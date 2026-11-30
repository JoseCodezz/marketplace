"""Password hashing shared by registration, login, and seed data."""
from werkzeug.security import check_password_hash, generate_password_hash

# PBKDF2 works on every Python build (scrypt is missing from some macOS Pythons).
HASH_METHOD = "pbkdf2:sha256:600000"
HASH_PREFIXES = ("pbkdf2:", "scrypt:")


def hash_password(password):
    """Return a salted hash that is safe to store."""
    return generate_password_hash(password, method=HASH_METHOD)


def is_hashed(stored):
    """Tell hashed values apart from older plaintext rows."""
    return isinstance(stored, str) and stored.startswith(HASH_PREFIXES)


def verify_password(stored, password):
    """Check a login attempt against the stored hash."""
    return is_hashed(stored) and check_password_hash(stored, password)


def rehash_plaintext_passwords(conn):
    """Hash any password still stored as plaintext; return how many were changed."""
    rows = conn.execute("SELECT user_id, password_hash FROM users").fetchall()
    plain = [(hash_password(row["password_hash"]), row["user_id"])
             for row in rows if not is_hashed(row["password_hash"])]
    conn.executemany("UPDATE users SET password_hash = ? WHERE user_id = ?", plain)
    return len(plain)
