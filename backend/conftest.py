"""Shared pytest fixtures: runs the real Flask app on a local port for HTTP tests."""
import copy
import json
import threading
import urllib.error
import urllib.request

import pytest
from werkzeug.serving import make_server

from conversations import CONVERSATIONS, MESSAGES
from inquiries import INQUIRIES
from listings import LISTINGS
from main import app
from orders import ORDERS
from payments import PAYMENTS
from user import USERS

MOCK_DATA = (USERS, LISTINGS, INQUIRIES, ORDERS, PAYMENTS, CONVERSATIONS, MESSAGES)


@pytest.fixture(name="base_url", scope="session")
def base_url_fixture():
    """Start the real app on a free local port for the whole test session."""
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)
    server.server_close()


@pytest.fixture(name="api")
def api_fixture(base_url):
    """Return a helper that sends real HTTP requests, and reset all mock data after each test."""
    original_data = copy.deepcopy(MOCK_DATA)

    def send(method, path, body=None, *, raw=None):
        """Send an HTTP request and return (status_code, json_body)."""
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if raw is not None:
            data = raw
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            base_url + path, data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    yield send
    for current, original in zip(MOCK_DATA, original_data):
        current[:] = original
