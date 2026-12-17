"""Faculty (teaching) resume evaluation for engineering colleges.

Industry resumes are judged on skills and projects; faculty resumes are judged on what
colleges and AICTE norms look for:

  * qualifications  - Ph.D. (completed / pursuing), M.Tech/M.E., NET/SET/GATE
  * publications    - journal papers (and whether they are SCI/Scopus/WoS/UGC-CARE indexed),
                      conference papers, books / chapters
  * teaching        - years of teaching experience, subjects taught
  * research        - patents, funded projects, Ph.D. scholars guided
  * development     - FDPs / workshops, NPTEL certifications, professional memberships
  * profile         - ORCID / Google Scholar / Scopus IDs, contact details

The result also shows eligibility for Assistant Professor, Associate Professor and Professor
using the thresholds in app/data/academic_norms.json, and a roadmap to the next cadre.
"""
import json
import math
import re
from pathlib import Path

NORMS = json.loads((Path(__file__).resolve().parent.parent / "data" / "academic_norms.json").read_text(encoding="utf-8"))

FACULTY_TITLE_RE = re.compile(
    r"\b(assistant\s+professor|associate\s+professor|asst\.?\s*prof(?:essor)?|assoc\.?\s*prof(?:essor)?|professor"
    r"|lecturer|senior\s+lecturer|head\s+of\s+(?:the\s+)?department|\bHOD\b|\bdean\b|principal|academic\s+coordinator)\b",
    re.I,
)
STUDENT_ROLE_RE = re.compile(r"\b(teaching\s+assistant|student|intern)\b", re.I)
TEACHING_YEARS_RE = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*years?\s+(?:of\s+)?(?:teaching|academic|teaching\s+and\s+research)", re.I)
EXAM_RE = re.compile(r"\b(UGC[- ]?NET|CSIR[- ]?NET|NET|SET|SLET|TS[- ]?SET|AP[- ]?SET|KSET|GATE)\b(?:\s*\(?\s*(?:qualified|cleared|\d{4}))?")
PHD_RE = re.compile(r"\bph\.?\s?d\.?\b|doctor\s+of\s+philosophy", re.I)
PHD_ONGOING_RE = re.compile(r"(pursuing|ongoing|thesis\s+submitted|submitted|registered|in\s+progress|pre[- ]?ph\.?d|course\s?work)", re.I)
PG_RE = re.compile(r"\b(m\.?\s?tech|m\.?\s?e\.?(?=\s|$|,|\()|m\.?\s?sc|mca|mba|master\s+of)\b", re.I)

ENTRY_START_RE = re.compile(r"^\s*(?:\[\d+\]|\(\d+\)|\d{1,3}[.)]\s|[•●▪◦‣\-–*►➢])")
JOURNAL_RE = re.compile(r"journal|transactions|\bj\.\s|\bvol(?:ume)?\.?\s*\d|\bissue\b|\bno\.\s*\d|\bpp\.?\s*\d|\bissn\b|\bdoi\b|letters\b", re.I)
CONFERENCE_RE = re.compile(r"conference|proceedings|symposium|\bconf\.|presented\s+(?:a\s+)?paper|\bICC|\bseminar\b", re.I)
BOOK_RE = re.compile(r"book\s+chapter|\bchapter\b|\bisbn\b|\bbook\b|text\s?book", re.I)
PATENT_RE = re.compile(r"\bpatent", re.I)
INDEX_PATTERNS = {
    "SCI/SCIE": re.compile(r"\bSCIE?\b|science\s+citation\s+index", re.I),
    "Web of Science": re.compile(r"web\s+of\s+science|\bWoS\b", re.I),
    "Scopus": re.compile(r"scopus", re.I),
    "UGC-CARE": re.compile(r"UGC[- ]?CARE|UGC\s+approved|UGC\s+listed", re.I),
}
PUBLISHER_PATTERNS = {
    "IEEE": re.compile(r"\bIEEE\b"), "Springer": re.compile(r"springer", re.I), "Elsevier": re.compile(r"elsevier", re.I),
    "Wiley": re.compile(r"wiley", re.I), "Taylor & Francis": re.compile(r"taylor\s*(?:&|and)\s*francis", re.I),
    "ACM": re.compile(r"\bACM\b"),
}
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
MEMBERSHIP_RE = re.compile(r"\b(IEEE|ISTE|IETE|IEI|CSI|IAENG|ACM|ISOI|IACSIT|SAE|ICI|ISHRAE|ASCE|IGS)\b")
NPTEL_RE = re.compile(r"\bNPTEL\b|\bSWAYAM\b", re.I)
PHD_GUIDED_RE = re.compile(r"(\d+)\s*(?:ph\.?\s?d\.?\s*)?(?:research\s+)?(?:scholars?\s+)?(?:guided|awarded|completed|produced)", re.I)
PHD_GUIDING_RE = re.compile(r"(\d+)\s*(?:ph\.?\s?d\.?\s*)?(?:research\s+)?(?:scholars?\s+)?(?:pursuing|ongoing|guiding|under\s+guidance)", re.I)


