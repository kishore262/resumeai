"""Shared MongoDB connection handle.

`get_db()` returns the database configured for the running Flask app. Indexes are
created once at start-up by `init_db`.
"""
from flask import current_app, g
from pymongo import ASCENDING, DESCENDING, MongoClient

_client = None


def init_db(app):
    """Create the Mongo client and ensure indexes exist."""
    global _client
    _client = MongoClient(app.config["MONGO_URI"], serverSelectionTimeoutMS=8000, tz_aware=True)
    db = _client[app.config["MONGO_DB_NAME"]]
    app.extensions["mongo_db"] = db
    try:
        _create_indexes(db)
    except Exception as exc:  # don't crash the whole app (e.g. serverless cold start); /api/health reports it
        app.logger.error("MongoDB not reachable at start-up: %s", type(exc).__name__)
        app.extensions["mongo_error"] = _describe(exc)


def _describe(exc) -> str:
    msg = str(exc).lower()
    if "auth" in msg:
        return "authentication failed: check the username/password in MONGO_URI"
    if "timed out" in msg or "timeout" in msg or "serverselection" in type(exc).__name__.lower():
        return "cannot reach the database: allow 0.0.0.0/0 in Atlas Network Access and check MONGO_URI"
    if "dns" in msg or "srv" in msg:
        return "invalid MONGO_URI host name"
    return type(exc).__name__


def _create_indexes(db):
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.resumes.create_index([("user_id", ASCENDING), ("uploaded_at", DESCENDING)])
    db.analyses.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.analyses.create_index([("resume_id", ASCENDING)])
    db.jd_matches.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.job_roles.create_index([("slug", ASCENDING)], unique=True)
    db.skills.create_index([("name", ASCENDING)], unique=True)
    db.learning_resources.create_index([("skill", ASCENDING)], unique=True)
    db.activity_logs.create_index([("created_at", DESCENDING)])
    db.job_cache.create_index("expires_at", expireAfterSeconds=0)  # MongoDB deletes expired cached searches


def get_db():
    if "db" not in g:
        g.db = current_app.extensions["mongo_db"]
    return g.db
