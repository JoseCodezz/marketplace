"""Main entry point for Marketplace API"""

import sqlite3

from flask import Flask, jsonify, request
from flask_cors import CORS
from flasgger import Swagger

from db import DB_PATH, close_db, init_db
from auth import auth_bp
from conversations import conversations_bp
from inquiries import inquiries_bp
from listings import listings_bp
from orders import orders_bp
from payments import payments_bp
from user import users_bp
from validation import record_id

SWAGGER = {'swagger': '2.0',
 'info': {'title': 'Team 27 Marketplace API',
          'version': '2.0',
          'description': 'SQLite-backed marketplace API. Checkout records payments locally '
                         'without charging a provider. User IDs are supplied by callers; '
                         'Login issues a seven-day bearer session token.'},
 'basePath': '/',
 'schemes': ['http'],
 'consumes': ['application/json'],
 'produces': ['application/json'],
 'definitions': {'User': {'type': 'object',
                          'properties': {'user_id': {'type': 'integer', 'minimum': 1},
                                         'first_name': {'type': 'string', 'minLength': 1},
                                         'last_name': {'type': 'string', 'minLength': 1},
                                         'email': {'type': 'string', 'minLength': 1}},
                          'required': ['user_id', 'first_name', 'last_name', 'email']},
                 'Listing': {'type': 'object',
                             'properties': {'listing_id': {'type': 'integer', 'minimum': 1},
                                            'seller_id': {'type': 'integer', 'minimum': 1},
                                            'title': {'type': 'string', 'minLength': 1},
                                            'description': {'type': 'string', 'minLength': 1},
                                            'price': {'type': 'number', 'minimum': 0},
                                            'category': {'type': 'string', 'minLength': 1},
                                            'condition': {'type': 'string', 'minLength': 1},
                                            'tags': {'type': 'array',
                                                     'items': {'type': 'string',
                                                               'minLength': 1}},
                                            'status': {'type': 'string',
                                                       'enum': ['available', 'sold']},
                                            'images': {'type': 'array',
                                                       'items': {'type': 'string',
                                                                 'minLength': 1}}},
                             'required': ['listing_id',
                                          'seller_id',
                                          'title',
                                          'description',
                                          'price',
                                          'category',
                                          'condition',
                                          'tags',
                                          'status',
                                          'images']},
                 'Inquiry': {'type': 'object',
                             'properties': {'inquiry_id': {'type': 'integer', 'minimum': 1},
                                            'listing_id': {'type': 'integer', 'minimum': 1},
                                            'buyer_id': {'type': 'integer', 'minimum': 1},
                                            'seller_id': {'type': 'integer', 'minimum': 1},
                                            'message': {'type': 'string', 'minLength': 1},
                                            'budget': {'type': 'number',
                                                       'minimum': 0,
                                                       'x-nullable': True},
                                            'status': {'type': 'string',
                                                       'minLength': 1,
                                                       'enum': ['pending',
                                                                'approved',
                                                                'rejected']}},
                             'required': ['inquiry_id',
                                          'listing_id',
                                          'buyer_id',
                                          'seller_id',
                                          'message',
                                          'budget',
                                          'status']},
                 'Conversation': {'type': 'object',
                                  'properties': {'conversation_id': {'type': 'integer',
                                                                     'minimum': 1},
                                                 'listing_id': {'type': 'integer',
                                                                'minimum': 1},
                                                 'buyer_id': {'type': 'integer', 'minimum': 1},
                                                 'seller_id': {'type': 'integer',
                                                               'minimum': 1}},
                                  'required': ['conversation_id',
                                               'listing_id',
                                               'buyer_id',
                                               'seller_id']},
                 'Message': {'type': 'object',
                             'properties': {'message_id': {'type': 'integer', 'minimum': 1},
                                            'conversation_id': {'type': 'integer',
                                                                'minimum': 1},
                                            'sender_id': {'type': 'integer', 'minimum': 1},
                                            'text': {'type': 'string', 'minLength': 1},
                                            'sent_at': {'type': 'string',
                                                        'format': 'date-time'},
                                            'read': {'type': 'boolean'}},
                             'required': ['message_id',
                                          'conversation_id',
                                          'sender_id',
                                          'text',
                                          'sent_at',
                                          'read']},
                 'Order': {'type': 'object',
                           'properties': {'order_id': {'type': 'integer', 'minimum': 1},
                                          'inquiry_id': {'type': 'integer', 'minimum': 1},
                                          'listing_id': {'type': 'integer', 'minimum': 1},
                                          'buyer_id': {'type': 'integer', 'minimum': 1},
                                          'seller_id': {'type': 'integer', 'minimum': 1},
                                          'title': {'type': 'string', 'minLength': 1},
                                          'total': {'type': 'number', 'minimum': 0},
                                          'status': {'type': 'string',
                                                     'minLength': 1,
                                                     'enum': ['paid', 'refunded']},
                                          'paid_at': {'type': 'string',
                                                      'format': 'date-time'}},
                           'required': ['order_id',
                                        'inquiry_id',
                                        'listing_id',
                                        'buyer_id',
                                        'seller_id',
                                        'title',
                                        'total',
                                        'status',
                                        'paid_at']},
                 'Payment': {'type': 'object',
                             'properties': {'payment_id': {'type': 'integer', 'minimum': 1},
                                            'order_id': {'type': 'integer', 'minimum': 1},
                                            'buyer_id': {'type': 'integer', 'minimum': 1},
                                            'amount': {'type': 'number', 'minimum': 0},
                                            'method': {'type': 'string',
                                                       'minLength': 1,
                                                       'enum': ['card']},
                                            'card_last_four': {'type': 'string',
                                                               'pattern': '[0-9]{4}'},
                                            'status': {'type': 'string',
                                                       'minLength': 1,
                                                       'enum': ['succeeded',
                                                                'failed',
                                                                'refunded']}},
                             'required': ['payment_id',
                                          'order_id',
                                          'buyer_id',
                                          'amount',
                                          'method',
                                          'card_last_four',
                                          'status']},
                 'Receipt': {'type': 'object',
                             'properties': {'receipt_number': {'type': 'string',
                                                               'minLength': 1},
                                            'order_id': {'type': 'integer', 'minimum': 1},
                                            'item': {'type': 'string', 'minLength': 1},
                                            'amount_paid': {'type': 'number', 'minimum': 0},
                                            'buyer_id': {'type': 'integer', 'minimum': 1},
                                            'seller_id': {'type': 'integer', 'minimum': 1},
                                            'paid_at': {'type': 'string',
                                                        'format': 'date-time'}},
                             'required': ['receipt_number',
                                          'order_id',
                                          'item',
                                          'amount_paid',
                                          'buyer_id',
                                          'seller_id',
                                          'paid_at']},
                 'ListingImages': {'type': 'object',
                                   'properties': {'listing_id': {'type': 'integer',
                                                                 'minimum': 1},
                                                  'images': {'type': 'array',
                                                             'items': {'type': 'string',
                                                                       'minLength': 1}}},
                                   'required': ['listing_id', 'images']},
                 'ReadReceipt': {'type': 'object',
                                 'properties': {'conversation_id': {'type': 'integer',
                                                                    'minimum': 1},
                                                'marked_read': {'type': 'integer',
                                                                'minimum': 0}},
                                 'required': ['conversation_id', 'marked_read']},
                 'Checkout': {'type': 'object',
                              'properties': {'order': {'$ref': '#/definitions/Order'},
                                             'payment': {'$ref': '#/definitions/Payment'}},
                              'required': ['order', 'payment']},
                 'Webhook': {'type': 'object',
                             'properties': {'received': {'type': 'boolean'},
                                            'payment': {'$ref': '#/definitions/Payment'}},
                             'required': ['received', 'payment']},
                 'Error': {'type': 'object',
                           'properties': {'error': {'type': 'string', 'minLength': 1}},
                           'required': ['error']},
                 'Notice': {'type': 'object',
                            'properties': {'message': {'type': 'string', 'minLength': 1}},
                            'required': ['message']},
                 'Health': {'type': 'object',
                            'properties': {'status': {'type': 'string',
                                                      'minLength': 1,
                                                      'enum': ['ok']}},
                            'required': ['status']}}}

