"""Multi-user authentication (username / phone / email + unique password) for Creator Studio Agent."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta
from typing import Any

from .database import DEFAULT_PROFILE, _now, connect, update_profile

USERNAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9._]{1,28}[a-z0-9])?$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PBKDF2_ITERATIONS = 200_000


def _public_user(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "username": row["username"],
        "email": row["email"] or "",
        "phone": row["phone"] or "",
        "full_name": row["full_name"] or "",
        "created_at": row["created_at"],
    }


def normalize_username(raw: str) -> str:
    """Validate and normalize a handle like Instagram/Snapchat usernames."""
    cleaned = raw.strip().lstrip("@").lower()
    if ".." in cleaned or not USERNAME_RE.match(cleaned):
        raise ValueError(
            "Username must be 3–30 characters using lowercase letters, numbers, dots, or underscores (no consecutive dots)."
        )
    return cleaned


def normalize_email(raw: str) -> str | None:
    cleaned = raw.strip().lower()
    if not cleaned:
        return None
    if not EMAIL_RE.match(cleaned):
        raise ValueError("Enter a valid email address (for example: name@example.com).")
    return cleaned


def normalize_phone(raw: str) -> str | None:
    cleaned = raw.strip()
    if not cleaned:
        return None
    has_plus = cleaned.startswith("+")
    digits = re.sub(r"[\s\-().]", "", cleaned[1:] if has_plus else cleaned)
    if not digits.isdigit() or not (7 <= len(digits) <= 15):
        raise ValueError("Enter a valid phone number (7–15 digits, optional leading +country code).")
    return f"+{digits}" if has_plus else digits


def validate_password(password: str) -> None:
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        raise ValueError("Password must include at least one letter and one number.")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iter_str, salt_hex, digest_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def _check_uniqueness(
    conn: sqlite3.Connection,
    username: str | None = None,
    email: str | None = None,
    phone: str | None = None,
    exclude_user_id: int | None = None,
) -> None:
    if username is not None:
        row = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if row and int(row["id"]) != exclude_user_id:
            raise ValueError("That username is already taken. Choose another one.")
    if email is not None:
        row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if row and int(row["id"]) != exclude_user_id:
            raise ValueError("An account with this email already exists.")
    if phone is not None:
        row = conn.execute("SELECT id FROM users WHERE phone = ?", (phone,)).fetchone()
        if row and int(row["id"]) != exclude_user_id:
            raise ValueError("An account with this phone number already exists.")


def register_user(
    username: str,
    password: str,
    email: str = "",
    phone: str = "",
    full_name: str = "",
) -> dict[str, Any]:
    """Create a new user account with username, email/phone, and password."""
    norm_username = normalize_username(username)
    norm_email = normalize_email(email)
    norm_phone = normalize_phone(phone)
    if not norm_email and not norm_phone:
        raise ValueError("Provide at least an email address or a phone number to sign up.")
    validate_password(password)
    pw_hash = hash_password(password)
    now = _now()

    with connect() as conn:
        _check_uniqueness(conn, username=norm_username, email=norm_email, phone=norm_phone)
        cur = conn.execute(
            "INSERT INTO users (username, email, phone, full_name, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (norm_username, norm_email, norm_phone, full_name.strip(), pw_hash, now),
        )
        user_id = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    personal_profile = DEFAULT_PROFILE.copy()
    personal_profile["creator_name"] = full_name.strip() or f"@{norm_username}"
    update_profile(personal_profile, user_id=user_id)
    return _public_user(row)


def authenticate_user(identifier: str, password: str) -> dict[str, Any]:
    """Authenticate a user by username, phone number, or email + password."""
    raw = identifier.strip()
    if not raw or not password:
        raise ValueError("Enter your username, phone number, or email and your password.")

    candidates: list[tuple[str, str]] = []
    if "@" in raw and not raw.startswith("@"):
        candidates.append(("email", raw.lower()))
    else:
        try:
            phone_norm = normalize_phone(raw)
        except ValueError:
            phone_norm = None
        if phone_norm:
            candidates.append(("phone", phone_norm))
        candidates.append(("username", raw.lstrip("@").lower()))

    row = None
    with connect() as conn:
        for column, value in candidates:
            row = conn.execute(f"SELECT * FROM users WHERE {column} = ?", (value,)).fetchone()
            if row is not None:
                break

    if row is None or not verify_password(password, row["password_hash"]):
        raise ValueError("Incorrect username/phone/email or password.")
    return _public_user(row)


def create_session(user_id: int, days: int = 30) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now()
    expires = now + timedelta(days=days)
    with connect() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, user_id, now.isoformat(timespec="seconds"), expires.isoformat(timespec="seconds")),
        )
    return token


def get_user_by_session(token: str) -> dict[str, Any] | None:
    if not token:
        return None
    with connect() as conn:
        row = conn.execute(
            "SELECT u.*, s.expires_at FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?",
            (token,),
        ).fetchone()
        if row is None:
            return None
        if datetime.fromisoformat(row["expires_at"]) <= datetime.now():
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return None
        return _public_user(row)


def revoke_session(token: str) -> None:
    if not token:
        return
    with connect() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def update_account_credentials(
    user_id: int,
    current_password: str,
    new_email: str | None = None,
    new_phone: str | None = None,
    new_password: str | None = None,
) -> dict[str, Any]:
    """Update email, phone, or password for the authenticated user."""
    with connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None or not verify_password(current_password, row["password_hash"]):
            raise ValueError("Current password is incorrect.")

        email_val = normalize_email(new_email) if new_email is not None else row["email"]
        phone_val = normalize_phone(new_phone) if new_phone is not None else row["phone"]
        if not email_val and not phone_val:
            raise ValueError("Keep at least one email address or phone number on your account.")

        _check_uniqueness(conn, email=email_val, phone=phone_val, exclude_user_id=user_id)

        pw_hash = row["password_hash"]
        if new_password and new_password.strip():
            validate_password(new_password)
            pw_hash = hash_password(new_password)

        conn.execute(
            "UPDATE users SET email = ?, phone = ?, password_hash = ? WHERE id = ?",
            (email_val, phone_val, pw_hash, user_id),
        )
        updated = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _public_user(updated)
