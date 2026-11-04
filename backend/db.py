"""Shared SQLite helpers for marketplace API"""
import os
import sqlite3

DB_PATH = os.environ.get("DB_PATH", "marketplace.db")

def get_connection():
    """Open a connection with dict-like rows and foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def query(sql, params=(), one=False):
    """RUN a SELECT and return rows as dicts (or one dict /None if one=True)"""
    conn = get_connection()
    try:
        cursor = conn.execute(sql, params)
        if one:
            row = cursor.fetchone()
            return dict(row) if row else None
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()

def execute(sql, params=()):
    """Run an INSERT/UPDATE/DELETE, commit it, and return the new row's id."""
    conn = get_connection()
    try:
        with conn:
            cursor = conn.execute(sql, params)
        return cursor.lastrowid
    finally:
        conn.close()
