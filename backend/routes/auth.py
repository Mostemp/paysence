from datetime import datetime, timezone
import sqlite3

from flask import Blueprint, jsonify, request

from backend.db import get_db
from backend.security import (
    create_access_token,
    error_response,
    hash_identifier,
    hash_password,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    """Register a new trader account with salted phone hash and hashed password."""
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    if not name or not phone or len(password) < 6:
        return error_response(
            "name, phone, and password (min 6 chars) are required",
            "VALIDATION_ERROR",
            400,
        )

    phone_hash = hash_identifier(phone)
    password_hash = hash_password(password)
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO users (name, phone_hash, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (name, phone_hash, password_hash, created_at),
        )
        db.commit()
    except sqlite3.IntegrityError:
        return error_response("An account with this phone number already exists", "USER_EXISTS", 409)

    user_id = cursor.lastrowid
    token = create_access_token(user_id=user_id, name=name)
    return jsonify({"token": token, "user": {"id": user_id, "name": name}}), 201


@auth_bp.post("/login")
def login():
    """Authenticate an existing trader and issue a JWT bearer token."""
    data = request.get_json(silent=True) or {}
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    if not phone or not password:
        return error_response("phone and password are required", "VALIDATION_ERROR", 400)

    phone_hash = hash_identifier(phone)
    db = get_db()
    user = db.execute(
        "SELECT id, name, password_hash FROM users WHERE phone_hash = ?",
        (phone_hash,),
    ).fetchone()

    if user is None or not verify_password(password, user["password_hash"]):
        return error_response("Invalid phone number or password", "INVALID_CREDENTIALS", 401)

    token = create_access_token(user_id=user["id"], name=user["name"])
    return jsonify({"token": token, "user": {"id": user["id"], "name": user["name"]}}), 200
