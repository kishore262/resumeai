"""End-to-end API tests against a throwaway MongoDB database (resume_analyzer_test).

Run:  python -m pytest -q   (from the backend folder, MongoDB running locally)
"""
import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "database"))

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402

SAMPLES = ROOT / "database" / "sample_resumes"
JDS = ROOT / "database" / "sample_job_descriptions"


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    TestConfig.UPLOAD_DIR = tmp_path_factory.mktemp("uploads")
    app = create_app(TestConfig)
    db = app.extensions["mongo_db"]
    db.client.drop_database(db.name)
    from app.extensions import init_db

    init_db(app)
    import seed

    with app.app_context():
        seed.seed_reference(app.extensions["mongo_db"])
        seed.seed_users(app.extensions["mongo_db"])
    yield app.test_client()
    db.client.drop_database(db.name)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def student(client):
    r = client.post("/api/auth/register", json={"name": "Test Student", "email": "test.student@example.test", "password": "Passw0rd!"})
    assert r.status_code == 201, r.json
    return r.json["token"]


@pytest.fixture(scope="module")
def admin(client):
    r = client.post("/api/auth/login", json={"email": "admin@resumeai.test", "password": "Admin@12345"})
    assert r.status_code == 200, r.json
    return r.json["token"]


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json["database"] == "connected"


def test_register_validation(client):
    r = client.post("/api/auth/register", json={"name": "A", "email": "bad", "password": "short"})
    assert r.status_code == 422
    assert set(r.json["error"]["fields"]) == {"name", "email", "password"}


def test_duplicate_and_bad_login(client, student):
    r = client.post("/api/auth/register", json={"name": "Test Student", "email": "test.student@example.test", "password": "Passw0rd!"})
    assert r.status_code == 409
    r = client.post("/api/auth/login", json={"email": "test.student@example.test", "password": "wrong-pass1"})
    assert r.status_code == 401


def test_requires_auth(client):
    assert client.get("/api/dashboard").status_code == 401
    assert client.get("/api/dashboard", headers=auth("garbage")).status_code == 401


def test_profile_update(client, student):
    r = client.put("/api/profile", json={"college": "Test College", "target_role": "data-scientist", "graduation_year": "2025"}, headers=auth(student))
    assert r.status_code == 200 and r.json["user"]["profile"]["target_role"] == "data-scientist"
    r = client.put("/api/profile", json={"target_role": "astronaut"}, headers=auth(student))
    assert r.status_code == 422


def test_upload_rejects_bad_files(client, student):
    r = client.post("/api/resumes", data={"file": (io.BytesIO(b"hello world"), "resume.txt")}, headers=auth(student), content_type="multipart/form-data")
    assert r.status_code == 400 and r.json["error"]["code"] == "unsupported_file_type"
    r = client.post("/api/resumes", data={"file": (io.BytesIO(b"not really a pdf"), "resume.pdf")}, headers=auth(student), content_type="multipart/form-data")
    assert r.status_code == 400 and r.json["error"]["code"] == "invalid_file"


@pytest.fixture(scope="module")
def uploaded(client, student):
    data = (SAMPLES / "priya_sharma_data_science.pdf").read_bytes()
    r = client.post("/api/resumes", data={"file": (io.BytesIO(data), "priya.pdf")}, headers=auth(student), content_type="multipart/form-data")
    assert r.status_code == 201, r.json
    return r.json


def test_analysis_content(uploaded):
    a = uploaded["analysis"]
    assert a["candidate"]["name"] == "Priya Sharma"
    assert a["candidate"]["email"] == "priya.sharma@student.test"
    assert {"Python", "SQL", "Pandas"} <= set(a["skills"]["technical"])
    assert a["recommendations"][0]["title"] in {"Data Analyst", "Data Scientist"}
    assert a["skill_gap"]["role"] == "Data Scientist"  # profile target role
    assert "Statistics" in a["skill_gap"]["missing_skills"]
    assert a["learning_plan"]["phases"]
    assert 0 < a["score"]["total"] <= 100


def test_docx_upload(client, student):
    data = (SAMPLES / "arjun_mehta_full_stack.docx").read_bytes()
    r = client.post("/api/resumes", data={"file": (io.BytesIO(data), "arjun.docx")}, headers=auth(student), content_type="multipart/form-data")
    assert r.status_code == 201
    assert r.json["analysis"]["recommendations"][0]["title"] == "Full Stack Developer"


