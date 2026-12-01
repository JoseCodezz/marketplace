"""Listing and image endpoints."""
from flask import Blueprint, jsonify, request

import auth
from db import get_db, query
from validation import number, record_id, text

listings_bp = Blueprint("listings", __name__)
EDITABLE_FIELDS = ("title", "description", "price", "category", "condition", "status")


def find_listing(listing_id):
    """Load a listing with its tags and image URLs."""
    listing = query("SELECT * FROM listings WHERE listing_id = ?", (listing_id,), one=True)
    if listing:
        listing["tags"] = [row["name"] for row in query(
            "SELECT t.name FROM tags t JOIN listing_tags lt ON t.tag_id = lt.tag_id "
            "WHERE lt.listing_id = ? ORDER BY lt.rowid", (listing_id,))]
        listing["images"] = [row["image_url"] for row in query(
            "SELECT image_url FROM listing_images WHERE listing_id = ? ORDER BY image_id",
            (listing_id,))]
    return listing


def listing_error(data, creating=False):
    """Check fields before changing a listing."""
    required = ("title", "description", "category") if creating else ()
    if (not isinstance(data, dict) or not data
            or any(key not in data for key in required)):
        return "Missing required listing fields"
    if any(not text(data[key]) for key in ("title", "description", "category", "condition")
           if key in data):
        return "Listing text fields must be nonempty strings"
    if (creating or "price" in data) and not number(data.get("price")):
        return "Price must be a nonnegative number"
    if "status" in data and data["status"] not in ("available", "sold"):
        return "status must be available or sold"
    tags = data.get("tags", [])
    error = None
    if not isinstance(tags, list) or any(not text(tag) for tag in tags):
        error = "tags must be an array of nonempty strings"
    return error


def set_tags(conn, listing_id, tags):
    """Replace the tag links in the current transaction."""
    conn.execute("DELETE FROM listing_tags WHERE listing_id = ?", (listing_id,))
    for tag in dict.fromkeys(tags):
        conn.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (tag,))
        conn.execute("INSERT INTO listing_tags (listing_id, tag_id) "
                     "SELECT ?, tag_id FROM tags WHERE name = ?", (listing_id, tag))


def seller_filter():
    """Turn ?seller=me into the logged-in user's ID.

    Returns (seller_id, None) on success, (None, None) when the filter is absent,
    or (None, (response, status)) when the request should be rejected.
    """
    if "seller" not in request.args:
        return None, None
    if request.args["seller"] != "me":
        return None, (jsonify(error="seller only accepts 'me'; use seller_id for others"), 400)
    user_id = auth.current_user_id()
    if user_id is None:
        return None, (jsonify(error="Log in to see your listings"), 401)
    return user_id, None


def ownership_error(listing):
    """Return 404 for a missing listing, or 403 when it belongs to another seller."""
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    if listing["seller_id"] != auth.current_user_id():
        return jsonify(error="Not your listing"), 403
    return None


