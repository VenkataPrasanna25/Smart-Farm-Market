"""Authentication and password hashing helpers for Smart Farm Market."""

from __future__ import annotations

import hashlib
import os
import re
import secrets
import sqlite3
from typing import Any

import streamlit as st

from db import get_connection

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PBKDF2_ITERATIONS = 200_000


def hash_password(password: str, salt: str | None = None) -> str:
    """Return a salted PBKDF2-HMAC-SHA256 hash formatted as ``salt$hex``."""
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored ``salt$hex`` PBKDF2 hash."""
    if not stored_hash or "$" not in stored_hash:
        return False
    try:
        salt, expected_hex = stored_hash.split("$", 1)
        computed_hex = hash_password(password, salt).split("$", 1)[1]
        return secrets.compare_digest(computed_hex, expected_hex)
    except ValueError:
        return False


def is_valid_phone(phone: str) -> bool:
    clean = phone.strip()
    return clean.isdigit() and 7 <= len(clean) <= 15


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.fullmatch(email.strip()))


def _safe_farmer_dict(row: Any) -> dict[str, Any]:
    """Convert a farmer SQLite row into a dict without exposing password_hash."""
    return {
        "id": int(row["id"]),
        "name": row["name"],
        "phone": row["phone"],
        "email": row["email"] or "",
        "village": row["village"],
        "account_status": row["account_status"],
    }


def _safe_buyer_dict(row: Any) -> dict[str, Any]:
    """Convert a buyer SQLite row into a dict without exposing password_hash."""
    return {
        "id": int(row["id"]),
        "name": row["name"],
        "phone": row["phone"],
        "email": row["email"],
    }


def register_farmer(
    name: str,
    phone: str,
    village: str,
    password: str,
    email: str | None = None,
) -> tuple[bool, str]:
    """Register a farmer account in Pending status.

    Returns (success, status_code) where status_code is a translation key suffix.
    """
    clean_email = email.strip().lower() if email and email.strip() else None
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO farmers
                    (name, phone, email, village, password_hash, account_status)
                VALUES (?, ?, ?, ?, ?, 'Pending')
                """,
                (
                    name.strip(),
                    phone.strip(),
                    clean_email,
                    village.strip(),
                    hash_password(password),
                ),
            )
            conn.commit()
        return True, "ok"
    except sqlite3.IntegrityError as exc:
        if "email" in str(exc).lower():
            return False, "duplicate_email"
        return False, "duplicate_phone"


def authenticate_farmer(identifier: str, password: str) -> tuple[dict[str, Any] | None, str]:
    """Authenticate a farmer using either phone number or email address.

    Returns (farmer_dict_or_None, status_code).
    """
    clean = identifier.strip()
    clean_lower = clean.lower()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, name, phone, email, village, password_hash, account_status
            FROM farmers
            WHERE phone = ? OR (email IS NOT NULL AND LOWER(email) = ?)
            """,
            (clean, clean_lower),
        ).fetchone()

    if row is None:
        return None, "account_not_found"
    if not row["password_hash"]:
        return None, "account_inactive"
    if not verify_password(password, row["password_hash"]):
        return None, "invalid_credentials"
    if row["account_status"] != "Approved":
        return None, f"status_{row['account_status'].lower()}"
    return _safe_farmer_dict(row), "ok"


def register_buyer(
    name: str, phone: str, email: str, password: str
) -> tuple[bool, str]:
    """Register a buyer account. Returns (success, status_code)."""
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO buyers (name, phone, email, password_hash)
                VALUES (?, ?, ?, ?)
                """,
                (
                    name.strip(),
                    phone.strip(),
                    email.strip().lower(),
                    hash_password(password),
                ),
            )
            conn.commit()
        return True, "ok"
    except sqlite3.IntegrityError as exc:
        if "email" in str(exc).lower():
            return False, "duplicate_email"
        return False, "duplicate_phone"


def authenticate_buyer(identifier: str, password: str) -> dict[str, Any] | None:
    """Authenticate a buyer using phone number or email address."""
    clean = identifier.strip()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, name, phone, email, password_hash
            FROM buyers
            WHERE phone = ? OR LOWER(email) = ?
            """,
            (clean, clean.lower()),
        ).fetchone()

    if row and verify_password(password, row["password_hash"]):
        return _safe_buyer_dict(row)
    return None


def _read_setting(key: str) -> str:
    """Read a secret from Streamlit secrets first, then process env vars."""
    try:
        if key in st.secrets:
            val = st.secrets[key]
            if val is not None:
                return str(val).strip()
    except Exception:
        # st.secrets raises if no secrets.toml exists in local dev.
        pass
    return os.getenv(key, "").strip()


def is_admin_configured() -> bool:
    """Return True only when admin credentials are configured."""
    username = _read_setting("ADMIN_USERNAME")
    pw_hash = _read_setting("ADMIN_PASSWORD_HASH")
    plain = _read_setting("ADMIN_PASSWORD")
    return bool(username and (pw_hash or plain))


def authenticate_admin(username: str, password: str) -> bool:
    """Authenticate the administrator using st.secrets or env vars.

    Fails closed when ADMIN_USERNAME and ADMIN_PASSWORD_HASH / ADMIN_PASSWORD are unset.
    """
    expected_user = _read_setting("ADMIN_USERNAME")
    expected_hash = _read_setting("ADMIN_PASSWORD_HASH")
    expected_plain = _read_setting("ADMIN_PASSWORD")

    if not expected_user or not (expected_hash or expected_plain):
        return False
    if not secrets.compare_digest(username.strip(), expected_user):
        return False
    if expected_hash:
        return verify_password(password, expected_hash)
    return secrets.compare_digest(password, expected_plain)
