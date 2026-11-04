"""Purchase request endpoints."""
from flask import Blueprint, jsonify, request

from db import get_db, query
from listings import find_listing
from validation import number, record_id, text

inquiries_bp = Blueprint("inquiries", __name__)
INQUIRY_FIELDS = "inquiry_id, listing_id, buyer_id, seller_id, message, budget, status"


def find_inquiry(inquiry_id):
    """Load a purchase request."""
    return query(f"SELECT {INQUIRY_FIELDS} FROM inquiries WHERE inquiry_id = ?",
                 (inquiry_id,), one=True)


@inquiries_bp.route("", methods=["POST"])
def create_inquiry():
    """Submit a purchase request.
    ---
    tags:
    - Inquiries
    parameters:
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          listing_id:
            type: integer
            minimum: 1
            example: 1
            maximum: 9223372036854775807
          buyer_id:
            type: integer
            minimum: 1
            example: 4
            maximum: 9223372036854775807
          message:
            type: string
            minLength: 1
            example: Interested
          budget:
            type: number
            minimum: 0
            x-nullable: true
            example: 80
        required:
        - listing_id
        - buyer_id
        - message
    responses:
      '201':
        description: Submit a purchase request
        schema:
          $ref: '#/definitions/Inquiry'
      '404':
        description: Listing not found.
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
    description: 'seller_id comes from the listing. Default budget: null; status: pending.
      Budget is informational; checkout uses listing price.'
    """
    data = request.get_json(silent=True)
    if (not isinstance(data, dict) or not text(data.get("message"))
            or not all(record_id(data.get(key)) for key in ("listing_id", "buyer_id"))):
        return jsonify(error="listing_id, buyer_id, and message are required"), 400
    budget = data.get("budget")
    if budget is not None and not number(budget):
        return jsonify(error="Budget must be a nonnegative number"), 400
    listing = find_listing(data["listing_id"])
    if listing is None:
        return jsonify(error="Listing not found"), 404
    if query("SELECT user_id FROM users WHERE user_id = ?", (data["buyer_id"],), one=True) is None:
        return jsonify(error="Buyer not found"), 404
    if listing["status"] != "available":
        return jsonify(error="Listing is not available"), 409
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO inquiries (listing_id, buyer_id, seller_id, message, budget) "
            "VALUES (?, ?, ?, ?, ?)",
            (data["listing_id"], data["buyer_id"], listing["seller_id"], data["message"],
             float(budget) if budget is not None else None))
    return jsonify(find_inquiry(cursor.lastrowid)), 201


@inquiries_bp.route("/<int:inquiry_id>", methods=["GET"])
def get_inquiry(inquiry_id):
    """Get a purchase request.
    ---
    tags:
    - Inquiries
    parameters:
    - name: inquiry_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 2
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get a purchase request
        schema:
          $ref: '#/definitions/Inquiry'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    """
    inquiry = find_inquiry(inquiry_id)
    if inquiry is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(inquiry), 200


@inquiries_bp.route("/mine", methods=["GET"])
def get_my_inquiries():
    """List a buyer's requests.
    ---
    tags:
    - Inquiries
    parameters:
    - name: buyer_id
      in: query
      required: true
      type: integer
      minimum: 1
      default: 4
      maximum: 9223372036854775807
    responses:
      '200':
        description: List a buyer's requests
        schema:
          type: array
          items:
            $ref: '#/definitions/Inquiry'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    """
    buyer_id = request.args.get("buyer_id", type=int)
    if not record_id(buyer_id):
        return jsonify(error="buyer_id is required"), 400
    return jsonify(query(f"SELECT {INQUIRY_FIELDS} FROM inquiries WHERE buyer_id = ? "
                         "ORDER BY inquiry_id", (buyer_id,))), 200


