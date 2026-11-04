"""Shared checks for JSON request fields."""


def text(value):
    """Accept nonempty strings."""
    return isinstance(value, str) and bool(value.strip())


def number(value):
    """Accept finite, nonnegative numbers, excluding booleans."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and 0 <= value <= 1.7976931348623157e308)


def record_id(value):
    """Accept positive integer IDs."""
    return (isinstance(value, int) and not isinstance(value, bool)
            and 0 < value <= 9223372036854775807)
