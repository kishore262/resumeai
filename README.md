# AI-Powered Smart Resume Analyzer and Career Recommendation System

A full-stack web application that lets students and job seekers upload a resume (PDF/DOCX), extracts
its content with NLP, detects technical and soft skills, recommends job roles with match percentages,
identifies skill gaps, scores the resume, builds a personalised learning roadmap, and matches the
resume against any job description. Includes a student dashboard and an admin dashboard.

| Folder | Contents |
|---|---|
| `backend/` | Python Flask REST API, NLP and recommendation engine, tests |
| `frontend/` | React 18 (Vite) single-page app, Bootstrap 5, Chart.js |
| `DEPLOYMENT.md` | Free cloud deployment guide (Vercel + Hugging Face Spaces + MongoDB Atlas) |
| `database/` | MongoDB seed script, datasets (skills, job roles, learning resources), sample resumes and job descriptions |

---

## 1. Architecture

```
 React SPA (Vite, Bootstrap, Chart.js)  ──/api──►  Flask REST API  ──►  MongoDB
                                                     │
                                                     ├─ text_extractor   PDF (pdfplumber) / DOCX (python-docx), magic-byte validation
                                                     ├─ resume_parser    section detection, regex contacts, spaCy NER for the name,
                                                     │                   education / projects / internships / experience / certifications
                                                     ├─ skill_extractor  taxonomy matching (122 skills, aliases) + semantic soft-skill
                                                     │                   detection with Sentence Transformers
                                                     ├─ recommender      weighted skill coverage (NumPy/scikit-learn style vectors)
                                                     │                   + semantic similarity (all-MiniLM-L6-v2) -> match %
                                                     ├─ learning         phased roadmap from the gap + learning-resources dataset
                                                     ├─ scorer           100-point resume score + actionable suggestions
                                                     └─ jd_matcher       resume vs job description: skills + semantic similarity
```

**Workflow:** register/login → upload resume → text extraction → NLP parsing → skill detection →
role scoring against the `job_roles` collection → skill-gap analysis → learning roadmap → resume
score → results stored in MongoDB and shown on the dashboard. Nothing on the dashboards is
hard-coded: every number is computed from uploaded resumes and stored analyses.

### How the scores are computed
- **Role match %** = 75% weighted skill coverage (core skills ×3, important ×2, nice-to-have ×1) + 25%
  semantic similarity between the resume text and the role description (Sentence Transformers; TF-IDF
  cosine from scikit-learn is used automatically if the transformer model is unavailable).
- **Readiness %** (skill gap) = weighted share of the target role's skills found in the resume.
- **Resume score** (0-100) = Skills 25 + Education 15 + Projects 20 + Internships/Experience 15 +
  Certifications 10 + Structure 15 (contact info, links, key sections, length, action verbs, metrics).
- **JD match %** = 70% coverage of the skills mentioned in the job description + 30% semantic similarity.

### MongoDB collections
`users`, `resumes` (extracted text + stored file name), `analyses` (full analysis result),
`jd_matches`, `job_roles`, `skills`, `learning_resources`, `activity_logs`.

---

## 2. Prerequisites

- Python 3.10 – 3.12
- Node.js 18+ and npm
- MongoDB 6+ running on `mongodb://localhost:27017` (or set `MONGO_URI`)
- Internet access on the **first** run only (downloads the spaCy model and the ~90 MB Sentence
  Transformer model; afterwards they load from the local cache)

## 3. Backend setup (http://localhost:5000)

```powershell
cd resume-analyzer\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu   # CPU-only torch (smaller)
pip install -r requirements.txt
python -m spacy download en_core_web_sm
copy .env.example .env
```

Edit `backend\.env` and set `SECRET_KEY` to a random value:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### Seed the database

```powershell
python ..\database\sample_resumes\generate_samples.py   # (re)creates sample resumes + job descriptions
python ..\database\seed.py --demo                        # datasets + sample accounts + analyses of sample resumes
```

`--demo` runs the real analysis pipeline on the sample resumes so the admin dashboard has data.
Use `--reset` to drop the database first. Omit `--demo` for an empty system with only the datasets and accounts.

### Run the API

```powershell
python run.py
```

Health check: http://localhost:5000/api/health (shows whether spaCy and the transformer model are loaded).

### Run the API tests (21 end-to-end tests, uses a separate `resume_analyzer_test` database)

```powershell
python -m pytest -q
```

### Google Sign-In (optional)