app = Flask(__name__)
app.config["DATABASE"] = str(DB_PATH)
app.teardown_appcontext(close_db)
init_db(app.config["DATABASE"])
CORS(app)
Swagger(app, template=SWAGGER)

app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(users_bp, url_prefix="/api/users")
app.register_blueprint(listings_bp, url_prefix="/api/listings")
app.register_blueprint(inquiries_bp, url_prefix="/api/inquiries")
app.register_blueprint(orders_bp, url_prefix="/api/orders")
app.register_blueprint(payments_bp, url_prefix="/api/payments")
app.register_blueprint(conversations_bp, url_prefix="/api/conversations")


@app.before_request
def check_path_ids():
    """Reject IDs outside SQLite's integer range before binding them."""
    if any(not record_id(value) for value in (request.view_args or {}).values()
           if isinstance(value, int)):
        return jsonify(error="NOT FOUND"), 404
    return None


@app.route("/health", methods=["GET"])
def health():
    """Check API health.
    ---
    tags:
    - Health
    parameters: []
    responses:
      '200':
        description: Check API health
        schema:
          $ref: '#/definitions/Health'
    """
    return jsonify({"status": "ok"}), 200

@app.errorhandler(sqlite3.IntegrityError)
def database_conflict(_error):
    """Return constraint conflicts without exposing SQL details."""
    return jsonify(error="Change conflicts with existing data"), 409


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
