"""Live job openings from the Adzuna job-search API, scored against the student's skills.

Adzuna aggregates listings from thousands of job boards and company sites. Results are
cached in MongoDB (collection `job_cache`) so repeated searches don't use up the free
API quota. Each listing is matched against the skills detected in the student's resume.
"""
import hashlib
import html
import re
from datetime import datetime, timedelta, timezone

import requests

from ..utils.errors import ApiError

ADZUNA_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"
COUNTRIES = {"in": "India", "gb": "United Kingdom", "us": "United States", "ca": "Canada", "au": "Australia",
             "de": "Germany", "sg": "Singapore", "nl": "Netherlands", "fr": "France", "za": "South Africa"}
CURRENCY = {"in": "₹", "gb": "£", "us": "$", "ca": "C$", "au": "A$", "sg": "S$", "za": "R", "de": "€", "nl": "€", "fr": "€"}
TAG_RE = re.compile(r"<[^>]+>")

# Excluded from fresher searches (Adzuna `what_exclude`, space separated).
SENIOR_WORDS = "senior sr lead principal manager head architect director vp staff"
# Signals that a listing welcomes freshers / recent graduates.
FRESHER_RE = re.compile(
    r"\b(fresher|freshers|fresh graduate|recent graduate|graduate trainee|graduate program|entry[- ]level|junior|jr\.?|"
    r"trainee|intern|internship|apprentice|campus|0\s*(?:-|to)\s*[12]\s*(?:years?|yrs?)|no experience)\b",
    re.I,
)
EXPERIENCED_RE = re.compile(r"\b([3-9]|1[0-9])\s*\+?\s*(?:-\s*\d+\s*)?(?:years?|yrs?)\b", re.I)


def is_fresher_friendly(title: str, description: str) -> bool:
    text = f"{title} {description}"
    if FRESHER_RE.search(text):
        return True
    return not EXPERIENCED_RE.search(text) and not re.search(SENIOR_WORDS.replace(" ", "|"), title, re.I)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", text or ""))).strip()


def fetch_jobs(config, db, what: str, where: str, country: str, page: int, fresher: bool = False) -> dict:
    """Raw Adzuna search with a MongoDB cache. Raises ApiError when unavailable.

    With `fresher=True`, senior/lead/manager titles are excluded at the source.
    """
    app_id, app_key = config["ADZUNA_APP_ID"], config["ADZUNA_APP_KEY"]
    if not app_id or not app_key:
        raise ApiError("Live jobs are not configured yet. The administrator must set ADZUNA_APP_ID and ADZUNA_APP_KEY.",
                       503, "jobs_not_configured")

    key = hashlib.sha1(f"{country}|{page}|{what.lower()}|{where.lower()}|{int(fresher)}".encode()).hexdigest()
    now = datetime.now(timezone.utc)
    cached = db.job_cache.find_one({"_id": key})
    if cached and cached["expires_at"] > now:
        return cached["data"]

    params = {"app_id": app_id, "app_key": app_key, "what": what, "results_per_page": 20,
              "max_days_old": 30, "sort_by": "relevance", "content-type": "application/json"}
    if where:
        params["where"] = where
    if fresher:
        params["what_exclude"] = SENIOR_WORDS
    try:
        resp = requests.get(ADZUNA_URL.format(country=country, page=page), params=params, timeout=15)
    except requests.RequestException:
        raise ApiError("Could not reach the job search service. Please try again.", 502, "jobs_unreachable")
    if resp.status_code in (401, 403):
        raise ApiError("The job search service rejected the API key. Check ADZUNA_APP_ID / ADZUNA_APP_KEY.", 502, "jobs_auth")
    if resp.status_code == 429:
        raise ApiError("Job search limit reached for now. Please try again later.", 429, "jobs_rate_limited")
    if resp.status_code != 200:
        raise ApiError("The job search service returned an error. Please try again.", 502, "jobs_error")

    data = resp.json()
    expires = now + timedelta(minutes=config["JOBS_CACHE_MINUTES"])
    db.job_cache.replace_one({"_id": key}, {"_id": key, "data": data, "expires_at": expires}, upsert=True)
    return data


def score_jobs(raw: dict, extractor, my_skills: list[str], country: str, fresher: bool = False) -> list[dict]:
    """Normalise listings and compute how well each one matches the student's skills."""
    have = {s.lower() for s in my_skills}
    cur = CURRENCY.get(country, "")
    jobs = []
    for r in raw.get("results", []):
        title = _clean(r.get("title"))
        description = _clean(r.get("description"))
        job_skills = extractor.extract_names(f"{title}. {description}")
        matching = [s for s in job_skills if s.lower() in have]
        missing = [s for s in job_skills if s.lower() not in have]
        match = round(100 * len(matching) / len(job_skills)) if job_skills else None
        smin, smax = r.get("salary_min"), r.get("salary_max")
        salary = None
        if smin or smax:
            lo, hi = int(smin or smax), int(smax or smin)
            salary = f"{cur}{lo:,}" if lo == hi else f"{cur}{lo:,} - {cur}{hi:,}"
            if r.get("salary_is_predicted") in ("1", 1, True):
                salary += " (estimated)"
        jobs.append({
            "id": str(r.get("id")),
            "title": title,
            "company": (r.get("company") or {}).get("display_name") or "Company not listed",
            "location": (r.get("location") or {}).get("display_name") or "",
            "description": description[:400],
            "salary": salary,
            "contract": r.get("contract_time") or r.get("contract_type"),
            "category": (r.get("category") or {}).get("label"),
            "posted": r.get("created"),
            "url": r.get("redirect_url"),
            "skills": job_skills,
            "matching_skills": matching,
            "missing_skills": missing,
            "match": match,
            "fresher_friendly": is_fresher_friendly(title, description),
        })
    # Fresher mode: fresher-friendly listings first. Then best skill match; no detectable skills last.
    jobs.sort(key=lambda j: (fresher and not j["fresher_friendly"], j["match"] is None, -(j["match"] or 0)))
    return jobs
