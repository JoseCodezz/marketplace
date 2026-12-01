"""HTTP boundaries and checks against committed SQLite rows."""
import sqlite3
from pathlib import Path

import pytest

import db
from db import connect, init_db
from main import app


def test_account_changes(api, db_rows):
    """Account creation and profile edits persist."""
    account = {"first_name": "Sam", "last_name": "Lee", "email": "sam@example.com",
               "password": "test-password"}
    status, user = api("POST", "/api/auth/register", account)
    assert status == 201
    stored = db_rows("SELECT * FROM users WHERE user_id = ?", (user["user_id"],))[0]
    assert stored["email"] == account["email"]
    status, _ = api("PATCH", f"/api/users/{user['user_id']}", {"first_name": "Samuel"})
    assert status == 200
    assert db_rows("SELECT first_name FROM users WHERE email = ?",
                   (account["email"],))[0]["first_name"] == "Samuel"
    status, logged_in = api("POST", "/api/auth/login",
                            {"email": account["email"], "password": account["password"]})
    assert status == 200
    assert logged_in["first_name"] == "Samuel"


def test_listing_changes(api, db_rows, logged_in_as):
    """Listing edits, tag links, images, and deletion reach SQLite."""
    logged_in_as(2)
    status, listing = api("POST", "/api/listings", {
        "seller_id": 2, "title": "Chair", "description": "Wooden chair", "price": 0,
        "category": "furniture", "tags": ["wood", "wood"],
    })
    assert status == 201
    listing_id = listing["listing_id"]
    path = f"/api/listings/{listing_id}"
    assert db_rows("SELECT price FROM listings WHERE listing_id = ?",
                   (listing_id,))[0]["price"] == 0
    assert len(db_rows("SELECT * FROM listing_tags WHERE listing_id = ?", (listing_id,))) == 1
    status, _ = api("PATCH", path, {"price": 25, "tags": ["home"]})
    assert status == 200
    assert db_rows("SELECT price FROM listings WHERE listing_id = ?",
                   (listing_id,))[0]["price"] == 25
    tags = db_rows("SELECT t.name FROM tags t JOIN listing_tags lt ON t.tag_id = lt.tag_id "
                   "WHERE lt.listing_id = ?", (listing_id,))
    assert tags == [{"name": "home"}]
    status, _ = api("POST", path + "/images", {"image_url": "https://example.com/chair.jpg"})
    assert status == 201
    assert db_rows("SELECT image_url FROM listing_images WHERE listing_id = ?",
                   (listing_id,)) == [{"image_url": "https://example.com/chair.jpg"}]
    status, _ = api("DELETE", path)
    assert status == 200
    for table in ("listings", "listing_tags", "listing_images"):
        assert db_rows(f"SELECT * FROM {table} WHERE listing_id = ?", (listing_id,)) == []


def test_request_decisions(api, db_rows):
    """Request details and the seller's decision are committed together."""
    status, inquiry = api("POST", "/api/inquiries", {
        "listing_id": 2, "buyer_id": 1, "message": "Can pick up today", "budget": 0,
    })
    assert status == 201
    stored = db_rows("SELECT * FROM inquiries WHERE inquiry_id = ?", (inquiry["inquiry_id"],))[0]
    assert stored["budget"] == 0
    assert stored["message"] == "Can pick up today"
    status, _ = api("PATCH", "/api/inquiries/2/status", {"status": "approved"})
    assert status == 200
    assert db_rows("SELECT inquiry_id, status FROM inquiries WHERE listing_id = 1 "
                   "ORDER BY inquiry_id") == [
        {"inquiry_id": 1, "status": "rejected"}, {"inquiry_id": 2, "status": "approved"},
    ]
    status, _ = api("PATCH", "/api/inquiries/1/status", {"status": "approved"})
    assert status == 409
    assert len(db_rows("SELECT * FROM inquiries WHERE listing_id = 1 AND status = 'approved'")) == 1


def test_cannot_approve_unavailable_listing(api, db_rows, logged_in_as):
    """Marking an item sold prevents approval of its pending requests."""
    logged_in_as(3)
    status, _ = api("PATCH", "/api/listings/1", {"status": "sold"})
    assert status == 200
    status, _ = api("PATCH", "/api/inquiries/2/status", {"status": "approved"})
    assert status == 409
    assert db_rows("SELECT status FROM inquiries WHERE listing_id = 1") == [
        {"status": "pending"}, {"status": "pending"},
    ]


