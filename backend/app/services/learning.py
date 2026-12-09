"""Personalised learning recommendations and a phased roadmap for the missing skills."""

PHASES = [
    ("core", "Phase 1 - Core foundations", "Skills the role cannot do without. Start here."),
    ("important", "Phase 2 - Job-ready skills", "Skills listed in most job descriptions for this role."),
    ("nice", "Phase 3 - Differentiators", "Skills that make your profile stand out."),
]
DEFAULT_WEEKS = 3


def build_learning_plan(gap: dict, resources_by_skill: dict) -> dict:
    """`gap` comes from recommender.skill_gap; `resources_by_skill` maps skill -> resource document."""
    phases, week = [], 0
    topics = []
    for key, title, desc in PHASES:
        missing = gap["by_importance"][key]["missing"]
        if not missing:
            continue
        items = []
        for skill in missing:
            res = resources_by_skill.get(skill.lower(), {})
            weeks = res.get("weeks", DEFAULT_WEEKS)
            items.append(
                {
                    "skill": skill,
                    "priority": key,
                    "weeks": weeks,
                    "start_week": week + 1,
                    "end_week": week + weeks,
                    "topics": res.get("topics", [f"Fundamentals of {skill}", f"Hands-on practice with {skill}"]),
                    "resources": res.get("resources", []),
                    "practice": res.get("project_idea") or f"Build a small project that applies {skill} end to end.",
                }
            )
            topics.extend(res.get("topics", [])[:2])
            week += weeks
        phases.append({"key": key, "title": title, "description": desc, "items": items})

    if phases:
        have = ", ".join(gap["existing_skills"][:4]) or "your current skills"
        phases.append(
            {
                "key": "capstone",
                "title": "Phase 4 - Capstone & job readiness",
                "description": f"Combine {have} with the new skills in one portfolio project, then update your resume and apply.",
                "items": [
                    {
                        "skill": f"{gap['role']} capstone project",
                        "priority": "capstone",
                        "weeks": 3,
                        "start_week": week + 1,
                        "end_week": week + 3,
                        "topics": ["Plan and scope a realistic project", "Publish code on GitHub with a README", "Write measurable resume bullet points"],
                        "resources": [],
                        "practice": f"Build an end-to-end {gap['role']} portfolio project and deploy it.",
                    }
                ],
            }
        )
        week += 3

    return {
        "target_role": gap["role"],
        "total_weeks": week,
        "phases": phases,
        "recommended_topics": list(dict.fromkeys(topics))[:12],
    }
