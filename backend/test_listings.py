"""Tests for the listing endpoints."""
import copy

import pytest
from flask import Flask

from listings import listings_bp, LISTINGS

NEW_LISTING = {
    "seller_id": 2,
    "title": "Bookshelf",
    "description": "Five shelf bookshelf",
    "price": 40,
    "category": "furniture",
}


@pytest.fixture(name="client")
def client_fixture():
    """Create a test client and reset the mock listings after each test."""
    original_listings = copy.deepcopy(LISTINGS)
    app = Flask(__name__)
    app.register_blueprint(listings_bp, url_prefix="/api/listings")
    yield app.test_client()
    LISTINGS[:] = original_listings


# ---------- GET /api/listings ----------

def test_get_all_listings(client):
    """GET all listings returns 200 and every mock listing."""
    response = client.get("/api/listings")
    assert response.status_code == 200
    assert len(response.get_json()) == 4


def test_filter_listings_by_seller(client):
    """GET with seller_id only returns that seller's listings."""
    response = client.get("/api/listings?seller_id=3")
    assert response.status_code == 200
    body = response.get_json()
    assert len(body) == 2
    assert all(item["seller_id"] == 3 for item in body)


def test_filter_listings_by_tag_and_price(client):
    """GET with a tag and max_price only returns listings matching both."""
    response = client.get("/api/listings?tag=furniture&max_price=100")
    assert response.status_code == 200
    titles = [item["title"] for item in response.get_json()]
    assert titles == ["Red Couch", "TV Stand"]


# ---------- GET /api/listings/<listing_id> ----------

def test_get_listing_found(client):
    """GET an existing listing returns 200 and that listing."""
    response = client.get("/api/listings/1")
    assert response.status_code == 200
    assert response.get_json()["title"] == "Red Couch"


def test_get_listing_not_found(client):
    """GET a missing listing returns 404."""
    response = client.get("/api/listings/99")
    assert response.status_code == 404
    assert response.get_json()["error"] == "NOT FOUND"


# ---------- POST /api/listings ----------

def test_create_listing_success(client):
    """POST with every required field returns 201 and the listing can be fetched."""
    response = client.post("/api/listings", json=NEW_LISTING)
    assert response.status_code == 201
    body = response.get_json()
    assert body["listing_id"] == 5
    assert body["status"] == "available"
    assert client.get("/api/listings/5").get_json()["title"] == "Bookshelf"


def test_create_listing_missing_fields(client):
    """POST without the required fields returns 400."""
    response = client.post("/api/listings", json={"title": "Chair"})
    assert response.status_code == 400


def test_create_listing_bad_price(client):
    """POST with a price that is not a number returns 400."""
    response = client.post("/api/listings", json=dict(NEW_LISTING, price="free"))
    assert response.status_code == 400


# ---------- PATCH /api/listings/<listing_id> ----------

def test_update_listing_success(client):
    """PATCH changes editable fields and ignores listing_id."""
    response = client.patch("/api/listings/1", json={"price": 75, "listing_id": 50})
    assert response.status_code == 200
    body = response.get_json()
    assert body["price"] == 75
    assert body["listing_id"] == 1


def test_update_listing_errors(client):
    """PATCH with no body returns 400 and a missing listing returns 404."""
    assert client.patch("/api/listings/1").status_code == 400
    assert client.patch("/api/listings/99", json={"price": 5}).status_code == 404


# ---------- DELETE /api/listings/<listing_id> ----------

def test_delete_listing(client):
    """DELETE removes the listing, so it can no longer be fetched or deleted."""
    assert client.delete("/api/listings/2").status_code == 200
    assert client.get("/api/listings/2").status_code == 404
    assert client.delete("/api/listings/2").status_code == 404


# ---------- /api/listings/<listing_id>/images ----------

def test_get_listing_images(client):
    """GET images returns the image list for a listing."""
    response = client.get("/api/listings/1/images")
    assert response.status_code == 200
    assert len(response.get_json()["images"]) == 1


def test_add_listing_image(client):
    """POST an image url adds it to the listing."""
    response = client.post(
        "/api/listings/1/images",
        json={"image_url": "https://example.com/images/couch-2.jpg"},
    )
    assert response.status_code == 201
    assert len(response.get_json()["images"]) == 2


def test_add_listing_image_missing_url(client):
    """POST images without an image_url returns 400."""
    response = client.post("/api/listings/1/images", json={})
    assert response.status_code == 400
