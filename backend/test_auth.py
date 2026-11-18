"""Tests for password hashing on register, login, and seed data (T27-261, T27-262)."""
from contextlib import closing

from db import connect, init_db
from passwords import hash_password, is_hashed, verify_password

NEW_USER = {"first_name": "test", "last_name": "user",
            "email": "new@uconn.edu", "password": "s3cret-pass"}


# ---------- passwords.py helpers ----------

def test_hash_password_is_salted_and_verifiable():
    """The same password hashes differently each time but still verifies."""
    first, second = hash_password("pw"), hash_password("pw")
    assert first != second
    assert is_hashed(first)
    assert verify_password(first, "pw")
    assert not verify_password(first, "wrong")


def test_verify_password_rejects_plaintext_rows():
    """A plaintext value in the column never counts as a valid hash."""
    assert not is_hashed("hashed_pw_1")
    assert not verify_password("hashed_pw_1", "hashed_pw_1")


# ---------- POST /api/auth/register ----------

def test_register_stores_a_hash_not_the_password(api, db_rows):
    """Register saves a salted hash, never the plaintext password."""
    status, data = api("POST", "/api/auth/register", NEW_USER)
    assert status == 201
    assert "password_hash" not in data
    stored = db_rows("SELECT password_hash FROM users WHERE email = ?",
                     (NEW_USER["email"],))[0]["password_hash"]
    assert stored != NEW_USER["password"]
    assert is_hashed(stored)
    assert verify_password(stored, NEW_USER["password"])


def test_register_then_login(api):
    """A newly registered account can log in with its password."""
    api("POST", "/api/auth/register", NEW_USER)
    status, data = api("POST", "/api/auth/login",
                       {"email": NEW_USER["email"], "password": NEW_USER["password"]})
    assert status == 200
    assert data["email"] == NEW_USER["email"]
    assert "password_hash" not in data


def test_register_then_login_wrong_password(api):
    """A newly registered account rejects the wrong password."""
    api("POST", "/api/auth/register", NEW_USER)
    status, data = api("POST", "/api/auth/login",
                       {"email": NEW_USER["email"], "password": "not-it"})
    assert status == 401
    assert "error" in data


def test_register_rejects_blank_password(api):
    """A whitespace-only password is treated as missing."""
    status, data = api("POST", "/api/auth/register", dict(NEW_USER, password="   "))
    assert status == 400
    assert "error" in data


def test_register_rejects_non_string_password(api):
    """A non-string password returns 400 instead of crashing the hasher."""
    status, _ = api("POST", "/api/auth/register", dict(NEW_USER, password=12345))
    assert status == 400


def test_login_cannot_use_the_stored_hash_as_password(api, db_rows):
    """Sending the stored hash itself as the password does not log in."""
    stored = db_rows("SELECT password_hash FROM users WHERE user_id = 1")[0]["password_hash"]
    status, _ = api("POST", "/api/auth/login", {"email": "jp@uconn.edu", "password": stored})
    assert status == 401


# ---------- seed data (T27-262) ----------

def test_seed_passwords_are_hashed(db_rows):
    """Every seeded user has a hashed password."""
    rows = db_rows("SELECT password_hash FROM users")
    assert len(rows) == 4
    assert all(is_hashed(row["password_hash"]) for row in rows)


def test_every_seed_user_can_log_in(api):
    """The documented seed logins (hashed_pw_1..4) still work after hashing."""
    for user_id, initials in enumerate(("jp", "gs", "as", "rs"), start=1):
        status, data = api("POST", "/api/auth/login",
                           {"email": f"{initials}@uconn.edu", "password": f"hashed_pw_{user_id}"})
        assert status == 200
        assert data["user_id"] == user_id


def test_init_db_rehashes_old_plaintext_rows(tmp_path):
    """An existing database with plaintext passwords is upgraded on startup."""
    path = tmp_path / "old.db"
    init_db(path)
    with closing(connect(path)) as conn:
        conn.execute("UPDATE users SET password_hash = 'hashed_pw_1' WHERE user_id = 1")
        conn.commit()
    init_db(path)
    with closing(connect(path)) as conn:
        stored = conn.execute("SELECT password_hash FROM users WHERE user_id = 1").fetchone()[0]
    assert is_hashed(stored)
    assert verify_password(stored, "hashed_pw_1")


def test_init_db_leaves_hashed_rows_alone(tmp_path):
    """Running init again does not rehash passwords that are already hashed."""
    path = tmp_path / "again.db"
    init_db(path)
    with closing(connect(path)) as conn:
        before = conn.execute("SELECT password_hash FROM users ORDER BY user_id").fetchall()
    init_db(path)
    with closing(connect(path)) as conn:
        after = conn.execute("SELECT password_hash FROM users ORDER BY user_id").fetchall()
    assert [tuple(row) for row in before] == [tuple(row) for row in after]