# ----------------------------------------------------------------------
# Detection
# ----------------------------------------------------------------------
def is_academic_profile(text: str, sections: dict, parsed: dict) -> bool:
    """True when the resume belongs to a teacher / faculty member rather than a student or industry candidate."""
    exp_text = " ".join(f"{e['title']} {e.get('subtitle', '')}" for e in parsed.get("experience", []))
    title_in_exp = bool(FACULTY_TITLE_RE.search(exp_text)) and not STUDENT_ROLE_RE.search(exp_text)
    title_anywhere = bool(FACULTY_TITLE_RE.search(sections.get("header", "") + " " + (sections.get("summary") or "")))
    signals = 0
    signals += 3 if title_in_exp else (2 if title_anywhere else 0)
    signals += 1 if TEACHING_YEARS_RE.search(text) else 0
    signals += 1 if sections.get("publications") or sections.get("conferences") else 0
    signals += 1 if sections.get("fdp") else 0
    signals += 1 if sections.get("subjects_taught") else 0
    signals += 1 if PHD_RE.search(text) else 0
    return (signals >= 3 and (title_in_exp or title_anywhere)) or signals >= 5


def detect_branch(text: str, parsed: dict) -> dict | None:
    """Engineering branch / department; the education section and job titles weigh more than the rest."""
    edu = " ".join(f"{e.get('degree') or ''} {e.get('field') or ''} {e.get('raw') or ''}" for e in parsed.get("education", []))
    titles = " ".join(f"{e['title']} {e.get('subtitle', '')}" for e in parsed.get("experience", []))
    best, best_score = None, 0
    for b in NORMS["branches"]:
        score = 0
        for p in b["patterns"]:
            rx = re.compile(p, re.I)
            score += 3 * len(rx.findall(edu)) + 3 * len(rx.findall(titles)) + len(rx.findall(text))
        if score > best_score:
            best, best_score = b, score
    return {"code": best["code"], "name": best["name"]} if best else None


# ----------------------------------------------------------------------
# Extraction
# ----------------------------------------------------------------------
def _entries(block: str) -> list[str]:
    """Split a list section into entries; wrapped lines are joined to the previous entry."""
    entries = []
    lines = [l.strip() for l in (block or "").splitlines() if l.strip()]
    # When the section is numbered / bulleted, only those markers start a new entry.
    marked = sum(1 for l in lines if ENTRY_START_RE.match(l)) >= 2
    for line in lines:
        starts_new = bool(ENTRY_START_RE.match(line)) or not entries
        if not starts_new and not marked:
            prev = entries[-1]
            # A complete-looking previous entry (ends with '.', ')' or a year) followed by a
            # capitalised line starts a new entry; anything else is a wrapped continuation line.
            complete = bool(re.search(r"(?:[.)]|\b(?:19|20)\d{2})\s*$", prev))
            starts_new = complete and (line[:1].isupper() or line[:1].isdigit() or line[:1] in "\"'“")
        clean = ENTRY_START_RE.sub("", line).strip()
        if starts_new:
            entries.append(clean)
        else:
            entries[-1] = f"{entries[-1]} {clean}".strip()
    return [e[:500] for e in entries if len(e) > 8]