def test_lists_and_dashboard(client, student, uploaded):
    assert len(client.get("/api/resumes", headers=auth(student)).json["resumes"]) >= 1
    assert len(client.get("/api/analyses", headers=auth(student)).json["analyses"]) >= 1
    d = client.get("/api/dashboard", headers=auth(student)).json
    assert d["stats"]["resumes_uploaded"] >= 1 and d["latest"] is not None


def test_gap_for_other_role(client, student, uploaded):
    aid = uploaded["analysis"]["id"]
    r = client.get(f"/api/analyses/{aid}/gap?role=machine-learning-engineer", headers=auth(student))
    assert r.status_code == 200 and r.json["skill_gap"]["role"] == "Machine Learning Engineer"


def test_jd_match(client, student, uploaded):
    jd = (JDS / "jd_data_scientist.txt").read_text()
    r = client.post("/api/jd-matches", json={"resume_id": uploaded["resume"]["id"], "jd_text": jd, "title": "Junior DS"}, headers=auth(student))
    assert r.status_code == 201, r.json
    m = r.json["match"]
    assert "Python" in m["matching_skills"] and "Apache Spark" in m["missing_skills"]
    assert len(client.get("/api/jd-matches", headers=auth(student)).json["matches"]) == 1


def test_jd_match_file_upload(client, student, uploaded):
    data = (JDS / "jd_full_stack.txt").read_bytes()
    r = client.post("/api/jd-matches", data={"resume_id": uploaded["resume"]["id"], "jd_file": (io.BytesIO(data), "jd.txt")}, headers=auth(student), content_type="multipart/form-data")
    assert r.status_code == 201


def test_other_users_cannot_read(client, uploaded):
    r = client.post("/api/auth/register", json={"name": "Other", "email": "other@example.test", "password": "Passw0rd!"})
    other = r.json["token"]
    assert client.get(f"/api/analyses/{uploaded['analysis']['id']}", headers=auth(other)).status_code == 404


def test_admin_forbidden_for_students(client, student):
    assert client.get("/api/admin/stats", headers=auth(student)).status_code == 403


def test_admin_endpoints(client, admin, uploaded):
    s = client.get("/api/admin/stats", headers=auth(admin)).json
    assert s["totals"]["analyses"] >= 1 and s["top_skills"]
    students = client.get("/api/admin/students", headers=auth(admin)).json["students"]
    assert any(u["email"] == "test.student@example.test" for u in students)
    assert client.get("/api/admin/activity", headers=auth(admin)).json["activity"]


def test_admin_role_crud(client, admin):
    body = {"title": "Cloud Engineer", "category": "Cloud", "description": "Runs cloud infra.", "required_skills": [{"name": "AWS", "importance": "core"}, {"name": "Docker", "importance": "important"}]}
    r = client.post("/api/admin/roles", json=body, headers=auth(admin))
    assert r.status_code == 201
    rid = r.json["role"]["id"]
    body["required_skills"].append({"name": "Kubernetes", "importance": "nice"})
    assert client.put(f"/api/admin/roles/{rid}", json=body, headers=auth(admin)).status_code == 200
    bad = {**body, "required_skills": [{"name": "Telepathy", "importance": "core"}]}
    assert client.post("/api/admin/roles", json=bad, headers=auth(admin)).status_code == 422
    assert client.delete(f"/api/admin/roles/{rid}", headers=auth(admin)).status_code == 200


def test_delete_resume(client, student):
    resumes = client.get("/api/resumes", headers=auth(student)).json["resumes"]
    rid = resumes[0]["id"]
    assert client.delete(f"/api/resumes/{rid}", headers=auth(student)).status_code == 200
    assert client.get(f"/api/resumes/{rid}/text", headers=auth(student)).status_code == 404


# ----------------------------------------------------------------------
# Google Sign-In (Google's token verification is mocked; everything else is real)
# ----------------------------------------------------------------------
@pytest.fixture
def google(client, monkeypatch):
    from app.services import google_auth

    client.application.config["GOOGLE_CLIENT_ID"] = "test-client.apps.googleusercontent.com"
    tokens = {}

    def fake_verify(token, _request, audience, clock_skew_in_seconds=0):
        assert audience == "test-client.apps.googleusercontent.com"
        if token not in tokens:
            raise ValueError("bad token")
        return tokens[token]

    monkeypatch.setattr(google_auth.id_token, "verify_oauth2_token", fake_verify)
    yield tokens
    client.application.config["GOOGLE_CLIENT_ID"] = ""


