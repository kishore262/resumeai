"""Live job openings matched to the student's latest resume analysis."""
from flask import Blueprint, current_app, g, jsonify, request

from ..extensions import get_db
from ..services.analyzer import get_extractor
from ..services.live_jobs import COUNTRIES, fetch_jobs, score_jobs
from ..utils.auth import log_activity, login_required
from ..utils.errors import ApiError
from ..utils.validators import clean_str

bp = Blueprint("jobs", __name__, url_prefix="/api/jobs")


@bp.get("/config")
@login_required
def jobs_config():
    cfg = current_app.config
    return jsonify({
        "enabled": bool(cfg["ADZUNA_APP_ID"] and cfg["ADZUNA_APP_KEY"]),
        "default_country": cfg["ADZUNA_COUNTRY"],
        "countries": [{"code": k, "name": v} for k, v in COUNTRIES.items()],
    })


@bp.get("/live")
@login_required
def live_jobs():
    """GET /api/jobs/live?role=Data Analyst&location=Bangalore&country=in&page=1&fresher=1"""
    cfg = current_app.config
    db = get_db()
    latest = db.analyses.find_one({"user_id": g.user["_id"]}, sort=[("created_at", -1)],
                                  projection={"skills.all.name": 1, "recommendations.title": 1})

    what = clean_str(request.args.get("role"), 80)
    if not what:  # default: the student's best-matching role
        what = latest["recommendations"][0]["title"] if latest and latest.get("recommendations") else ""
    if len(what) < 2:
        raise ApiError("Choose a job role or keyword to search for.", 422, "validation_error", {"role": "Required."})
    where = clean_str(request.args.get("location"), 80)
    country = (request.args.get("country") or cfg["ADZUNA_COUNTRY"]).lower()
    if country not in COUNTRIES:
        raise ApiError("Unsupported country.", 422, "validation_error", {"country": "Unsupported."})
    try:
        page = max(1, min(int(request.args.get("page", 1)), 20))
    except ValueError:
        page = 1

    fresher = request.args.get("fresher", "1").lower() in {"1", "true", "yes"}  # default: fresher jobs
    raw = fetch_jobs(cfg, db, what, where, country, page, fresher)
    my_skills = [s["name"] for s in latest["skills"]["all"]] if latest else []
    jobs = score_jobs(raw, get_extractor(db), my_skills, country, fresher)
    log_activity("live_jobs_search", {"role": what, "location": where, "country": country, "fresher": fresher, "results": len(jobs)})
    return jsonify({
        "query": {"role": what, "location": where, "country": country, "page": page, "fresher": fresher},
        "total": raw.get("count", len(jobs)),
        "has_resume": bool(latest),
        "jobs": jobs,
    })
