"""Shared pytest fixtures: runs the real Flask app on a local port for HTTP tests."""
import json
import threading
import urllib.error
import urllib.request

import pytest

from werkzeug.serving import make_server

from db import connect, init_db

from main import app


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

    def send(method, path, body=None):
        """Send an HTTP request and return (status_code, json_body)."""
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            base_url + path, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    return send
