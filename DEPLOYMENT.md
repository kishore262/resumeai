# Deploying ResumeAI for free

| Part | Free host | Why |
|---|---|---|
| Frontend (React) | **Vercel** (Hobby plan) | Static site, global CDN, HTTPS, deploys in seconds |
| Backend (Flask + NLP) | **Hugging Face Spaces** (Docker, CPU basic) | Free 2 vCPU / 16 GB RAM, enough for PyTorch + Sentence Transformers |
| Database | **MongoDB Atlas** (M0 free cluster) | 512 MB managed MongoDB; also stores the uploaded resume files (GridFS) |

> Why not the backend on Vercel? Vercel functions are limited to ~250 MB, and PyTorch plus the
> NLP models are well over 1 GB. Render's free plan (512 MB RAM) also runs out of memory with
> the transformer model loaded; it works only with `USE_TRANSFORMERS=false` (TF-IDF fallback).

Order: **1. Database → 2. Backend → 3. Frontend → 4. Connect them (CORS + Google).**

---

## 1. MongoDB Atlas (database)

1. Sign up at https://www.mongodb.com/cloud/atlas/register and create a **free M0** cluster
   (any region close to you).
2. **Database Access → Add New Database User**: username `resumeai`, password = a long random
   password (letters and digits only avoids URL-encoding trouble). Role: *Read and write to any database*.
3. **Network Access → Add IP Address → Allow access from anywhere** (`0.0.0.0/0`). Hugging Face
   Spaces has no fixed IP, so this is required; the database password protects it.
4. **Database → Connect → Drivers** and copy the connection string, e.g.
   `mongodb+srv://resumeai:<password>@cluster0.abcde.mongodb.net/?retryWrites=true&w=majority`
   Replace `<password>` with the real password.
5. Load the datasets and create the admin account **from your computer** (PowerShell):

   ```powershell
   cd resume-analyzer\backend
   $env:MONGO_URI = "mongodb+srv://resumeai:YOUR_PASSWORD@cluster0.abcde.mongodb.net/?retryWrites=true&w=majority"
   $env:SEED_ADMIN_PASSWORD = "choose-a-strong-admin-password"
   $env:SEED_STUDENT_PASSWORD = "choose-another-strong-password"
   .\.venv\Scripts\python ..\database\seed.py
   ```

   Add `--demo` to also create the analysed sample students. On a public site, **always** set
   your own strong seed passwords as above; the README defaults are for local testing only.
   Close the PowerShell window afterwards so the variables are cleared.

## 2. Hugging Face Spaces (backend)

