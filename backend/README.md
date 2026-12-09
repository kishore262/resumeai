---
title: ResumeAI API
emoji: 📄
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# ResumeAI API (Flask)

Backend of the AI-Powered Smart Resume Analyzer. The front matter above lets this folder be
pushed as-is to a **Hugging Face Space** (Docker SDK). See `../DEPLOYMENT.md` for the full
deployment guide and `../README.md` for local development.

Required environment variables / secrets on the host:
`SECRET_KEY`, `MONGO_URI`, `MONGO_DB_NAME`, `CORS_ORIGINS`, `GOOGLE_CLIENT_ID` (optional).