Students can sign up / log in with their Google account. The browser gets a signed ID token
from Google Identity Services; the backend verifies its signature, audience, issuer, expiry and
that the email is verified, then signs the user in. If a password account already exists with the
same email it is linked to the Google account; otherwise a new student account is created (with no
password; the student can set one later on the Profile page).

1. Open https://console.cloud.google.com/apis/credentials and create (or pick) a project.
2. Configure the **OAuth consent screen** (External, app name, support email; while in
   "Testing" status add the Google accounts that may sign in as **test users**).
3. **Create credentials → OAuth client ID → Web application**.
   - Authorized JavaScript origins: `http://localhost:5173` (and `http://localhost` to be safe; add your
     production origin later). No redirect URI is needed (popup flow).
4. Put the client ID in `backend/.env`:
   ```
   GOOGLE_CLIENT_ID=1234567890-abc.apps.googleusercontent.com
   ```
5. Restart the backend. The "Sign in with Google" button appears on the login and register pages
   (it stays hidden while `GOOGLE_CLIENT_ID` is empty).

The client ID is not a secret (it is visible in the browser); no client secret is used.

## 4. Frontend setup (http://localhost:5173)

```powershell
cd resume-analyzer\frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` to `http://127.0.0.1:5000` (change with `VITE_BACKEND_URL` in
`frontend/.env`, see `.env.example`). Production build: `npm run build` (output in `frontend/dist`).

## 5. Sample accounts and test data

Created by `database/seed.py` (passwords come from `SEED_ADMIN_PASSWORD` / `SEED_STUDENT_PASSWORD`
in `backend/.env`; defaults shown). These are local test accounts only.

| Role | Email | Password | Seeded resume |
|---|---|---|---|
| Admin | admin@resumeai.test | Admin@12345 | – |
| Student | priya.sharma@student.test | Student@123 | Data science (PDF), target role Data Scientist |
| Student | arjun.mehta@student.test | Student@123 | Full stack (DOCX) |
| Student | rahul.verma@student.test | Student@123 | Java backend (PDF), target role Java Developer |
| Student | sneha.iyer@student.test | Student@123 | none – use her to try the upload flow from scratch |

Test files (fictional personas):
- `database/sample_resumes/*.pdf` and `*.docx` – three resumes, each in both formats
- `database/sample_job_descriptions/*.txt` – three job descriptions for JD matching

## 6. Datasets (`database/seed_data/`)

| File | Contents |
|---|---|
| `skills.json` | 122 skills with category, technical/soft type and aliases (e.g. `sklearn` → Scikit-learn) |
| `job_roles.json` | 12 roles (Python, Java, Full Stack, Frontend, Backend, Mobile, DevOps, Data Analyst, Data Scientist, ML Engineer, AI Engineer, NLP Engineer) with weighted required skills |
| `learning_resources.json` | 83 skills with topics, estimated weeks, a practice project idea and links to official docs / free courses |

Admins can add, edit, deactivate or delete job roles (and their skill requirements) from the UI;
recommendations use the updated roles immediately.

## 7. REST API

All endpoints are under `/api`. Authenticated endpoints need `Authorization: Bearer <JWT>`.
Errors always use `{"error": {"code", "message", "fields"?}}`.

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | – | DB and model status |
| POST | `/auth/register` | – | `{name, email, password}` → token + user |
| POST | `/auth/login` | – | `{email, password}` → token + user |
| GET | `/auth/config` | – | `{google_enabled, google_client_id}` |
| POST | `/auth/google` | – | `{credential}` (Google ID token) → token + user (creates or links the account) |
| GET | `/auth/me` | user | Current user |
| PUT | `/profile` | user | Update name / profile (college, degree, target_role, ...) |
| PUT | `/profile/password` | user | `{current_password, new_password}` |
| GET | `/roles` | user | Active job roles |
| POST | `/resumes` | student | Multipart `file` (PDF/DOCX ≤ 5 MB) → stored + analysed |
| GET | `/resumes` | student | My resumes with latest score |
| GET | `/resumes/<id>/text` | student | Extracted text |
| GET | `/resumes/<id>/download` | student | Original file |
| POST | `/resumes/<id>/reanalyze` | student | Re-run the analysis |
| DELETE | `/resumes/<id>` | student | Delete resume, its analyses and JD matches |
| GET | `/analyses` | student | Analysis history |
| GET | `/analyses/latest` | student | Latest full analysis |
| GET | `/analyses/<id>` | student | Full analysis |
| GET | `/analyses/<id>/gap?role=<slug>` | student | Skill gap + roadmap for any role |
| POST | `/jd-matches` | student | JSON `{resume_id, jd_text, title?, company?}` or multipart with `jd_file` (PDF/DOCX/TXT) |
| GET | `/jd-matches` · `/jd-matches/<id>` | student | Match history / detail |
| DELETE | `/jd-matches/<id>` | student | Delete a match |
| GET | `/dashboard` | student | Aggregated dashboard data |
| GET | `/admin/stats` | admin | Totals, daily activity, top roles/skills/gaps, score distribution |
| GET | `/admin/students?q=` | admin | Students with resume/analysis counts |
| GET · PATCH | `/admin/students/<id>` | admin | Detail · `{is_active}` to deactivate/reactivate |
| GET | `/admin/activity?limit=` | admin | Activity log |
| GET | `/admin/skills` | admin | Skill taxonomy (for the role editor) |
| GET · POST | `/admin/roles` | admin | List / create job roles |
| PUT · DELETE | `/admin/roles/<id>` | admin | Update / delete a job role |

