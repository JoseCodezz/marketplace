"""HTTP tests for the payment endpoints, run against the real app."""

VALID_CARD = "4111111111111111"


# ---------- POST /api/payments/checkout ----------

def test_checkout_approved_request(api):
    """Paying for an approved request creates a paid order and a payment."""
    api("PATCH", "/api/inquiries/2/status", {"status": "approved"})
    status, data = api(
        "POST", "/api/payments/checkout", {"inquiry_id": 2, "card_number": VALID_CARD}
    )
    receipt_status, _ = api("GET", "/api/orders/2/receipt")
    assert status == 201
    assert data["order"]["title"] == "Red Couch"
    assert data["order"]["total"] == 89.0
    assert data["payment"]["card_last_four"] == "1111"
    assert receipt_status == 200


def test_checkout_blocked_requests(api):
    """Pending requests and requests that were already paid for return 409."""
    pending, _ = api(
        "POST", "/api/payments/checkout", {"inquiry_id": 1, "card_number": VALID_CARD}
    )
    already_paid, _ = api(
        "POST", "/api/payments/checkout", {"inquiry_id": 3, "card_number": VALID_CARD}
    )
    assert pending == 409
    assert already_paid == 409


def test_checkout_bad_input(api):
    """Missing fields or a bad card return 400 and an unknown request returns 404."""
    no_body, _ = api("POST", "/api/payments/checkout")
    bad_card, _ = api("POST", "/api/payments/checkout", {"inquiry_id": 3, "card_number": "1234"})
    unknown, _ = api(
        "POST", "/api/payments/checkout", {"inquiry_id": 99, "card_number": VALID_CARD}
    )
    assert no_body == 400
    assert bad_card == 400
    assert unknown == 404


# ---------- GET /api/payments/<payment_id> ----------

def test_get_payment(api):
    """GET returns an existing payment and 404 for a missing one."""
    status, data = api("GET", "/api/payments/1")
    missing, _ = api("GET", "/api/payments/99")
    assert status == 200
    assert data["status"] == "succeeded"
    assert missing == 404


# ---------- POST /api/payments/webhook ----------

def test_webhook_refund(api):
    """A refunded webhook updates the payment and its order."""
    status, _ = api("POST", "/api/payments/webhook", {"payment_id": 1, "status": "refunded"})
    _, payment = api("GET", "/api/payments/1")
    _, order = api("GET", "/api/orders/1")
    assert status == 200
    assert payment["status"] == "refunded"
    assert order["status"] == "refunded"


def test_webhook_errors(api):
    """A bad status returns 400 and an unknown payment returns 404."""
    bad, _ = api("POST", "/api/payments/webhook", {"payment_id": 1, "status": "maybe"})
    missing, _ = api("POST", "/api/payments/webhook", {"payment_id": 99, "status": "failed"})
    assert bad == 400
    assert missing == 404
