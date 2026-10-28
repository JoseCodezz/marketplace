"""HTTP tests for the inquiry (purchase request) endpoints, run against the real app."""


# ---------- POST /api/inquiries ----------

def test_create_inquiry_with_budget(api):
    """POST a request with a budget returns 201 and fills in the seller."""
    status, data = api(
        "POST",
        "/api/inquiries",
        {"listing_id": 2, "buyer_id": 1, "message": "Interested", "budget": 100},
    )
    assert status == 201
    assert data["inquiry_id"] == 5
    assert data["seller_id"] == 3
    assert data["status"] == "pending"


def test_create_inquiry_without_budget(api):
    """POST without a budget is allowed and stores the budget as null."""
    status, data = api(
        "POST", "/api/inquiries", {"listing_id": 3, "buyer_id": 4, "message": "Available?"}
    )
    assert status == 201
    assert data["budget"] is None


def test_create_inquiry_bad_requests(api):
    """POST with missing fields or a bad budget returns 400."""
    missing, _ = api("POST", "/api/inquiries", {"listing_id": 1})
    bad_budget, _ = api(
        "POST",
        "/api/inquiries",
        {"listing_id": 1, "buyer_id": 1, "message": "hi", "budget": "cheap"},
    )
    assert missing == 400
    assert bad_budget == 400


def test_create_inquiry_unknown_listing(api):
    """POST for a listing that does not exist returns 404."""
    status, _ = api("POST", "/api/inquiries", {"listing_id": 99, "buyer_id": 1, "message": "hi"})
    assert status == 404


# ---------- GET /api/inquiries/<inquiry_id> ----------

def test_get_inquiry(api):
    """GET returns an existing inquiry and 404 for a missing one."""
    status, data = api("GET", "/api/inquiries/1")
    missing, _ = api("GET", "/api/inquiries/99")
    assert status == 200
    assert data["buyer_id"] == 1
    assert missing == 404


# ---------- GET /api/inquiries/mine ----------

def test_get_my_inquiries(api):
    """GET mine returns only the buyer's own inquiries."""
    status, data = api("GET", "/api/inquiries/mine?buyer_id=1")
    assert status == 200
    assert [inq["inquiry_id"] for inq in data] == [1, 4]


def test_get_my_inquiries_requires_buyer(api):
    """GET mine without a buyer_id returns 400."""
    status, _ = api("GET", "/api/inquiries/mine")
    assert status == 400


# ---------- GET /api/inquiries/seller ----------

def test_get_seller_inquiries(api):
    """GET seller returns requests on the seller's listings, optionally for one listing."""
    status, data = api("GET", "/api/inquiries/seller?seller_id=2")
    _, one_listing = api("GET", "/api/inquiries/seller?seller_id=2&listing_id=4")
    no_seller, _ = api("GET", "/api/inquiries/seller")
    assert status == 200
    assert len(data) == 2
    assert len(one_listing) == 1
    assert no_seller == 400


# ---------- GET /api/inquiries/approved ----------

def test_get_approved_inquiries(api):
    """GET approved returns only approved requests, optionally for one buyer."""
    status, data = api("GET", "/api/inquiries/approved")
    _, for_buyer = api("GET", "/api/inquiries/approved?buyer_id=1")
    assert status == 200
    assert [inq["inquiry_id"] for inq in data] == [3]
    assert for_buyer == []


# ---------- PATCH /api/inquiries/<inquiry_id>/status ----------

def test_approve_inquiry_rejects_other_pending(api):
    """Approving one request rejects the other pending requests on the same listing."""
    status, data = api("PATCH", "/api/inquiries/2/status", {"status": "approved"})
    _, other = api("GET", "/api/inquiries/1")
    assert status == 200
    assert data["status"] == "approved"
    assert other["status"] == "rejected"


def test_reject_inquiry(api):
    """Rejecting a request only changes that request."""
    status, _ = api("PATCH", "/api/inquiries/1/status", {"status": "rejected"})
    _, other = api("GET", "/api/inquiries/2")
    assert status == 200
    assert other["status"] == "pending"


def test_update_inquiry_status_errors(api):
    """A bad status returns 400 and a missing inquiry returns 404."""
    bad, _ = api("PATCH", "/api/inquiries/1/status", {"status": "maybe"})
    missing, _ = api("PATCH", "/api/inquiries/99/status", {"status": "approved"})
    assert bad == 400
    assert missing == 404
