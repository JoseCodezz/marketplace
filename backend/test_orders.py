"""Tests for the order endpoints."""
import copy

import pytest
from flask import Flask

from orders import orders_bp, ORDERS


@pytest.fixture(name="client")
def client_fixture():
    """Create a test client and reset the mock orders after each test."""
    original_orders = copy.deepcopy(ORDERS)
    app = Flask(__name__)
    app.register_blueprint(orders_bp, url_prefix="/api/orders")
    yield app.test_client()
    ORDERS[:] = original_orders


# ---------- GET /api/orders ----------

def test_get_buyer_orders(client):
    """GET with a buyer_id returns only that buyer's orders."""
    response = client.get("/api/orders?buyer_id=3")
    assert response.status_code == 200
    assert [order["title"] for order in response.get_json()] == ["TV Stand"]
    assert client.get("/api/orders?buyer_id=1").get_json() == []


def test_get_seller_orders(client):
    """GET with a seller_id returns the orders for that seller's items."""
    response = client.get("/api/orders?seller_id=2")
    assert response.status_code == 200
    assert len(response.get_json()) == 1


def test_get_orders_requires_id(client):
    """GET without a buyer_id or seller_id returns 400."""
    assert client.get("/api/orders").status_code == 400


# ---------- GET /api/orders/<order_id> ----------

def test_get_order(client):
    """GET returns an existing order and 404 for a missing one."""
    response = client.get("/api/orders/1")
    assert response.status_code == 200
    assert response.get_json()["total"] == 60.0
    assert client.get("/api/orders/99").status_code == 404


# ---------- GET /api/orders/<order_id>/receipt ----------

def test_get_order_receipt(client):
    """GET receipt returns the receipt details for an order."""
    response = client.get("/api/orders/1/receipt")
    assert response.status_code == 200
    body = response.get_json()
    assert body["receipt_number"] == "R-00001"
    assert body["amount_paid"] == 60.0
    assert client.get("/api/orders/99/receipt").status_code == 404
