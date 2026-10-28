"""order endpoints for marketplace API"""
from flask import Blueprint, jsonify, request

orders_bp = Blueprint("orders", __name__)

ORDERS = [
    {"order_id": 1,
     "inquiry_id": 3,
     "listing_id": 4,
     "buyer_id": 3,
     "seller_id": 2,
     "title": "TV Stand",
     "total": 60.0,
     "status": "paid",
     "paid_at": "2026-10-20T14:30:00+00:00"}
]


def find_order(order_id):
    """return the order with the given id, or None if it does not exist."""
    return next((order for order in ORDERS if order["order_id"] == order_id), None)


@orders_bp.route("", methods=["GET"])
def get_orders():
    """return a buyer's orders or a seller's orders. one of the two ids is required."""
    buyer_id = request.args.get("buyer_id", type=int)
    seller_id = request.args.get("seller_id", type=int)
    if buyer_id is not None:
        return jsonify([order for order in ORDERS if order["buyer_id"] == buyer_id]), 200
    if seller_id is not None:
        return jsonify([order for order in ORDERS if order["seller_id"] == seller_id]), 200
    return jsonify(error="buyer_id or seller_id is required"), 400


@orders_bp.route("/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """return one order by id."""
    order = find_order(order_id)
    if order is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(order), 200


@orders_bp.route("/<int:order_id>/receipt", methods=["GET"])
def get_order_receipt(order_id):
    """return a receipt for an order."""
    order = find_order(order_id)
    if order is None:
        return jsonify(error="NOT FOUND"), 404
    receipt = {
        "receipt_number": f"R-{order['order_id']:05d}",
        "order_id": order["order_id"],
        "item": order["title"],
        "amount_paid": order["total"],
        "buyer_id": order["buyer_id"],
        "seller_id": order["seller_id"],
        "paid_at": order["paid_at"],
    }
    return jsonify(receipt), 200