def _classify(entry: str, default: str) -> str:
    if PATENT_RE.search(entry):
        return "patent"
    if BOOK_RE.search(entry) and not JOURNAL_RE.search(entry):
        return "book"
    if CONFERENCE_RE.search(entry):
        return "conference"
    if JOURNAL_RE.search(entry):
        return "journal"
    return default


def _publication(entry: str, kind: str) -> dict:
    indexing = [k for k, rx in INDEX_PATTERNS.items() if rx.search(entry)]
    publisher = [k for k, rx in PUBLISHER_PATTERNS.items() if rx.search(entry)]
    years = [int(y) for y in YEAR_RE.findall(entry)]
    return {"text": entry, "type": kind, "indexing": indexing, "publishers": publisher,
            "indexed": bool(indexing), "year": max(years) if years else None}


def extract_publications(sections: dict, text: str) -> list[dict]:
    pubs = []
    for key, default in (("publications", "journal"), ("conferences", "conference"), ("books", "book"), ("patents", "patent")):
        for e in _entries(sections.get(key, "")):
            pubs.append(_publication(e, _classify(e, default)))
    if not any(p["type"] in ("journal", "conference") for p in pubs):
        # No publications heading: look for citation-like lines anywhere in the resume.
        for line in text.splitlines():
            line = ENTRY_START_RE.sub("", line).strip()
            if len(line) > 40 and YEAR_RE.search(line) and (JOURNAL_RE.search(line) or CONFERENCE_RE.search(line)):
                kind = _classify(line, "journal")
                if kind in ("journal", "conference"):
                    pubs.append(_publication(line, kind))
    # De-duplicate (same paper listed twice).
    seen, unique = set(), []
    for p in pubs:
        key = re.sub(r"\W+", "", p["text"].lower())[:80]
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def extract_profile(text: str, sections: dict, parsed: dict) -> dict:
    # Experience split into teaching vs industry.
    teaching_months = industry_months = 0
    teaching_roles = []
    for e in parsed.get("experience", []):
        head = f"{e['title']} {e.get('subtitle', '')}"
        if FACULTY_TITLE_RE.search(head) and not STUDENT_ROLE_RE.search(head):
            teaching_months += e.get("months") or 0
            teaching_roles.append({"title": e["title"], "subtitle": e.get("subtitle", ""), "duration": e.get("duration"), "months": e.get("months")})
        else:
            industry_months += e.get("months") or 0
    stated = [float(y) for y in TEACHING_YEARS_RE.findall(text)]
    teaching_years = round(max([teaching_months / 12] + stated), 1)

    edu = parsed.get("education", [])
    edu_text = " ".join(e.get("raw") or "" for e in edu) or sections.get("education", "")
    phd_line = next((l for l in (sections.get("education", "") + "\n" + text).splitlines() if PHD_RE.search(l)), "")
    phd_status = None
    if phd_line:
        phd_status = "pursuing" if PHD_ONGOING_RE.search(phd_line) else "completed"
    has_pg = bool(PG_RE.search(edu_text)) or any((e.get("level") or 0) >= 4 for e in edu)
    exams = sorted({re.sub(r"\s+", " ", m.group(1)).upper() for m in EXAM_RE.finditer(text)})

    fdp_items = _entries(sections.get("fdp", ""))
    nptel = len(NPTEL_RE.findall(" ".join([sections.get("certifications", ""), sections.get("fdp", "")])))
    memberships = sorted(set(MEMBERSHIP_RE.findall(sections.get("memberships", "") or "")))
    if not memberships:
        memberships = sorted(set(m for m in MEMBERSHIP_RE.findall(text) if re.search(rf"(member|membership|life\s+member)[^\n]{{0,40}}{m}|{m}[^\n]{{0,40}}member", text, re.I)))
    guidance = sections.get("phd_guidance", "")
    guided = sum(int(n) for n in PHD_GUIDED_RE.findall(guidance))
    guiding = sum(int(n) for n in PHD_GUIDING_RE.findall(guidance))
    subjects = [s.strip(" .") for part in _entries(sections.get("subjects_taught", "")) for s in re.split(r"[,;|]", part) if len(s.strip()) > 2]
    interests = [s.strip(" .") for part in _entries(sections.get("research_interests", "")) for s in re.split(r"[,;|]", part) if len(s.strip()) > 2]
    links = parsed.get("links", [])
    return {
        "teaching_years": teaching_years,
        "industry_years": round(industry_months / 12, 1),
        "teaching_roles": teaching_roles,
        "phd_status": phd_status,
        "has_pg": has_pg,
        "exams": exams,
        "fdps": fdp_items,
        "nptel_certifications": nptel,
        "memberships": memberships,
        "phd_guided": guided,
        "phd_guiding": guiding,
        "research_projects": _entries(sections.get("research_projects", "")),
        "administration": _entries(sections.get("administration", "")),
        "subjects_taught": subjects[:30],
        "research_interests": interests[:20],
        "research_ids": {
            "orcid": any("orcid.org" in l for l in links),
            "google_scholar": any("scholar.google" in l for l in links),
            "scopus": any("scopus.com" in l for l in links) or bool(re.search(r"scopus\s+(?:author\s+)?id", text, re.I)),
            "researchgate": any("researchgate" in l for l in links),
            "vidwan": any("vidwan" in l for l in links) or bool(re.search(r"vidwan", text, re.I)),
        },
    }