@listings_bp.route("", methods=["GET"])
def get_listings():
    """Browse and filter listings.
    ---
    tags:
    - Listings
    parameters:
    - name: seller_id
      in: query
      required: false
      type: integer
      minimum: 1
      default: 3
      maximum: 9223372036854775807
    - name: category
      in: query
      required: false
      type: string
      minLength: 1
      default: furniture
    - name: tag
      in: query
      required: false
      type: string
      minLength: 1
    - name: max_price
      in: query
      required: false
      type: number
      minimum: 0
    - name: q
      in: query
      required: false
      type: string
      description: Text to match in the title or description
    - name: seller
      in: query
      required: false
      type: string
      enum:
      - me
      description: Only the logged-in user's listings (sold included). Requires a session;
        returns 401 without one.
    responses:
      '200':
        description: Browse and filter listings
        schema:
          type: array
          items:
            $ref: '#/definitions/Listing'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
      '401':
        description: seller=me was sent without a logged-in session.
        schema:
          $ref: '#/definitions/Error'
    description: Filters combine with AND. Results include sold listings. Invalid numeric
      filters return 400. seller=me returns the logged-in seller's own listings.
    """
    clauses, values = [], []
    my_id, rejected = seller_filter()
    if rejected:
        return rejected
    if my_id is not None:
        clauses.append("l.seller_id = ?")
        values.append(my_id)
    for field, kind in (("seller_id", int), ("max_price", float)):
        value = request.args.get(field, type=kind)
        if field in request.args:
            valid = record_id(value) if field == "seller_id" else number(value)
            if not valid:
                return jsonify(error=f"Invalid {field}"), 400
            clauses.append("l.seller_id = ?" if field == "seller_id" else "l.price <= ?")
            values.append(value)
    if request.args.get("category"):
        clauses.append("l.category = ?")
        values.append(request.args["category"])
    if request.args.get("tag"):
        clauses.append("EXISTS (SELECT 1 FROM listing_tags lt JOIN tags t ON t.tag_id = lt.tag_id "
                       "WHERE lt.listing_id = l.listing_id AND t.name = ?)")
        values.append(request.args["tag"])
    search = request.args.get("q", "").strip()
    if search:
        clauses.append("(l.title LIKE ? OR l.description LIKE ?)")
        values.extend([f"%{search}%", f"%{search}%"])
    sql = "SELECT l.listing_id FROM listings l"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    return jsonify([find_listing(row["listing_id"]) for row in
                    query(sql + " ORDER BY l.listing_id", values)]), 200


@listings_bp.route("/<int:listing_id>", methods=["GET"])
def get_listing(listing_id):
    """Get one listing.
    ---
    tags:
    - Listings
    parameters:
    - name: listing_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get one listing
        schema:
          $ref: '#/definitions/Listing'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    """
    listing = find_listing(listing_id)
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(listing), 200


@listings_bp.route("", methods=["POST"])
@auth.require_auth
def create_listing():
    """Create a listing.
    ---
    tags:
    - Listings
    parameters:
    - name: Authorization
      in: header
      required: true
      type: string
      description: "Bearer <token> from POST /api/auth/login"
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          title:
            type: string
            minLength: 1
            example: Bookshelf
          description:
            type: string
            minLength: 1
            example: Five shelf bookshelf
          price:
            type: number
            minimum: 0
            example: 40
          category:
            type: string
            minLength: 1
            example: furniture
          condition:
            type: string
            minLength: 1
            example: used
          tags:
            type: array
            items:
              type: string
              minLength: 1
            example:
            - furniture
        required:
        - title
        - description
        - price
        - category
    responses:
      '401':
        description: Missing, unknown, or expired token.
        schema:
          $ref: '#/definitions/Error'
      '201':
        description: Create a listing
        schema:
          $ref: '#/definitions/Listing'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
      '404':
        description: Related listing or user not found.
        schema:
          $ref: '#/definitions/Error'
    description: 'The logged-in user becomes the seller; a seller_id in the body is ignored.
      Default condition: used; tags: []; status: available; images: []. Add picture URLs
      with the images endpoint.'
    """
    data = request.get_json(silent=True)
    error = listing_error(data, creating=True)
    if error:
        return jsonify(error=error), 400
    seller_id = auth.current_user_id()
    if query("SELECT user_id FROM users WHERE user_id = ?", (seller_id,), one=True) is None:
        return jsonify(error="Seller not found"), 404
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO listings (seller_id, title, description, price, category, condition) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (seller_id, data["title"], data["description"], float(data["price"]),
             data["category"], data.get("condition", "used")))
        listing_id = cursor.lastrowid
        set_tags(conn, listing_id, data.get("tags", []))
    return jsonify(find_listing(listing_id)), 201


