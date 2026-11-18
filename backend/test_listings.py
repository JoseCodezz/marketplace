"""HTTP tests for the listing endpoints, run against the real app."""
import pytest

import auth

NEW_LISTING = {
    "seller_id": 2,
    "title": "Bookshelf",
    "description": "Five shelf bookshelf",
    "price": 40,
    "category": "furniture",
}


# ---------- GET /api/listings ----------

def test_get_all_listings(api):
    """GET all listings returns 200 and every mock listing."""
    status, data = api("GET", "/api/listings")
    assert status == 200
    assert len(data) == 4


def test_filter_listings_by_seller(api):
    """GET with seller_id only returns that seller's listings."""
    status, data = api("GET", "/api/listings?seller_id=3")
    assert status == 200
    assert len(data) == 2
    assert all(item["seller_id"] == 3 for item in data)


def test_filter_listings_by_tag_and_price(api):
    """GET with a tag and max_price only returns listings matching both."""
    status, data = api("GET", "/api/listings?tag=furniture&max_price=100")
    assert status == 200
    assert [item["title"] for item in data] == ["Red Couch", "TV Stand"]


def test_search_listings_by_title(api):
    """GET with q only returns listings whose title matches."""
    status, data = api("GET", "/api/listings?q=couch")
    assert status == 200
    assert [item["title"] for item in data] == ["Red Couch"]


def test_search_matches_description_ignoring_case(api):
    """GET with q matches the description and ignores capital letters."""
    status, data = api("GET", "/api/listings?q=SHELVES")
    assert status == 200
    assert [item["title"] for item in data] == ["TV Stand"]


def test_search_no_matches(api):
    """GET with q that matches nothing returns an empty list."""
    status, data = api("GET", "/api/listings?q=zzz")
    assert status == 200
    assert data == []


def test_search_blank_returns_everything(api):
    """GET with a blank q is ignored and returns every listing."""
    status, data = api("GET", "/api/listings?q=")
    assert status == 200
    assert len(data) == 4


def test_search_combines_with_other_filters(api):
    """GET with q and max_price only returns listings matching both."""
    status, data = api("GET", "/api/listings?q=wood&max_price=100")
    assert status == 200
    assert data == []


# ---------- GET /api/listings?seller=me ----------

@pytest.fixture(name="logged_in_as")
def logged_in_as_fixture(monkeypatch):
    """Pretend a user is logged in until real sessions (T27-263/264) land."""
    def login(user_id):
        monkeypatch.setattr(auth, "current_user_id", lambda: user_id)
    return login


def test_my_listings_requires_login(api):
    """seller=me without a session returns 401."""
    status, data = api("GET", "/api/listings?seller=me")
    assert status == 401
    assert "error" in data


def test_my_listings_returns_only_mine(api, logged_in_as):
    """seller=me returns the logged-in seller's listings, sold ones included."""
    logged_in_as(2)
    status, data = api("GET", "/api/listings?seller=me")
    assert status == 200
    assert [item["title"] for item in data] == ["Desk Lamp", "TV Stand"]
    assert all(item["seller_id"] == 2 for item in data)


def test_my_listings_empty_for_new_seller(api, logged_in_as):
    """A user with no listings gets an empty list, not an error."""
    logged_in_as(1)
    status, data = api("GET", "/api/listings?seller=me")
    assert status == 200
    assert data == []


def test_my_listings_include_a_new_listing(api, logged_in_as):
    """A listing the user just created shows up in their own listings."""
    logged_in_as(1)
    api("POST", "/api/listings", dict(NEW_LISTING, seller_id=1))
    _, data = api("GET", "/api/listings?seller=me")
    assert [item["title"] for item in data] == ["Bookshelf"]


def test_my_listings_combine_with_search(api, logged_in_as):
    """seller=me works together with the navbar search (q)."""
    logged_in_as(3)
    status, data = api("GET", "/api/listings?seller=me&q=couch")
    assert status == 200
    assert [item["title"] for item in data] == ["Red Couch"]