# ----------------------------------------------------------------------
# Scoring, eligibility and roadmap
# ----------------------------------------------------------------------
WEIGHTS = {"qualifications": 25, "publications": 30, "teaching": 15, "research": 10, "development": 10, "profile": 10}


# Points per journal paper by its best indexing; conference / book points per item.
# SCI/SCIE and Web of Science papers count most, then Scopus, then UGC-CARE, then other journals.
PAPER_POINTS = {"sci": 5, "scopus": 4, "ugc": 3, "other": 2}
CONF_POINTS, BOOK_POINTS = 1, 1.5
PUB_SCALE = 45  # publications score = 30 * (1 - e^(-points / PUB_SCALE)): more papers keep adding, with diminishing returns

# "Published 50 papers in SCI journals", "35+ Scopus indexed publications", "60 journal papers" ...
CLAIM_INDEXED_RE = re.compile(
    r"(\d{1,3})\s*\+?\s*(?:research\s+)?(?:papers?|publications?|articles?)?\s*(?:published\s+)?(?:in\s+)?(?:reputed\s+|international\s+)?"
    r"(SCIE?|Web\s+of\s+Science|WoS|Scopus|UGC[- ]?CARE)[\s-]*(?:indexed\s+|listed\s+)?(?:journals?|papers?|publications?|articles?)",
    re.I,
)
CLAIM_TOTAL_RE = re.compile(
    r"(\d{1,3})\s*\+?\s*(?:research\s+)?(?:papers?|publications?|articles?)\s+(?:published\s+)?in\s+(?:reputed\s+|peer[- ]reviewed\s+)?"
    r"(?:international\s+|national\s+)?(?:and\s+national\s+)?journals?"
    r"|(\d{1,3})\s*\+?\s*(?:international\s+|national\s+|peer[- ]reviewed\s+|reputed\s+)?journal\s+(?:papers?|publications?|articles?)",
    re.I,
)


def _index_class(p: dict) -> str:
    idx = p["indexing"]
    if "SCI/SCIE" in idx or "Web of Science" in idx:
        return "sci"
    if "Scopus" in idx:
        return "scopus"
    if "UGC-CARE" in idx:
        return "ugc"
    return "other"


def extract_claims(text: str) -> dict:
    """Paper totals a resume states in words (largest number for each kind)."""
    claims = {"sci": 0, "scopus": 0, "ugc": 0, "journals": 0}
    for n, kind in CLAIM_INDEXED_RE.findall(text):
        k = kind.lower()
        key = "scopus" if "scopus" in k else "ugc" if "ugc" in k else "sci"
        claims[key] = max(claims[key], int(n))
    for a, b in CLAIM_TOTAL_RE.findall(text):
        claims["journals"] = max(claims["journals"], int(a or b))
    return claims


