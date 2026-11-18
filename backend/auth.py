"""Account endpoints."""
from flask import Blueprint, g, jsonify, request

from db import get_db, query
from passwords import hash_password, verify_password
from user import public_user
from validation import text

auth_bp = Blueprint("auth", __name__)
REQUIRED_FIELDS = ("first_name", "last_name", "email", "password")


def current_user_id():
    """Return the logged-in user's ID, or None if the request has no valid session.

    Placeholder until sessions land (T27-263/264): the token check should set g.user_id,
    or replace this body to read the token. GET /api/listings?seller=me calls this.
    """
    return getattr(g, "user_id", None)


@auth_bp.route("/login", methods=["POST"])
def login():
    """Check credentials.
    ---
    tags:
    - Auth
    parameters:
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          email:
            type: string
            minLength: 1
            example: sam@example.com
          password:
            type: string
            minLength: 1
            example: example-password
        required:
        - email
        - password
    responses:
      '200':
        description: Check credentials
        schema:
          $ref: '#/definitions/User'
      '401':
        description: Invalid email or password.
        schema:
          $ref: '#/definitions/Error'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    description: 'Returns the public user without creating a session. Seed login: jp@uconn.edu
      / hashed_pw_1.'
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not all(text(data.get(key)) for key in ("email", "password")):
        return jsonify(error="Email and Password are required"), 400
    user = query("SELECT * FROM users WHERE email = ?", (data["email"],), one=True)
    if user is None or not verify_password(user["password_hash"], data["password"]):
        return jsonify(error="Invalid Email or Password"), 401
    return jsonify(public_user(user)), 200


@auth_bp.route("/register", methods=["POST"])
def register():
    """Register an account.
    ---
    tags:
    - Auth
    parameters:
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
          password:
            type: string
            minLength: 1
            example: example-password
        required:
        - first_name
        - last_name
        - email
        - password
    responses:
      '201':
        description: Register an account
        schema:
          $ref: '#/definitions/User'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    description: Stores the account in SQLite with a salted PBKDF2 password hash; the plaintext
      password is never saved. Returns public fields only. Duplicate emails return 409.
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not all(text(data.get(key)) for key in REQUIRED_FIELDS):
        return jsonify(error="First name, last name, email, and password are required"), 400
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO users (first_name, last_name, email, password_hash) VALUES (?, ?, ?, ?)",
            (data["first_name"], data["last_name"], data["email"],
             hash_password(data["password"])))
    user = query("SELECT * FROM users WHERE user_id = ?", (cursor.lastrowid,), one=True)
    return jsonify(public_user(user)), 201


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Acknowledge logout.
    ---
    tags:
    - Auth
    parameters: []
    responses:
      '200':
        description: Acknowledge logout
        schema:
          $ref: '#/definitions/Notice'
    description: No session is maintained.
    """
    return jsonify(message="Logged out successfully"), 200
