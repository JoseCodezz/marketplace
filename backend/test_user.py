"""HTTP tests for the user and auth endpoints."""


# ---------- GET /api/users/<user_id> ----------

def test_get_user_found(api):
    """GET an existing user returns 200 and the user without a password hash."""
    status, data = api("GET", "/api/users/1")
    assert status == 200
    assert data["user_id"] == 1
    assert data["email"] == "jp@uconn.edu"
    assert "password_hash" not in data


def test_get_user_not_found(api):
    """GET a missing user returns 404 with an error message."""
    status, data = api("GET", "/api/users/99")
    assert status == 404
    assert "error" in data


# ---------- PATCH /api/users/<user_id> ----------

def test_update_user_success(api):
    """PATCH with a valid field updates the user and returns 200."""
    status, data = api("PATCH", "/api/users/1", {"first_name": "Joe"})
    assert status == 200
    assert data["first_name"] == "Joe"
    assert "password_hash" not in data


def test_update_user_ignores_protected_fields(api, db_rows):
    """PATCH cannot change user_id or password_hash."""
    before = db_rows("SELECT password_hash FROM users WHERE user_id = 1")[0]["password_hash"]
    status, data = api(
        "PATCH",
        "/api/users/1",
        {"user_id": 50, "password_hash": "hacked", "last_name": "P"},
    )
    assert status == 200
    assert data["user_id"] == 1
    assert data["last_name"] == "P"
    stored = db_rows("SELECT password_hash FROM users WHERE user_id = 1")[0]
    assert stored["password_hash"] == before


def test_update_user_no_body(api):
    """PATCH with no JSON body returns 400."""
    status, data = api("PATCH", "/api/users/1")
    assert status == 400
    assert "error" in data


def test_update_user_not_found(api):
    """PATCH a missing user returns 404."""
    status, data = api("PATCH", "/api/users/99", {"first_name": "Joe"})
    assert status == 404
    assert "error" in data


# ---------- POST /api/auth/login ----------

def test_login_success(api):
    """Login with correct credentials returns 200 and the user."""
    status, data = api(
        "POST", "/api/auth/login", {"email": "jp@uconn.edu", "password": "hashed_pw_1"}
    )
    assert status == 200
    assert data["user_id"] == 1
    assert "password_hash" not in data


def test_login_wrong_password(api):
    """Login with a wrong password returns 401."""
    status, data = api(
        "POST", "/api/auth/login", {"email": "jp@uconn.edu", "password": "wrong"}
    )
    assert status == 401
    assert "error" in data


def test_login_unknown_email(api):
    """Login with an unregistered email returns 401."""
    status, _ = api(
        "POST", "/api/auth/login", {"email": "nobody@uconn.edu", "password": "hashed_pw_1"}
    )
    assert status == 401


def test_login_missing_field(api):
    """Login without a password returns 400."""
    status, data = api("POST", "/api/auth/login", {"email": "jp@uconn.edu"})
    assert status == 400
    assert "error" in data


# ---------- POST /api/auth/register ----------

def test_register_success(api):
    """Register with all fields returns 201 and the new user is retrievable."""
    status, data = api(
        "POST",
        "/api/auth/register",
        {"first_name": "test", "last_name": "user", "email": "new@uconn.edu", "password": "pw"},
    )
    assert status == 201
    assert data["user_id"] == 5
    assert "password_hash" not in data

    status, data = api("GET", "/api/users/5")
    assert status == 200
    assert data["email"] == "new@uconn.edu"


def test_register_duplicate_email(api):
    """Register with an email that already exists returns 409."""
    status, data = api(
        "POST",
        "/api/auth/register",
        {"first_name": "dup", "last_name": "user", "email": "jp@uconn.edu", "password": "pw"},
    )
    assert status == 409
    assert "error" in data


def test_register_missing_field(api):
    """Register without all required fields returns 400."""
    status, data = api("POST", "/api/auth/register", {"first_name": "test"})
    assert status == 400
    assert "error" in data


# ---------- POST /api/auth/logout ----------

def test_logout(api):
    """Logout returns 200 with a message."""
    status, data = api("POST", "/api/auth/logout")
    assert status == 200
    assert "message" in data
