"""Tests for the inquiry (purchase request) endpoints."""
import copy

import pytest
from flask import Flask

from inquiries import inquiries_bp, INQUIRIES


@pytest.fixture(name="client")
def client_fixture():
    """Create a test client and reset the mock inquiries after each test."""
    original_inquiries = copy.deepcopy(INQUIRIES)
    app = Flask(__name__)
    app.register_blueprint(inquiries_bp, url_prefix="/api/inquiries")
    yield app.test_client()
    INQUIRIES[:] = original_inquiries


# ---------- POST /api/inquiries ----------

def test_create_inquiry_with_budget(client):
    """POST a request with a budget returns 201 and fills in the seller."""
    response = client.post(
        "/api/inquiries",
        json={"listing_id": 2, "buyer_id": 1, "message": "Interested", "budget": 100},
    )
    assert response.status_code == 201
    body = response.get_json()
    assert body["inquiry_id"] == 5
    assert body["seller_id"] == 3
    assert body["status"] == "pending"


def test_create_inquiry_without_budget(client):
    """POST without a budget is allowed and stores the budget as null."""
    response = client.post(
        "/api/inquiries", json={"listing_id": 3, "buyer_id": 4, "message": "Still available?"}
    )
    assert response.status_code == 201
    assert response.get_json()["budget"] is None


def test_create_inquiry_bad_requests(client):
    """POST with missing fields or a bad budget returns 400."""
    missing = client.post("/api/inquiries", json={"listing_id": 1})
    bad_budget = client.post(
        "/api/inquiries",
        json={"listing_id": 1, "buyer_id": 1, "message": "hi", "budget": "cheap"},
    )
    assert missing.status_code == 400
    assert bad_budget.status_code == 400


def test_create_inquiry_unknown_listing(client):
    """POST for a listing that does not exist returns 404."""
    response = client.post(
        "/api/inquiries", json={"listing_id": 99, "buyer_id": 1, "message": "hi"}
    )
    assert response.status_code == 404


# ---------- GET /api/inquiries/<inquiry_id> ----------

def test_get_inquiry(client):
    """GET returns an existing inquiry and 404 for a missing one."""
    response = client.get("/api/inquiries/1")
    assert response.status_code == 200
    assert response.get_json()["buyer_id"] == 1
    assert client.get("/api/inquiries/99").status_code == 404


# ---------- GET /api/inquiries/mine ----------

def test_get_my_inquiries(client):
    """GET mine returns only the buyer's own inquiries."""
    response = client.get("/api/inquiries/mine?buyer_id=1")
    assert response.status_code == 200
    assert [inq["inquiry_id"] for inq in response.get_json()] == [1, 4]


def test_get_my_inquiries_requires_buyer(client):
    """GET mine without a buyer_id returns 400."""
    assert client.get("/api/inquiries/mine").status_code == 400


# ---------- GET /api/inquiries/seller ----------

def test_get_seller_inquiries(client):
    """GET seller returns requests on the seller's listings, optionally for one listing."""
    all_requests = client.get("/api/inquiries/seller?seller_id=2")
    one_listing = client.get("/api/inquiries/seller?seller_id=2&listing_id=4")
    assert all_requests.status_code == 200
    assert len(all_requests.get_json()) == 2
    assert len(one_listing.get_json()) == 1
    assert client.get("/api/inquiries/seller").status_code == 400


# ---------- GET /api/inquiries/approved ----------

def test_get_approved_inquiries(client):
    """GET approved returns only approved requests, optionally for one buyer."""
    response = client.get("/api/inquiries/approved")
    assert response.status_code == 200
    assert [inq["inquiry_id"] for inq in response.get_json()] == [3]
    assert client.get("/api/inquiries/approved?buyer_id=1").get_json() == []


# ---------- PATCH /api/inquiries/<inquiry_id>/status ----------

def test_approve_inquiry_rejects_other_pending(client):
    """Approving one request rejects the other pending requests on the same listing."""
    response = client.patch("/api/inquiries/2/status", json={"status": "approved"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "approved"
    assert client.get("/api/inquiries/1").get_json()["status"] == "rejected"


def test_reject_inquiry(client):
    """Rejecting a request only changes that request."""
    response = client.patch("/api/inquiries/1/status", json={"status": "rejected"})
    assert response.status_code == 200
    assert client.get("/api/inquiries/2").get_json()["status"] == "pending"


def test_update_inquiry_status_errors(client):
    """A bad status returns 400 and a missing inquiry returns 404."""
    bad = client.patch("/api/inquiries/1/status", json={"status": "maybe"})
    missing = client.patch("/api/inquiries/99/status", json={"status": "approved"})
    assert bad.status_code == 400
    assert missing.status_code == 404
