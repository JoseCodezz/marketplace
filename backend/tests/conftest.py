"""Shared pytest fixtures and helpers for the API tests."""

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

import pytest

PORT = 5001
BASE_URL = f"http://localhost:{PORT}"
MAIN_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"
)
STARTUP_TIMEOUT = 15


def _parse_json(raw):
    """Parse a response body as JSON, or return None if it is not JSON."""
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError:
        return None


def send_request(method, url, body=None):
    """Send an HTTP request and return a (status_code, parsed_json) tuple."""
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, _parse_json(response.read())
    except urllib.error.HTTPError as err:
        return err.code, _parse_json(err.read())


def _wait_until_ready(proc):
    """Poll /health until the server answers, or fail after the timeout."""
    deadline = time.monotonic() + STARTUP_TIMEOUT
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            pytest.fail("API server exited during startup")
        try:
            with urllib.request.urlopen(f"{BASE_URL}/health", timeout=1):
                return
        except OSError:
            time.sleep(0.2)
    pytest.fail("API server did not start in time")


@pytest.fixture(scope="session", name="base_url")
def start_server():
    """Start the API server once for the whole test session."""
    with subprocess.Popen(
        [sys.executable, MAIN_PATH],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as proc:
        try:
            _wait_until_ready(proc)
            yield BASE_URL
        finally:
            proc.terminate()


@pytest.fixture(name="api")
def api_client():
    """Return a helper that sends a request and returns (status, json)."""
    return send_request
