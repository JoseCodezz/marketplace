"""Payment records for checkout and status callbacks."""
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from db import get_db, query
from inquiries import find_inquiry
from listings import find_listing
from orders import find_order
from validation import record_id

payments_bp = Blueprint("payments", __name__)
VALID_WEBHOOK_STATUSES = ("succeeded", "failed", "refunded")


def find_payment(payment_id):
    """Load a payment record."""
    return query("SELECT * FROM payments WHERE payment_id = ?", (payment_id,), one=True)


def checkout_error(data):
    """Check the request and sale state before recording payment."""
    if not isinstance(data, dict) or not record_id(data.get("inquiry_id")):
        return "inquiry_id is required", 400
    card = data.get("card_number", "")
    if not isinstance(card, str) or len(card) != 16 or not card.isascii() or not card.isdigit():
        return "card_number must be 16 digits", 400
    inquiry = find_inquiry(data["inquiry_id"])
    if inquiry is None:
        return "Request not found", 404
    if inquiry["status"] != "approved":
        return "Request has not been approved by the seller", 409
    if query("SELECT order_id FROM orders WHERE listing_id = ?",
             (inquiry["listing_id"],), one=True):
        return "This request has already been paid for", 409
    listing = find_listing(inquiry["listing_id"])
    if listing is None or listing["status"] != "available":
        error = ("Listing is not available", 409)
    else:
        error = None
    return error


@payments_bp.route("/checkout", methods=["POST"])
def checkout():
    """Simulate checkout for an approved request.
    ---
    tags:
    - Payments
    parameters:
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          inquiry_id:
            type: integer
            minimum: 1
            example: 2
            maximum: 9223372036854775807
          card_number:
            type: string
            pattern: '[0-9]{16}'
            description: Fictional test digits only, e.g. 4111111111111111.
            example: '4111111111111111'
        required:
        - inquiry_id
        - card_number
    responses:
      '201':
        description: Simulate checkout for an approved request
        schema:
          $ref: '#/definitions/Checkout'
      '404':
        description: Inquiry or listing not found.
        schema:
          $ref: '#/definitions/Error'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    description: 'Mock only: use fictional test digits. No provider call or real charge. Creates
      a paid order and succeeded payment at listing price; listing becomes sold. Stores only
      the last four digits.'
    """
    data = request.get_json(silent=True)
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        error = checkout_error(data)
        if error:
            return jsonify(error=error[0]), error[1]
        inquiry = find_inquiry(data["inquiry_id"])
        listing = find_listing(inquiry["listing_id"])
        paid_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        cursor = conn.execute(
            "INSERT INTO orders (inquiry_id, listing_id, buyer_id, seller_id, title, total, "
            "status, paid_at) VALUES (?, ?, ?, ?, ?, ?, 'paid', ?)",
            (inquiry["inquiry_id"], listing["listing_id"], inquiry["buyer_id"],
             inquiry["seller_id"], listing["title"], listing["price"], paid_at))
        order_id = cursor.lastrowid
        cursor = conn.execute(
            "INSERT INTO payments (order_id, buyer_id, amount, method, card_last_four, status) "
            "VALUES (?, ?, ?, 'card', ?, 'succeeded')",
            (order_id, inquiry["buyer_id"], listing["price"], data["card_number"][-4:]))
        payment_id = cursor.lastrowid
        conn.execute("INSERT INTO receipts (order_id, receipt_number, issued_at) VALUES (?, ?, ?)",
                     (order_id, f"R-{order_id:05d}", paid_at))
        conn.execute("UPDATE listings SET status = 'sold' WHERE listing_id = ?",
                     (listing["listing_id"],))
    return jsonify(order=find_order(order_id), payment=find_payment(payment_id)), 201


@payments_bp.route("/<int:payment_id>", methods=["GET"])
def get_payment(payment_id):
    """Get a payment record.
    ---
    tags:
    - Payments
    parameters:
    - name: payment_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get a payment record
        schema:
          $ref: '#/definitions/Payment'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    description: ''
    """
    payment = find_payment(payment_id)
    if payment is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(payment), 200


@payments_bp.route("/webhook", methods=["POST"])
def payment_webhook():
    """Simulate a provider status callback.
    ---
    tags:
    - Payments
    parameters:
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          payment_id:
            type: integer
            minimum: 1
            example: 1
            maximum: 9223372036854775807
          status:
            type: string
            minLength: 1
            enum:
            - succeeded
            - failed
            - refunded
        required:
        - payment_id
        - status
    responses:
      '200':
        description: Simulate a provider status callback
        schema:
          $ref: '#/definitions/Webhook'
      '404':
        description: Payment not found.
        schema:
          $ref: '#/definitions/Error'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
    description: Unsigned local stub. Updates payment status. Refunded also marks its order
      refunded; succeeded/failed do not change order status. Do not expose as a real provider
      webhook.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("status") not in VALID_WEBHOOK_STATUSES:
        return jsonify(error="status must be succeeded, failed, or refunded"), 400
    if not record_id(data.get("payment_id")):
        return jsonify(error="Payment not found"), 404
    with get_db() as conn:
        payment = find_payment(data["payment_id"])
        if payment is None:
            return jsonify(error="Payment not found"), 404
        conn.execute("UPDATE payments SET status = ? WHERE payment_id = ?",
                     (data["status"], payment["payment_id"]))
        if data["status"] == "refunded":
            conn.execute("UPDATE orders SET status = 'refunded' WHERE order_id = ?",
                         (payment["order_id"],))
    return jsonify(received=True, payment=find_payment(payment["payment_id"])), 200
