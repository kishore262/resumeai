"""Extract plain text from uploaded PDF and DOCX resumes.

Files are validated by their content signature (magic bytes), not only the extension,
so a renamed executable or image is rejected.
"""
import io
import re

import pdfplumber
from docx import Document

from ..utils.errors import ApiError

PDF_MAGIC = b"%PDF"
ZIP_MAGIC = b"PK\x03\x04"  # DOCX files are ZIP containers


def detect_type(filename: str, head: bytes) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in {"pdf", "docx"}:
        raise ApiError("Only PDF and DOCX resumes are supported.", 400, "unsupported_file_type")
    if ext == "pdf" and not head.startswith(PDF_MAGIC):
        raise ApiError("The file does not look like a valid PDF.", 400, "invalid_file")
    if ext == "docx" and not head.startswith(ZIP_MAGIC):
        raise ApiError("The file does not look like a valid DOCX document.", 400, "invalid_file")
    return ext


def _extract_pdf(data: bytes) -> str:
    pages = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) > 15:
            raise ApiError("Resume is too long (max 15 pages).", 400, "too_many_pages")
        for page in pdf.pages:
            pages.append(page.extract_text(x_tolerance=1.5, y_tolerance=3) or "")
    return "\n".join(pages)


def _extract_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    lines = [p.text for p in doc.paragraphs]
    # Tables are common in resume templates (e.g. skills grids); read them too.
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                lines.append(" | ".join(dict.fromkeys(cells)))
    return "\n".join(lines)


def normalize_text(text: str) -> str:
    text = text.replace(" ", " ").replace("", "•").replace("•", "•")
    # pdfminer emits "(cid:N)" for glyphs without a unicode mapping; in resumes these are bullets.
    text = re.sub(r"\(cid:\d+\)", "•", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def extract_text(filename: str, data: bytes) -> tuple[str, str]:
    """Return (file_type, normalized_text). Raises ApiError on bad input."""
    if not data:
        raise ApiError("The uploaded file is empty.", 400, "empty_file")
    file_type = detect_type(filename, data[:8])
    try:
        raw = _extract_pdf(data) if file_type == "pdf" else _extract_docx(data)
    except ApiError:
        raise
    except Exception:
        raise ApiError("Could not read the document. It may be corrupted or password protected.", 400, "unreadable_file")

    text = normalize_text(raw)
    if len(text) < 80:
        raise ApiError(
            "Very little text could be extracted. Scanned/image-only resumes are not supported; "
            "please upload a text-based PDF or DOCX.",
            422,
            "no_text",
        )
    return file_type, text
