import hashlib
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Any, Callable

import jwt
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash


def hash_identifier(value: str, salt: str | None = None) -> str:
    """Return a salted SHA-256 hex digest for phone numbers and counterparties."""
    effective_salt = salt if salt is not None else current_app.config["HASH_SALT"]
    normalized = value.strip().lower()
    digest = hashlib.sha256(f"{effective_salt}:{normalized}".encode("utf-8")).hexdigest()
    return digest


def hash_password(password: str) -> str:
    """Hash a user password using Werkzeug's salted PBKDF2/scrypt."""
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plain password against its stored hash."""
    return check_password_hash(password_hash, password)


def create_access_token(user_id: int, name: str) -> str:
    """Create a signed JWT bearer token for a user."""
    now = datetime.now(timezone.utc)
    expiry = now + timedelta(hours=current_app.config.get("JWT_EXPIRY_HOURS", 24))
    payload = {
        "sub": str(user_id),
        "name": name,
        "iat": int(now.timestamp()),
        "exp": int(expiry.timestamp()),
    }
    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm=current_app.config.get("JWT_ALGORITHM", "HS256"),
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT bearer token."""
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=[current_app.config.get("JWT_ALGORITHM", "HS256")],
    )


def error_response(message: str, code: str, status_code: int = 400):
    """Build a standard Paysence API error response: {error, code}."""
    return jsonify({"error": message, "code": code}), status_code


def require_auth(fn: Callable) -> Callable:
    """Protect an endpoint with JWT bearer token authentication."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return error_response("Missing or invalid Authorization header", "UNAUTHORIZED", 401)
        token = auth_header[len("Bearer "):].strip()
        if not token:
            return error_response("Missing bearer token", "UNAUTHORIZED", 401)
        try:
            payload = decode_access_token(token)
            g.current_user_id = int(payload["sub"])
            g.current_user_name = payload.get("name", "")
        except jwt.ExpiredSignatureError:
            return error_response("Token has expired", "TOKEN_EXPIRED", 401)
        except (jwt.InvalidTokenError, KeyError, ValueError):
            return error_response("Invalid token", "INVALID_TOKEN", 401)
        return fn(*args, **kwargs)

    return wrapper
