"""HTTP tests for the order endpoints, run against the real app."""


# ---------- GET /api/orders ----------

def test_get_buyer_orders(api):
    """GET with a buyer_id returns only that buyer's orders."""
    status, data = api("GET", "/api/orders?buyer_id=3")
    _, other_buyer = api("GET", "/api/orders?buyer_id=1")
    assert status == 200
    assert [order["title"] for order in data] == ["TV Stand"]
    assert other_buyer == []


def test_get_seller_orders(api):
    """GET with a seller_id returns the orders for that seller's items."""
    status, data = api("GET", "/api/orders?seller_id=2")
    assert status == 200
    assert len(data) == 1


def test_get_orders_requires_id(api):
    """GET without a buyer_id or seller_id returns 400."""
    status, _ = api("GET", "/api/orders")
    assert status == 400


# ---------- GET /api/orders/<order_id> ----------

def test_get_order(api):
    """GET returns an existing order and 404 for a missing one."""
    status, data = api("GET", "/api/orders/1")
    missing, _ = api("GET", "/api/orders/99")
    assert status == 200
    assert data["total"] == 60.0
    assert missing == 404


# ---------- GET /api/orders/<order_id>/receipt ----------

def test_get_order_receipt(api):
    """GET receipt returns the receipt details for an order."""
    status, data = api("GET", "/api/orders/1/receipt")
    missing, _ = api("GET", "/api/orders/99/receipt")
    assert status == 200
    assert data["receipt_number"] == "R-00001"
    assert data["amount_paid"] == 60.0
    assert missing == 404
