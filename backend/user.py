"""user endpoints for marketplace API"""
from flask import Blueprint, jsonify, request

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
    """return one user by ID."""
    for user in USERS:
        if user["user_id"] == user_id:
            p_user = public_user(user)
            return jsonify(p_user), 200

    return jsonify(error="NOT FOUND"), 404

@users_bp.route("/<int:user_id>", methods=["PATCH"])
def update_user(user_id):
    """update user information given id"""
    user_info = request.get_json(silent=True)
    if not user_info:
        return jsonify(error="no body"), 400
    for user in USERS:
        if user["user_id"] == user_id:
            for key, value in user_info.items():
                if key in EDITABLE_FIELDS:
                    user[key] = value
            p_user = public_user(user)
            return jsonify(p_user), 200
    return jsonify(error="NOT FOUND"), 404
            


