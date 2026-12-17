"""Structured information extraction from resume text.

Pipeline:
  1. Split the text into sections using heading detection (EDUCATION, PROJECTS, ...).
  2. Contact details via regular expressions.
  3. Candidate name via spaCy PERSON entities in the header, with a heuristic fallback.
  4. Section bodies are segmented into entries (projects, internships, jobs, ...).
  5. Education entries are enriched with degree, institution, year and grade.
"""
import re
from datetime import datetime

from . import nlp_models

# Canonical section -> heading variants (matched case-insensitively on a short line).
SECTION_HEADINGS = {
    "summary": ["summary", "profile", "objective", "career objective", "professional summary", "about me", "profile summary"],
    "education": ["education", "academic details", "academics", "educational qualification", "educational qualifications", "academic background", "qualifications"],
    "skills": ["skills", "technical skills", "key skills", "skill set", "core competencies", "technologies", "technical proficiency", "tools and technologies", "skills & tools", "soft skills"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "project work", "major projects"],
    "internships": ["internships", "internship", "internship experience", "industrial training", "training"],
    "experience": ["experience", "work experience", "professional experience", "employment history", "work history", "employment",
                   "teaching experience", "academic experience", "teaching & research experience", "teaching and research experience",
                   "industry experience", "professional and teaching experience"],
    # --- Faculty / academic resumes ---
    "publications": ["publications", "journal publications", "research publications", "papers published", "list of publications",
                     "publications in journals", "international journals", "national journals", "journal papers", "research papers",
                     "papers published in journals", "publication details"],
    "conferences": ["conference publications", "conferences", "papers presented", "conference papers", "papers presented in conferences",
                    "international conferences", "national conferences"],
    "patents": ["patents", "patents filed", "patents published", "ipr", "intellectual property"],
    "books": ["books", "books published", "book chapters", "books and book chapters"],
    "fdp": ["fdp", "fdps attended", "faculty development programmes", "faculty development programs", "workshops attended",
            "workshops", "seminars attended", "workshops and seminars", "workshops fdps attended", "fdps workshops attended",
            "workshops fdps", "fdps workshops", "fdp sttp attended", "fdps sttps attended", "workshops & fdps attended",
            "trainings attended", "sttp", "sttps attended", "programmes attended", "fdp workshops seminars attended"],
    "research_projects": ["research projects", "funded projects", "sponsored projects", "research grants", "consultancy", "research and consultancy"],
    "phd_guidance": ["phd guidance", "research guidance", "ph.d guidance", "ph.d. guidance", "research scholars"],
    "memberships": ["memberships", "professional memberships", "professional bodies", "membership in professional bodies", "professional affiliations"],
    "subjects_taught": ["subjects taught", "subjects handled", "courses taught", "courses handled", "teaching interests", "subjects"],
    "research_interests": ["research interests", "areas of interest", "research areas", "area of specialization", "specialization"],
    "administration": ["administrative responsibilities", "administrative experience", "administrative roles", "responsibilities held"],
    "certifications": ["certifications", "certification", "certificates", "courses", "courses & certifications", "certifications & courses", "licenses & certifications", "online courses"],
    "achievements": ["achievements", "awards", "honors", "accomplishments", "awards & achievements", "extracurricular activities", "extra-curricular activities", "activities", "positions of responsibility", "leadership"],
    "languages": ["languages", "languages known"],
    "interests": ["interests", "hobbies", "hobbies & interests"],
}
_HEADING_LOOKUP = {v: k for k, vs in SECTION_HEADINGS.items() for v in vs}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{2,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,5}")
URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(linkedin\.com/in/[\w-]+|github\.com/[\w-]+|[\w-]+\.github\.io|leetcode\.com/[\w/-]+"
    r"|orcid\.org/\d{4}-\d{4}-\d{4}-\d{3}[\dX]|scholar\.google\.[a-z.]+/citations\?user=[\w-]+|researchgate\.net/profile/[\w-]+"
    r"|scopus\.com/authid/detail\.uri\?authorId=\d+|vidwan\.inflibnet\.ac\.in/profile/\d+)",
    re.I,
)
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
BULLET_RE = re.compile(r"^\s*[•●▪◦‣\-–*►➢✓]\s*")
DATE_RANGE_RE = re.compile(
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s*)?(19\d\d|20\d\d)\s*(?:-|–|to)\s*"
    r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s*)?(19\d\d|20\d\d|present|current|now|till date)",
    re.I,
)
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}

