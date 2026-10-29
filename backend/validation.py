"""Shared checks for JSON request fields."""
import math


def text(value):
    """Accept nonempty strings."""
    return isinstance(value, str) and bool(value.strip())


def number(value):
    """Accept finite, nonnegative numbers, excluding booleans."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value >= 0)


def record_id(value):
    """Accept positive integer IDs."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0
