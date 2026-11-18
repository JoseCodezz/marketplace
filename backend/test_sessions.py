"""Tests for login sessions: tokens, /api/auth/me, logout, and the seller=me filter."""
from contextlib import closing

from db import connect, init_db

SEED_LOGIN = {"email": "as@uconn.edu", "password": "hashed_pw_3"}  # Amareen, user 3


def bearer(token):
    """Build the Authorization header for a token."""
    return {"Authorization": f"Bearer {token}"}


def log_in(api, credentials=None):
    """Log in and return the session token."""
    status, data = api("POST", "/api/auth/login", credentials or SEED_LOGIN)
    assert status == 200
    return data["token"]


# ---------- POST /api/auth/login ----------

def test_login_returns_token_and_user_fields(api, db_rows):
    """Login keeps the public user fields and adds a token that is stored server-side."""
    status, data = api("POST", "/api/auth/login", SEED_LOGIN)
    assert status == 200
    assert data["user_id"] == 3
    assert data["email"] == "as@uconn.edu"
    assert "password_hash" not in data
    rows = db_rows("SELECT user_id FROM sessions WHERE token = ?", (data["token"],))
    assert rows == [{"user_id": 3}]


def test_each_login_gets_its_own_token(api):
    """Two logins never share a token."""
    assert log_in(api) != log_in(api)


def test_failed_login_creates_no_session(api, db_rows):
    """A wrong password returns 401 and leaves the sessions table empty."""
    status, data = api("POST", "/api/auth/login", dict(SEED_LOGIN, password="nope"))
    assert status == 401
    assert "token" not in data
    assert not db_rows("SELECT * FROM sessions")


# ---------- GET /api/auth/me ----------

def test_me_returns_the_logged_in_user(api):
    """A valid token identifies its user, without the password hash."""
    status, data = api("GET", "/api/auth/me", headers=bearer(log_in(api)))
    assert status == 200
    assert data["user_id"] == 3
    assert "password_hash" not in data


def test_me_without_a_token_is_401(api):
    """No Authorization header means not logged in."""
    status, data = api("GET", "/api/auth/me")
    assert status == 401
    assert "error" in data


def test_me_rejects_bad_tokens(api):
    """Unknown tokens, empty tokens, and other auth schemes are all 401."""
    for header in ("Bearer not-a-real-token", "Bearer", "Bearer   ",
                   f"Basic {log_in(api)}", log_in(api)):
        status, _ = api("GET", "/api/auth/me", headers={"Authorization": header})
        assert status == 401, header


def test_me_rejects_an_expired_token(api, database):
    """A session past its expiry stops working."""
    token = log_in(api)
    with closing(connect(database)) as conn:
        conn.execute("UPDATE sessions SET expires_at = datetime('now', '-1 minute')")
        conn.commit()
    status, _ = api("GET", "/api/auth/me", headers=bearer(token))
    assert status == 401


def test_scheme_name_is_case_insensitive(api):
    """'bearer <token>' works the same as 'Bearer <token>'."""
    status, _ = api("GET", "/api/auth/me", headers={"Authorization": f"bearer {log_in(api)}"})
    assert status == 200


# ---------- POST /api/auth/logout ----------

def test_logout_ends_the_session(api, db_rows):
    """After logout the token is rejected and its row is gone."""
    token = log_in(api)
    status, data = api("POST", "/api/auth/logout", headers=bearer(token))
    assert status == 200
    assert data == {"message": "Logged out successfully"}
    assert not db_rows("SELECT * FROM sessions WHERE token = ?", (token,))
    status, _ = api("GET", "/api/auth/me", headers=bearer(token))
    assert status == 401


def test_logout_only_ends_that_session(api):
    """Logging out one device leaves the user's other sessions alone."""
    first, second = log_in(api), log_in(api)
    api("POST", "/api/auth/logout", headers=bearer(first))
    status, _ = api("GET", "/api/auth/me", headers=bearer(second))
    assert status == 200


def test_logout_without_a_valid_token_is_harmless(api):
    """Logging out with no token, or with an unknown one, still returns 200."""
    assert api("POST", "/api/auth/logout")[0] == 200
    assert api("POST", "/api/auth/logout", headers=bearer("unknown"))[0] == 200


# ---------- sessions with the rest of the API ----------

def test_seller_me_works_with_a_real_session(api):
    """GET /api/listings?seller=me uses the token, with no monkeypatching."""
    status, data = api("GET", "/api/listings?seller=me", headers=bearer(log_in(api)))
    assert status == 200
    assert [item["title"] for item in data] == ["Red Couch", "Wooden Dresser"]
    assert all(item["seller_id"] == 3 for item in data)


def test_seller_me_with_a_bad_token_is_401(api):
    """An unknown token does not count as logged in."""
    status, _ = api("GET", "/api/listings?seller=me", headers=bearer("unknown"))
    assert status == 401


def test_registered_user_can_log_in_and_use_the_token(api):
    """Register, log in, then call /me as the new user."""
    new_user = {"first_name": "new", "last_name": "person",
                "email": "np@uconn.edu", "password": "s3cret-pass"}
    api("POST", "/api/auth/register", new_user)
    token = log_in(api, {"email": new_user["email"], "password": new_user["password"]})
    status, data = api("GET", "/api/auth/me", headers=bearer(token))
    assert status == 200
    assert data["email"] == "np@uconn.edu"


def test_expired_sessions_are_cleaned_up_on_login(api, database, db_rows):
    """Logging in clears out sessions that already expired."""
    stale = log_in(api)
    with closing(connect(database)) as conn:
        conn.execute("UPDATE sessions SET expires_at = datetime('now', '-1 day')")
        conn.commit()
    log_in(api)
    assert not db_rows("SELECT * FROM sessions WHERE token = ?", (stale,))


# ---------- database setup ----------

def test_new_database_has_a_sessions_table(db_rows):
    """schema.sql creates sessions for a brand-new database."""
    assert db_rows("SELECT name FROM sqlite_master WHERE name = 'sessions'")


def test_init_db_adds_sessions_to_an_older_database(tmp_path):
    """A database created before sessions existed gets the table on the next start."""
    path = tmp_path / "old.db"
    init_db(path)
    with closing(connect(path)) as conn:
        conn.execute("DROP TABLE sessions")
        conn.commit()
    init_db(path)
    with closing(connect(path)) as conn:
        found = conn.execute(
            "SELECT name FROM sqlite_master WHERE name = 'sessions'").fetchone()
    assert found is not None


def test_deleting_a_user_deletes_their_sessions(api, database, db_rows):
    """Sessions cannot outlive their user (ON DELETE CASCADE)."""
    new_user = {"first_name": "temp", "last_name": "user",
                "email": "temp@uconn.edu", "password": "s3cret-pass"}
    api("POST", "/api/auth/register", new_user)
    log_in(api, {"email": new_user["email"], "password": new_user["password"]})
    assert db_rows("SELECT * FROM sessions")
    with closing(connect(database)) as conn:
        conn.execute("DELETE FROM users WHERE email = ?", (new_user["email"],))
        conn.commit()
    assert not db_rows("SELECT * FROM sessions")
