"""Application configuration loaded from environment variables (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # --- Security -------------------------------------------------------
    SECRET_KEY = os.getenv("SECRET_KEY", "")
    JWT_EXPIRES_HOURS = int(os.getenv("JWT_EXPIRES_HOURS", "24"))

    # --- Database -------------------------------------------------------
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "resume_analyzer")

    # --- Uploads --------------------------------------------------------
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "5"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024
    ALLOWED_EXTENSIONS = {"pdf", "docx"}

    # --- CORS -----------------------------------------------------------
    CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]

    # --- Google Sign-In ---------------------------------------------------
    # OAuth 2.0 Web client ID from Google Cloud Console. Empty = Google login disabled.
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()

    # --- Live job listings (Adzuna API, https://developer.adzuna.com) -------
    # Empty = the Live Jobs page shows a "not configured" notice.
    ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "").strip()
    ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "").strip()
    ADZUNA_COUNTRY = os.getenv("ADZUNA_COUNTRY", "in").strip().lower()  # in, gb, us, ...
    JOBS_CACHE_MINUTES = int(os.getenv("JOBS_CACHE_MINUTES", "360"))

    # --- NLP ------------------------------------------------------------
    USE_TRANSFORMERS = _bool("USE_TRANSFORMERS", True)
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    SPACY_MODEL = os.getenv("SPACY_MODEL", "en_core_web_sm")


class TestConfig(Config):
    TESTING = True
    MONGO_DB_NAME = os.getenv("MONGO_TEST_DB_NAME", "resume_analyzer_test")
    SECRET_KEY = "test-secret-key-for-pytest-only-0123456789"
    GOOGLE_CLIENT_ID = ""  # tests enable it explicitly with a mocked verifier
    ADZUNA_APP_ID = ""  # tests enable it with a mocked HTTP call
    ADZUNA_APP_KEY = ""