@listings_bp.route("/<int:listing_id>", methods=["PATCH"])
@auth.require_auth
def update_listing(listing_id):
    """Edit a listing.
    ---
    tags:
    - Listings
    parameters:
    - name: Authorization
      in: header
      required: true
      type: string
      description: "Bearer <token> from POST /api/auth/login"
    - name: listing_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          title:
            type: string
            minLength: 1
            example: Bookshelf
          description:
            type: string
            minLength: 1
            example: Five shelf bookshelf
          price:
            type: number
            minimum: 0
            example: 40
          category:
            type: string
            minLength: 1
            example: furniture
          condition:
            type: string
            minLength: 1
            example: used
          tags:
            type: array
            items:
              type: string
              minLength: 1
            example:
            - furniture
          status:
            type: string
            enum:
            - available
            - sold
        required: []
    responses:
      '401':
        description: Missing, unknown, or expired token.
        schema:
          $ref: '#/definitions/Error'
      '403':
        description: The listing belongs to another seller.
        schema:
          $ref: '#/definitions/Error'
      '200':
        description: Edit a listing
        schema:
          $ref: '#/definitions/Listing'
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
    description: Only the listing's seller can edit it. Nonempty JSON body. seller_id and
      listing_id are ignored. Tags replace the
      existing tag links. Listings with completed orders cannot be edited.
    """
    updates = request.get_json(silent=True)
    error = listing_error(updates)
    if error:
        return jsonify(error=error), 400
    denied = ownership_error(find_listing(listing_id))
    if denied:
        return denied
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if query("SELECT order_id FROM orders WHERE listing_id = ?", (listing_id,), one=True):
            return jsonify(error="Listing already has an order"), 409
        for key in EDITABLE_FIELDS:
            if key in updates:
                value = float(updates[key]) if key == "price" else updates[key]
                conn.execute(f"UPDATE listings SET {key} = ? WHERE listing_id = ?",
                             (value, listing_id))
        if "tags" in updates:
            set_tags(conn, listing_id, updates["tags"])
    return jsonify(find_listing(listing_id)), 200


@listings_bp.route("/<int:listing_id>", methods=["DELETE"])
@auth.require_auth
def delete_listing(listing_id):
    """Delete a listing.
    ---
    tags:
    - Listings
    parameters:
    - name: Authorization
      in: header
      required: true
      type: string
      description: "Bearer <token> from POST /api/auth/login"
    - name: listing_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '401':
        description: Missing, unknown, or expired token.
        schema:
          $ref: '#/definitions/Error'
      '403':
        description: The listing belongs to another seller.
        schema:
          $ref: '#/definitions/Error'
      '200':
        description: Delete a listing
        schema:
          $ref: '#/definitions/Notice'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    description: Only the listing's seller can delete it. Listings referenced by inquiries,
      conversations, or orders return 409. Image and tag links are removed with the listing.
    """
    denied = ownership_error(find_listing(listing_id))
    if denied:
        return denied
    with get_db() as conn:
        deleted = conn.execute("DELETE FROM listings WHERE listing_id = ?", (listing_id,))
    if not deleted.rowcount:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(message="Listing deleted"), 200


@listings_bp.route("/<int:listing_id>/images", methods=["GET"])
def get_listing_images(listing_id):
    """Get listing image URLs.
    ---
    tags:
    - Listings
    parameters:
    - name: listing_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get listing image URLs
        schema:
          $ref: '#/definitions/ListingImages'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    """
    listing = find_listing(listing_id)
    if listing is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(listing_id=listing_id, images=listing["images"]), 200


@listings_bp.route("/<int:listing_id>/images", methods=["POST"])
@auth.require_auth
def add_listing_image(listing_id):
    """Append an image URL.
    ---
    tags:
    - Listings
    parameters:
    - name: Authorization
      in: header
      required: true
      type: string
      description: "Bearer <token> from POST /api/auth/login"
    - name: listing_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          image_url:
            type: string
            minLength: 1
            example: https://example.com/chair.jpg
        required:
        - image_url
    responses:
      '401':
        description: Missing, unknown, or expired token.
        schema:
          $ref: '#/definitions/Error'
      '403':
        description: The listing belongs to another seller.
        schema:
          $ref: '#/definitions/Error'
      '201':
        description: Append an image URL
        schema:
          $ref: '#/definitions/ListingImages'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
    description: Only the listing's seller can add images. Stores a nonempty image_url string.
      This endpoint does not upload image files.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not text(data.get("image_url")):
        return jsonify(error="image_url is required"), 400
    denied = ownership_error(find_listing(listing_id))
    if denied:
        return denied
    with get_db() as conn:
        conn.execute("INSERT INTO listing_images (listing_id, image_url) VALUES (?, ?)",
                     (listing_id, data["image_url"]))
    return jsonify(listing_id=listing_id, images=find_listing(listing_id)["images"]), 201
