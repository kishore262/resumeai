"""Job description matching against one of the student's analysed resumes."""
from datetime import datetime, timezone

from flask import Blueprint, g, jsonify, request

from ..extensions import get_db
from ..services.analyzer import get_extractor
from ..services.jd_matcher import match_job_description
from ..services.text_extractor import extract_text
from ..utils.auth import log_activity, login_required
from ..utils.errors import ApiError
from ..utils.validators import clean_str, serialize, to_object_id

bp = Blueprint("jd", __name__, url_prefix="/api/jd-matches")


@bp.post("")
@login_required
def create_match():
    """Accepts JSON {resume_id, jd_text, title?, company?} or multipart with `jd_file` (PDF/DOCX/TXT)."""
    if request.files.get("jd_file"):
        form = request.form
        f = request.files["jd_file"]
        data = f.read()
        if f.filename.lower().endswith(".txt"):
            try:
                jd_text = data.decode("utf-8", errors="ignore").strip()
            except Exception:
                raise ApiError("Could not read the text file.", 400, "unreadable_file")
        else:
            _, jd_text = extract_text(f.filename, data)
        payload = {"resume_id": form.get("resume_id"), "title": form.get("title"), "company": form.get("company")}
    else:
        payload = request.get_json(silent=True) or {}
        jd_text = clean_str(payload.get("jd_text"), 20000)

    if len(jd_text) < 50:
        raise ApiError("Please paste the full job description (at least 50 characters).", 422, "validation_error", {"jd_text": "Too short."})
    if not payload.get("resume_id"):
        raise ApiError("Select a resume to compare.", 422, "validation_error", {"resume_id": "Required."})

    db = get_db()
    resume = db.resumes.find_one({"_id": to_object_id(payload["resume_id"], "resume id"), "user_id": g.user["_id"]})
    if not resume:
        raise ApiError("Resume not found.", 404, "not_found")
    analysis = db.analyses.find_one({"resume_id": resume["_id"]}, sort=[("created_at", -1)])
    if not analysis:
        raise ApiError("This resume has not been analysed yet.", 409, "not_analyzed")

    extractor = get_extractor(db)
    result = match_job_description(jd_text, resume["text"], [s["name"] for s in analysis["skills"]["all"]], analysis["candidate"], extractor)
    title = clean_str(payload.get("title"), 120) or _guess_title(jd_text)
    doc = {
        "user_id": g.user["_id"],
        "resume_id": resume["_id"],
        "resume_filename": resume["filename"],
        "title": title,
        "company": clean_str(payload.get("company"), 120),
        "jd_text": jd_text,
        **result,
        "created_at": datetime.now(timezone.utc),
    }
    doc["_id"] = db.jd_matches.insert_one(doc).inserted_id
    log_activity("jd_match", {"title": title, "score": result["match_score"]})
    return jsonify({"match": serialize(doc)}), 201


def _guess_title(jd_text):
    first = next((l.strip() for l in jd_text.splitlines() if l.strip()), "Job description")
    return first[:80]


@bp.get("")
@login_required
def list_matches():
    rows = get_db().jd_matches.find({"user_id": g.user["_id"]}, {"jd_text": 0}).sort("created_at", -1).limit(100)
    return jsonify({"matches": serialize(list(rows))})


@bp.get("/<match_id>")
@login_required
def get_match(match_id):
    m = get_db().jd_matches.find_one({"_id": to_object_id(match_id), "user_id": g.user["_id"]})
    if not m:
        raise ApiError("Match not found.", 404, "not_found")
    return jsonify({"match": serialize(m)})


@bp.delete("/<match_id>")
@login_required
def delete_match(match_id):
    res = get_db().jd_matches.delete_one({"_id": to_object_id(match_id), "user_id": g.user["_id"]})
    if not res.deleted_count:
        raise ApiError("Match not found.", 404, "not_found")
    return jsonify({"message": "Deleted."})
