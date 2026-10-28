"""Main entry point for Marketplace API"""

from flask import Flask, jsonify
from flask_cors import CORS
from flasgger import Swagger

from auth import auth_bp
from user import users_bp

app = Flask(__name__)
CORS(app)
Swagger(app)

app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(users_bp, url_prefix="/api/users")

@app.route("/health", methods=["GET"])
def health():
    """Health Route
    ---
    responses:
        200:
            description: The API is running.
    """
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(port=5001)