def test_seller_only_accepts_me(api, logged_in_as):
    """Any seller value other than 'me' returns 400."""
    logged_in_as(3)
    status, data = api("GET", "/api/listings?seller=3")
    assert status == 400
    assert "error" in data


# ---------- Swagger docs ----------

def test_swagger_documents_listing_endpoints(api):
    """The generated spec lists every listing route and the seller=me filter."""
    status, spec = api("GET", "/apispec_1.json")
    assert status == 200
    paths = spec["paths"]
    assert set(paths["/api/listings"]) >= {"get", "post"}
    assert set(paths["/api/listings/{listing_id}"]) >= {"get", "patch", "delete"}
    assert set(paths["/api/listings/{listing_id}/images"]) >= {"get", "post"}
    params = {param["name"]: param for param in paths["/api/listings"]["get"]["parameters"]}
    assert params["seller"]["enum"] == ["me"]
    assert "401" in paths["/api/listings"]["get"]["responses"]


# ---------- GET /api/listings/<listing_id> ----------

def test_get_listing_found(api):
    """GET an existing listing returns 200 and that listing."""
    status, data = api("GET", "/api/listings/1")
    assert status == 200
    assert data["title"] == "Red Couch"


def test_get_listing_not_found(api):
    """GET a missing listing returns 404."""
    status, data = api("GET", "/api/listings/99")
    assert status == 404
    assert data["error"] == "NOT FOUND"


# ---------- POST /api/listings ----------

def test_create_listing_success(api):
    """POST with every required field returns 201 and the listing can be fetched."""
    status, data = api("POST", "/api/listings", NEW_LISTING)
    assert status == 201
    assert data["listing_id"] == 5
    assert data["status"] == "available"
    _, fetched = api("GET", "/api/listings/5")
    assert fetched["title"] == "Bookshelf"


def test_create_listing_missing_fields(api):
    """POST without the required fields returns 400."""
    status, _ = api("POST", "/api/listings", {"title": "Chair"})
    assert status == 400


def test_create_listing_bad_price(api):
    """POST with a price that is not a number returns 400."""
    status, _ = api("POST", "/api/listings", dict(NEW_LISTING, price="free"))
    assert status == 400


# ---------- PATCH /api/listings/<listing_id> ----------

def test_update_listing_success(api):
    """PATCH changes editable fields and ignores listing_id."""
    status, data = api("PATCH", "/api/listings/1", {"price": 75, "listing_id": 50})
    assert status == 200
    assert data["price"] == 75
    assert data["listing_id"] == 1


def test_update_listing_errors(api):
    """PATCH with no body returns 400 and a missing listing returns 404."""
    no_body, _ = api("PATCH", "/api/listings/1")
    missing, _ = api("PATCH", "/api/listings/99", {"price": 5})
    assert no_body == 400
    assert missing == 404


# ---------- DELETE /api/listings/<listing_id> ----------

def test_delete_listing(api):
    """DELETE removes the listing, so it can no longer be fetched or deleted."""
    first, _ = api("DELETE", "/api/listings/2")
    after, _ = api("GET", "/api/listings/2")
    again, _ = api("DELETE", "/api/listings/2")
    assert first == 200
    assert after == 404
    assert again == 404


# ---------- /api/listings/<listing_id>/images ----------

def test_get_listing_images(api):
    """GET images returns the image list for a listing."""
    status, data = api("GET", "/api/listings/1/images")
    assert status == 200
    assert len(data["images"]) == 1


def test_add_listing_image(api):
    """POST an image url adds it to the listing."""
    status, data = api(
        "POST", "/api/listings/1/images", {"image_url": "https://example.com/images/couch-2.jpg"}
    )
    assert status == 201
    assert len(data["images"]) == 2


def test_add_listing_image_missing_url(api):
    """POST images without an image_url returns 400."""
    status, _ = api("POST", "/api/listings/1/images", {})
    assert status == 400
