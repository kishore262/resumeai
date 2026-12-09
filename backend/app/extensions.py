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
    _client = MongoClient(app.config["MONGO_URI"], serverSelectionTimeoutMS=5000, tz_aware=True)
    db = _client[app.config["MONGO_DB_NAME"]]
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.resumes.create_index([("user_id", ASCENDING), ("uploaded_at", DESCENDING)])
    db.analyses.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.analyses.create_index([("resume_id", ASCENDING)])
    db.jd_matches.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.job_roles.create_index([("slug", ASCENDING)], unique=True)
    db.skills.create_index([("name", ASCENDING)], unique=True)
    db.learning_resources.create_index([("skill", ASCENDING)], unique=True)
    db.activity_logs.create_index([("created_at", DESCENDING)])
    app.extensions["mongo_db"] = db


def get_db():
    if "db" not in g:
        g.db = current_app.extensions["mongo_db"]
    return g.db
