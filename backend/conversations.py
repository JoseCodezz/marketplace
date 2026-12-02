"""Conversations and messages."""
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from db import get_db, query
from listings import find_listing
from validation import record_id, text

conversations_bp = Blueprint("conversations", __name__)


def find_conversation(conversation_id):
    """Load the conversation participants."""
    return query("SELECT * FROM conversations WHERE conversation_id = ?",
                 (conversation_id,), one=True)


def is_participant(conversation, user_id):
    """Check membership before changing messages."""
    return user_id in (conversation["buyer_id"], conversation["seller_id"])


def message_rows(sql, params):
    """Convert SQLite read flags to JSON booleans."""
    rows = query(sql, params)
    for row in rows:
        row["read"] = bool(row["read"])
    return rows


@conversations_bp.route("", methods=["POST"])
def start_conversation():
    """Start or reuse a conversation.
    ---
    tags:
    - Conversations
    parameters:
    - name: body
      in: body
      required: true
      schema:
        type: object
        properties:
          listing_id:
            type: integer
            minimum: 1
            example: 1
            maximum: 9223372036854775807
          buyer_id:
            type: integer
            minimum: 1
            example: 4
            maximum: 9223372036854775807
          seller_id:
            type: integer
            minimum: 1
            example: 3
            maximum: 9223372036854775807
        required:
        - listing_id
        - buyer_id
        - seller_id
    responses:
      '201':
        description: Start or reuse a conversation
        schema:
          $ref: '#/definitions/Conversation'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
      '200':
        description: Start or reuse a conversation
        schema:
          $ref: '#/definitions/Conversation'
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
      '404':
        description: Related listing or user not found.
        schema:
          $ref: '#/definitions/Error'
    description: The listing and buyer must exist, and seller_id must match the listing. The
      same listing/buyer/seller combination returns 200 with the existing conversation.
    """
    data = request.get_json(silent=True)
    fields = ("listing_id", "buyer_id", "seller_id")
    if not isinstance(data, dict) or not all(record_id(data.get(key)) for key in fields):
        return jsonify(error="listing_id, buyer_id, and seller_id are required"), 400
    listing = find_listing(data["listing_id"])
    if listing is None or not query("SELECT user_id FROM users WHERE user_id = ?",
                                    (data["buyer_id"],), one=True):
        return jsonify(error="Listing or buyer not found"), 404
    if listing["seller_id"] != data["seller_id"]:
        return jsonify(error="seller_id does not own this listing"), 400
    values = tuple(data[key] for key in fields)
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        convo = query("SELECT * FROM conversations WHERE listing_id = ? "
                      "AND buyer_id = ? AND seller_id = ?", values, one=True)
        if convo:
            return jsonify(convo), 200
        cursor = conn.execute("INSERT INTO conversations (listing_id, buyer_id, seller_id) "
                              "VALUES (?, ?, ?)", values)
    return jsonify(find_conversation(cursor.lastrowid)), 201


@conversations_bp.route("", methods=["GET"])
def get_conversations():
    """List a user's conversations.
    ---
    tags:
    - Conversations
    parameters:
    - name: user_id
      in: query
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: List a user's conversations
        schema:
          type: array
          items:
            $ref: '#/definitions/Conversation'
      '400':
        description: Missing required input, invalid JSON, or invalid input type/format.
        schema:
          $ref: '#/definitions/Error'
    """
    sql = """SELECT c.*,
       l.title AS listing_title,
       b.first_name AS buyer_name,
       s.first_name AS seller_name
FROM conversations c
JOIN listings l ON l.listing_id = c.listing_id
JOIN users b ON b.user_id = c.buyer_id
JOIN users s ON s.user_id = c.seller_id
WHERE c.buyer_id = ? OR c.seller_id = ?
ORDER BY c.conversation_id"""
    user_id = request.args.get("user_id", type=int)
    if not record_id(user_id):
        return jsonify(error="user_id is required"), 400
    return jsonify(query(sql, (user_id, user_id))), 200


@conversations_bp.route("/<int:conversation_id>/messages", methods=["GET"])
def get_messages(conversation_id):
    """Get messages oldest first.
    ---
    tags:
    - Conversations
    parameters:
    - name: conversation_id
      in: path
      required: true
      type: integer
      minimum: 1
      default: 1
      maximum: 9223372036854775807
    responses:
      '200':
        description: Get messages oldest first
        schema:
          type: array
          items:
            $ref: '#/definitions/Message'
      '404':
        description: Resource not found.
        schema:
          $ref: '#/definitions/Error'
    """
    if find_conversation(conversation_id) is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify(message_rows("SELECT * FROM messages WHERE conversation_id = ? "
                                "ORDER BY sent_at, message_id", (conversation_id,))), 200


@conversations_bp.route("/<int:conversation_id>/messages", methods=["POST"])
def send_message(conversation_id):
    """Send a message.
    ---
    tags:
    - Conversations
    parameters:
    - name: conversation_id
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
          sender_id:
            type: integer
            minimum: 1
            example: 1
            maximum: 9223372036854775807
          text:
            type: string
            minLength: 1
            example: Is this available?
        required:
        - sender_id
        - text
    responses:
      '201':
        description: Send a message
        schema:
          $ref: '#/definitions/Message'
      '403':
        description: Sender is not a participant.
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
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
    description: sent_at is a UTC ISO 8601 timestamp; read defaults to false.
    """
    data = request.get_json(silent=True)
    if (not isinstance(data, dict) or not record_id(data.get("sender_id"))
            or not text(data.get("text"))):
        return jsonify(error="sender_id and text are required"), 400
    conversation = find_conversation(conversation_id)
    if conversation is None:
        return jsonify(error="NOT FOUND"), 404
    if not is_participant(conversation, data["sender_id"]):
        return jsonify(error="Sender is not part of this conversation"), 403
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO messages (conversation_id, sender_id, text, sent_at) VALUES (?, ?, ?, ?)",
            (conversation_id, data["sender_id"], data["text"],
             datetime.now(timezone.utc).isoformat(timespec="seconds")))
    message = message_rows("SELECT * FROM messages WHERE message_id = ?", (cursor.lastrowid,))[0]
    return jsonify(message), 201


@conversations_bp.route("/<int:conversation_id>/read", methods=["PATCH"])
def mark_messages_read(conversation_id):
    """Mark incoming messages read.
    ---
    tags:
    - Conversations
    parameters:
    - name: conversation_id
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
          user_id:
            type: integer
            minimum: 1
            example: 1
            maximum: 9223372036854775807
        required:
        - user_id
    responses:
      '200':
        description: Mark incoming messages read
        schema:
          $ref: '#/definitions/ReadReceipt'
      '403':
        description: Reader is not a participant.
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
      '409':
        description: Duplicate record or a conflicting database relationship/state.
        schema:
          $ref: '#/definitions/Error'
    description: 'Only unread messages from the other participant are marked. Repeating the
      call returns marked_read: 0.'
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not record_id(data.get("user_id")):
        return jsonify(error="user_id is required"), 400
    conversation = find_conversation(conversation_id)
    if conversation is None:
        return jsonify(error="NOT FOUND"), 404
    if not is_participant(conversation, data["user_id"]):
        return jsonify(error="User is not part of this conversation"), 403
    with get_db() as conn:
        cursor = conn.execute("UPDATE messages SET read = 1 WHERE conversation_id = ? "
                              "AND sender_id != ? AND read = 0", (conversation_id, data["user_id"]))
    return jsonify(conversation_id=conversation_id, marked_read=cursor.rowcount), 200
