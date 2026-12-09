"""Registration, login and profile management."""
from datetime import datetime, timezone

from flask import Blueprint, current_app, g, jsonify, request
from pymongo.errors import DuplicateKeyError

from ..extensions import get_db
from ..services import google_auth
from ..utils.auth import check_password, create_token, hash_password, log_activity, login_required, public_user
from ..utils.errors import ApiError
from ..utils.validators import PHONE_RE, clean_str, require_json, validate_email, validate_password

bp = Blueprint("auth", __name__, url_prefix="/api")

PROFILE_FIELDS = {"phone": 20, "college": 150, "degree": 100, "branch": 100, "graduation_year": 4, "location": 100, "target_role": 60, "linkedin": 200, "github": 200, "bio": 600}


@bp.post("/auth/register")
def register():
    data = require_json(request)
    name = clean_str(data.get("name"), 80)
    email = clean_str(data.get("email"), 120).lower()
    password = data.get("password") or ""

    errors = {}
    if len(name) < 2:
        errors["name"] = "Name must be at least 2 characters."
    if not validate_email(email):
        errors["email"] = "Enter a valid email address."
    if not validate_password(password):
        errors["password"] = "Password must be 8+ characters and include a letter and a number."
    if errors:
        raise ApiError("Please fix the highlighted fields.", 422, "validation_error", errors)

    now = datetime.now(timezone.utc)
    user = {
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "role": "student",  # admins are created only by the seed script / other admins
        "profile": {},
        "is_active": True,
        "created_at": now,
        "last_login": now,
    }
    try:
        user["_id"] = get_db().users.insert_one(user).inserted_id
    except DuplicateKeyError:
        raise ApiError("An account with this email already exists.", 409, "email_taken", {"email": "Email already registered."})
    log_activity("register", {"email": email}, user)
    return jsonify({"token": create_token(user), "user": public_user(user)}), 201


@bp.post("/auth/login")
def login():
    data = require_json(request)
    email = clean_str(data.get("email"), 120).lower()
    password = data.get("password") or ""
    if not email or not password:
        raise ApiError("Email and password are required.", 422, "validation_error")

    db = get_db()
    user = db.users.find_one({"email": email})
    if user and not user.get("password_hash"):
        raise ApiError("This account uses Google sign-in. Click 'Sign in with Google'.", 401, "use_google")
    if not user or not check_password(password, user.get("password_hash", "")):
        raise ApiError("Invalid email or password.", 401, "invalid_credentials")
    if not user.get("is_active", True):
        raise ApiError("This account has been deactivated. Contact the administrator.", 403, "account_disabled")

    now = datetime.now(timezone.utc)
    db.users.update_one({"_id": user["_id"]}, {"$set": {"last_login": now}})
    user["last_login"] = now
    log_activity("login", {}, user)
    return jsonify({"token": create_token(user), "user": public_user(user)})


@bp.get("/auth/config")
def auth_config():
    """Public: tells the frontend whether Google sign-in is enabled and which client ID to use."""
    cid = current_app.config["GOOGLE_CLIENT_ID"]
    return jsonify({"google_enabled": bool(cid), "google_client_id": cid or None})


@bp.post("/auth/google")
def google_login():
    """Sign in (or sign up) with a Google ID token from Google Identity Services.

    - Existing account with the same verified email: linked to the Google account and signed in.
    - No account: a new student account is created (no password; Google-only).
    """
    data = require_json(request)
    info = google_auth.verify_google_credential(data.get("credential"), current_app.config["GOOGLE_CLIENT_ID"])

    db = get_db()
    now = datetime.now(timezone.utc)
    user = db.users.find_one({"google_sub": info["sub"]}) or db.users.find_one({"email": info["email"]})

    if user:
        if user.get("google_sub") and user["google_sub"] != info["sub"]:
            raise ApiError("This email is linked to a different Google account.", 409, "google_mismatch")
        if not user.get("is_active", True):
            raise ApiError("This account has been deactivated. Contact the administrator.", 403, "account_disabled")
        providers = sorted(set(user.get("auth_providers", ["password"] if user.get("password_hash") else [])) | {"google"})
        updates = {"google_sub": info["sub"], "auth_providers": providers, "last_login": now}
        if info.get("picture"):
            updates["picture"] = info["picture"]
        db.users.update_one({"_id": user["_id"]}, {"$set": updates})
        user.update(updates)
        log_activity("login", {"method": "google"}, user)
        return jsonify({"token": create_token(user), "user": public_user(user), "created": False})

    user = {
        "name": info["name"][:80],
        "email": info["email"],
        "password_hash": None,
        "google_sub": info["sub"],
        "auth_providers": ["google"],
        "picture": info.get("picture"),
        "role": "student",
        "profile": {},
        "is_active": True,
        "created_at": now,
        "last_login": now,
    }
    try:
        user["_id"] = db.users.insert_one(user).inserted_id
    except DuplicateKeyError:  # concurrent first sign-in with the same email
        raise ApiError("Account already exists. Please try again.", 409, "email_taken")
    log_activity("register", {"email": info["email"], "method": "google"}, user)
    return jsonify({"token": create_token(user), "user": public_user(user), "created": True}), 201


@bp.get("/auth/me")
@login_required
def me():
    return jsonify({"user": public_user(g.user)})


@bp.put("/profile")
@login_required
def update_profile():
    data = require_json(request)
    db = get_db()
    updates, errors = {}, {}

    if "name" in data:
        name = clean_str(data["name"], 80)
        if len(name) < 2:
            errors["name"] = "Name must be at least 2 characters."
        updates["name"] = name

    profile = dict(g.user.get("profile") or {})
    for field, max_len in PROFILE_FIELDS.items():
        if field in data:
            profile[field] = clean_str(data[field], max_len)
    if profile.get("phone") and not PHONE_RE.match(profile["phone"]):
        errors["phone"] = "Enter a valid phone number."
    if profile.get("graduation_year") and not (profile["graduation_year"].isdigit() and 1990 <= int(profile["graduation_year"]) <= 2040):
        errors["graduation_year"] = "Enter a valid year."
    if profile.get("target_role") and not db.job_roles.find_one({"slug": profile["target_role"]}):
        errors["target_role"] = "Unknown job role."
    if errors:
        raise ApiError("Please fix the highlighted fields.", 422, "validation_error", errors)

    updates["profile"] = profile
    db.users.update_one({"_id": g.user["_id"]}, {"$set": updates})
    user = db.users.find_one({"_id": g.user["_id"]})
    log_activity("profile_update", {})
    return jsonify({"user": public_user(user)})


@bp.put("/profile/password")
@login_required
def change_password():
    data = require_json(request)
    has_password = bool(g.user.get("password_hash"))
    # Google-only accounts may set a first password without a current one (they are already authenticated).
    if has_password and not check_password(data.get("current_password") or "", g.user["password_hash"]):
        raise ApiError("Current password is incorrect.", 422, "validation_error", {"current_password": "Incorrect password."})
    if not validate_password(data.get("new_password") or ""):
        raise ApiError("Password must be 8+ characters and include a letter and a number.", 422, "validation_error", {"new_password": "Too weak."})
    providers = sorted(set(g.user.get("auth_providers", ["password"])) | {"password"})
    get_db().users.update_one({"_id": g.user["_id"]}, {"$set": {"password_hash": hash_password(data["new_password"]), "auth_providers": providers}})
    log_activity("password_change", {})
    return jsonify({"message": "Password updated."})
