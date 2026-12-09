"""Job-role recommendation and skill-gap analysis.

Each job role (from the `job_roles` collection) lists required skills with an
importance level: core (weight 3), important (2) or nice-to-have (1).

Match % = 75% weighted skill coverage + 25% semantic similarity between the resume
text and the role description (Sentence Transformers, or TF-IDF fallback).
Skill coverage uses scikit-learn style vectors: a binary vector over the role's
skills, dot-producted with the importance weights.
"""
import numpy as np

from . import nlp_models

IMPORTANCE_WEIGHT = {"core": 3, "important": 2, "nice": 1}
SKILL_WEIGHT = 0.75
SEMANTIC_WEIGHT = 0.25


def _role_document(role: dict) -> str:
    skills = ", ".join(s["name"] for s in role.get("required_skills", []))
    return f"{role['title']}. {role.get('description', '')} Key skills: {skills}."


def score_roles(resume_text: str, resume_skills: list[str], roles: list[dict], top_n: int = 5) -> list[dict]:
    have = {s.lower() for s in resume_skills}
    semantic = nlp_models.semantic_similarity(resume_text[:6000], [_role_document(r) for r in roles])

    results = []
    for role, sem_raw in zip(roles, semantic):
        req = role.get("required_skills", [])
        if not req:
            continue
        weights = np.array([IMPORTANCE_WEIGHT.get(s.get("importance", "important"), 2) for s in req], dtype=float)
        present = np.array([1.0 if s["name"].lower() in have else 0.0 for s in req])
        skill_cov = float(present @ weights / weights.sum())
        sem = nlp_models.calibrate(sem_raw)
        match = SKILL_WEIGHT * skill_cov + SEMANTIC_WEIGHT * sem

        matching = [s for s, p in zip(req, present) if p]
        missing = [s for s, p in zip(req, present) if not p]
        results.append(
            {
                "role_id": str(role["_id"]),
                "title": role["title"],
                "slug": role["slug"],
                "category": role.get("category"),
                "match_percentage": round(match * 100, 1),
                "skill_coverage": round(skill_cov * 100, 1),
                "semantic_similarity": round(sem * 100, 1),
                "matching_skills": [s["name"] for s in matching],
                "missing_skills": [{"name": s["name"], "importance": s.get("importance", "important")} for s in missing],
                "explanation": _explain(role, matching, missing, skill_cov, sem),
            }
        )
    results.sort(key=lambda r: -r["match_percentage"])
    return results[:top_n]


def _explain(role, matching, missing, skill_cov, sem) -> str:
    core_have = [s["name"] for s in matching if s.get("importance") == "core"]
    core_miss = [s["name"] for s in missing if s.get("importance") == "core"]
    parts = []
    if core_have:
        parts.append(f"Your resume shows core {role['title']} skills: {', '.join(core_have[:5])}.")
    elif matching:
        parts.append(f"You have supporting skills for this role ({', '.join(s['name'] for s in matching[:4])}) but none of its core skills yet.")
    else:
        parts.append("Few of this role's required skills appear in your resume.")
    parts.append(f"You cover {round(skill_cov * 100)}% of the weighted skill requirements")
    parts[-1] += (
        " and your project/experience descriptions are closely aligned with the role."
        if sem >= 0.6
        else " and your resume content is moderately aligned with the role." if sem >= 0.35 else "; your resume content is only loosely related to this role."
    )
    if core_miss:
        parts.append(f"Priority gaps: {', '.join(core_miss[:4])}.")
    return " ".join(parts)


def skill_gap(role: dict, resume_skills: list[str]) -> dict:
    """Detailed gap for a single target role, grouped by importance."""
    have = {s.lower() for s in resume_skills}
    groups = {"core": {"have": [], "missing": []}, "important": {"have": [], "missing": []}, "nice": {"have": [], "missing": []}}
    total_w = got_w = 0
    for s in role.get("required_skills", []):
        imp = s.get("importance", "important")
        w = IMPORTANCE_WEIGHT.get(imp, 2)
        total_w += w
        if s["name"].lower() in have:
            groups[imp]["have"].append(s["name"])
            got_w += w
        else:
            groups[imp]["missing"].append(s["name"])
    existing = [n for g in groups.values() for n in g["have"]]
    missing = [n for g in groups.values() for n in g["missing"]]
    return {
        "role_id": str(role["_id"]),
        "role": role["title"],
        "slug": role["slug"],
        "readiness": round(100 * got_w / total_w, 1) if total_w else 0,
        "existing_skills": existing,
        "missing_skills": missing,
        "by_importance": groups,
        "counts": {"required": len(existing) + len(missing), "have": len(existing), "missing": len(missing)},
    }
