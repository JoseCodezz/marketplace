"""inquiry (purchase request) endpoints for marketplace API"""
from flask import Blueprint, jsonify, request
from listings import find_listing

inquiries_bp = Blueprint("inquiries", __name__)

INQUIRIES = [
    {"inquiry_id": 1,
     "listing_id": 1,
     "buyer_id": 1,
     "seller_id": 3,
     "message": "Is the couch still available?",
     "budget": 80.0,
     "status": "pending"},
    {"inquiry_id": 2,
     "listing_id": 1,
     "buyer_id": 4,
     "seller_id": 3,
     "message": "I can pay full price and pick it up tomorrow",
     "budget": 89.0,
     "status": "pending"},
    {"inquiry_id": 3,
     "listing_id": 4,
     "buyer_id": 3,
     "seller_id": 2,
     "message": "Looking for a TV stand for my apartment",
     "budget": None,
     "status": "approved"},
    {"inquiry_id": 4,
     "listing_id": 3,
     "buyer_id": 1,
     "seller_id": 2,
     "message": "Would you take 10 for the lamp?",
     "budget": 10.0,
     "status": "rejected"}
]
REQUIRED_FIELDS = ["listing_id", "buyer_id", "message"]
VALID_STATUSES = ["approved", "rejected"]


def find_inquiry(inquiry_id):
    """return the inquiry with the given id, or None if it does not exist."""
    return next((inq for inq in INQUIRIES if inq["inquiry_id"] == inquiry_id), None)


@inquiries_bp.route("", methods=["POST"])
def create_inquiry():
    """submit a purchase request for a listing, with an optional budget."""
    inquiry_info = request.get_json(silent=True)
    if not inquiry_info or not all(field in inquiry_info for field in REQUIRED_FIELDS):
        return jsonify(error="listing_id, buyer_id, and message are required"), 400
    budget = inquiry_info.get("budget")
    if budget is not None and (not isinstance(budget, (int, float)) or budget < 0):
        return jsonify(error="Budget must be a positive number"), 400
    listing = find_listing(inquiry_info["listing_id"])
    if listing is None:
        return jsonify(error="Listing not found"), 404
    if listing["status"] != "available":
        return jsonify(error="Listing is not available"), 409
    if inquiry_info["buyer_id"] == listing["seller_id"]:
        return jsonify(error="Sellers cannot request their own listing"), 409
    new_inquiry = {
        "inquiry_id": max((inq["inquiry_id"] for inq in INQUIRIES), default=0) + 1,
        "listing_id": listing["listing_id"],
        "buyer_id": inquiry_info["buyer_id"],
        "seller_id": listing["seller_id"],
        "message": inquiry_info["message"],
        "budget": None if budget is None else float(budget),
        "status": "pending",
    }
    INQUIRIES.append(new_inquiry)
    return jsonify(new_inquiry), 201


@inquiries_bp.route("/<int:inquiry_id>", methods=["GET"])
def get_inquiry(inquiry_id):
    """return one inquiry by id."""
    inquiry = find_inquiry(inquiry_id)
    if inquiry is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(inquiry), 200


@inquiries_bp.route("/mine", methods=["GET"])
def get_my_inquiries():
    """return every inquiry a buyer has submitted."""
    buyer_id = request.args.get("buyer_id", type=int)
    if buyer_id is None:
        return jsonify(error="buyer_id is required"), 400
    return jsonify([inq for inq in INQUIRIES if inq["buyer_id"] == buyer_id]), 200


@inquiries_bp.route("/seller", methods=["GET"])
def get_seller_inquiries():
    """return every inquiry on a seller's listings, optionally for one listing."""
    seller_id = request.args.get("seller_id", type=int)
    if seller_id is None:
        return jsonify(error="seller_id is required"), 400
    results = [inq for inq in INQUIRIES if inq["seller_id"] == seller_id]
    listing_id = request.args.get("listing_id", type=int)
    if listing_id is not None:
        results = [inq for inq in results if inq["listing_id"] == listing_id]
    return jsonify(results), 200


@inquiries_bp.route("/approved", methods=["GET"])
def get_approved_inquiries():
    """return approved inquiries, optionally only for one buyer."""
    results = [inq for inq in INQUIRIES if inq["status"] == "approved"]
    buyer_id = request.args.get("buyer_id", type=int)
    if buyer_id is not None:
        results = [inq for inq in results if inq["buyer_id"] == buyer_id]
    return jsonify(results), 200


@inquiries_bp.route("/<int:inquiry_id>/status", methods=["PATCH"])
def update_inquiry_status(inquiry_id):
    """approve or reject an inquiry. approving one rejects the other pending
    inquiries on the same listing, since the seller picks one buyer."""
    status_info = request.get_json(silent=True)
    if not status_info or status_info.get("status") not in VALID_STATUSES:
        return jsonify(error="status must be approved or rejected"), 400
    inquiry = find_inquiry(inquiry_id)
    if inquiry is None:
        return jsonify(error="NOT FOUND"), 404
    if inquiry["status"] != "pending":
        return jsonify(error="Only pending requests can be reviewed"), 409
    listing = find_listing(inquiry["listing_id"])
    if listing is None or listing["status"] != "available":
        return jsonify(error="Listing is not available"), 409
    inquiry["status"] = status_info["status"]
    if inquiry["status"] == "approved":
        listing["status"] = "reserved"
        for other in INQUIRIES:
            if (other["listing_id"] == inquiry["listing_id"]
                    and other["status"] == "pending"):
                other["status"] = "rejected"
    return jsonify(inquiry), 200