def research_tier(counts: dict) -> dict:
    sci, idx, j = counts["journals_sci"], counts["journals_indexed"], counts["journals"]
    if sci >= 20 or idx >= 30:
        return {"level": "Outstanding", "description": "An exceptional, sustained publication record in indexed journals."}
    if sci >= 8 or idx >= 15:
        return {"level": "Strong", "description": "A strong record of indexed journal publications."}
    if idx >= 5:
        return {"level": "Active", "description": "An active researcher with several indexed journal papers."}
    if j:
        return {"level": "Emerging", "description": "Early-stage publication record; focus on indexed journals."}
    return {"level": "Not yet started", "description": "No journal papers found yet."}


def _counts(pubs: list[dict], claims: dict | None = None) -> dict:
    j = [p for p in pubs if p["type"] == "journal"]
    classes = [_index_class(p) for p in j]
    listed = {"sci": classes.count("sci"), "scopus": classes.count("scopus"), "ugc": classes.count("ugc"), "other": classes.count("other")}
    points = sum(PAPER_POINTS[c] for c in classes)
    stated = None
    claims = claims or {}
    # If the resume states more indexed papers than it lists, count the unlisted ones as well.
    extra = {k: max(0, claims.get(k, 0) - listed[k]) for k in ("sci", "scopus", "ugc")}
    extra_other = max(0, claims.get("journals", 0) - len(j) - sum(extra.values()))
    if any(extra.values()) or extra_other:
        stated = {"sci": claims.get("sci", 0), "scopus": claims.get("scopus", 0), "ugc": claims.get("ugc", 0),
                  "journals": claims.get("journals", 0), "listed_journals": len(j)}
        points += sum(PAPER_POINTS[k] * v for k, v in extra.items()) + PAPER_POINTS["other"] * extra_other
    sci_total = listed["sci"] + extra["sci"]
    indexed_total = sum(1 for c in classes if c != "other") + sum(extra.values())
    journals_total = len(j) + sum(extra.values()) + extra_other
    conferences = sum(1 for p in pubs if p["type"] == "conference")
    books = sum(1 for p in pubs if p["type"] == "book")
    points += conferences * CONF_POINTS + books * BOOK_POINTS
    return {
        "journals": journals_total,
        "journals_indexed": indexed_total,
        "journals_sci": sci_total,
        "journals_by_class": {"SCI/SCIE/WoS": sci_total, "Scopus": listed["scopus"] + extra["scopus"],
                              "UGC-CARE": listed["ugc"] + extra["ugc"], "Not indexed": listed["other"] + extra_other},
        "stated": stated,
        "publication_points": round(points, 1),
        "conferences": conferences,
        "books": books,
        "patents": sum(1 for p in pubs if p["type"] == "patent"),
        "by_index": {k: sum(1 for p in j if k in p["indexing"]) for k in INDEX_PATTERNS},
        "by_year": {str(y): sum(1 for p in pubs if p["year"] == y and p["type"] in ("journal", "conference"))
                    for y in sorted({p["year"] for p in pubs if p["year"]})},
    }


