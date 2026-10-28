"""Validate the request types declared in the API contract before mutating mock data."""
import math
import re
from urllib.parse import urlparse

from flask import abort, request


def validate_value(value, schema):
    """Return whether a JSON value matches the subset of Swagger used by this API."""
    if value is None:
        return schema.get("x-nullable", False)
    value_type = schema.get("type")
    if value_type == "object":
        return (isinstance(value, dict)
                and all(key in value for key in schema.get("required", []))
                and all(validate_value(value[key], rule)
                        for key, rule in schema.get("properties", {}).items() if key in value))
    if value_type == "array":
        return (isinstance(value, list)
                and all(validate_value(item, schema["items"]) for item in value))
    if value_type == "string":
        return validate_text(value, schema)
    if value_type in ("integer", "number"):
        expected_type = int if value_type == "integer" else (int, float)
        return (not isinstance(value, bool) and isinstance(value, expected_type)
                and (isinstance(value, int) or math.isfinite(value))
                and value >= schema.get("minimum", 0))
    return value_type == "boolean" and isinstance(value, bool)


def validate_text(value, schema):
    """Check nonempty strings and the contract's enums, email, URL and card formats."""
    if not isinstance(value, str) or len(value.strip()) < schema.get("minLength", 0):
        return False
    if (("enum" in schema and value not in schema["enum"])
            or ("pattern" in schema and re.fullmatch(schema["pattern"], value) is None)):
        return False
    if schema.get("format") == "email":
        return re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value) is not None
    if schema.get("format") == "uri":
        try:
            parsed = urlparse(value)
            return parsed.scheme in ("http", "https") and bool(parsed.netloc)
        except ValueError:
            return False
    return True


def validate_parameter(parameter):
    """Reject malformed query numbers instead of silently dropping a filter."""
    name = parameter["name"]
    raw = request.args.get(name)
    if raw is None:
        if parameter.get("required"):
            abort(400, description=f"{name} is required")
        return
    value = raw
    try:
        if parameter["type"] == "integer":
            value = int(raw)
        elif parameter["type"] == "number":
            value = float(raw)
    except ValueError:
        abort(400, description=f"Invalid {name}")
    if not validate_value(value, parameter):
        abort(400, description=f"Invalid {name}")


def validate_request(contract):
    """Find this route's contract and enforce its body and query parameters."""
    if request.url_rule is None or request.method in ("HEAD", "OPTIONS"):
        return
    path = re.sub(r"<int:(\w+)>", r"{\1}", request.url_rule.rule)
    operation = contract["paths"].get(path, {}).get(request.method.lower(), {})
    for parameter in operation.get("parameters", []):
        if parameter["in"] == "query":
            validate_parameter(parameter)
        elif parameter["in"] == "body":
            body = request.get_json(silent=True)
            if not validate_value(body, parameter["schema"]):
                abort(400, description="Body must be a JSON object with valid field types")
