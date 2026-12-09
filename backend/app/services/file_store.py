"""Resume file storage in MongoDB GridFS.

Free cloud hosts (Render, Hugging Face Spaces, Railway...) have temporary disks that are
wiped on every restart or redeploy, so uploaded files are stored in the database instead.
Documents created by older versions that kept files on local disk (`stored_name`) are
still served from UPLOAD_DIR when present.
"""
import gridfs
from flask import current_app

from ..utils.errors import ApiError

CONTENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def _fs(db):
    return gridfs.GridFS(db, collection="resume_files")


def save_file(db, user_id, filename: str, file_type: str, data: bytes):
    """Store the bytes and return the GridFS file id."""
    return _fs(db).put(data, filename=filename, user_id=user_id, content_type=CONTENT_TYPES.get(file_type))


def read_file(db, resume: dict) -> bytes:
    if resume.get("file_id"):
        try:
            return _fs(db).get(resume["file_id"]).read()
        except gridfs.errors.NoFile:
            raise ApiError("The stored file is no longer available.", 404, "not_found")
    if resume.get("stored_name"):  # legacy: file on local disk
        path = current_app.config["UPLOAD_DIR"] / str(resume["user_id"]) / resume["stored_name"]
        if path.exists():
            return path.read_bytes()
    raise ApiError("The stored file is no longer available.", 404, "not_found")


def delete_file(db, resume: dict):
    if resume.get("file_id"):
        try:
            _fs(db).delete(resume["file_id"])
        except Exception:
            pass
    if resume.get("stored_name"):
        path = current_app.config["UPLOAD_DIR"] / str(resume["user_id"]) / resume["stored_name"]
        path.unlink(missing_ok=True)
