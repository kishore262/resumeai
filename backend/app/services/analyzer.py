"""Orchestrates the full resume analysis workflow (steps 3-9 of the application flow)."""
from datetime import datetime, timezone

from . import nlp_models
from .academic import analyze_academic, is_academic_profile
from .learning import build_learning_plan
from .recommender import score_roles, skill_gap
from .resume_parser import parse_resume
from .scorer import score_resume
from .skill_extractor import SkillExtractor

_extractor_cache = {"key": None, "extractor": None}


def get_extractor(db) -> SkillExtractor:
    """Build (and cache) the skill extractor from the `skills` taxonomy collection."""
    count = db.skills.count_documents({})
    latest = db.skills.find_one(sort=[("updated_at", -1)], projection={"updated_at": 1})
    key = (count, latest.get("updated_at") if latest else None)
    if _extractor_cache["key"] != key:
        _extractor_cache["extractor"] = SkillExtractor(list(db.skills.find({}, {"_id": 0})))
        _extractor_cache["key"] = key
    return _extractor_cache["extractor"]


def resources_map(db) -> dict:
    return {r["skill"].lower(): r for r in db.learning_resources.find({}, {"_id": 0})}


def build_gap_and_plan(db, role: dict, skill_names: list[str]) -> tuple[dict, dict]:
    gap = skill_gap(role, skill_names)
    plan = build_learning_plan(gap, resources_map(db))
    return gap, plan


def analyze_resume(db, user: dict, resume: dict) -> dict:
    text = resume["text"]
    parsed = parse_resume(text)
    sections = parsed.pop("_sections")

    extractor = get_extractor(db)
    skills = extractor.extract(text, sections)
    skill_names = [s["name"] for s in skills["all"]]
    engine = {"similarity": nlp_models.active_engine(), "ner": "spacy" if nlp_models.get_spacy() is not None else "rules"}

    # Teaching / faculty resumes are evaluated on academic criteria (publications, Ph.D.,
    # teaching experience, cadre eligibility) instead of industry job roles.
    if is_academic_profile(text, sections, parsed):
        academic = analyze_academic(text, sections, parsed)
        return {
            "user_id": user["_id"],
            "resume_id": resume["_id"],
            "resume_filename": resume["filename"],
            "profile_type": "academic",
            "candidate": parsed,
            "skills": skills,
            "academic": academic,
            "recommendations": academic["cadres"],
            "all_role_scores": [{"title": c["title"], "slug": c["slug"], "match_percentage": c["match_percentage"]} for c in academic["cadres"]],
            "target_role": None,
            "skill_gap": None,
            "role_gaps": [],
            "learning_plan": academic["roadmap"],
            "score": academic["score"],
            "engine": engine,
            "created_at": datetime.now(timezone.utc),
        }

    roles = list(db.job_roles.find({"active": {"$ne": False}}))
    recommendations = score_roles(text, skill_names, roles, top_n=len(roles))
    top = recommendations[:5]

    # Target role: the student's chosen role from their profile, else the best match.
    target_slug = (user.get("profile") or {}).get("target_role") or (top[0]["slug"] if top else None)
    target_role = next((r for r in roles if r["slug"] == target_slug), None) or (
        next((r for r in roles if r["slug"] == top[0]["slug"]), None) if top else None
    )

    gap, plan = (build_gap_and_plan(db, target_role, skill_names) if target_role else (None, None))
    # Compact gaps for the other top roles, for side-by-side charts.
    other_gaps = [skill_gap(next(r for r in roles if r["slug"] == rec["slug"]), skill_names) for rec in top[:3]]

    score = score_resume(parsed, skills, text)

    return {
        "user_id": user["_id"],
        "resume_id": resume["_id"],
        "resume_filename": resume["filename"],
        "profile_type": "industry",
        "candidate": parsed,
        "skills": skills,
        "recommendations": top,
        "all_role_scores": [{"title": r["title"], "slug": r["slug"], "match_percentage": r["match_percentage"]} for r in recommendations],
        "target_role": target_role["slug"] if target_role else None,
        "skill_gap": gap,
        "role_gaps": other_gaps,
        "learning_plan": plan,
        "score": score,
        "engine": engine,
        "created_at": datetime.now(timezone.utc),
    }
