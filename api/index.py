"""Vercel serverless entry point: runs the Flask backend (backend/app) as a Python function.

vercel.json rewrites every /api/* request here; Flask still sees the original path
(e.g. /api/auth/login), so all routes work unchanged. Local development does not use
this file (see backend/run.py).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))

from app import create_app  # noqa: E402

app = create_app()