DEGREE_PATTERNS = [
    (r"\bph\.?\s?d\b|doctor of philosophy", "PhD", 5),
    (r"\bm\.?\s?tech\b|master of technology", "M.Tech", 4),
    (r"\bm\.?\s?e\.?\b(?=\s|$|,)|master of engineering", "M.E.", 4),
    (r"\bm\.?\s?s\.?\b(?=\s|$|,)|\bm\.?sc\b|master of science", "M.Sc / M.S.", 4),
    (r"\bmca\b|master of computer applications", "MCA", 4),
    (r"\bmba\b|master of business administration", "MBA", 4),
    (r"\bb\.?\s?tech\b|bachelor of technology", "B.Tech", 3),
    (r"\bb\.?\s?e\.?\b(?=\s|$|,)|bachelor of engineering", "B.E.", 3),
    (r"\bb\.?\s?sc\b|bachelor of science", "B.Sc", 3),
    (r"\bbca\b|bachelor of computer applications", "BCA", 3),
    (r"\bb\.?\s?com\b|bachelor of commerce", "B.Com", 3),
    (r"\bb\.?\s?a\.?\b(?=\s|$|,)|bachelor of arts", "B.A.", 3),
    (r"\bdiploma\b", "Diploma", 2),
    (r"\b(?:xii|12th|class 12|hsc|higher secondary|senior secondary|intermediate)\b", "Class XII", 1),
    (r"\b(?:x|10th|class 10|ssc|secondary school|matriculation)\b(?!\w)", "Class X", 0),
]
GRADE_RE = re.compile(r"(?:cgpa|gpa|cpi|sgpa)\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)(?:\s*/\s*(\d{1,2}(?:\.\d)?))?|(\d{2}(?:\.\d{1,2})?)\s*%", re.I)


# ----------------------------------------------------------------------
# Sectioning
# ----------------------------------------------------------------------
def _heading_key(line: str):
    cleaned = re.sub(r"[^A-Za-z& -]", "", line).strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned or len(cleaned) > 40 or len(line.split()) > 5:
        return None
    return _HEADING_LOOKUP.get(cleaned)


def split_sections(text: str) -> dict:
    """Return {"header": ..., "<section>": ...} with each section's raw text."""
    sections = {"header": []}
    current = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        # "Skills: Python, Java" -> heading with inline content
        inline = re.match(r"^([A-Za-z &]{3,40})\s*[:|]\s*(.+)$", line)
        key = _heading_key(line)
        if key:
            current = key
            sections.setdefault(current, [])
            continue
        # Sub-lists inside the skills block ("Languages: C, Java") must not switch section.
        if inline and _heading_key(inline.group(1)) and current != "skills":
            current = _heading_key(inline.group(1))
            sections.setdefault(current, []).append(inline.group(2))
            continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v) for k, v in sections.items() if v}


def split_entries(block: str) -> list[dict]:
    """Group the lines of a section into entries: a title line followed by bullet details."""
    entries = []
    for line in block.splitlines():
        line = line.strip()
        if not line:
            continue
        is_bullet = bool(BULLET_RE.match(line))
        content = BULLET_RE.sub("", line).strip()
        starts_lower = content[:1].islower()
        if is_bullet and entries:
            entries[-1]["details"].append(content)
        elif entries and (starts_lower or (not entries[-1]["details"] and not entries[-1]["subtitle"] and len(entries[-1]["title"]) < 140 and _looks_like_subtitle(content))):
            # continuation of the title (e.g. company / date line)
            if starts_lower and entries[-1]["details"]:
                entries[-1]["details"][-1] += " " + content
            else:
                entries[-1]["subtitle"] = (entries[-1].get("subtitle", "") + " " + content).strip()
        else:
            entries.append({"title": content, "subtitle": "", "details": []})
    return entries


def _looks_like_subtitle(line: str) -> bool:
    return bool(DATE_RANGE_RE.search(line) or YEAR_RE.search(line)) and len(line.split()) <= 12


# ----------------------------------------------------------------------
# Field extraction
# ----------------------------------------------------------------------
def extract_contact(text: str) -> dict:
    email = EMAIL_RE.search(text)
    phone = None
    for m in PHONE_RE.finditer(text[:1500]):
        digits = re.sub(r"\D", "", m.group())
        if 10 <= len(digits) <= 13 and not YEAR_RE.fullmatch(m.group().strip()):
            phone = m.group().strip()
            break
    links = sorted({m.group(0) if m.group(0).startswith("http") else m.group(1) for m in URL_RE.finditer(text)})
    return {"email": email.group(0) if email else None, "phone": phone, "links": links}


def extract_name(header: str, full_text: str) -> str | None:
    lines = [l.strip() for l in (header or full_text).splitlines() if l.strip()][:6]
    nlp = nlp_models.get_spacy()
    if nlp is not None:
        doc = nlp("\n".join(lines))
        for ent in doc.ents:
            if ent.label_ == "PERSON" and 1 < len(ent.text.split()) <= 4 and not EMAIL_RE.search(ent.text):
                return ent.text.strip().title() if ent.text.isupper() else ent.text.strip()
    # Heuristic: first line made of 2-4 alphabetic words, not a heading.
    for line in lines:
        words = line.replace(".", " ").split()
        if 2 <= len(words) <= 4 and all(w.isalpha() for w in words) and not _heading_key(line):
            return line.title() if line.isupper() else line
    return None


