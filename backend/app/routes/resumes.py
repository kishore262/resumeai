"""Resume upload, listing, analysis retrieval and re-analysis."""
import io
from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request, send_file

from ..extensions import get_db
from ..services import file_store
from ..services.analyzer import analyze_resume, build_gap_and_plan
from ..services.text_extractor import extract_text
from ..utils.auth import log_activity, login_required
from ..utils.errors import ApiError
from ..utils.validators import serialize, to_object_id

bp = Blueprint("resumes", __name__, url_prefix="/api")


def _own_resume(resume_id):
    resume = get_db().resumes.find_one({"_id": to_object_id(resume_id, "resume id"), "user_id": g.user["_id"]})
    if not resume:
        raise ApiError("Resume not found.", 404, "not_found")
    return resume


def _own_analysis(analysis_id):
    analysis = get_db().analyses.find_one({"_id": to_object_id(analysis_id, "analysis id"), "user_id": g.user["_id"]})
    if not analysis:
        raise ApiError("Analysis not found.", 404, "not_found")
    return analysis


def _resume_summary(r, analysis=None):
    return {
        "id": str(r["_id"]),
        "filename": r["filename"],
        "file_type": r["file_type"],
        "file_size": r["file_size"],
        "uploaded_at": r["uploaded_at"].isoformat(),
        "word_count": len(r["text"].split()),
        "analysis_id": str(analysis["_id"]) if analysis else None,
        "score": analysis["score"]["total"] if analysis else None,
        "top_role": analysis["recommendations"][0]["title"] if analysis and analysis.get("recommendations") else None,
    }


@bp.post("/resumes")
@login_required
def upload_resume():
    """Upload a PDF/DOCX resume, extract its text and run the AI analysis."""
    file = request.files.get("file")
    if file is None or not file.filename:
        raise ApiError("Please choose a resume file to upload.", 400, "no_file")

    original_name = file.filename.replace("\\", "/").split("/")[-1][:150]
    data = file.read()
    file_type, text = extract_text(original_name, data)

    db = get_db()
    # Stored in MongoDB GridFS so files survive restarts on hosts with temporary disks.
    file_id = file_store.save_file(db, g.user["_id"], original_name, file_type, data)
    resume = {
        "user_id": g.user["_id"],
        "filename": original_name,
        "file_type": file_type,
        "file_size": len(data),
        "file_id": file_id,
        "text": text,
        "uploaded_at": datetime.now(timezone.utc),
    }
    resume["_id"] = db.resumes.insert_one(resume).inserted_id

    try:
        analysis = analyze_resume(db, g.user, resume)
    except Exception:
        db.resumes.delete_one({"_id": resume["_id"]})
        file_store.delete_file(db, resume)
        raise
    analysis["_id"] = db.analyses.insert_one(analysis).inserted_id
    log_activity("resume_analyzed", {"filename": original_name, "score": analysis["score"]["total"]})
    return jsonify({"resume": _resume_summary(resume, analysis), "analysis": serialize(analysis)}), 201


@bp.get("/resumes")
@login_required
def list_resumes():
    db = get_db()
    resumes = list(db.resumes.find({"user_id": g.user["_id"]}).sort("uploaded_at", -1))
    latest = {}
    for a in db.analyses.find({"user_id": g.user["_id"]}, {"resume_id": 1, "score.total": 1, "recommendations": {"$slice": 1}, "created_at": 1}).sort("created_at", 1):
        latest[a["resume_id"]] = a
    return jsonify({"resumes": [_resume_summary(r, latest.get(r["_id"])) for r in resumes]})


@bp.get("/resumes/<resume_id>/text")
@login_required
def resume_text(resume_id):
    r = _own_resume(resume_id)
    return jsonify({"id": str(r["_id"]), "filename": r["filename"], "text": r["text"]})


@bp.get("/resumes/<resume_id>/download")
@login_required
def download_resume(resume_id):
    r = _own_resume(resume_id)
    data = file_store.read_file(get_db(), r)
    mimetype = file_store.CONTENT_TYPES.get(r["file_type"], "application/octet-stream")
    return send_file(io.BytesIO(data), mimetype=mimetype, as_attachment=True, download_name=r["filename"])


@bp.delete("/resumes/<resume_id>")
@login_required
def delete_resume(resume_id):
    r = _own_resume(resume_id)
    db = get_db()
    db.analyses.delete_many({"resume_id": r["_id"]})
    db.jd_matches.delete_many({"resume_id": r["_id"]})
    db.resumes.delete_one({"_id": r["_id"]})
    file_store.delete_file(db, r)
    log_activity("resume_deleted", {"filename": r["filename"]})
    return jsonify({"message": "Resume deleted."})


@bp.post("/resumes/<resume_id>/reanalyze")
@login_required
def reanalyze(resume_id):
    """Re-run the analysis, e.g. after changing the target role or admin role updates."""
    r = _own_resume(resume_id)
    db = get_db()
    analysis = analyze_resume(db, g.user, r)
    analysis["_id"] = db.analyses.insert_one(analysis).inserted_id
    log_activity("resume_analyzed", {"filename": r["filename"], "score": analysis["score"]["total"], "reanalysis": True})
    return jsonify({"analysis": serialize(analysis)}), 201


# ----------------------------------------------------------------------
# Analyses
# ----------------------------------------------------------------------
@bp.get("/analyses")
@login_required
def list_analyses():
    rows = get_db().analyses.find(
        {"user_id": g.user["_id"]},
        {"resume_filename": 1, "score.total": 1, "score.grade": 1, "recommendations": {"$slice": 1}, "created_at": 1, "resume_id": 1, "skills.counts": 1},
    ).sort("created_at", -1)
    out = []
    for a in rows:
        out.append(
            {
                "id": str(a["_id"]),
                "resume_id": str(a["resume_id"]),
                "resume_filename": a["resume_filename"],
                "score": a["score"]["total"],
                "grade": a["score"]["grade"],
                "top_role": a["recommendations"][0]["title"] if a.get("recommendations") else None,
                "top_match": a["recommendations"][0]["match_percentage"] if a.get("recommendations") else None,
                "skills_count": a["skills"]["counts"]["total"],
                "created_at": a["created_at"].isoformat(),
            }
        )
    return jsonify({"analyses": out})


@bp.get("/analyses/latest")
@login_required
def latest_analysis():
    a = get_db().analyses.find_one({"user_id": g.user["_id"]}, sort=[("created_at", -1)])
    return jsonify({"analysis": serialize(a) if a else None})


@bp.get("/analyses/<analysis_id>")
@login_required
def get_analysis(analysis_id):
    return jsonify({"analysis": serialize(_own_analysis(analysis_id))})


@bp.get("/analyses/<analysis_id>/gap")
@login_required
def gap_for_role(analysis_id):
    """Skill gap + learning roadmap for any role the student selects."""
    a = _own_analysis(analysis_id)
    slug = request.args.get("role", "").strip()
    db = get_db()
    role = db.job_roles.find_one({"slug": slug})
    if not role:
        raise ApiError("Unknown job role.", 404, "not_found")
    names = [s["name"] for s in a["skills"]["all"]]
    gap, plan = build_gap_and_plan(db, role, names)
    return jsonify({"skill_gap": gap, "learning_plan": plan})
