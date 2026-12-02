"""HTTP tests for the conversation and messaging endpoints, run against the real app."""


# ---------- POST /api/conversations ----------

def test_start_conversation(api):
    """Starting a new conversation returns 201, and starting it again returns the same one."""
    new_convo = {"listing_id": 2, "buyer_id": 4, "seller_id": 3}
    first_status, first = api("POST", "/api/conversations", new_convo)
    again_status, again = api("POST", "/api/conversations", new_convo)
    assert first_status == 201
    assert first["conversation_id"] == 3
    assert again_status == 200
    assert again["conversation_id"] == 3


def test_start_conversation_missing_fields(api):
    """Starting a conversation without every id returns 400."""
    status, _ = api("POST", "/api/conversations", {"listing_id": 1})
    assert status == 400


# ---------- GET /api/conversations ----------

def test_get_conversations_for_user(api):
    """GET returns only the conversations the user is part of."""
    status, data = api("GET", "/api/conversations?user_id=3")
    _, outsider = api("GET", "/api/conversations?user_id=4")
    no_user, _ = api("GET", "/api/conversations")
    assert status == 200
    assert [c["conversation_id"] for c in data] == [1, 2]
    assert outsider == []
    assert no_user == 400

def test_get_conversations_includes_names(api):
    """GET adds the listing title and both people's first names."""
    status, data = api("GET", "/api/conversations?user_id=3")
    assert status == 200
    assert "listing_title" in data[0]
    assert "buyer_name" in data[0]
    assert "seller_name" in data[0]



# ---------- GET /api/conversations/<conversation_id>/messages ----------

def test_get_messages(api):
    """GET messages returns the messages in a conversation and 404 for a missing one."""
    status, data = api("GET", "/api/conversations/1/messages")
    missing, _ = api("GET", "/api/conversations/99/messages")
    assert status == 200
    assert len(data) == 2
    assert missing == 404


# ---------- POST /api/conversations/<conversation_id>/messages ----------

def test_send_message(api):
    """Sending a message returns 201 and it shows up as unread in the conversation."""
    status, data = api(
        "POST", "/api/conversations/1/messages", {"sender_id": 1, "text": "Is 85 okay?"}
    )
    _, messages = api("GET", "/api/conversations/1/messages")
    assert status == 201
    assert data["read"] is False
    assert len(messages) == 3


def test_send_message_errors(api):
    """Missing text is 400, an outsider is 403, and a missing conversation is 404."""
    path = "/api/conversations/1/messages"
    no_text, _ = api("POST", path, {"sender_id": 1})
    outsider, _ = api("POST", path, {"sender_id": 4, "text": "hey"})
    missing, _ = api("POST", "/api/conversations/99/messages", {"sender_id": 1, "text": "hey"})
    assert no_text == 400
    assert outsider == 403
    assert missing == 404


# ---------- PATCH /api/conversations/<conversation_id>/read ----------

def test_mark_messages_read(api):
    """Marking read updates the other person's unread messages only once."""
    first_status, first = api("PATCH", "/api/conversations/1/read", {"user_id": 1})
    _, again = api("PATCH", "/api/conversations/1/read", {"user_id": 1})
    assert first_status == 200
    assert first["marked_read"] == 1
    assert again["marked_read"] == 0


def test_mark_messages_read_errors(api):
    """Missing user_id is 400, an outsider is 403, and a missing conversation is 404."""
    no_user, _ = api("PATCH", "/api/conversations/1/read", {})
    outsider, _ = api("PATCH", "/api/conversations/1/read", {"user_id": 4})
    missing, _ = api("PATCH", "/api/conversations/99/read", {"user_id": 1})
    assert no_user == 400
    assert outsider == 403
    assert missing == 404
