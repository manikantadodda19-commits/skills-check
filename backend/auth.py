"""
Authentication & Session Authorization Helpers — Handles registration, login,
password hashing, HTTP-only session cookies, and analysis ownership checks.
"""

import hashlib
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

import db

SESSION_COOKIE_NAME = "skills_check_auth"
GUEST_COOKIE_NAME = "skills_check_guest"
SESSION_TTL_DAYS = 7
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def hash_token(raw_token):
    """Return SHA-256 hex digest for a session or guest token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_token():
    """Generate a cryptographically secure URL-safe token."""
    return secrets.token_urlsafe(32)


def validate_registration_input(name, email, password):
    """Validate name, email, and password strength."""
    name = (name or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    if len(name) < 2 or len(name) > 80:
        return False, "Name must be between 2 and 80 characters."
    if not EMAIL_REGEX.match(email) or len(email) > 254:
        return False, "Please enter a valid email address."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password is too long."
    return True, ""


def register_user(name, email, password):
    """Create a new user account with securely hashed password."""
    valid, err = validate_registration_input(name, email, password)
    if not valid:
        return None, err

    email_norm = email.strip().lower()
    if db.get_user_by_email(email_norm):
        return None, "An account with this email already exists."

    user_id = uuid.uuid4().hex
    pw_hash = generate_password_hash(password)
    user = db.create_user(
        user_id=user_id,
        name=name.strip(),
        email=email_norm,
        password_hash=pw_hash,
        preferences={"darkMode": True, "autoAnalysis": False, "emailNotif": False},
    )
    return user, None


def authenticate_user(email, password):
    """Verify user credentials and return user dict without password_hash."""
    email_norm = (email or "").strip().lower()
    if not email_norm or not password:
        return None

    user_row = db.get_user_by_email(email_norm)
    if not user_row:
        return None
    if not check_password_hash(user_row["password_hash"], password):
        return None

    import json

    return {
        "id": user_row["id"],
        "name": user_row["name"],
        "email": user_row["email"],
        "preferences": json.loads(user_row.get("preferences_json") or "{}"),
        "created_at": user_row["created_at"],
    }


def start_user_session(user_id):
    """Create a persistent DB session and return raw token."""
    raw_token = generate_token()
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=SESSION_TTL_DAYS)
    ).isoformat()
    db.create_user_session(hash_token(raw_token), user_id, expires_at)
    return raw_token


def extract_auth_token():
    """Read auth token from Authorization header or HTTP-only cookie."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    return request.cookies.get(SESSION_COOKIE_NAME)


def extract_guest_token():
    """Read guest session token from header or HTTP-only guest cookie."""
    header_token = (request.headers.get("X-Analysis-Token") or "").strip()
    if header_token:
        return header_token
    return request.cookies.get(GUEST_COOKIE_NAME)


def get_current_user():
    """Return currently authenticated user dict or None."""
    token = extract_auth_token()
    if not token:
        return None
    return db.get_user_by_session_token(hash_token(token))


def _is_https_request():
    """Return True when the current request arrived over HTTPS (direct or proxied)."""
    if request.is_secure:
        return True
    proto = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
    return proto == "https"


def set_auth_cookie(response, raw_token):
    """Attach HTTP-only auth session cookie to response."""
    response.set_cookie(
        SESSION_COOKIE_NAME,
        raw_token,
        max_age=SESSION_TTL_DAYS * 86400,
        httponly=True,
        samesite="Lax",
        secure=_is_https_request(),
        path="/",
    )
    return response


def clear_auth_cookie(response):
    """Remove auth cookie on logout."""
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return response


def set_guest_cookie(response, raw_guest_token):
    """Attach HTTP-only guest cookie for anonymous analysis protection."""
    response.set_cookie(
        GUEST_COOKIE_NAME,
        raw_guest_token,
        max_age=7 * 86400,
        httponly=True,
        samesite="Lax",
        secure=_is_https_request(),
        path="/",
    )
    return response


def login_required(fn):
    """Decorator requiring an authenticated user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required. Please log in."}), 401
        return fn(*args, **kwargs)

    return wrapper


def get_authorized_analysis(session_id):
    """
    Retrieve an analysis record only if the caller owns it:
    - Authenticated user whose user_id matches analysis.user_id, OR
    - Guest analysis whose guest_token_hash matches the caller's guest token.
    Returns (record, error_response_tuple_or_None).
    """
    if not session_id:
        return None, (jsonify({"error": "Session ID is required. Please upload a resume first."}), 400)

    record = db.get_analysis_by_id(session_id)
    if not record:
        return None, (jsonify({"error": "Analysis session not found. Please upload a resume first."}), 404)

    user = get_current_user()
    owner_id = record.get("user_id")

    if owner_id:
        if not user or user["id"] != owner_id:
            return None, (jsonify({"error": "Unauthorized access to this analysis."}), 403)
        return record, None

    # Guest-owned analysis: require matching guest token
    guest_hash = record.get("guest_token_hash")
    if guest_hash:
        raw_guest = extract_guest_token()
        if not raw_guest or hash_token(raw_guest) != guest_hash:
            return None, (jsonify({"error": "Unauthorized access to this analysis session."}), 403)

    return record, None