def score_academic(parsed: dict, prof: dict, counts: dict) -> dict:
    b, suggestions = {}, []
    q = (15 if prof["phd_status"] == "completed" else 8 if prof["phd_status"] == "pursuing" else 0)
    q += 7 if prof["has_pg"] else 0
    q += 3 if prof["exams"] else 0
    b["qualifications"] = min(25, q)

    b["publications"] = 30 * (1 - math.exp(-counts["publication_points"] / PUB_SCALE))
    b["teaching"] = min(15, prof["teaching_years"] * 1.5)
    r = counts["patents"] * 2.5 + len(prof["research_projects"]) * 3 + prof["phd_guided"] * 3 + prof["phd_guiding"] * 1
    b["research"] = min(10, r)
    d = min(6, len(prof["fdps"])) + prof["nptel_certifications"] + len(prof["memberships"])
    b["development"] = min(10, d)
    ids = prof["research_ids"]
    pr = (2 if parsed.get("email") else 0) + (1 if parsed.get("phone") else 0)
    pr += min(3, sum(1 for k in ("orcid", "google_scholar", "scopus", "vidwan") if ids[k]) * 1.5)
    pr += 2 if prof["subjects_taught"] else 0
    pr += 2 if prof["research_interests"] else 0
    b["profile"] = min(10, pr)

    # --- suggestions ---------------------------------------------------
    if prof["phd_status"] is None:
        suggestions.append(("Qualifications", "high", "No Ph.D. found. A Ph.D. is mandatory for Associate Professor and Professor; if you are pursuing one, state the university, registration year and status."))
    elif prof["phd_status"] == "pursuing":
        suggestions.append(("Qualifications", "medium", "Ph.D. is in progress. Mention the expected completion date and thesis title."))
    if not prof["has_pg"]:
        suggestions.append(("Qualifications", "high", "List your Master's degree (M.Tech/M.E.) with specialisation, university, year and percentage/CGPA. It is the minimum qualification for Assistant Professor."))
    if not prof["exams"]:
        suggestions.append(("Qualifications", "low", "If you have qualified UGC-NET, SET or GATE, add it with the year."))
    if counts["journals"] == 0:
        suggestions.append(("Publications", "high", "No journal papers were detected. Add a 'Journal Publications' section listing each paper in citation format: authors, title, journal, volume/issue, pages, year, DOI."))
    elif counts["journals_indexed"] < counts["journals"]:
        suggestions.append(("Publications", "high", f"Only {counts['journals_indexed']} of {counts['journals']} journal papers show their indexing. Mark each as SCI/SCIE, Scopus, Web of Science or UGC-CARE; colleges and AICTE count indexed papers."))
    if counts["stated"] and counts["stated"]["listed_journals"] < counts["journals"]:
        suggestions.append(("Publications", "medium", f"You state {counts['journals']} journal papers but list {counts['stated']['listed_journals']}. Add a full numbered list (authors, title, journal, volume, year, DOI, indexing) so committees can verify every paper."))
    if counts["journals"] and counts["journals_indexed"] < 6:
        suggestions.append(("Publications", "medium", "Target Scopus / UGC-CARE indexed journals in your branch; check a journal on the UGC-CARE list or Scopus sources before submitting."))
    if prof["teaching_years"] == 0:
        suggestions.append(("Teaching", "high", "Teaching experience was not detected. List each post as 'Assistant Professor, Department of <branch>, <College>, <from> - <to>'."))
    if not prof["subjects_taught"]:
        suggestions.append(("Teaching", "medium", "Add a 'Subjects Taught' section (UG and PG courses) so committees can match you to the department's needs."))
    if counts["patents"] == 0 and not prof["research_projects"]:
        suggestions.append(("Research", "medium", "Patents (published/granted) and funded projects (AICTE, DST, ANRF/SERB) carry weight for promotion; add any you have."))
    if len(prof["fdps"]) < 3:
        suggestions.append(("Development", "medium", "List FDPs / STTPs / workshops attended (title, organiser, dates). AICTE ATAL FDPs and NPTEL certifications count."))
    if not prof["memberships"]:
        suggestions.append(("Development", "low", "Add professional memberships such as IEEE, ISTE, IETE, IEI or CSI with membership numbers."))
    if not any(ids[k] for k in ("orcid", "google_scholar", "scopus")):
        suggestions.append(("Profile", "high", "Add your ORCID iD, Google Scholar and Scopus Author ID links at the top so your publications can be verified."))
    if not prof["research_interests"]:
        suggestions.append(("Profile", "low", "Add 'Research Interests' (3-5 focused areas in your branch)."))

    order = {"high": 0, "medium": 1, "low": 2}
    suggestions.sort(key=lambda s: order[s[1]])
    breakdown = {k: round(v, 1) for k, v in b.items()}
    total = round(sum(breakdown.values()))
    grade = "Excellent" if total >= 80 else "Good" if total >= 60 else "Average" if total >= 40 else "Needs Improvement"
    return {
        "total": total,
        "grade": grade,
        "breakdown": [{"category": k, "score": breakdown[k], "max": WEIGHTS[k]} for k in WEIGHTS],
        "suggestions": [{"category": c, "priority": pr_, "text": t} for c, pr_, t in suggestions],
        "stats": {"word_count": parsed.get("word_count", 0)},
        "stats_display": [
            ["Journal papers", counts["journals"]],
            ["SCI / WoS", counts["journals_sci"]],
            ["Indexed (all)", counts["journals_indexed"]],
            ["Teaching years", prof["teaching_years"]],
        ],
    }


