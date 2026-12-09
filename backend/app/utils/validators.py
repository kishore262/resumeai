"""Small input-validation helpers shared by the route handlers."""
import re

from bson import ObjectId
from bson.errors import InvalidId

from .errors import ApiError

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?[0-9 ()-]{7,20}$")


def require_json(request):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Request body must be a JSON object.", 400, "invalid_json")
    return data


def clean_str(value, max_len=200):
    if value is None:
        return ""
    if not isinstance(value, (str, int, float)):
        raise ApiError("Invalid value type.", 400, "validation_error")
    return str(value).strip()[:max_len]


def validate_email(email):
    return bool(EMAIL_RE.match(email or ""))


def validate_password(password):
    """At least 8 characters with a letter and a digit."""
    if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
        return False
    return bool(re.search(r"[A-Za-z]", password) and re.search(r"\d", password))


def to_object_id(value, what="id"):
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        raise ApiError(f"Invalid {what}.", 400, "invalid_id")


def serialize(doc):
    """Recursively convert ObjectIds/datetimes so a Mongo document is JSON-serialisable."""
    from datetime import datetime

    if isinstance(doc, list):
        return [serialize(d) for d in doc]
    if isinstance(doc, dict):
        out = {}
        for k, v in doc.items():
            key = "id" if k == "_id" else k
            out[key] = serialize(v)
        return out
    if isinstance(doc, ObjectId):
        return str(doc)
    if isinstance(doc, datetime):
        return doc.isoformat()
    return doc
