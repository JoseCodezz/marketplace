"""Tests for the payment endpoints."""
import copy

import pytest
from flask import Flask

from inquiries import inquiries_bp, INQUIRIES
from listings import LISTINGS
from orders import orders_bp, ORDERS
from payments import payments_bp, PAYMENTS

VALID_CARD = "4111111111111111"


@pytest.fixture(name="client")
def client_fixture():
    """Create a test client with payment, inquiry, and order routes, and reset mock data."""
    saved = copy.deepcopy((PAYMENTS, ORDERS, INQUIRIES, LISTINGS))
    app = Flask(__name__)
    app.register_blueprint(payments_bp, url_prefix="/api/payments")
    app.register_blueprint(inquiries_bp, url_prefix="/api/inquiries")
    app.register_blueprint(orders_bp, url_prefix="/api/orders")
    yield app.test_client()
    PAYMENTS[:], ORDERS[:], INQUIRIES[:], LISTINGS[:] = saved


# ---------- POST /api/payments/checkout ----------

def test_checkout_approved_request(client):
    """Paying for an approved request creates a paid order and a payment."""
    client.patch("/api/inquiries/2/status", json={"status": "approved"})
    response = client.post(
        "/api/payments/checkout", json={"inquiry_id": 2, "card_number": VALID_CARD}
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["order"]["title"] == "Red Couch"
    assert body["order"]["total"] == 89.0
    assert body["payment"]["card_last_four"] == "1111"
    assert client.get("/api/orders/2/receipt").status_code == 200


def test_checkout_blocked_requests(client):
    """Pending requests and requests that were already paid for return 409."""
    pending = client.post(
        "/api/payments/checkout", json={"inquiry_id": 1, "card_number": VALID_CARD}
    )
    already_paid = client.post(
        "/api/payments/checkout", json={"inquiry_id": 3, "card_number": VALID_CARD}
    )
    assert pending.status_code == 409
    assert already_paid.status_code == 409


def test_checkout_bad_input(client):
    """Missing fields or a bad card return 400 and an unknown request returns 404."""
    assert client.post("/api/payments/checkout").status_code == 400
    bad_card = client.post(
        "/api/payments/checkout", json={"inquiry_id": 3, "card_number": "1234"}
    )
    unknown = client.post(
        "/api/payments/checkout", json={"inquiry_id": 99, "card_number": VALID_CARD}
    )
    assert bad_card.status_code == 400
    assert unknown.status_code == 404


# ---------- GET /api/payments/<payment_id> ----------

def test_get_payment(client):
    """GET returns an existing payment and 404 for a missing one."""
    response = client.get("/api/payments/1")
    assert response.status_code == 200
    assert response.get_json()["status"] == "succeeded"
    assert client.get("/api/payments/99").status_code == 404


# ---------- POST /api/payments/webhook ----------

def test_webhook_refund(client):
    """A refunded webhook updates the payment and its order."""
    response = client.post("/api/payments/webhook", json={"payment_id": 1, "status": "refunded"})
    assert response.status_code == 200
    assert client.get("/api/payments/1").get_json()["status"] == "refunded"
    assert client.get("/api/orders/1").get_json()["status"] == "refunded"


def test_webhook_errors(client):
    """A bad status returns 400 and an unknown payment returns 404."""
    bad = client.post("/api/payments/webhook", json={"payment_id": 1, "status": "maybe"})
    missing = client.post("/api/payments/webhook", json={"payment_id": 99, "status": "failed"})
    assert bad.status_code == 400
    assert missing.status_code == 404
