"""auth endpoints for marketplace API"""
from flask import Blueprint, jsonify, request
from user import USERS, public_user


auth_bp = Blueprint("auth", __name__)

REQUIRED_FIELDS = ["first_name", "last_name", "email", "password"]

@auth_bp.route("/login", methods=["POST"])
def login():
    """login with credentials."""
    login_info = request.get_json(silent=True)
    if not login_info or "email" not in login_info or "password" not in login_info:
        return jsonify(error="Email and Password are required"), 400
    for user in USERS:
        if (user["email"] == login_info["email"] and
            user["password_hash"] == login_info["password"]):
            return jsonify(public_user(user)), 200
    return jsonify(error="Invalid Email or Password"), 401


@auth_bp.route("/register", methods=["POST"])
def register():
    """register account."""
    register_info = request.get_json(silent=True)
    if (not register_info or
        not all(field in register_info for field in REQUIRED_FIELDS)):
        return jsonify(error="First name, last name, email, and password are required"), 400

    for user in USERS:
        if user["email"] == register_info["email"]:
            return jsonify(error="Email already registered."), 409
    new_id = max((user["user_id"] for user in USERS), default=0) + 1
    new_user = {
        "user_id": new_id,
        "first_name": register_info["first_name"],
        "last_name": register_info["last_name"],
        "email": register_info["email"],
        "password_hash": register_info["password"],
    }
    USERS.append(new_user)
    return jsonify(public_user(new_user)), 201

@auth_bp.route("/logout", methods=["POST"])
def logout():
    """logout of current account."""
    return jsonify(message="Logged out successfully"), 200