def cadre_eligibility(prof: dict, counts: dict, branch: dict | None) -> list[dict]:
    dept = f" - {branch['code']}" if branch else ""
    results = []
    for c in NORMS["cadres"]:
        req = c["requirements"]
        checks = []
        if req["pg_degree"]:
            checks.append(("Master's degree (M.Tech/M.E.)", "Yes", "Yes" if prof["has_pg"] else "Not found", prof["has_pg"]))
        if req["phd"]:
            done = prof["phd_status"] == "completed"
            checks.append(("Ph.D. awarded", "Yes", {"completed": "Yes", "pursuing": "Pursuing"}.get(prof["phd_status"], "No"), done))
        if req["teaching_years"]:
            checks.append(("Teaching / research experience", f"{req['teaching_years']}+ years", f"{prof['teaching_years']} years", prof["teaching_years"] >= req["teaching_years"]))
        if req["journals_total"]:
            checks.append(("Journal papers", f"{req['journals_total']}+", str(counts["journals"]), counts["journals"] >= req["journals_total"]))
        if req["journals_indexed"]:
            checks.append(("Indexed journal papers (SCI/Scopus/UGC-CARE)", f"{req['journals_indexed']}+", str(counts["journals_indexed"]), counts["journals_indexed"] >= req["journals_indexed"]))
        if req["phd_guided"]:
            checks.append(("Ph.D. scholars guided", f"{req['phd_guided']}+", str(prof["phd_guided"]), prof["phd_guided"] >= req["phd_guided"]))
        met = [x for x in checks if x[3]]
        pct = round(100 * len(met) / len(checks), 1) if checks else 100.0
        missing = [x for x in checks if not x[3]]
        explanation = (
            f"You meet all {len(checks)} criteria for {c['title']}." if not missing else
            f"You meet {len(met)} of {len(checks)} criteria. Still needed: " + "; ".join(f"{m[0]} ({m[2]} of {m[1]})" for m in missing) + "."
        )
        results.append({
            "role_id": c["slug"], "slug": c["slug"], "title": f"{c['title']}{dept}", "cadre": c["title"],
            "category": "Academic", "eligible": not missing,
            "match_percentage": pct, "skill_coverage": pct, "semantic_similarity": pct,
            "criteria": [{"label": l, "required": r, "actual": a, "met": m} for l, r, a, m in checks],
            "matching_skills": [x[0] for x in met],
            "missing_skills": [{"name": f"{x[0]}: need {x[1]}, have {x[2]}", "importance": "core"} for x in missing],
            "explanation": explanation, "notes": c["notes"],
        })
    return results


