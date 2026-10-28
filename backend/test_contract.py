"""HTTP regressions for contract coverage, validation and the complete purchase flow."""
import re

import pytest

from main import API_CONTRACT, app


BODY_OPERATIONS = [
    (method.upper(), re.sub(r"\{\w+\}", "1", path))
    for path, methods in API_CONTRACT["paths"].items()
    for method, operation in methods.items()
    if any(parameter["in"] == "body" for parameter in operation["parameters"])
]


def test_health_and_published_contract(api):
    """Health and served Swagger cover every implemented application operation."""
    status, health = api("GET", "/health")
    assert (status, health) == (200, {"status": "ok"})
    status, spec = api("GET", "/apispec_1.json")
    assert status == 200
    actual = {
        (method.lower(), re.sub(r"<int:(\w+)>", r"{\1}", rule.rule))
        for rule in app.url_map.iter_rules()
        if rule.rule.startswith("/api/") or rule.rule == "/health"
        for method in rule.methods - {"HEAD", "OPTIONS"}
    }
    documented = {(method, path) for path, methods in spec["paths"].items()
                  for method in methods}
    assert actual == documented
    assert len(actual) == 30
    assert spec["definitions"] == API_CONTRACT["definitions"]
    assert all("schema" in response for methods in spec["paths"].values()
               for operation in methods.values() for response in operation["responses"].values())


@pytest.mark.parametrize("method,path", BODY_OPERATIONS)
@pytest.mark.parametrize("body", [["not", "an", "object"], "text", 7, True])
def test_non_object_json_is_rejected(api, method, path, body):
    """Every body-consuming route rejects non-object JSON with a JSON 400."""
    status, data = api(method, path, body)
    assert status == 400
    assert isinstance(data["error"], str)


@pytest.mark.parametrize("method,path", BODY_OPERATIONS)
def test_malformed_json_is_rejected(api, method, path):
    """Malformed JSON never reaches the route's mock-data mutation."""
    status, data = api(method, path, raw=b'{"unfinished":')
    assert status == 400
    assert "error" in data


@pytest.mark.parametrize("path", [
    "/api/listings?seller_id=oops", "/api/listings?max_price=NaN",
    "/api/listings?max_price=-1", "/api/inquiries/mine?buyer_id=0",
    "/api/inquiries/seller?seller_id=2&listing_id=bad",
    "/api/inquiries/approved?buyer_id=bad", "/api/conversations?user_id=-1",
    "/api/orders?buyer_id=bad&seller_id=2",
])
def test_invalid_query_filters(api, path):
    """Invalid filters return 400 instead of unintentionally broad results."""
    status, data = api("GET", path)
    assert status == 400
    assert "error" in data


@pytest.mark.parametrize("body", [
    {"price": -1}, {"price": True}, {"price": float("inf")}, {"price": "free"},
    {"tags": "furniture"}, {"tags": [3]}, {"title": "  "}, {"description": None},
])
def test_invalid_listing_patch_does_not_mutate(api, body):
    """Reject invalid editable values without corrupting subsequent listing reads."""
    _, before = api("GET", "/api/listings/1")
    status, _ = api("PATCH", "/api/listings/1", body)
    _, after = api("GET", "/api/listings/1")
    assert status == 400
    assert before == after


def test_input_formats_and_json_errors(api):
    """Reject invalid email, image URL, IDs and whitespace-only messages."""
    cases = [
        ("PATCH", "/api/users/1", {"email": "bad"}),
        ("POST", "/api/listings/1/images", {"image_url": "file:///private.png"}),
        ("POST", "/api/conversations/1/messages", {"sender_id": True, "text": "Hi"}),
        ("POST", "/api/conversations/1/messages", {"sender_id": 1, "text": "  "}),
        ("POST", "/api/payments/webhook", {"payment_id": "1", "status": "refunded"}),
    ]
    for method, path, body in cases:
        status, data = api(method, path, body)
        assert status == 400
        assert "error" in data
    assert api("GET", "/api/missing")[0] == 404
    assert api("PUT", "/health")[0] == 405


def test_purchase_lifecycle_preserves_single_buyer(api):
    """Approval reserves an item; it cannot be reassigned, edited or deleted before payment."""
    approved, inquiry = api("PATCH", "/api/inquiries/2/status", {"status": "approved"})
    assert approved == 200
    assert inquiry["status"] == "approved"
    assert api("GET", "/api/listings/1")[1]["status"] == "reserved"
    assert api("PATCH", "/api/inquiries/1/status", {"status": "approved"})[0] == 409
    assert api("POST", "/api/inquiries", {
        "listing_id": 1, "buyer_id": 1, "message": "Still available?"})[0] == 409
    assert api("PATCH", "/api/listings/1", {"price": 0})[0] == 409
    assert api("DELETE", "/api/listings/1")[0] == 409
    status, checkout = api("POST", "/api/payments/checkout", {
        "inquiry_id": 2, "card_number": "4111111111111111"})
    assert status == 201
    assert checkout["order"]["total"] == 89.0
    assert "card_number" not in checkout["payment"]
    assert api("GET", "/api/listings/1")[1]["status"] == "sold"
    assert api("POST", "/api/payments/checkout", {
        "inquiry_id": 2, "card_number": "4111111111111111"})[0] == 409
    receipt_status, receipt = api("GET", "/api/orders/2/receipt")
    assert receipt_status == 200
    assert receipt["amount_paid"] == 89.0


def test_seller_cannot_request_own_item(api):
    """A seller cannot become the buyer of their own available listing."""
    status, _ = api("POST", "/api/inquiries", {
        "listing_id": 1, "buyer_id": 3, "message": "Mine"})
    assert status == 409
