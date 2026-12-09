"""Student dashboard and public reference data (job roles)."""
from flask import Blueprint, g, jsonify

from ..extensions import get_db
from ..services import nlp_models
from ..utils.auth import login_required
from ..utils.validators import serialize

bp = Blueprint("dashboard", __name__, url_prefix="/api")


@bp.get("/health")
def health():
    from flask import current_app

    from ..extensions import _describe

    try:
        get_db().command("ping")
    except Exception as exc:
        return jsonify({"status": "error", "database": _describe(exc), "models": nlp_models.model_status()}), 503
    current_app.extensions.pop("mongo_error", None)
    return jsonify({"status": "ok", "database": "connected", "models": nlp_models.model_status()})


@bp.get("/roles")
@login_required
def list_roles():
    roles = get_db().job_roles.find({"active": {"$ne": False}}, {"title": 1, "slug": 1, "category": 1, "description": 1, "required_skills": 1}).sort("title", 1)
    return jsonify({"roles": serialize(list(roles))})


@bp.get("/dashboard")
@login_required
def dashboard():
    """Everything the dashboard shows is computed from this student's stored data."""
    db = get_db()
    uid = g.user["_id"]
    analyses = list(
        db.analyses.find({"user_id": uid}, {"score.total": 1, "created_at": 1, "resume_filename": 1}).sort("created_at", 1)
    )
    latest = db.analyses.find_one({"user_id": uid}, sort=[("created_at", -1)])
    jd = list(db.jd_matches.find({"user_id": uid}, {"jd_text": 0}).sort("created_at", -1).limit(10))

    return jsonify(
        {
            "stats": {
                "resumes_uploaded": db.resumes.count_documents({"user_id": uid}),
                "analyses_run": len(analyses),
                "jd_matches": db.jd_matches.count_documents({"user_id": uid}),
                "latest_score": latest["score"]["total"] if latest else None,
                "best_score": max((a["score"]["total"] for a in analyses), default=None),
                "skills_detected": latest["skills"]["counts"]["total"] if latest else 0,
                "top_match": latest["recommendations"][0]["match_percentage"] if latest and latest.get("recommendations") else None,
            },
            "score_history": [
                {"date": a["created_at"].isoformat(), "score": a["score"]["total"], "resume": a["resume_filename"]} for a in analyses[-12:]
            ],
            "latest": serialize(latest) if latest else None,
            "jd_history": serialize(jd),
        }
    )