def build_academic_roadmap(prof: dict, counts: dict, cadres: list[dict]) -> dict:
    """Steps to reach the next cadre, in the same shape as the industry learning plan."""
    res = NORMS["resources"]
    current = next((c for c in reversed(cadres) if c["eligible"]), None)
    target = next((c for c in cadres if not c["eligible"]), None)
    target_req = next((n["requirements"] for n in NORMS["cadres"] if target and n["slug"] == target["slug"]), {})
    core, important, nice = [], [], []

    def item(skill, priority, weeks, topics, resources, practice):
        return {"skill": skill, "priority": priority, "weeks": weeks, "topics": topics, "resources": resources, "practice": practice}

    if target:
        if target_req.get("phd") and prof["phd_status"] != "completed":
            core.append(item("Complete your Ph.D.", "core", 52 if prof["phd_status"] == "pursuing" else 156,
                             ["Register with a recognised university / QIP scheme", "Complete course work and publish from your research", "Thesis submission and viva"],
                             res["research"][:1], "Publish at least 2 indexed journal papers from your Ph.D. work."))
        need_idx = max(0, target_req.get("journals_indexed", 0) - counts["journals_indexed"])
        need_tot = max(0, target_req.get("journals_total", 0) - counts["journals"])
        if need_idx or need_tot:
            n = max(need_idx, need_tot)
            core.append(item(f"Publish {n} more journal paper{'s' if n != 1 else ''} ({need_idx} indexed)", "core", 12 * max(1, n),
                             ["Pick a focused problem in your research area", "Choose a Scopus / UGC-CARE indexed journal in your branch", "Avoid predatory journals: verify on the UGC-CARE list"],
                             res["journals"], "Write one paper per term from your projects or student work."))
        if target_req.get("teaching_years", 0) > prof["teaching_years"]:
            gap = round(target_req["teaching_years"] - prof["teaching_years"], 1)
            core.append(item(f"Gain {gap} more years of teaching experience", "core", int(gap * 52),
                             ["Teach core and elective courses in your branch", "Take on lab and project coordination"], [], "Keep appointment and relieving letters for every post."))
        if target_req.get("phd_guided", 0) > prof["phd_guided"]:
            core.append(item("Guide Ph.D. scholars", "core", 156, ["Become a recognised research supervisor at your university", "Take on scholars in your area"], res["research"][:1],
                             "Co-guide with a senior professor to start."))
    if not any(prof["research_ids"][k] for k in ("orcid", "google_scholar", "scopus")):
        important.append(item("Create ORCID, Google Scholar and Vidwan profiles", "important", 1,
                              ["Link all your publications", "Add the profile links to your resume"], res["profiles"], "Update them after every new paper."))
    if len(prof["fdps"]) < 5 or prof["nptel_certifications"] < 2:
        important.append(item("Attend FDPs and earn NPTEL certifications", "important", 8,
                              ["AICTE ATAL FDPs in your specialisation", "NPTEL courses for subjects you teach (Elite/Gold grade)"], res["development"], "Aim for 2 FDPs and 1 NPTEL certificate per year."))
    if counts["patents"] == 0:
        nice.append(item("File a patent", "nice", 12, ["Identify a novel idea from your research or student projects", "Prior-art search and drafting", "File through your institution's IPR cell"],
                         res["research"][1:2], "Start with a design patent or a published utility patent application."))
    if not prof["research_projects"]:
        nice.append(item("Apply for a funded research project", "nice", 16, ["AICTE (RPS/MODROBS), DST and ANRF/SERB schemes", "Write a focused proposal with your department"],
                         res["research"][2:3], "Apply as Co-PI with a senior colleague first."))
    if not prof["memberships"]:
        nice.append(item("Join professional bodies", "nice", 1, ["IEEE / ISTE / IETE / IEI / CSI membership for your branch"], [], "Volunteer for a student chapter in your college."))

    phases, week = [], 0
    for key, title, desc, items in (
        ("core", "Phase 1 - Requirements for the next cadre", "What the next cadre's norms require that is still missing.", core),
        ("important", "Phase 2 - Profile and professional development", "Makes your record visible and verifiable.", important),
        ("nice", "Phase 3 - Research distinctions", "Strengthens promotion and recruitment applications.", nice),
    ):
        if not items:
            continue
        for it in items:
            it["start_week"], it["end_week"] = week + 1, week + it["weeks"]
            week += it["weeks"]
        phases.append({"key": key, "title": title, "description": desc, "items": items})
    return {
        "target_role": target["cadre"] if target else (current["cadre"] if current else "Faculty"),
        "current_cadre": current["cadre"] if current else None,
        "total_weeks": week,
        "phases": phases,
        "recommended_topics": [t for p in phases for i in p["items"] for t in i["topics"][:1]][:10],
    }


def analyze_academic(text: str, sections: dict, parsed: dict) -> dict:
    branch = detect_branch(text, parsed)
    pubs = extract_publications(sections, text)
    prof = extract_profile(text, sections, parsed)
    counts = _counts(pubs, extract_claims(text))
    cadres = cadre_eligibility(prof, counts, branch)
    return {
        "branch": branch,
        "profile": prof,
        "publications": pubs,
        "counts": counts,
        "research_tier": research_tier(counts),
        "cadres": cadres,
        "score": score_academic(parsed, prof, counts),
        "roadmap": build_academic_roadmap(prof, counts, cadres),
        "norms_note": NORMS["_note"],
    }
