"""Account endpoints and login sessions."""
import secrets
from functools import wraps

from flask import Blueprint, g, jsonify, request

from db import get_db, query
from passwords import hash_password, verify_password
from user import public_user
from validation import text

auth_bp = Blueprint("auth", __name__)
REQUIRED_FIELDS = ("first_name", "last_name", "email", "password")


SESSION_LENGTH = "+7 days"


def create_session(user_id):
    """Start a session for the user and return its random token."""
    token = secrets.token_urlsafe(32)
    with get_db() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at <= datetime('now')")
        conn.execute("INSERT INTO sessions (token, user_id, expires_at) "
                     "VALUES (?, ?, datetime('now', ?))", (token, user_id, SESSION_LENGTH))
    return token


def bearer_token():
    """Return the token from an 'Authorization: Bearer <token>' header, or None."""
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    token = token.strip()
    return token if scheme.lower() == "bearer" and token else None


def current_user_id():
    """Return the logged-in user's ID, or None if the request has no valid session.

    Reads the bearer token, looks it up among unexpired sessions, and remembers the
    result on g.user_id for the rest of the request. GET /api/listings?seller=me calls this.
    """
    if getattr(g, "user_id", None) is not None:
        return g.user_id
    token = bearer_token()
    if token is None:
        return None
    session = query("SELECT user_id FROM sessions WHERE token = ? AND expires_at > datetime('now')",
                    (token,), one=True)
    if session is None:
        return None
    g.user_id = session["user_id"]
    return g.user_id


def require_auth(view):
    """Decorator: answer 401 unless the request carries a valid session token."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if current_user_id() is None:
            return jsonify(error="Log in required"), 401
        return view(*args, **kwargs)
    return wrapper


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
        description: Credentials accepted. The public user plus a session token.
        schema:
          allOf:
          - $ref: '#/definitions/User'
          - type: object
            properties:
              token:
                type: string
                description: "Send as 'Authorization: Bearer <token>' on later requests."
      '401':
        description: Invalid email or password.
        schema:
          $ref: '#/definitions/Error'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    description: 'Returns the public user plus a session token that expires after 7 days.
      Seed login: jp@uconn.edu / hashed_pw_1.'
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not all(text(data.get(key)) for key in ("email", "password")):
        return jsonify(error="Email and Password are required"), 400
    user = query("SELECT * FROM users WHERE email = ?", (data["email"],), one=True)
    if user is None or not verify_password(user["password_hash"], data["password"]):
        return jsonify(error="Invalid Email or Password"), 401
    return jsonify({**public_user(user), "token": create_session(user["user_id"])}), 200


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
    """Log out.
    ---
    tags:
    - Auth
    parameters:
    - name: Authorization
      in: header
      required: false
      type: string
      description: "Bearer <token> from POST /api/auth/login"
    responses:
      '200':
        description: The session is ended (or there was none).
        schema:
          $ref: '#/definitions/Notice'
    description: Deletes the session for the token. Safe to call twice or without a token.
    """
    token = bearer_token()
    if token is not None:
        with get_db() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    return jsonify(message="Logged out successfully"), 200


@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    """Get the logged-in user.
    ---
    tags:
    - Auth
    parameters:
    - name: Authorization
      in: header
      required: true
      type: string
      description: "Bearer <token> from POST /api/auth/login"
    responses:
      '200':
        description: The public user for this session.
        schema:
          $ref: '#/definitions/User'
      '401':
        description: Missing, unknown, or expired token.
        schema:
          $ref: '#/definitions/Error'
    description: Lets the frontend restore who is logged in from a saved token.
    """
    user = query("SELECT * FROM users WHERE user_id = ?", (g.user_id,), one=True)
    return jsonify(public_user(user)), 200