def _claims(sub, email, verified=True):
    return {"iss": "https://accounts.google.com", "sub": sub, "email": email, "email_verified": verified, "name": "Gina Google"}


def test_google_disabled_by_default(client):
    assert client.get("/api/auth/config").json == {"google_enabled": False, "google_client_id": None}
    assert client.post("/api/auth/google", json={"credential": "x" * 30}).status_code == 503


def test_google_signup_then_login(client, google):
    assert client.get("/api/auth/config").json["google_enabled"] is True
    google["tok-new-user-000000000"] = _claims("g-1", "gina@example.test")
    r = client.post("/api/auth/google", json={"credential": "tok-new-user-000000000"})
    assert r.status_code == 201 and r.json["created"] is True
    assert r.json["user"]["role"] == "student" and r.json["user"]["has_password"] is False
    token = r.json["token"]
    # second sign-in returns the same account
    r2 = client.post("/api/auth/google", json={"credential": "tok-new-user-000000000"})
    assert r2.status_code == 200 and r2.json["user"]["id"] == r.json["user"]["id"]
    # password login is refused with a helpful code
    r3 = client.post("/api/auth/login", json={"email": "gina@example.test", "password": "Whatever1"})
    assert r3.status_code == 401 and r3.json["error"]["code"] == "use_google"
    # a Google-only user can set a first password without the current one
    assert client.put("/api/profile/password", json={"new_password": "NewPass123"}, headers=auth(token)).status_code == 200
    assert client.post("/api/auth/login", json={"email": "gina@example.test", "password": "NewPass123"}).status_code == 200


def test_google_links_existing_password_account(client, google, student):
    google["tok-link-existing-00000"] = _claims("g-2", "test.student@example.test")
    r = client.post("/api/auth/google", json={"credential": "tok-link-existing-00000"})
    assert r.status_code == 200 and r.json["created"] is False
    assert set(r.json["user"]["auth_providers"]) == {"google", "password"}
    # a different Google account claiming the same email is rejected
    google["tok-other-google-000000"] = _claims("g-999", "test.student@example.test")
    assert client.post("/api/auth/google", json={"credential": "tok-other-google-000000"}).status_code == 409


def test_google_rejects_bad_tokens(client, google):
    assert client.post("/api/auth/google", json={"credential": "not-a-known-token-0000"}).status_code == 401
    google["tok-unverified-00000000"] = _claims("g-3", "nov@example.test", verified=False)
    r = client.post("/api/auth/google", json={"credential": "tok-unverified-00000000"})
    assert r.status_code == 401 and r.json["error"]["code"] == "email_not_verified"


def test_download_from_gridfs(client, student, uploaded):
    rid = uploaded["resume"]["id"]
    r = client.get(f"/api/resumes/{rid}/download", headers=auth(student))
    assert r.status_code == 200 and r.data.startswith(b"%PDF")
    assert r.mimetype == "application/pdf"


# ----------------------------------------------------------------------
# Live jobs (Adzuna HTTP call is mocked)
# ----------------------------------------------------------------------
class _FakeResp:
    def __init__(self, status, data=None):
        self.status_code, self._data = status, data or {}

    def json(self):
        return self._data


ADZUNA_SAMPLE = {
    "count": 2,
    "results": [
        {"id": "1", "title": "Junior <b>Data Analyst</b>", "description": "SQL, Python, Pandas and Power BI dashboards.",
         "company": {"display_name": "Acme Analytics"}, "location": {"display_name": "Bengaluru, Karnataka"},
         "salary_min": 400000, "salary_max": 600000, "created": "2026-12-01T10:00:00Z", "redirect_url": "https://example.test/job/1"},
        {"id": "2", "title": "Office Assistant", "description": "Front desk duties.",
         "company": {"display_name": "Beta Ltd"}, "location": {"display_name": "Pune"}, "redirect_url": "https://example.test/job/2"},
    ],
}


def test_live_jobs_not_configured(client, student):
    assert client.get("/api/jobs/config", headers=auth(student)).json["enabled"] is False
    r = client.get("/api/jobs/live?role=Data Analyst", headers=auth(student))
    assert r.status_code == 503 and r.json["error"]["code"] == "jobs_not_configured"


