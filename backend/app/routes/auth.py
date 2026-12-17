import re
from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from app.auth_utils import create_access_token, login_required
from app.extensions import db
from app.models import RevokedToken, User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if len(username) < 3 or len(username) > 40:
        return jsonify({"error": "Username must be between 3 and 40 characters"}), 400
    if not re.match(r"^[a-zA-Z0-9_.-]+$", username):
        return jsonify({"error": "Username may only contain letters, numbers, underscores, hyphens, and dots"}), 400
    if not EMAIL_RE.match(email):
        return jsonify({"error": "Please provide a valid email address"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    existing = User.query.filter(or_(User.username == username, User.email == email)).first()
    if existing:
        return jsonify({"error": "Username or email is already registered"}), 409

    user = User(username=username, email=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    token = create_access_token(user)
    return jsonify({"token": token, "user": user.to_dict()}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("identifier") or data.get("email") or data.get("username") or "").strip()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "Username/email and password are required"}), 400

    user = User.query.filter(
        or_(User.email == identifier.lower(), User.username == identifier)
    ).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    token = create_access_token(user)
    return jsonify({"token": token, "user": user.to_dict()}), 200


@auth_bp.post("/logout")
@login_required
def logout():
    jti = g.jwt_payload.get("jti")
    if jti and not RevokedToken.query.filter_by(jti=jti).first():
        db.session.add(RevokedToken(jti=jti))
        db.session.commit()
    return jsonify({"message": "Logged out successfully"}), 200


@auth_bp.get("/me")
@login_required
def me():
    return jsonify({"user": g.current_user.to_dict()}), 200
