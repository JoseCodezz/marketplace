"""Tests for the conversation and messaging endpoints."""
import copy

import pytest
from flask import Flask

from conversations import conversations_bp, CONVERSATIONS, MESSAGES


@pytest.fixture(name="client")
def client_fixture():
    """Create a test client and reset the mock conversations and messages after each test."""
    saved = copy.deepcopy((CONVERSATIONS, MESSAGES))
    app = Flask(__name__)
    app.register_blueprint(conversations_bp, url_prefix="/api/conversations")
    yield app.test_client()
    CONVERSATIONS[:], MESSAGES[:] = saved


# ---------- POST /api/conversations ----------

def test_start_conversation(client):
    """Starting a new conversation returns 201, and starting it again returns the same one."""
    new_convo = {"listing_id": 2, "buyer_id": 4, "seller_id": 3}
    first = client.post("/api/conversations", json=new_convo)
    again = client.post("/api/conversations", json=new_convo)
    assert first.status_code == 201
    assert first.get_json()["conversation_id"] == 3
    assert again.status_code == 200
    assert again.get_json()["conversation_id"] == 3


def test_start_conversation_missing_fields(client):
    """Starting a conversation without every id returns 400."""
    assert client.post("/api/conversations", json={"listing_id": 1}).status_code == 400


# ---------- GET /api/conversations ----------

def test_get_conversations_for_user(client):
    """GET returns only the conversations the user is part of."""
    response = client.get("/api/conversations?user_id=3")
    assert response.status_code == 200
    assert [c["conversation_id"] for c in response.get_json()] == [1, 2]
    assert client.get("/api/conversations?user_id=4").get_json() == []
    assert client.get("/api/conversations").status_code == 400


# ---------- GET /api/conversations/<conversation_id>/messages ----------

def test_get_messages(client):
    """GET messages returns the messages in a conversation and 404 for a missing one."""
    response = client.get("/api/conversations/1/messages")
    assert response.status_code == 200
    assert len(response.get_json()) == 2
    assert client.get("/api/conversations/99/messages").status_code == 404


# ---------- POST /api/conversations/<conversation_id>/messages ----------

def test_send_message(client):
    """Sending a message returns 201 and it shows up as unread in the conversation."""
    response = client.post(
        "/api/conversations/1/messages", json={"sender_id": 1, "text": "Is 85 okay?"}
    )
    assert response.status_code == 201
    assert response.get_json()["read"] is False
    assert len(client.get("/api/conversations/1/messages").get_json()) == 3


def test_send_message_errors(client):
    """Missing text is 400, an outsider is 403, and a missing conversation is 404."""
    no_text = client.post("/api/conversations/1/messages", json={"sender_id": 1})
    outsider = client.post(
        "/api/conversations/1/messages", json={"sender_id": 4, "text": "hey"}
    )
    missing = client.post(
        "/api/conversations/99/messages", json={"sender_id": 1, "text": "hey"}
    )
    assert no_text.status_code == 400
    assert outsider.status_code == 403
    assert missing.status_code == 404


# ---------- PATCH /api/conversations/<conversation_id>/read ----------

def test_mark_messages_read(client):
    """Marking read updates the other person's unread messages only once."""
    first = client.patch("/api/conversations/1/read", json={"user_id": 1})
    again = client.patch("/api/conversations/1/read", json={"user_id": 1})
    assert first.status_code == 200
    assert first.get_json()["marked_read"] == 1
    assert again.get_json()["marked_read"] == 0


def test_mark_messages_read_errors(client):
    """Missing user_id is 400, an outsider is 403, and a missing conversation is 404."""
    assert client.patch("/api/conversations/1/read", json={}).status_code == 400
    assert client.patch("/api/conversations/1/read", json={"user_id": 4}).status_code == 403
    assert client.patch("/api/conversations/99/read", json={"user_id": 1}).status_code == 404
