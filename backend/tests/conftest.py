"""HTTP request helper shared by the API tests."""

import json
import urllib.error
import urllib.request


def _parse_json(raw):
    """Parse a response body as JSON, or return None if it is not JSON."""
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError:
        return None


def send_request(method, url, body=None, headers=None):
    """Send an HTTP request and return a (status_code, parsed_json) tuple."""
    data = None
    headers = dict(headers or {})
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, _parse_json(response.read())
    except urllib.error.HTTPError as err:
        return err.code, _parse_json(err.read())
