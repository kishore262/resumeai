"""Compare a resume with a job description.

Score = 70% skill coverage of the skills the JD asks for + 30% semantic similarity of
the resume and the JD text.
"""
import re

from . import nlp_models

YEARS_RE = re.compile(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?years?", re.I)
DEGREE_RE = re.compile(r"\b(b\.?tech|b\.?e\b|bachelor'?s?|master'?s?|m\.?tech|mca|bca|b\.?sc|m\.?sc|phd)\b", re.I)


def match_job_description(jd_text: str, resume_text: str, resume_skills: list[str], parsed: dict, extractor) -> dict:
    jd_skills = extractor.extract_names(jd_text)
    have = {s.lower() for s in resume_skills}
    matching = [s for s in jd_skills if s.lower() in have]
    missing = [s for s in jd_skills if s.lower() not in have]
    coverage = len(matching) / len(jd_skills) if jd_skills else 0.0

    sem_raw = nlp_models.semantic_similarity(jd_text[:6000], [resume_text[:6000]])[0]
    sem = nlp_models.calibrate(sem_raw)
    score = (0.7 * coverage + 0.3 * sem) if jd_skills else sem

    suggestions = []
    if missing:
        suggestions.append(
            f"The job asks for {', '.join(missing[:6])}. If you have used any of these, add them to your skills section and mention them in a project bullet."
        )
        suggestions.append(f"If you lack {missing[0]}, a short course plus a small project using it would close the most visible gap.")
    if matching:
        suggestions.append(f"Move your strongest matching skills ({', '.join(matching[:4])}) to the top of your skills section and summary.")

    years = [int(y) for y in YEARS_RE.findall(jd_text) if int(y) <= 20]
    required_years = min(years) if years else None
    have_months = parsed.get("experience_months", 0) + sum(i.get("months") or 0 for i in parsed.get("internships", []))
    if required_years and have_months < required_years * 12:
        suggestions.append(
            f"The role mentions {required_years}+ years of experience; you show about {round(have_months / 12, 1)} years. "
            "Highlight internships, freelance and substantial project work with dates."
        )
    if DEGREE_RE.search(jd_text) and not parsed.get("education"):
        suggestions.append("The job lists a degree requirement; make your education section clearly visible.")
    if sem < 0.4:
        suggestions.append("Your resume wording differs from the job description. Mirror key phrases from the JD (truthfully) in your summary and project descriptions.")
    if not suggestions:
        suggestions.append("Strong match. Tailor your summary to mention the company and role.")

    return {
        "match_score": round(score * 100, 1),
        "skill_coverage": round(coverage * 100, 1),
        "semantic_similarity": round(sem * 100, 1),
        "jd_skills": jd_skills,
        "matching_skills": matching,
        "missing_skills": missing,
        "required_years": required_years,
        "verdict": "Strong match" if score >= 0.7 else "Good match" if score >= 0.5 else "Partial match" if score >= 0.3 else "Weak match",
        "suggestions": suggestions,
    }
