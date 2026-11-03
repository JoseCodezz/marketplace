"""user endpoints for marketplace API"""
from flask import Blueprint, jsonify, request
from db import query, execute

users_bp = Blueprint("users", __name__)

USERS = [
    {"user_id":1,
     "first_name":"jose",
     "last_name":"pomavilla",
     "email":"jp@uconn.edu",
     "password_hash":"hashed_pw_1"},
    {"user_id":2,
     "first_name":"giancarlo",
     "last_name":"stabler",
     "email":"gs@uconn.edu",
     "password_hash":"hashed_pw_2"},
    {"user_id":3,
     "first_name":"amareen",
     "last_name":"singh",
     "email":"as@uconn.edu",
     "password_hash":"hashed_pw_3"},
    {"user_id":4,
     "first_name":"rohan",
     "last_name":"sinha",
     "email":"rs@uconn.edu",
     "password_hash":"hashed_pw_4"}
]
EDITABLE_FIELDS = ["first_name", "last_name", "email"]

def public_user(user):
    """returns a public user to frontend."""
    pub_user = {key:value for key, value in user.items() if key != "password_hash"}
    return pub_user

@users_bp.route("/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """return one user by ID.
    ---
    tags:
      - Users
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: The user, without password_hash
      404:
        description: User not found"""
    user = query("SELECT * FROM users WHERE user_id = ?", (user_id,), one=True)
    if user is None:
        return jsonify(error="NOT FOUND"), 404
    p_user = public_user(user)
    return jsonify(p_user), 200

@users_bp.route("/<int:user_id>", methods=["PATCH"])
def update_user(user_id):
    """update user information given id
    ---
    tags:
      - Users
    parameters:
      - name: user_id
        in: path
        type: integer
        required: true
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            first_name:
              type: string
            last_name:
              type: string
            email:
              type: string
    responses:
      200:
        description: The updated user, without password_hash
      400:
        description: Missing or empty request body
      404:
        description: User not found"""
    user_info = request.get_json(silent=True)
    if not user_info:
        return jsonify(error="no body"), 400
    user = query("SELECT * FROM users where user_id = ?", (user_id,), one=True)
    if user is None:
        return jsonify(error="NOT FOUND"), 404
    updates = {key: value for key, value in user_info.items() if key in EDITABLE_FIELDS}
    if not updates:
        return jsonify(error="no editable fields"), 400
    set_clause = ', '.join(f"{key} = ?" for key in updates)
    params = tuple(updates.values()) + (user_id,)
    execute(f"UPDATE users SET {set_clause} WHERE user_id = ?", params)

    user = query("SELECT * FROM users WHERE user_id = ?", (user_id,), one=True)
    return jsonify(public_user(user)), 200