def test_live_jobs_search_and_cache(client, student, uploaded, monkeypatch):
    from app.services import live_jobs

    cfg = client.application.config
    cfg.update(ADZUNA_APP_ID="id", ADZUNA_APP_KEY="key")
    calls = []

    def fake_get(url, params, timeout):
        calls.append((url, params))
        return _FakeResp(200, ADZUNA_SAMPLE)

    monkeypatch.setattr(live_jobs.requests, "get", fake_get)
    try:
        r = client.get("/api/jobs/live?role=Data Analyst&location=Bengaluru", headers=auth(student))
        assert r.status_code == 200, r.json
        jobs = r.json["jobs"]
        assert jobs[0]["title"] == "Junior Data Analyst"  # HTML stripped, best match first
        assert {"SQL", "Python", "Pandas"} <= set(jobs[0]["matching_skills"])
        assert "Power BI" in jobs[0]["missing_skills"]
        assert jobs[0]["salary"].startswith("₹400,000")
        assert jobs[1]["match"] is None  # no detectable skills
        assert "in/search/1" in calls[0][0] and calls[0][1]["where"] == "Bengaluru"
        # identical search is served from the MongoDB cache
        client.get("/api/jobs/live?role=Data Analyst&location=Bengaluru", headers=auth(student))
        assert len(calls) == 1
        # Adzuna rejecting the key is reported clearly
        monkeypatch.setattr(live_jobs.requests, "get", lambda *a, **k: _FakeResp(401))
        r = client.get("/api/jobs/live?role=Java Developer", headers=auth(student))
        assert r.status_code == 502 and r.json["error"]["code"] == "jobs_auth"
    finally:
        cfg.update(ADZUNA_APP_ID="", ADZUNA_APP_KEY="")


def test_live_jobs_fresher_filter(client, student, uploaded, monkeypatch):
    from app.services import live_jobs

    assert live_jobs.is_fresher_friendly("Graduate Trainee - Data", "")
    assert live_jobs.is_fresher_friendly("Data Analyst", "0-1 years experience with SQL")
    assert not live_jobs.is_fresher_friendly("Data Analyst", "Minimum 5+ years of experience")
    assert not live_jobs.is_fresher_friendly("Senior Data Analyst", "SQL")

    sample = {"count": 2, "results": [
        {"id": "a", "title": "Data Analyst", "description": "5+ years experience. SQL, Python, Pandas.", "redirect_url": "https://example.test/a"},
        {"id": "b", "title": "Data Analyst Fresher", "description": "Freshers welcome. SQL, Excel.", "redirect_url": "https://example.test/b"},
    ]}
    calls = []
    monkeypatch.setattr(live_jobs.requests, "get", lambda url, params, timeout: calls.append(params) or _FakeResp(200, sample))
    cfg = client.application.config
    cfg.update(ADZUNA_APP_ID="id", ADZUNA_APP_KEY="key")
    try:
        r = client.get("/api/jobs/live?role=Data Analyst&location=Pune", headers=auth(student))  # fresher is the default
        assert r.status_code == 200 and r.json["query"]["fresher"] is True
        assert "senior" in calls[-1]["what_exclude"]
        assert [j["id"] for j in r.json["jobs"]] == ["b", "a"]  # fresher-friendly first despite lower skill match
        assert r.json["jobs"][0]["fresher_friendly"] is True and r.json["jobs"][1]["fresher_friendly"] is False
        r = client.get("/api/jobs/live?role=Data Analyst&location=Pune&fresher=0", headers=auth(student))
        assert "what_exclude" not in calls[-1] and r.json["query"]["fresher"] is False
    finally:
        cfg.update(ADZUNA_APP_ID="", ADZUNA_APP_KEY="")


