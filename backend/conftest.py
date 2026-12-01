"""Shared pytest fixtures: runs the real Flask app on a local port for HTTP tests."""
import threading

import pytest

from werkzeug.serving import make_server

import auth
from db import connect, init_db

from main import app
from tests.conftest import send_request


@pytest.fixture(name="database")
def database_fixture(tmp_path):
    """Give each test its own seeded database."""
    path = tmp_path / "marketplace.db"
    init_db(path)
    previous = app.config["DATABASE"]
    app.config["DATABASE"] = str(path)
    yield path
    app.config["DATABASE"] = previous


@pytest.fixture(name="db_rows")
def db_rows_fixture(database):
    """Read committed rows independently of the HTTP connection."""
    def fetch(sql, params=()):
        conn = connect(database)
        try:
            return [dict(row) for row in conn.execute(sql, params)]
        finally:
            conn.close()
    return fetch


@pytest.fixture(name="base_url", scope="session")
def base_url_fixture():
    """Start the real app on a free local port for the whole test session."""
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(name="api")
def api_fixture(base_url, database):
    """Send HTTP requests to the app using the test database."""
    app.config["DATABASE"] = str(database)

    def send(method, path, body=None, headers=None):
        """Adapt relative paths to the shared HTTP helper."""
        return send_request(method, base_url + path, body, headers)

    return send


@pytest.fixture(name="logged_in_as")
def logged_in_as_fixture(monkeypatch):
    """Act as if a user is logged in, skipping the login request.

    Tests that need a real token log in through POST /api/auth/login instead.
    """
    def login(user_id):
        monkeypatch.setattr(auth, "current_user_id", lambda: user_id)
    return login