def test_message_changes(api, db_rows):
    """Conversation creation, sending, and read receipts persist."""
    status, convo = api("POST", "/api/conversations",
                        {"listing_id": 2, "buyer_id": 4, "seller_id": 3})
    assert status == 201
    convo_id = convo["conversation_id"]
    assert db_rows("SELECT * FROM conversations WHERE conversation_id = ?", (convo_id,)) == [convo]
    path = f"/api/conversations/{convo_id}"
    status, message = api("POST", path + "/messages", {"sender_id": 4, "text": "Pickup today?"})
    assert status == 201
    stored = db_rows("SELECT * FROM messages WHERE message_id = ?", (message["message_id"],))[0]
    assert stored["text"] == "Pickup today?"
    assert stored["read"] == 0
    status, _ = api("PATCH", path + "/read", {"user_id": 3})
    assert status == 200
    assert db_rows("SELECT read FROM messages WHERE message_id = ?",
                   (message["message_id"],))[0]["read"] == 1


def test_checkout_and_refund(api, db_rows):
    """Checkout writes every related record and cannot be repeated."""
    api("PATCH", "/api/inquiries/2/status", {"status": "approved"})
    payload = {"inquiry_id": 2, "card_number": "4111111111111111"}
    status, result = api("POST", "/api/payments/checkout", payload)
    assert status == 201
    order_id = result["order"]["order_id"]
    payment_id = result["payment"]["payment_id"]
    assert db_rows("SELECT * FROM orders WHERE order_id = ?", (order_id,)) == [result["order"]]
    assert db_rows("SELECT * FROM payments WHERE payment_id = ?",
                   (payment_id,)) == [result["payment"]]
    assert db_rows("SELECT receipt_number FROM receipts WHERE order_id = ?",
                   (order_id,)) == [{"receipt_number": f"R-{order_id:05d}"}]
    assert db_rows("SELECT status FROM listings WHERE listing_id = 1") == [{"status": "sold"}]
    status, _ = api("POST", "/api/payments/checkout", payload)
    assert status == 409
    assert len(db_rows("SELECT * FROM orders WHERE inquiry_id = 2")) == 1
    status, _ = api("POST", "/api/payments/webhook",
                    {"payment_id": payment_id, "status": "refunded"})
    assert status == 200
    assert db_rows("SELECT status FROM payments WHERE payment_id = ?",
                   (payment_id,)) == [{"status": "refunded"}]
    assert db_rows("SELECT status FROM orders WHERE order_id = ?",
                   (order_id,)) == [{"status": "refunded"}]


def test_checkout_rollback(api, database, db_rows):
    """A receipt constraint failure must not leave a partial sale."""
    conn = connect(database)
    with conn:
        conn.execute("UPDATE receipts SET receipt_number = 'R-00002' WHERE receipt_id = 1")
    conn.close()
    api("PATCH", "/api/inquiries/2/status", {"status": "approved"})
    status, _ = api("POST", "/api/payments/checkout",
                    {"inquiry_id": 2, "card_number": "4111111111111111"})
    assert status == 409
    assert len(db_rows("SELECT * FROM orders")) == 1
    assert len(db_rows("SELECT * FROM payments")) == 1
    assert db_rows("SELECT status FROM listings WHERE listing_id = 1") == [{"status": "available"}]


@pytest.mark.parametrize("price", [-1, -0.01, "free", True, None, 10 ** 400])
def test_invalid_prices(api, db_rows, logged_in_as, price):
    """Invalid prices must not alter stored listings."""
    logged_in_as(3)
    status, _ = api("PATCH", "/api/listings/1", {"price": price})
    assert status == 400
    assert db_rows("SELECT price FROM listings WHERE listing_id = 1") == [{"price": 89}]


@pytest.mark.parametrize("budget", [-1, "cheap", True])
def test_invalid_budgets(api, db_rows, budget):
    """Invalid budgets must not create requests."""
    status, _ = api("POST", "/api/inquiries",
                    {"listing_id": 2, "buyer_id": 1, "message": "Interested", "budget": budget})
    assert status == 400
    assert len(db_rows("SELECT * FROM inquiries")) == 4


@pytest.fixture(name="owner_of_listing_1")
def owner_of_listing_1_fixture(logged_in_as):
    """Log in as user 3, who owns listings 1 and 2."""
    logged_in_as(3)