@inquiries_bp.route("/seller", methods=["GET"])
def get_seller_inquiries():
    """List requests on a seller's listings.
    ---
    tags:
    - Inquiries
    parameters:
    - name: seller_id
      in: query
      required: true
      type: integer
      minimum: 1
      default: 3
      maximum: 9223372036854775807
    - name: listing_id
      in: query
      required: false
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: List requests on a seller's listings
        schema:
          type: array
          items:
            $ref: '#/definitions/Inquiry'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    """
    seller_id = request.args.get("seller_id", type=int)
    listing_id = request.args.get("listing_id", type=int)
    if not record_id(seller_id):
        return jsonify(error="seller_id is required"), 400
    if "listing_id" in request.args and not record_id(listing_id):
        return jsonify(error="Invalid listing_id"), 400
    sql = f"SELECT {INQUIRY_FIELDS} FROM inquiries WHERE seller_id = ?"
    values = [seller_id]
    if listing_id is not None:
        sql += " AND listing_id = ?"
        values.append(listing_id)
    return jsonify(query(sql + " ORDER BY inquiry_id", values)), 200


@inquiries_bp.route("/approved", methods=["GET"])
def get_approved_inquiries():
    """List approved requests.
    ---
    tags:
    - Inquiries
    parameters:
    - name: buyer_id
      in: query
      required: false
      type: integer
      minimum: 1
      default: 4
      maximum: 9223372036854775807
    responses:
      '200':
        description: List approved requests
        schema:
          type: array
          items:
            $ref: '#/definitions/Inquiry'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    description: Without buyer_id, returns all approved requests.
    """
    buyer_id = request.args.get("buyer_id", type=int)
    if "buyer_id" in request.args and not record_id(buyer_id):
        return jsonify(error="Invalid buyer_id"), 400
    sql = f"SELECT {INQUIRY_FIELDS} FROM inquiries WHERE status = 'approved'"
    values = []
    if buyer_id is not None:
        sql += " AND buyer_id = ?"
        values.append(buyer_id)
    return jsonify(query(sql + " ORDER BY inquiry_id", values)), 200


@inquiries_bp.route("/<int:inquiry_id>/status", methods=["PATCH"])
def update_inquiry_status(inquiry_id):
    """Approve or reject a request.
    ---
    tags:
    - Inquiries
    parameters:
    - name: inquiry_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 2
      maximum: 9223372036854775807
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          status:
            type: string
            minLength: 1
            enum:
            - approved
            - rejected
        required:
        - status
    responses:
      '200':
        description: Approve or reject a request
        schema:
          $ref: '#/definitions/Inquiry'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    description: Approval rejects other pending requests for the listing. An unavailable
      listing, another approved buyer, or an existing order prevents a new approval.
      Changes are committed together.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get("status") not in ("approved", "rejected"):
        return jsonify(error="status must be approved or rejected"), 400
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        inquiry = find_inquiry(inquiry_id)
        if inquiry is None:
            return jsonify(error="NOT FOUND"), 404
        if query("SELECT order_id FROM orders WHERE listing_id = ?",
                 (inquiry["listing_id"],), one=True):
            return jsonify(error="Listing already has an order"), 409
        if data["status"] == "approved":
            listing = find_listing(inquiry["listing_id"])
            if listing["status"] != "available":
                return jsonify(error="Listing is not available"), 409
            other = query("SELECT inquiry_id FROM inquiries WHERE listing_id = ? "
                          "AND status = 'approved' AND inquiry_id != ?",
                          (inquiry["listing_id"], inquiry_id), one=True)
            if other:
                return jsonify(error="Another buyer is already approved"), 409
            conn.execute("UPDATE inquiries SET status = 'rejected' WHERE listing_id = ? "
                         "AND status = 'pending' AND inquiry_id != ?",
                         (inquiry["listing_id"], inquiry_id))
        conn.execute("UPDATE inquiries SET status = ? WHERE inquiry_id = ?",
                     (data["status"], inquiry_id))
    return jsonify(find_inquiry(inquiry_id)), 200
