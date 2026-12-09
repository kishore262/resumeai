"""Admin dashboard: students, activity, statistics and job-role management."""
import re
from datetime import datetime, timedelta, timezone

from flask import Blueprint, g, jsonify, request
from pymongo.errors import DuplicateKeyError

from ..extensions import get_db
from ..utils.auth import admin_required, log_activity, public_user
from ..utils.errors import ApiError
from ..utils.validators import clean_str, require_json, serialize, to_object_id

bp = Blueprint("admin", __name__, url_prefix="/api/admin")
IMPORTANCE = {"core", "important", "nice"}


@bp.get("/stats")
@admin_required
def stats():
    db = get_db()
    since = datetime.now(timezone.utc) - timedelta(days=13)
    since = since.replace(hour=0, minute=0, second=0, microsecond=0)

    daily = {d["_id"]: d["count"] for d in db.analyses.aggregate([
        {"$match": {"created_at": {"$gte": since}}},
        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}}, "count": {"$sum": 1}}},
    ])}
    days = [(since + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(14)]

    top_roles = list(db.analyses.aggregate([
        {"$project": {"role": {"$arrayElemAt": ["$recommendations.title", 0]}}},
        {"$group": {"_id": "$role", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 8},
    ]))
    top_skills = list(db.analyses.aggregate([
        {"$unwind": "$skills.technical"},
        {"$group": {"_id": "$skills.technical", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 12},
    ]))
    top_missing = list(db.analyses.aggregate([
        {"$unwind": "$skill_gap.missing_skills"},
        {"$group": {"_id": "$skill_gap.missing_skills", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}, {"$limit": 10},
    ]))
    score_dist = list(db.analyses.aggregate([
        {"$bucket": {"groupBy": "$score.total", "boundaries": [0, 40, 50, 60, 70, 80, 90, 101], "default": "other", "output": {"count": {"$sum": 1}}}}
    ]))
    avg = list(db.analyses.aggregate([{"$group": {"_id": None, "avg": {"$avg": "$score.total"}}}]))

    return jsonify({
        "totals": {
            "students": db.users.count_documents({"role": "student"}),
            "active_students": db.users.count_documents({"role": "student", "is_active": {"$ne": False}}),
            "resumes": db.resumes.count_documents({}),
            "analyses": db.analyses.count_documents({}),
            "jd_matches": db.jd_matches.count_documents({}),
            "job_roles": db.job_roles.count_documents({}),
            "average_score": round(avg[0]["avg"], 1) if avg and avg[0]["avg"] is not None else None,
        },
        "daily_analyses": [{"date": d, "count": daily.get(d, 0)} for d in days],
        "top_roles": [{"role": r["_id"], "count": r["count"]} for r in top_roles if r["_id"]],
        "top_skills": [{"skill": s["_id"], "count": s["count"]} for s in top_skills],
        "top_missing_skills": [{"skill": s["_id"], "count": s["count"]} for s in top_missing],
        "score_distribution": [{"range": _bucket_label(b["_id"]), "count": b["count"]} for b in score_dist],
    })


def _bucket_label(lo):
    labels = {0: "0-39", 40: "40-49", 50: "50-59", 60: "60-69", 70: "70-79", 80: "80-89", 90: "90-100"}
    return labels.get(lo, str(lo))


@bp.get("/students")
@admin_required
def students():
    db = get_db()
    q = clean_str(request.args.get("q"), 80)
    query = {"role": "student"}
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        query["$or"] = [{"name": rx}, {"email": rx}]
    users = list(db.users.find(query).sort("created_at", -1).limit(500))
    ids = [u["_id"] for u in users]
    resume_counts = {r["_id"]: r["n"] for r in db.resumes.aggregate([{"$match": {"user_id": {"$in": ids}}}, {"$group": {"_id": "$user_id", "n": {"$sum": 1}}}])}
    latest = {a["_id"]: a for a in db.analyses.aggregate([
        {"$match": {"user_id": {"$in": ids}}}, {"$sort": {"created_at": -1}},
        {"$group": {"_id": "$user_id", "score": {"$first": "$score.total"}, "role": {"$first": {"$arrayElemAt": ["$recommendations.title", 0]}}, "n": {"$sum": 1}}},
    ])}
    out = []
    for u in users:
        row = public_user(u)
        a = latest.get(u["_id"], {})
        row.update(resumes=resume_counts.get(u["_id"], 0), analyses=a.get("n", 0), latest_score=a.get("score"), top_role=a.get("role"))
        out.append(row)
    return jsonify({"students": out})


@bp.get("/students/<user_id>")
@admin_required
def student_detail(user_id):
    db = get_db()
    u = db.users.find_one({"_id": to_object_id(user_id), "role": "student"})
    if not u:
        raise ApiError("Student not found.", 404, "not_found")
    analyses = db.analyses.find({"user_id": u["_id"]}, {"resume_filename": 1, "score.total": 1, "recommendations": {"$slice": 3}, "skills.technical": 1, "created_at": 1}).sort("created_at", -1)
    return jsonify({"student": public_user(u), "analyses": serialize(list(analyses))})


@bp.patch("/students/<user_id>")
@admin_required
def update_student(user_id):
    data = require_json(request)
    if "is_active" not in data or not isinstance(data["is_active"], bool):
        raise ApiError("is_active (boolean) is required.", 422, "validation_error")
    res = get_db().users.update_one({"_id": to_object_id(user_id), "role": "student"}, {"$set": {"is_active": data["is_active"]}})
    if not res.matched_count:
        raise ApiError("Student not found.", 404, "not_found")
    log_activity("admin_student_status", {"student_id": user_id, "is_active": data["is_active"]})
    return jsonify({"message": "Student updated."})


@bp.get("/activity")
@admin_required
def activity():
    limit = min(int(request.args.get("limit", 50) or 50), 200)
    rows = get_db().activity_logs.find({}).sort("created_at", -1).limit(limit)
    return jsonify({"activity": serialize(list(rows))})


# ----------------------------------------------------------------------
# Job role skill requirements
# ----------------------------------------------------------------------
@bp.get("/skills")
@admin_required
def skills():
    rows = get_db().skills.find({}, {"_id": 0, "name": 1, "category": 1, "type": 1}).sort("name", 1)
    return jsonify({"skills": list(rows)})


@bp.get("/roles")
@admin_required
def roles():
    return jsonify({"roles": serialize(list(get_db().job_roles.find({}).sort("title", 1)))})


def _validate_role(data):
    title = clean_str(data.get("title"), 80)
    description = clean_str(data.get("description"), 1000)
    category = clean_str(data.get("category"), 60) or "General"
    errors = {}
    if len(title) < 3:
        errors["title"] = "Title is required."
    req = data.get("required_skills")
    if not isinstance(req, list) or not req:
        errors["required_skills"] = "Add at least one required skill."
        req = []
    known = {s["name"].lower(): s["name"] for s in get_db().skills.find({}, {"name": 1})}
    skills, seen = [], set()
    for item in req:
        if not isinstance(item, dict):
            continue
        name = known.get(clean_str(item.get("name"), 60).lower())
        imp = item.get("importance", "important")
        if not name:
            errors["required_skills"] = f"Unknown skill: {item.get('name')}. Skills must exist in the taxonomy."
            continue
        if imp not in IMPORTANCE:
            errors["required_skills"] = "Importance must be core, important or nice."
            continue
        if name not in seen:
            seen.add(name)
            skills.append({"name": name, "importance": imp})
    if errors:
        raise ApiError("Please fix the highlighted fields.", 422, "validation_error", errors)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return {"title": title, "slug": slug, "description": description, "category": category, "required_skills": skills, "active": bool(data.get("active", True))}


@bp.post("/roles")
@admin_required
def create_role():
    role = _validate_role(require_json(request))
    role["created_at"] = role["updated_at"] = datetime.now(timezone.utc)
    try:
        role["_id"] = get_db().job_roles.insert_one(role).inserted_id
    except DuplicateKeyError:
        raise ApiError("A role with this title already exists.", 409, "duplicate", {"title": "Already exists."})
    log_activity("admin_role_created", {"title": role["title"]})
    return jsonify({"role": serialize(role)}), 201


@bp.put("/roles/<role_id>")
@admin_required
def update_role(role_id):
    role = _validate_role(require_json(request))
    role["updated_at"] = datetime.now(timezone.utc)
    try:
        res = get_db().job_roles.update_one({"_id": to_object_id(role_id)}, {"$set": role})
    except DuplicateKeyError:
        raise ApiError("A role with this title already exists.", 409, "duplicate", {"title": "Already exists."})
    if not res.matched_count:
        raise ApiError("Role not found.", 404, "not_found")
    log_activity("admin_role_updated", {"title": role["title"]})
    return jsonify({"role": serialize(get_db().job_roles.find_one({"_id": to_object_id(role_id)}))})


@bp.delete("/roles/<role_id>")
@admin_required
def delete_role(role_id):
    db = get_db()
    role = db.job_roles.find_one({"_id": to_object_id(role_id)})
    if not role:
        raise ApiError("Role not found.", 404, "not_found")
    db.job_roles.delete_one({"_id": role["_id"]})
    db.users.update_many({"profile.target_role": role["slug"]}, {"$unset": {"profile.target_role": ""}})
    log_activity("admin_role_deleted", {"title": role["title"]})
    return jsonify({"message": "Role deleted."})