@pytest.mark.parametrize("method,path", [
    ("POST", "/api/auth/register"), ("POST", "/api/auth/login"),
    ("PATCH", "/api/users/1"), ("POST", "/api/listings"), ("PATCH", "/api/listings/1"),
    ("POST", "/api/listings/1/images"), ("POST", "/api/inquiries"),
    ("PATCH", "/api/inquiries/1/status"), ("POST", "/api/conversations"),
    ("POST", "/api/conversations/1/messages"), ("PATCH", "/api/conversations/1/read"),
    ("POST", "/api/payments/checkout"), ("POST", "/api/payments/webhook"),
])
@pytest.mark.parametrize("body", [[], "wrong shape", 1, True])
@pytest.mark.usefixtures("owner_of_listing_1")
def test_json_object_required(api, db_rows, method, path, body):
    """Reject non-object JSON before writing to the database."""
    before = db_rows("SELECT * FROM users")
    status, _ = api(method, path, body)
    assert status == 400
    assert db_rows("SELECT * FROM users") == before
    assert len(db_rows("SELECT * FROM listings")) == 4
    assert len(db_rows("SELECT * FROM inquiries")) == 4
    assert len(db_rows("SELECT * FROM conversations")) == 2
    assert len(db_rows("SELECT * FROM messages")) == 4
    assert len(db_rows("SELECT * FROM orders")) == 1


@pytest.mark.parametrize("path", [
    "/api/listings?seller_id=bad", "/api/listings?max_price=-1",
    "/api/inquiries/mine?buyer_id=0", "/api/inquiries/seller?seller_id=2&listing_id=bad",
    "/api/inquiries/approved?buyer_id=bad", "/api/conversations?user_id=0",
    "/api/orders?seller_id=bad",
])
def test_invalid_query_ids(api, db_rows, path):
    """Invalid query parameters are rejected without changing records."""
    before = db_rows("SELECT * FROM listings")
    status, _ = api("GET", path)
    assert status == 400
    assert db_rows("SELECT * FROM listings") == before


def test_missing_related_records(api, db_rows, logged_in_as):
    """Foreign key references must exist before an insert."""
    logged_in_as(99)
    status, _ = api("POST", "/api/listings", {
        "seller_id": 99, "title": "Chair", "description": "Wooden", "price": 5,
        "category": "furniture",
    })
    assert status == 404
    status, _ = api("POST", "/api/inquiries",
                    {"listing_id": 2, "buyer_id": 99, "message": "Interested"})
    assert status == 404
    status, _ = api("POST", "/api/conversations",
                    {"listing_id": 99, "buyer_id": 1, "seller_id": 3})
    assert status == 404
    assert len(db_rows("SELECT * FROM listings")) == 4
    assert len(db_rows("SELECT * FROM inquiries")) == 4
    assert len(db_rows("SELECT * FROM conversations")) == 2


def test_duplicate_email_and_referenced_listing(api, db_rows, logged_in_as):
    """Constraint failures preserve existing data."""
    logged_in_as(3)
    status, _ = api("PATCH", "/api/users/1", {"first_name": "Changed", "email": "gs@uconn.edu"})
    assert status == 409
    assert db_rows("SELECT first_name FROM users WHERE user_id = 1") == [{"first_name": "jose"}]
    status, _ = api("DELETE", "/api/listings/1")
    assert status == 409
    assert len(db_rows("SELECT * FROM listings WHERE listing_id = 1")) == 1
    assert len(db_rows("SELECT * FROM inquiries WHERE listing_id = 1")) == 2


def test_initialization_preserves_changes(api, database, db_rows):
    """Repeated startup leaves existing user changes intact."""
    status, _ = api("PATCH", "/api/users/1", {"first_name": "Joe"})
    assert status == 200
    init_db(database)
    status, user = api("GET", "/api/users/1")
    assert status == 200
    assert user["first_name"] == "Joe"
    assert len(db_rows("SELECT * FROM users")) == 4
    assert db_rows("PRAGMA foreign_key_check") == []