# ----------------------------------------------------------------------
# Faculty (teaching) resumes use the academic evaluation track
# ----------------------------------------------------------------------
def test_faculty_resume_academic_track(client):
    r = client.post("/api/auth/register", json={"name": "Faculty Tester", "email": "faculty.tester@example.test", "password": "Passw0rd!"})
    token = r.json["token"]
    data = (SAMPLES / "lakshmi_rao_ece_faculty.pdf").read_bytes()
    r = client.post("/api/resumes", data={"file": (io.BytesIO(data), "lakshmi.pdf")}, headers=auth(token), content_type="multipart/form-data")
    assert r.status_code == 201, r.json
    a = r.json["analysis"]
    assert a["profile_type"] == "academic"
    ac = a["academic"]
    assert ac["branch"]["code"] == "ECE"
    assert ac["profile"]["phd_status"] == "pursuing" and ac["profile"]["has_pg"]
    assert ac["counts"]["journals"] == 5 and ac["counts"]["journals_indexed"] == 4 and ac["counts"]["conferences"] == 3
    assert len(ac["profile"]["fdps"]) == 4 and ac["profile"]["memberships"] == ["IEEE", "ISTE"]
    cadres = {c["cadre"]: c for c in ac["cadres"]}
    assert cadres["Assistant Professor"]["eligible"] and not cadres["Associate Professor"]["eligible"]
    assert any("Ph.D." in m["name"] for m in cadres["Associate Professor"]["missing_skills"])
    assert a["learning_plan"]["target_role"] == "Associate Professor"
    assert [b["category"] for b in a["score"]["breakdown"]] == ["qualifications", "publications", "teaching", "research", "development", "profile"]
    # the dashboard keeps working for faculty analyses
    assert client.get("/api/dashboard", headers=auth(token)).status_code == 200


def test_senior_faculty_meets_professor_norms(client):
    r = client.post("/api/auth/register", json={"name": "Senior Faculty", "email": "senior.faculty@example.test", "password": "Passw0rd!"})
    token = r.json["token"]
    data = (SAMPLES / "suresh_kumar_cse_faculty.docx").read_bytes()
    r = client.post("/api/resumes", data={"file": (io.BytesIO(data), "suresh.docx")}, headers=auth(token), content_type="multipart/form-data")
    ac = r.json["analysis"]["academic"]
    assert ac["branch"]["code"] == "CSE"
    assert ac["profile"]["phd_status"] == "completed" and ac["profile"]["phd_guided"] == 2
    assert ac["counts"]["patents"] == 1 and ac["counts"]["journals_indexed"] == 8
    assert all(c["eligible"] for c in ac["cadres"])


def test_student_resume_stays_industry_track(uploaded):
    assert uploaded["analysis"]["profile_type"] == "industry"


def _faculty_analysis(text):
    from app.services.academic import analyze_academic
    from app.services.resume_parser import parse_resume

    parsed = parse_resume(text)
    sections = parsed.pop("_sections")
    return analyze_academic(text, sections, parsed)


def _faculty_text(n_sci, summary=""):
    papers = "\n".join(
        f'{i}. A. Author, "Paper {i} on signal processing", IEEE Transactions on Signal Processing, vol. {i}, 20{10 + i % 15} (SCIE).'
        for i in range(1, n_sci + 1)
    )
    return (
        "Dr. Meena Iyer\nmeena@faculty.test | +91 90000 55566\n"
        f"PROFILE SUMMARY\nProfessor of Electronics and Communication Engineering. {summary}\n"
        "EDUCATION\nPh.D. in Electronics and Communication Engineering, Riverbend University | 2010 (Awarded)\n"
        "M.Tech in Communication Systems, Riverbend University | 2004\n"
        "TEACHING EXPERIENCE\nProfessor, Department of ECE, Sunrise Institute of Technology | Jun 2005 - Present\n"
        f"JOURNAL PUBLICATIONS\n{papers}\n"
    )


def test_publication_score_keeps_growing_with_more_sci_papers():
    scores = {}
    for n in (5, 20, 50):
        a = _faculty_analysis(_faculty_text(n))
        assert a["counts"]["journals_sci"] == n
        scores[n] = next(b["score"] for b in a["score"]["breakdown"] if b["category"] == "publications")
        if n == 50:
            assert a["research_tier"]["level"] == "Outstanding"
    assert scores[5] < scores[20] < scores[50] <= 30


def test_stated_paper_totals_are_counted():
    a = _faculty_analysis(_faculty_text(3, "Published 50 SCI indexed journal papers and 70 papers in international journals."))
    c = a["counts"]
    assert c["journals_sci"] == 50 and c["journals"] == 70
    assert c["stated"]["listed_journals"] == 3
    assert a["research_tier"]["level"] == "Outstanding"
    assert any("list 3" in s["text"] for s in a["score"]["suggestions"])