def extract_education(block: str) -> list[dict]:
    if not block:
        return []
    results = []
    for entry in split_entries(block):
        lines = [l for l in [entry["title"], entry.get("subtitle", ""), *entry["details"]] if l]
        text = " ".join(lines)
        degree, level, degree_line = None, -1, ""
        for pattern, label, lvl in DEGREE_PATTERNS:
            hit = next((l for l in lines if re.search(pattern, l, re.I)), None)
            if hit:
                degree, level, degree_line = label, lvl, hit
                break
        institution = _find_institution(lines)
        field = _find_field(degree_line) if degree_line else None
        years = [int(y) for y in YEAR_RE.findall(text)]
        grade = None
        g = GRADE_RE.search(text)
        if g:
            if g.group(1):
                grade = f"CGPA {g.group(1)}" + (f"/{g.group(2)}" if g.group(2) else "")
            else:
                grade = f"{g.group(3)}%"
        if degree or institution:
            results.append(
                {
                    "degree": degree,
                    "level": level,
                    "field": field,
                    "institution": institution,
                    "year": max(years) if years else None,
                    "grade": grade,
                    "raw": text[:300],
                }
            )
    # Merge consecutive fragments that only had institution or only degree.
    results.sort(key=lambda e: -e["level"])
    return results


_INSTITUTION_WORDS = re.compile(r"\b(University|College|Institute|School|Academy|Vidyalaya|IIT|NIT|IIIT|Polytechnic)\b", re.I)


def _find_institution(lines: list[str]) -> str | None:
    """The '|' / ',' / ' - ' separated segment that names an institution."""
    for line in lines:
        for seg in re.split(r"\s*[|,]\s*|\s+[-–]\s+", line):
            if _INSTITUTION_WORDS.search(seg) and not re.search(r"\b(?:b\.?tech|bachelor|master|mca|bca|class|cgpa)\b", seg, re.I):
                return seg.strip(" .")[:120]
    return None


def _find_field(degree_line: str) -> str | None:
    """'B.Tech in Computer Science, XYZ' -> 'Computer Science'; 'Master of Computer Applications' -> same."""
    head = re.split(r"\s*[|,(]\s*|\s+[-–]\s+(?=[A-Z][a-z])", degree_line)
    for part in head:
        m = re.search(r"\bin\s+([A-Z][A-Za-z&. ]{2,60})$", part) or re.search(r"\bof\s+([A-Z][A-Za-z&. ]{2,60})$", part)
        if m:
            return m.group(1).strip()
    return None


def _entries_with_meta(block: str) -> list[dict]:
    out = []
    for e in split_entries(block):
        combined = " ".join([e["title"], e.get("subtitle", "")])
        dr = DATE_RANGE_RE.search(combined) or DATE_RANGE_RE.search(" ".join(e["details"][:1]))
        out.append(
            {
                "title": re.sub(r"\s*[|,–-]?\s*$", "", e["title"])[:160],
                "subtitle": e.get("subtitle", "")[:160],
                "details": [d[:400] for d in e["details"][:8]],
                "duration": dr.group(0) if dr else None,
                "months": _months_between(dr) if dr else None,
            }
        )
    return out


def _months_between(m) -> int | None:
    try:
        start_m = MONTHS.get((m.group(1) or "jan")[:3].lower(), 1)
        start = datetime(int(m.group(2)), start_m, 1)
        end_raw = m.group(4).lower()
        if end_raw.isdigit():
            end = datetime(int(end_raw), MONTHS.get((m.group(3) or "dec")[:3].lower(), 12), 1)
        else:
            end = datetime.now()
        return max(1, (end.year - start.year) * 12 + end.month - start.month + 1)
    except Exception:
        return None


def extract_list_items(block: str) -> list[str]:
    items = []
    for line in block.splitlines():
        line = BULLET_RE.sub("", line).strip()
        if len(line) > 3:
            items.append(line[:200])
    return items


# ----------------------------------------------------------------------
def parse_resume(text: str) -> dict:
    sections = split_sections(text)
    contact = extract_contact(text)
    name = extract_name(sections.get("header", ""), text)

    experience = _entries_with_meta(sections.get("experience", ""))
    internships = _entries_with_meta(sections.get("internships", ""))
    # Experience entries mentioning "intern" are internships.
    still_exp = []
    for e in experience:
        if re.search(r"\bintern(ship)?\b", e["title"] + " " + e["subtitle"], re.I):
            internships.append(e)
        else:
            still_exp.append(e)
    experience = still_exp

    total_months = sum(e["months"] or 0 for e in experience)

    projects = _entries_with_meta(sections.get("projects", ""))
    words = len(re.findall(r"\w+", text))

    return {
        "name": name,
        "email": contact["email"],
        "phone": contact["phone"],
        "links": contact["links"],
        "summary": sections.get("summary", "")[:800] or None,
        "education": extract_education(sections.get("education", "")),
        "projects": projects,
        "internships": internships,
        "experience": experience,
        "experience_months": total_months,
        "certifications": extract_list_items(sections.get("certifications", "")),
        "achievements": extract_list_items(sections.get("achievements", "")),
        "sections_found": sorted(k for k in sections if k != "header"),
        "word_count": words,
        "_sections": sections,  # raw section text, used internally (not stored)
    }