## 8. Security notes

- Passwords hashed with bcrypt; JWT (HS256) sessions signed with `SECRET_KEY` from `.env`.
- Students can only access their own resumes, analyses and matches; admin routes require the admin role.
  New registrations are always students.
- Uploads are validated by extension **and** file signature, limited to 5 MB / 15 pages, and stored under
  random names in `backend/uploads/<user_id>/` (git-ignored).
- All configuration and secrets are read from environment variables (`backend/.env`, git-ignored).

## 9. Configuration (`backend/.env`)

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | – (required, 32+ chars) | JWT signing key |
| `JWT_EXPIRES_HOURS` | 24 | Session length |
| `MONGO_URI` / `MONGO_DB_NAME` | `mongodb://localhost:27017` / `resume_analyzer` | Database |
| `MAX_UPLOAD_MB` | 5 | Upload limit |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed browser origins when not using the Vite proxy |
| `USE_TRANSFORMERS` | true | `false` = TF-IDF similarity only (no model download) |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Sentence Transformer model |
| `SPACY_MODEL` | `en_core_web_sm` | spaCy model for NER |
| `GOOGLE_CLIENT_ID` | empty (disabled) | OAuth web client ID for Google Sign-In |

## 10. Limitations

- Scanned/image-only PDFs are rejected (no OCR).
- Parsing is heuristic: unusual layouts (multi-column templates, missing headings) may reduce accuracy.
- Learning-resource links point to official documentation and well-known course pages; check that they are still current before relying on them.

## 11. Faculty (teaching) resumes

Resumes of teachers / faculty at engineering colleges (Assistant / Associate Professor, Lecturer, HOD,
with teaching experience, publications, FDPs ...) are detected automatically and evaluated on an
**academic track** instead of industry job roles:

| Area | What is extracted |
|---|---|
| Branch | CSE, AI&ML/AI&DS, IT, ECE, EEE, EIE, Mechanical, Civil, Chemical, Aeronautical, Biotech, MBA, S&H |
| Qualifications | Ph.D. (awarded / pursuing), M.Tech/M.E., UGC-NET / SET / GATE |
| Publications | Journal papers (with SCI/SCIE, Scopus, Web of Science, UGC-CARE indexing and publisher), conference papers, books, patents |
| Teaching | Years of teaching experience, posts held, subjects taught, research interests |
| Research & development | Funded projects, Ph.D. scholars guided, FDPs/STTPs, NPTEL, IEEE/ISTE/IETE/... memberships, ORCID/Scholar/Scopus IDs |

The **Cadre Eligibility** tab checks Assistant Professor, Associate Professor and Professor criteria
(Ph.D., years of experience, journal papers, indexed papers, Ph.D. guidance). Thresholds live in
`backend/app/data/academic_norms.json`; they follow the structure of AICTE's 2019 faculty
regulations, so verify them against the latest AICTE/UGC notification and edit as needed. The resume
score uses academic categories (qualifications 25, publications 30, teaching 15, research 10,
development 10, profile 10), and the roadmap lists what is needed for the next cadre.

Publications are weighted by index (SCI/SCIE/WoS 5, Scopus 4, UGC-CARE 3, other journals 2,
conference 1, book 1.5 points) and scored with diminishing returns, so 50 SCI papers score higher than
20, and 20 higher than 8. A research tier (Emerging / Active / Strong / Outstanding) is shown, and paper
totals stated in words ("Published 50 SCI journal papers") are counted when the list is shorter.

Sample faculty resumes: `database/sample_resumes/lakshmi_rao_ece_faculty.*` and `suresh_kumar_cse_faculty.*`.
