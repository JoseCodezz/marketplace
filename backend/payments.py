"""payment endpoints for marketplace API"""
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from inquiries import find_inquiry
from listings import find_listing
from orders import ORDERS, find_order

payments_bp = Blueprint("payments", __name__)

PAYMENTS = [
    {"payment_id": 1,
     "order_id": 1,
     "buyer_id": 3,
     "amount": 60.0,
     "method": "card",
     "card_last_four": "4242",
     "status": "succeeded"}
]
VALID_WEBHOOK_STATUSES = ["succeeded", "failed", "refunded"]


def find_payment(payment_id):
    """return the payment with the given id, or None if it does not exist."""
    return next((pay for pay in PAYMENTS if pay["payment_id"] == payment_id), None)


def checkout_error(checkout_info):
    """return an (error message, status code) pair if checkout should fail, else None."""
    if not checkout_info or "inquiry_id" not in checkout_info:
        return "inquiry_id is required", 400
    card_number = str(checkout_info.get("card_number", ""))
    if len(card_number) != 16 or not card_number.isdigit():
        return "card_number must be 16 digits", 400
    return checkout_target_error(find_inquiry(checkout_info["inquiry_id"]))


def checkout_target_error(inquiry):
    """Require an approved, unpaid inquiry with a reserved listing."""
    if inquiry is None:
        return "Request not found", 404
    if inquiry["status"] != "approved":
        return "Request has not been approved by the seller", 409
    if any(order["inquiry_id"] == inquiry["inquiry_id"] for order in ORDERS):
        return "This request has already been paid for", 409
    listing = find_listing(inquiry["listing_id"])
    if listing is None:
        return "Listing not found", 404
    if listing["status"] != "reserved":
        return "Listing is not reserved for checkout", 409
    return None


@payments_bp.route("/checkout", methods=["POST"])
def checkout():
    """pay for an approved request. creates a paid order and a payment record."""
    checkout_info = request.get_json(silent=True)
    error = checkout_error(checkout_info)
    if error:
        return jsonify(error=error[0]), error[1]
    inquiry = find_inquiry(checkout_info["inquiry_id"])
    listing = find_listing(inquiry["listing_id"])
    listing["status"] = "sold"
    order = {
        "order_id": max((existing["order_id"] for existing in ORDERS), default=0) + 1,
        "inquiry_id": inquiry["inquiry_id"],
        "listing_id": inquiry["listing_id"],
        "buyer_id": inquiry["buyer_id"],
        "seller_id": inquiry["seller_id"],
        "title": listing["title"],
        "total": listing["price"],
        "status": "paid",
        "paid_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    payment = {
        "payment_id": max((existing["payment_id"] for existing in PAYMENTS), default=0) + 1,
        "order_id": order["order_id"],
        "buyer_id": inquiry["buyer_id"],
        "amount": order["total"],
        "method": "card",
        "card_last_four": card_number_last_four(checkout_info["card_number"]),
        "status": "succeeded",
    }
    ORDERS.append(order)
    PAYMENTS.append(payment)
    return jsonify(order=order, payment=payment), 201


def card_number_last_four(card_number):
    """only keep the last four digits so a full card number is never stored."""
    return str(card_number)[-4:]


@payments_bp.route("/<int:payment_id>", methods=["GET"])
def get_payment(payment_id):
    """return one payment by id."""
    payment = find_payment(payment_id)
    if payment is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(payment), 200


@payments_bp.route("/webhook", methods=["POST"])
def payment_webhook():
    """mock of the payment provider calling back with a new payment status."""
    event = request.get_json(silent=True)
    if not event or event.get("status") not in VALID_WEBHOOK_STATUSES:
        return jsonify(error="status must be succeeded, failed, or refunded"), 400
    payment = find_payment(event.get("payment_id"))
    if payment is None:
        return jsonify(error="Payment not found"), 404
    payment["status"] = event["status"]
    order = find_order(payment["order_id"])
    if order is not None and event["status"] == "refunded":
        order["status"] = "refunded"
    return jsonify(received=True, payment=payment), 200
