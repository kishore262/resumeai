"""Resume scoring (0-100) with a transparent per-category breakdown and suggestions."""
import re

ACTION_VERBS = {
    "developed", "built", "designed", "implemented", "created", "led", "managed", "optimized", "improved",
    "automated", "analyzed", "analysed", "deployed", "engineered", "launched", "reduced", "increased",
    "collaborated", "trained", "integrated", "architected", "delivered", "achieved", "researched", "migrated",
}
WEIGHTS = {"skills": 25, "education": 15, "projects": 20, "experience": 15, "certifications": 10, "structure": 15}


def score_resume(parsed: dict, skills: dict, text: str) -> dict:
    breakdown, suggestions = {}, []

    # --- Skills (25) ---------------------------------------------------
    tech, soft = skills["counts"]["technical"], skills["counts"]["soft"]
    categories = len([c for c in skills["by_category"] if c != "Soft Skills"])
    s = min(15, tech * 1.2) + min(5, categories) + min(5, soft * 1.25)
    breakdown["skills"] = s
    if tech < 8:
        suggestions.append({"category": "Skills", "priority": "high", "text": f"Only {tech} technical skills were detected. Add a dedicated 'Technical Skills' section listing languages, frameworks, databases and tools you have used."})
    if soft < 2:
        suggestions.append({"category": "Skills", "priority": "medium", "text": "Show soft skills through evidence, e.g. 'Led a team of 4' or 'Presented findings to faculty', rather than listing them."})

    # --- Education (15) ------------------------------------------------
    edu = parsed["education"]
    e = 0
    if edu:
        top = edu[0]
        e += 7 if top.get("degree") else 3
        e += 3 if top.get("institution") else 0
        e += 2 if top.get("year") else 0
        e += 3 if any(x.get("grade") for x in edu) else 0
    breakdown["education"] = e
    if not edu:
        suggestions.append({"category": "Education", "priority": "high", "text": "No education section was found. Add your degree, institution, graduation year and CGPA under an 'Education' heading."})
    elif not any(x.get("grade") for x in edu):
        suggestions.append({"category": "Education", "priority": "low", "text": "Mention your CGPA or percentage if it is a strength."})

    # --- Projects (20) -------------------------------------------------
    projects = parsed["projects"]
    p = min(14, len(projects) * 5)
    detailed = [pr for pr in projects if len(" ".join(pr["details"]).split()) >= 15]
    p += min(6, len(detailed) * 2)
    breakdown["projects"] = p
    if len(projects) < 2:
        suggestions.append({"category": "Projects", "priority": "high", "text": "Add at least 2-3 projects relevant to your target role, each with the tech stack used and the outcome."})
    elif len(detailed) < len(projects):
        suggestions.append({"category": "Projects", "priority": "medium", "text": "Some projects have little description. Use 2-3 bullet points per project: what you built, how, and the measurable result."})

    # --- Internships / experience (15) ----------------------------------
    x = min(10, len(parsed["internships"]) * 6) + min(9, len(parsed["experience"]) * 6)
    breakdown["experience"] = min(15, x)
    if not parsed["internships"] and not parsed["experience"]:
        suggestions.append({"category": "Experience", "priority": "high", "text": "No internships or work experience were found. Internships, freelance work or open-source contributions significantly strengthen a student resume."})

    # --- Certifications (10) -------------------------------------------
    c = min(10, len(parsed["certifications"]) * 3.5)
    breakdown["certifications"] = c
    if len(parsed["certifications"]) < 2:
        suggestions.append({"category": "Certifications", "priority": "medium", "text": "Add relevant certifications (e.g. cloud, data or language certifications) in a 'Certifications' section."})

    # --- Structure (15) ------------------------------------------------
    st = 0
    st += 2 if parsed.get("email") else 0
    st += 2 if parsed.get("phone") else 0
    st += 2 if parsed.get("links") else 0
    key_sections = {"education", "skills", "projects"}
    st += 3 * len(key_sections & set(parsed["sections_found"])) / len(key_sections)
    wc = parsed["word_count"]
    st += 2 if 250 <= wc <= 1100 else 1 if 150 <= wc <= 1500 else 0
    words = {w.lower() for w in re.findall(r"[A-Za-z]+", text)}
    verbs = len(words & ACTION_VERBS)
    st += min(2, verbs / 3)
    quantified = len(re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|percent|x\b|users|students|ms\b|hours|records|accuracy)", text, re.I))
    st += min(2, quantified)
    breakdown["structure"] = st

    if not parsed.get("email") or not parsed.get("phone"):
        suggestions.append({"category": "Structure", "priority": "high", "text": "Make sure your email address and phone number are at the top of the resume."})
    if not parsed.get("links"):
        suggestions.append({"category": "Structure", "priority": "medium", "text": "Add your LinkedIn and GitHub profile links so recruiters can verify your work."})
    if wc < 250:
        suggestions.append({"category": "Structure", "priority": "medium", "text": f"The resume is short ({wc} words). Expand project and experience descriptions."})
    elif wc > 1100:
        suggestions.append({"category": "Structure", "priority": "low", "text": f"The resume is long ({wc} words). Keep a student resume to one page where possible."})
    if verbs < 4:
        suggestions.append({"category": "Structure", "priority": "medium", "text": "Start bullet points with strong action verbs (Developed, Implemented, Optimized, Led...)."})
    if quantified < 2:
        suggestions.append({"category": "Structure", "priority": "medium", "text": "Quantify achievements, e.g. 'improved accuracy to 92%' or 'reduced load time by 40%'."})
    missing_sections = key_sections - set(parsed["sections_found"])
    if missing_sections:
        suggestions.append({"category": "Structure", "priority": "high", "text": "Use clear section headings. Missing: " + ", ".join(sorted(s.title() for s in missing_sections)) + "."})

    breakdown = {k: round(v, 1) for k, v in breakdown.items()}
    total = round(sum(breakdown.values()))
    grade = "Excellent" if total >= 85 else "Good" if total >= 70 else "Average" if total >= 50 else "Needs Improvement"
    order = {"high": 0, "medium": 1, "low": 2}
    suggestions.sort(key=lambda s: order[s["priority"]])
    return {
        "total": total,
        "grade": grade,
        "breakdown": [{"category": k, "score": breakdown[k], "max": WEIGHTS[k]} for k in WEIGHTS],
        "suggestions": suggestions,
        "stats": {"word_count": wc, "action_verbs": verbs, "quantified_achievements": quantified},
    }
