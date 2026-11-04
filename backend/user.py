"""User profile endpoints."""
from flask import Blueprint, jsonify, request

from db import get_db, query
from validation import text

users_bp = Blueprint("users", __name__)
EDITABLE_FIELDS = ("first_name", "last_name", "email")


def public_user(user):
    """Remove stored credentials from a response."""
    return {key: value for key, value in user.items() if key != "password_hash"}


@users_bp.route("/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """Get a public user.
    ---
    tags:
    - Users
    parameters:
    - name: user_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get a public user
        schema:
          $ref: '#/definitions/User'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    """
    user = query("SELECT * FROM users WHERE user_id = ?", (user_id,), one=True)
    if user is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(public_user(user)), 200


@users_bp.route("/<int:user_id>", methods=["PATCH"])
def update_user(user_id):
    """Update a profile.
    ---
    tags:
    - Users
    parameters:
    - name: user_id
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
          first_name:
            type: string
            minLength: 1
            example: Sam
          last_name:
            type: string
            minLength: 1
            example: Lee
          email:
            type: string
            minLength: 1
            example: sam@example.com
        required: []
    responses:
      '200':
        description: Update a profile
        schema:
          $ref: '#/definitions/User'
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
    description: Nonempty JSON body. Only first_name, last_name, and email are editable. Duplicate
      emails return 409.
    """
    updates = request.get_json(silent=True)
    if not isinstance(updates, dict) or not updates:
        return jsonify(error="no body"), 400
    if any(not text(value) for key, value in updates.items() if key in EDITABLE_FIELDS):
        return jsonify(error="Profile fields must be nonempty strings"), 400
    if query("SELECT user_id FROM users WHERE user_id = ?", (user_id,), one=True) is None:
        return jsonify(error="NOT FOUND"), 404
    with get_db() as conn:
        for key in EDITABLE_FIELDS:
            if key in updates:
                conn.execute(f"UPDATE users SET {key} = ? WHERE user_id = ?",
                             (updates[key], user_id))
    return get_user(user_id)
