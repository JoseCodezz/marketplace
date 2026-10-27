"""Tests for the user and auth endpoints."""
import copy

import pytest
from flask import Flask

from user import users_bp, USERS
from auth import auth_bp


@pytest.fixture(name="client")
def client_fixture():
    """Create a test client and reset the mock users after each test."""
    original_users = copy.deepcopy(USERS)
    app = Flask(__name__)
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    yield app.test_client()
    USERS[:] = original_users


# ---------- GET /api/users/<user_id> ----------

def test_get_user_found(client):
    """GET an existing user returns 200 and the user without a password hash."""
    response = client.get("/api/users/1")
    data = response.get_json()
    assert response.status_code == 200
    assert data["user_id"] == 1
    assert data["email"] == "jp@uconn.edu"
    assert "password_hash" not in data


def test_get_user_not_found(client):
    """GET a missing user returns 404 with an error message."""
    response = client.get("/api/users/99")
    assert response.status_code == 404
    assert "error" in response.get_json()


# ---------- PATCH /api/users/<user_id> ----------

def test_update_user_success(client):
    """PATCH with a valid field updates the user and returns 200."""
    response = client.patch("/api/users/1", json={"first_name": "Joe"})
    data = response.get_json()
    assert response.status_code == 200
    assert data["first_name"] == "Joe"
    assert "password_hash" not in data


def test_update_user_ignores_protected_fields(client):
    """PATCH cannot change user_id or password_hash."""
    response = client.patch(
        "/api/users/1",
        json={"user_id": 50, "password_hash": "hacked", "last_name": "P"},
    )
    data = response.get_json()
    assert response.status_code == 200
    assert data["user_id"] == 1
    assert data["last_name"] == "P"
    assert USERS[0]["password_hash"] == "hashed_pw_1"


def test_update_user_no_body(client):
    """PATCH with no JSON body returns 400."""
    response = client.patch("/api/users/1")
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_update_user_not_found(client):
    """PATCH a missing user returns 404."""
    response = client.patch("/api/users/99", json={"first_name": "Joe"})
    assert response.status_code == 404
    assert "error" in response.get_json()


# ---------- POST /api/auth/login ----------

def test_login_success(client):
    """Login with correct credentials returns 200 and the user."""
    response = client.post(
        "/api/auth/login",
        json={"email": "jp@uconn.edu", "password": "hashed_pw_1"},
    )
    data = response.get_json()
    assert response.status_code == 200
    assert data["user_id"] == 1
    assert "password_hash" not in data


def test_login_wrong_password(client):
    """Login with a wrong password returns 401."""
    response = client.post(
        "/api/auth/login",
        json={"email": "jp@uconn.edu", "password": "wrong"},
    )
    assert response.status_code == 401
    assert "error" in response.get_json()


def test_login_unknown_email(client):
    """Login with an unregistered email returns 401."""
    response = client.post(
        "/api/auth/login",
        json={"email": "nobody@uconn.edu", "password": "hashed_pw_1"},
    )
    assert response.status_code == 401


def test_login_missing_field(client):
    """Login without a password returns 400."""
    response = client.post("/api/auth/login", json={"email": "jp@uconn.edu"})
    assert response.status_code == 400
    assert "error" in response.get_json()


# ---------- POST /api/auth/register ----------

def test_register_success(client):
    """Register with all fields returns 201 and the new user is retrievable."""
    response = client.post(
        "/api/auth/register",
        json={
            "first_name": "test",
            "last_name": "user",
            "email": "new@uconn.edu",
            "password": "pw",
        },
    )
    data = response.get_json()
    assert response.status_code == 201
    assert data["user_id"] == 5
    assert "password_hash" not in data

    follow_up = client.get("/api/users/5")
    assert follow_up.status_code == 200
    assert follow_up.get_json()["email"] == "new@uconn.edu"


def test_register_duplicate_email(client):
    """Register with an email that already exists returns 409."""
    response = client.post(
        "/api/auth/register",
        json={
            "first_name": "dup",
            "last_name": "user",
            "email": "jp@uconn.edu",
            "password": "pw",
        },
    )
    assert response.status_code == 409
    assert "error" in response.get_json()


def test_register_missing_field(client):
    """Register without all required fields returns 400."""
    response = client.post("/api/auth/register", json={"first_name": "test"})
    assert response.status_code == 400
    assert "error" in response.get_json()


# ---------- POST /api/auth/logout ----------

def test_logout(client):
    """Logout returns 200 with a message."""
    response = client.post("/api/auth/logout")
    assert response.status_code == 200
    assert "message" in response.get_json()
