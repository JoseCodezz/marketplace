"""listing (item) endpoints for marketplace API"""
from flask import Blueprint, jsonify, request

listings_bp = Blueprint("listings", __name__)

LISTINGS = [
    {"listing_id": 1,
     "seller_id": 3,
     "title": "Red Couch",
     "description": "Red three seat couch, used but good, comes with 2 pillows",
     "price": 89.0,
     "category": "furniture",
     "condition": "used",
     "tags": ["red", "furniture"],
     "status": "available",
     "images": ["https://example.com/images/red-couch.jpg"]},
    {"listing_id": 2,
     "seller_id": 3,
     "title": "Wooden Dresser",
     "description": "Sanded and repainted wooden dresser",
     "price": 120.0,
     "category": "furniture",
     "condition": "refurbished",
     "tags": ["wood", "furniture"],
     "status": "available",
     "images": []},
    {"listing_id": 3,
     "seller_id": 2,
     "title": "Desk Lamp",
     "description": "Small desk lamp, works perfectly",
     "price": 15.0,
     "category": "home",
     "condition": "used",
     "tags": ["lamp", "home"],
     "status": "available",
     "images": []},
    {"listing_id": 4,
     "seller_id": 2,
     "title": "TV Stand",
     "description": "Black TV stand with two shelves",
     "price": 60.0,
     "category": "furniture",
     "condition": "used",
     "tags": ["wood", "furniture"],
     "status": "sold",
     "images": []}
]
REQUIRED_FIELDS = ["seller_id", "title", "description", "price", "category"]
EDITABLE_FIELDS = ["title", "description", "price", "category", "condition", "tags"]


def find_listing(listing_id):
    """return the listing with the given id, or None if it does not exist."""
    return next((item for item in LISTINGS if item["listing_id"] == listing_id), None)


@listings_bp.route("", methods=["GET"])
def get_listings():
    """return all listings, optionally filtered by seller, category, tag, or max price."""
    results = LISTINGS
    seller_id = request.args.get("seller_id", type=int)
    category = request.args.get("category")
    tag = request.args.get("tag")
    max_price = request.args.get("max_price", type=float)
    if seller_id is not None:
        results = [item for item in results if item["seller_id"] == seller_id]
    if category:
        results = [item for item in results if item["category"] == category]
    if tag:
        results = [item for item in results if tag in item["tags"]]
    if max_price is not None:
        results = [item for item in results if item["price"] <= max_price]
    return jsonify(results), 200


@listings_bp.route("/<int:listing_id>", methods=["GET"])
def get_listing(listing_id):
    """return one listing by id."""
    listing = find_listing(listing_id)
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(listing), 200


@listings_bp.route("", methods=["POST"])
def create_listing():
    """create a new listing from the request body."""
    listing_info = request.get_json(silent=True)
    if not listing_info or not all(field in listing_info for field in REQUIRED_FIELDS):
        return jsonify(error="Missing required listing fields"), 400
    price = listing_info["price"]
    if not isinstance(price, (int, float)) or price < 0:
        return jsonify(error="Price must be a positive number"), 400
    new_listing = {
        "listing_id": max((item["listing_id"] for item in LISTINGS), default=0) + 1,
        "seller_id": listing_info["seller_id"],
        "title": listing_info["title"],
        "description": listing_info["description"],
        "price": float(price),
        "category": listing_info["category"],
        "condition": listing_info.get("condition", "used"),
        "tags": listing_info.get("tags", []),
        "status": "available",
        "images": [],
    }
    LISTINGS.append(new_listing)
    return jsonify(new_listing), 201


@listings_bp.route("/<int:listing_id>", methods=["PATCH"])
def update_listing(listing_id):
    """update the editable fields of a listing."""
    updates = request.get_json(silent=True)
    if not updates:
        return jsonify(error="no body"), 400
    listing = find_listing(listing_id)
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    if listing["status"] != "available":
        return jsonify(error="Only available listings can be edited"), 409
    for key, value in updates.items():
        if key in EDITABLE_FIELDS:
            listing[key] = value
    return jsonify(listing), 200


@listings_bp.route("/<int:listing_id>", methods=["DELETE"])
def delete_listing(listing_id):
    """delete a listing by id."""
    listing = find_listing(listing_id)
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    if listing["status"] != "available":
        return jsonify(error="Reserved and sold listings must be kept for transaction history"), 409
    LISTINGS.remove(listing)
    return jsonify(message="Listing deleted"), 200


@listings_bp.route("/<int:listing_id>/images", methods=["GET"])
def get_listing_images(listing_id):
    """return the image urls for a listing."""
    listing = find_listing(listing_id)
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(listing_id=listing_id, images=listing["images"]), 200


@listings_bp.route("/<int:listing_id>/images", methods=["POST"])
def add_listing_image(listing_id):
    """add an image url to a listing."""
    image_info = request.get_json(silent=True)
    if not image_info or "image_url" not in image_info:
        return jsonify(error="image_url is required"), 400
    listing = find_listing(listing_id)
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    listing["images"].append(image_info["image_url"])
    return jsonify(listing_id=listing_id, images=listing["images"]), 201
