"""JWT authentication helpers and route decorators."""
from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
import jwt
from flask import current_app, g, request

from ..extensions import get_db
from .errors import ApiError
from .validators import to_object_id


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def check_password(password: str, hashed: str | None) -> bool:
    if not hashed:  # Google-only accounts have no password
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_token(user) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["_id"]),
        "role": user.get("role", "student"),
        "iat": now,
        "exp": now + timedelta(hours=current_app.config["JWT_EXPIRES_HOURS"]),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def _current_user_from_header():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ApiError("Authentication required.", 401, "unauthorized")
    token = header[7:].strip()
    try:
        payload = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise ApiError("Session expired. Please log in again.", 401, "token_expired")
    except jwt.InvalidTokenError:
        raise ApiError("Invalid authentication token.", 401, "invalid_token")

    user = get_db().users.find_one({"_id": to_object_id(payload.get("sub"), "token")})
    if not user:
        raise ApiError("Account not found.", 401, "unauthorized")
    if not user.get("is_active", True):
        raise ApiError("This account has been deactivated.", 403, "account_disabled")
    return user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.user = _current_user_from_header()
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        g.user = _current_user_from_header()
        if g.user.get("role") != "admin":
            raise ApiError("Administrator access required.", 403, "forbidden")
        return fn(*args, **kwargs)

    return wrapper


def public_user(user):
    """User document without secrets, safe to return to the client."""
    return {
        "id": str(user["_id"]),
        "name": user.get("name", ""),
        "email": user.get("email", ""),
        "role": user.get("role", "student"),
        "profile": user.get("profile", {}),
        "is_active": user.get("is_active", True),
        "auth_providers": user.get("auth_providers", ["password"]),
        "has_password": bool(user.get("password_hash")),
        "picture": user.get("picture"),
        "created_at": user["created_at"].isoformat() if user.get("created_at") else None,
        "last_login": user["last_login"].isoformat() if user.get("last_login") else None,
    }


def log_activity(action, details=None, user=None):
    """Record an audit/activity entry shown on the admin dashboard."""
    user = user or getattr(g, "user", None)
    get_db().activity_logs.insert_one(
        {
            "user_id": user["_id"] if user else None,
            "user_name": user.get("name") if user else None,
            "action": action,
            "details": details or {},
            "created_at": datetime.now(timezone.utc),
        }
    )
