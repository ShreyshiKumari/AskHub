from datetime import datetime, timezone
from functools import wraps
import uuid
from flask import current_app, g, jsonify, request
import jwt

from app.extensions import db
from app.models import RevokedToken, User


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + current_app.config["JWT_EXPIRES_DELTA"],
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def _extract_bearer_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    token = auth_header.split(" ", 1)[1].strip()
    return token or None


def decode_token(token: str) -> dict:
    payload = jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=["HS256"],
    )
    jti = payload.get("jti")
    if jti and db.session.query(RevokedToken.id).filter_by(jti=jti).first():
        raise jwt.InvalidTokenError("Token has been revoked")
    return payload


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            return jsonify({"error": "Authentication required"}), 401
        try:
            payload = decode_token(token)
            user_id = int(payload["sub"])
        except (jwt.PyJWTError, KeyError, ValueError):
            return jsonify({"error": "Invalid or expired token"}), 401

        user = db.session.get(User, user_id)
        if not user:
            return jsonify({"error": "User not found"}), 401

        g.current_user = user
        g.jwt_payload = payload
        return fn(*args, **kwargs)

    return wrapper


def load_optional_user() -> User | None:
    token = _extract_bearer_token()
    if not token:
        return None
    try:
        payload = decode_token(token)
        return db.session.get(User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        return None
