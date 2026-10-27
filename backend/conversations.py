"""conversation and messaging endpoints for marketplace API"""
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

conversations_bp = Blueprint("conversations", __name__)

CONVERSATIONS = [
    {"conversation_id": 1, "listing_id": 1, "buyer_id": 1, "seller_id": 3},
    {"conversation_id": 2, "listing_id": 4, "buyer_id": 3, "seller_id": 2}
]
MESSAGES = [
    {"message_id": 1,
     "conversation_id": 1,
     "sender_id": 1,
     "text": "Would you take 80 for the couch?",
     "sent_at": "2026-10-19T18:00:00+00:00",
     "read": True},
    {"message_id": 2,
     "conversation_id": 1,
     "sender_id": 3,
     "text": "Sorry, 89 is the lowest I can go",
     "sent_at": "2026-10-19T18:05:00+00:00",
     "read": False},
    {"message_id": 3,
     "conversation_id": 2,
     "sender_id": 2,
     "text": "Your request was approved, when can you pick it up?",
     "sent_at": "2026-10-20T15:00:00+00:00",
     "read": True},
    {"message_id": 4,
     "conversation_id": 2,
     "sender_id": 3,
     "text": "Tomorrow around 3 works",
     "sent_at": "2026-10-20T15:10:00+00:00",
     "read": False}
]
REQUIRED_FIELDS = ["listing_id", "buyer_id", "seller_id"]


def find_conversation(conversation_id):
    """return the conversation with the given id, or None if it does not exist."""
    return next((convo for convo in CONVERSATIONS
                 if convo["conversation_id"] == conversation_id), None)


def is_participant(conversation, user_id):
    """return True if the user is the buyer or seller in the conversation."""
    return user_id in (conversation["buyer_id"], conversation["seller_id"])


@conversations_bp.route("", methods=["POST"])
def start_conversation():
    """start a conversation about a listing, or return the one that already exists."""
    convo_info = request.get_json(silent=True)
    if not convo_info or not all(field in convo_info for field in REQUIRED_FIELDS):
        return jsonify(error="listing_id, buyer_id, and seller_id are required"), 400
    for convo in CONVERSATIONS:
        if all(convo[field] == convo_info[field] for field in REQUIRED_FIELDS):
            return jsonify(convo), 200
    new_convo = {
        "conversation_id": max((c["conversation_id"] for c in CONVERSATIONS), default=0) + 1,
        "listing_id": convo_info["listing_id"],
        "buyer_id": convo_info["buyer_id"],
        "seller_id": convo_info["seller_id"],
    }
    CONVERSATIONS.append(new_convo)
    return jsonify(new_convo), 201


@conversations_bp.route("", methods=["GET"])
def get_conversations():
    """return every conversation a user is part of."""
    user_id = request.args.get("user_id", type=int)
    if user_id is None:
        return jsonify(error="user_id is required"), 400
    return jsonify([convo for convo in CONVERSATIONS if is_participant(convo, user_id)]), 200


@conversations_bp.route("/<int:conversation_id>/messages", methods=["GET"])
def get_messages(conversation_id):
    """return every message in a conversation, oldest first."""
    if find_conversation(conversation_id) is None:
        return jsonify(error="NOT FOUND"), 404
    return jsonify([msg for msg in MESSAGES if msg["conversation_id"] == conversation_id]), 200


@conversations_bp.route("/<int:conversation_id>/messages", methods=["POST"])
def send_message(conversation_id):
    """send a message in a conversation. only the buyer or seller can send."""
    message_info = request.get_json(silent=True)
    if not message_info or "sender_id" not in message_info or not message_info.get("text"):
        return jsonify(error="sender_id and text are required"), 400
    conversation = find_conversation(conversation_id)
    if conversation is None:
        return jsonify(error="NOT FOUND"), 404
    if not is_participant(conversation, message_info["sender_id"]):
        return jsonify(error="Sender is not part of this conversation"), 403
    new_message = {
        "message_id": max((msg["message_id"] for msg in MESSAGES), default=0) + 1,
        "conversation_id": conversation_id,
        "sender_id": message_info["sender_id"],
        "text": message_info["text"],
        "sent_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "read": False,
    }
    MESSAGES.append(new_message)
    return jsonify(new_message), 201


@conversations_bp.route("/<int:conversation_id>/read", methods=["PATCH"])
def mark_messages_read(conversation_id):
    """mark every message from the other person as read (message receipts)."""
    reader_info = request.get_json(silent=True)
    if not reader_info or "user_id" not in reader_info:
        return jsonify(error="user_id is required"), 400
    conversation = find_conversation(conversation_id)
    if conversation is None:
        return jsonify(error="NOT FOUND"), 404
    if not is_participant(conversation, reader_info["user_id"]):
        return jsonify(error="User is not part of this conversation"), 403
    marked = 0
    for msg in MESSAGES:
        if (msg["conversation_id"] == conversation_id
                and msg["sender_id"] != reader_info["user_id"] and not msg["read"]):
            msg["read"] = True
            marked += 1
    return jsonify(conversation_id=conversation_id, marked_read=marked), 200
