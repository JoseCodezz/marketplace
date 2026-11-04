"""Orders and receipts."""
from flask import Blueprint, jsonify, request

from db import query
from validation import record_id

orders_bp = Blueprint("orders", __name__)


def find_order(order_id):
    """Load a completed order."""
    return query("SELECT * FROM orders WHERE order_id = ?", (order_id,), one=True)


@orders_bp.route("", methods=["GET"])
def get_orders():
    """List orders for a buyer or seller.
    ---
    tags:
    - Orders
    parameters:
    - name: buyer_id
      in: query
      required: false
      type: integer
      minimum: 1
      default: 4
      maximum: 9223372036854775807
    - name: seller_id
      in: query
      required: false
      type: integer
      minimum: 1
      default: 3
      maximum: 9223372036854775807
    responses:
      '200':
        description: List orders for a buyer or seller
        schema:
          type: array
          items:
            $ref: '#/definitions/Order'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    description: At least one query ID is required. If both are supplied, buyer_id takes precedence.
    """
    buyer_id = request.args.get("buyer_id", type=int)
    seller_id = request.args.get("seller_id", type=int)
    if any(key in request.args and not record_id(value)
           for key, value in (("buyer_id", buyer_id), ("seller_id", seller_id))):
        return jsonify(error="Invalid buyer_id or seller_id"), 400
    if buyer_id is not None:
        rows = query("SELECT * FROM orders WHERE buyer_id = ? ORDER BY order_id", (buyer_id,))
    elif seller_id is not None:
        rows = query("SELECT * FROM orders WHERE seller_id = ? ORDER BY order_id", (seller_id,))
    else:
        return jsonify(error="buyer_id or seller_id is required"), 400
    return jsonify(rows), 200


@orders_bp.route("/<int:order_id>", methods=["GET"])
def get_order(order_id):
    """Get an order.
    ---
    tags:
    - Orders
    parameters:
    - name: order_id
      in: path
      required: true
      type: integer
      minimum: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get an order
        schema:
          $ref: '#/definitions/Order'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    """
    order = find_order(order_id)
    if order is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(order), 200


@orders_bp.route("/<int:order_id>/receipt", methods=["GET"])
def get_order_receipt(order_id):
    """Get a JSON order receipt.
    ---
    tags:
    - Orders
    parameters:
    - name: order_id
      in: path
      required: true
      type: integer
      minimum: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get a JSON order receipt
        schema:
          $ref: '#/definitions/Receipt'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    description: A historical receipt, including after a refund; amount_paid records the original
      payment amount. This endpoint does not generate a PDF.
    """
    receipt = query("SELECT r.receipt_number, o.order_id, o.title AS item, "
                    "o.total AS amount_paid, o.buyer_id, o.seller_id, o.paid_at "
                    "FROM receipts r JOIN orders o ON r.order_id = o.order_id "
                    "WHERE o.order_id = ?", (order_id,), one=True)
    if receipt is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(receipt), 200
