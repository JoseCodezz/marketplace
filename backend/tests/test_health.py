"""Tests for the health check endpoint."""


def test_health_returns_ok(base_url, api):
    """GET /health returns 200 and a status of ok."""
    status, body = api("GET", f"{base_url}/health")
    assert status == 200
    assert body == {"status": "ok"}
