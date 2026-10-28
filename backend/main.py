"""Main entry point for Marketplace API"""

import json
from copy import deepcopy
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS
from flasgger import Swagger

from auth import auth_bp
from conversations import conversations_bp
from inquiries import inquiries_bp
from listings import listings_bp
from orders import orders_bp
from payments import payments_bp
from user import users_bp
from validation import validate_request

with Path(__file__).with_name("openapi.json").open(encoding="utf-8") as contract_file:
    API_CONTRACT = json.load(contract_file)

app = Flask(__name__)
CORS(app)
Swagger(app, template=deepcopy(API_CONTRACT))
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(users_bp, url_prefix="/api/users")
app.register_blueprint(listings_bp, url_prefix="/api/listings")
app.register_blueprint(inquiries_bp, url_prefix="/api/inquiries")
app.register_blueprint(orders_bp, url_prefix="/api/orders")
app.register_blueprint(payments_bp, url_prefix="/api/payments")
app.register_blueprint(conversations_bp, url_prefix="/api/conversations")


@app.before_request
def check_request():
    """Validate all documented request bodies and query fields."""
    validate_request(API_CONTRACT)


def json_error(error):
    """Keep client errors in the same JSON format as endpoint errors."""
    return jsonify(error=error.description), error.code


for error_code in (400, 404, 405, 413, 415):
    app.register_error_handler(error_code, json_error)

@app.route("/health", methods=["GET"])
def health():
    """Health Route."""
    return jsonify({"status": "ok"}), 200

if __name__ == "__main__":
    app.run(port=5001)