1. Sign up at https://huggingface.co/join.
2. **New Space** (https://huggingface.co/new-space):
   - Space name: e.g. `resumeai-api` · SDK: **Docker** (Blank template) · Hardware: **CPU basic (free)**
   - Visibility: **Public** (private Spaces cannot be called from your website without a token).
3. Add the secrets: Space → **Settings → Variables and secrets → New secret**:

   | Name | Value |
   |---|---|
   | `SECRET_KEY` | output of `python -c "import secrets; print(secrets.token_hex(32))"` |
   | `MONGO_URI` | the Atlas connection string from step 1 |
   | `MONGO_DB_NAME` | `resume_analyzer` |
   | `CORS_ORIGINS` | `http://localhost:5173` for now; the Vercel URL is added in step 4 |
   | `GOOGLE_CLIENT_ID` | your OAuth client ID (optional) |

4. Upload the code. Either:
   - **Web upload:** Space → **Files → Add file → Upload files**, then drag in the **contents**
     of `resume-analyzer/backend` *except* `.venv`, `uploads`, `.env`, `__pycache__`.
     The files must sit at the top level of the Space (`Dockerfile`, `README.md`, `app/`, ...).
   - **Git:**
     ```powershell
     git clone https://huggingface.co/spaces/YOUR_USERNAME/resumeai-api hf-space
     robocopy resume-analyzer\backend hf-space /E /XD .venv uploads __pycache__ .pytest_cache /XF .env
     cd hf-space
     git add . ; git commit -m "Deploy ResumeAI API" ; git push
     ```
     (Git asks for your Hugging Face username and an **access token** with write permission from
     https://huggingface.co/settings/tokens as the password.)
5. The Space builds the Docker image (about 10 minutes the first time). When the status is
   **Running**, open `https://YOUR_USERNAME-resumeai-api.hf.space/api/health`; you should see
   `"database":"connected"`.

   Your API base URL is `https://YOUR_USERNAME-resumeai-api.hf.space/api`.

   Free Spaces sleep after ~48 hours without traffic; the first visit afterwards wakes it up (about a minute).

## 3. Vercel (frontend)

1. Sign up at https://vercel.com/signup.
2. Deploy, either:
   - **From GitHub:** push this project to a GitHub repository, then Vercel → **Add New → Project →
     Import** it, and set **Root Directory** = `resume-analyzer/frontend` (framework auto-detects as Vite).
   - **From your computer with the CLI:**
     ```powershell
     cd resume-analyzer\frontend
     npx vercel login
     npx vercel --prod
     ```
3. Vercel → Project → **Settings → Environment Variables**, add
   `VITE_API_BASE` = `https://YOUR_USERNAME-resumeai-api.hf.space/api` (all environments), then
   **Deployments → ⋯ → Redeploy**. Vite bakes this value in at build time, so a redeploy is required
   after changing it. (With the CLI: `npx vercel env add VITE_API_BASE production` then `npx vercel --prod`.)
4. Note your site URL, e.g. `https://resumeai.vercel.app`.

`vercel.json` already sends every route (`/dashboard`, `/analysis/...`) to `index.html`, so page
refreshes work.

## 4. Connect everything

1. **CORS:** in the Space secrets set
   `CORS_ORIGINS` = `https://resumeai.vercel.app,http://localhost:5173` (your real Vercel URL, no
   trailing slash). The Space restarts automatically.
2. **Google Sign-In:** Google Cloud → Google Auth Platform → **Clients → your web client → Authorized
   JavaScript origins → Add URI** `https://resumeai.vercel.app` → Save. To let people other than your
   test users sign in, go to **Audience → Publish app**.
3. Open your Vercel URL, log in (admin account from step 1, or Continue with Google), upload a resume.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Cannot reach the server" on the site | `VITE_API_BASE` missing/wrong, or not redeployed after setting it; check the Space is Running |
| Browser console: *blocked by CORS policy* | `CORS_ORIGINS` must exactly match the Vercel URL (https, no trailing slash) |
| `/api/health` fails or Space shows *Runtime error* | Check the Space **Logs**; usually a wrong `MONGO_URI` or Atlas Network Access not set to `0.0.0.0/0` |
| Google popup: *origin_mismatch* | Add the exact Vercel URL to the client's Authorized JavaScript origins |
| Google: *Access blocked* | The app is in Testing mode; add the user under Audience → Test users, or publish the app |
| First upload slow after a quiet period | The free Space was asleep; later requests are fast |

## Updating

- Frontend: push to GitHub (auto-deploy) or run `npx vercel --prod` again.
- Backend: upload the changed files to the Space (or `git push`); it rebuilds automatically.
- New job roles/skills datasets: re-run `seed.py` with `MONGO_URI` pointing to Atlas (it upserts; no data loss).

## Fresher Jobs: live listings (Adzuna API, free, optional)

The **Fresher Jobs** page always shows one-click searches on LinkedIn, Naukri, Indeed, Foundit,
Glassdoor, Internshala, Unstop, Wellfound and the National Career Service, pre-filled with the
student's matched roles and fresher filters. No setup is needed for that.

Adding an Adzuna key also shows **live fresher openings inside the app** (senior roles excluded,
fresher-friendly listings first), each with a skill-match score against the student's resume.

1. Sign up at https://developer.adzuna.com/signup (free) and open **Dashboard → API Access Details**.
2. Copy the **Application ID** and **Application Key**.
3. Vercel → Project → **Settings → Environment Variables**, add (Production):
   - `ADZUNA_APP_ID` = your Application ID
   - `ADZUNA_APP_KEY` = your Application Key
   - `ADZUNA_COUNTRY` = `in` (or `gb`, `us`, `ca`, `au`, ...)
4. Redeploy. For local development put the same three lines in `backend/.env`.

Searches are cached in MongoDB for 6 hours (`JOBS_CACHE_MINUTES`) to stay within the free quota.
Without the keys, the portal links still work and the live section shows a short notice.