@pytest.mark.parametrize("invalid_seed", [False, True])
def test_initialization_scripts(api, database, monkeypatch, invalid_seed):
    """Quoted semicolons survive initialization, and failed seeds roll back the schema."""
    source = Path(db.__file__).parent
    scripts = database.parent / "init-scripts"
    scripts.mkdir()
    (scripts / "schema.sql").write_text(
        (source / "schema.sql").read_text(encoding="utf-8"), encoding="utf-8")
    seed = (source / "seed.sql").read_text(encoding="utf-8").replace("'jose'", "'jose; junior'", 1)
    seed_path = scripts / "seed.sql"
    seed_path.write_text(seed, encoding="utf-8")
    monkeypatch.setattr(db, "__file__", str(scripts / "db.py"))
    fresh = database.parent / "initialized.db"
    if invalid_seed:
        seed_path.write_text(seed + "\nINSERT INTO missing_table VALUES (1);", encoding="utf-8")
        with pytest.raises(sqlite3.OperationalError):
            init_db(fresh)
        conn = connect(fresh)
        assert conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall() == []
        conn.close()
        seed_path.write_text(seed, encoding="utf-8")
    init_db(fresh)
    init_db(fresh)
    monkeypatch.setitem(app.config, "DATABASE", str(fresh))
    status, user = api("GET", "/api/users/1")
    assert status == 200
    assert user["first_name"] == "jose; junior"
    conn = connect(fresh)
    assert conn.execute("SELECT count(*) FROM users").fetchone()[0] == 4
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    conn.close()


def test_api_docs(api):
    """Every application operation is present in generated Swagger."""
    status, spec = api("GET", "/apispec_1.json")
    assert status == 200
    assert sum(len(methods) for methods in spec["paths"].values()) == 31
    assert "get" in spec["paths"]["/api/auth/me"]
    assert "post" in spec["paths"]["/api/payments/checkout"]
    assert "patch" in spec["paths"]["/api/conversations/{conversation_id}/read"]
    assert "get" in spec["paths"]["/health"]


@pytest.mark.parametrize("path", [
    "/api/users/", "/api/listings/", "/api/inquiries/", "/api/orders/", "/api/payments/",
])
def test_id_above_sqlite_limit(api, db_rows, path):
    """An out-of-range path ID is a missing resource, not a database error."""
    status, _ = api("GET", path + str(2 ** 63))
    assert status == 404
    assert len(db_rows("SELECT * FROM listings")) == 4


def test_large_query_and_body_ids(api, db_rows):
    """Reject IDs that cannot be stored as SQLite integers."""
    status, _ = api("GET", f"/api/inquiries/mine?buyer_id={2 ** 63}")
    assert status == 400
    status, _ = api("GET", f"/api/listings?seller_id={2 ** 63}")
    assert status == 400
    status, _ = api("POST", "/api/inquiries",
                    {"listing_id": 2, "buyer_id": 2 ** 63, "message": "Interested"})
    assert status == 400
    assert len(db_rows("SELECT * FROM inquiries")) == 4


def test_marketplace_purchase(api, db_rows, logged_in_as):
    """Run a seller listing through buyer approval, messages, and a stored receipt."""
    logged_in_as(2)
    status, listing = api("POST", "/api/listings", {
        "seller_id": 2, "title": "TV stand", "description": "Ready for pickup",
        "price": 30, "category": "furniture",
    })
    assert status == 201
    listing_id = listing["listing_id"]
    status, inquiry = api("POST", "/api/inquiries", {
        "listing_id": listing_id, "buyer_id": 1, "message": "I can pick it up today",
    })
    assert status == 201
    status, _ = api("PATCH", f"/api/inquiries/{inquiry['inquiry_id']}/status",
                    {"status": "approved"})
    assert status == 200
    status, convo = api("POST", "/api/conversations",
                        {"listing_id": listing_id, "buyer_id": 1, "seller_id": 2})
    assert status == 201
    status, _ = api("POST", f"/api/conversations/{convo['conversation_id']}/messages",
                    {"sender_id": 2, "text": "Pickup at 3 works"})
    assert status == 201
    status, purchase = api("POST", "/api/payments/checkout",
                           {"inquiry_id": inquiry["inquiry_id"], "card_number": "4111111111111111"})
    assert status == 201
    order_id = purchase["order"]["order_id"]
    status, receipt = api("GET", f"/api/orders/{order_id}/receipt")
    assert status == 200
    assert receipt["amount_paid"] == 30
    assert receipt["buyer_id"] == 1
    assert receipt["seller_id"] == 2
    assert db_rows("SELECT order_id FROM receipts WHERE order_id = ?", (order_id,))
    status, _ = api("PATCH", f"/api/listings/{listing_id}", {"price": 1, "status": "available"})
    assert status == 409
    assert db_rows("SELECT price, status FROM listings WHERE listing_id = ?",
                   (listing_id,)) == [{"price": 30, "status": "sold"}]
