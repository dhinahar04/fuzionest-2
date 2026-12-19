import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import fitz  # PyMuPDF

from app.core.config import settings


class PDFValidationError(ValueError):
    """Raised when an uploaded PDF fails validation."""


@dataclass
class ExtractedPage:
    page_number: int  # 1-indexed human-readable page number
    section_name: Optional[str]
    text: str


@dataclass
class ProcessedPDF:
    page_count: int
    content_hash: str
    pages: List[ExtractedPage]


def compute_sha256(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


def sanitize_filename(filename: str) -> str:
    base = Path(filename).name
    sanitized = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return sanitized[:120] or "policy.pdf"


def clean_page_text(raw_text: str) -> str:
    # Normalize line endings and collapse excessive blank lines
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # Remove trailing spaces on lines
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    cleaned_lines: List[str] = []
    blank_streak = 0
    for line in lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
        else:
            blank_streak = 0
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines).strip()


def detect_section_heading(text: str) -> Optional[str]:
    """Heuristically extract the first prominent section heading on a page."""
    for line in text.split("\n"):
        candidate = line.strip()
        if not candidate or len(candidate) > 90:
            continue
        # Match numbered headings like "1. Purpose", "2.1 Annual Leave", "SECTION 3: ..."
        if re.match(r"^(\d+(\.\d+)*\.?\s+[A-Z]|[A-Z][A-Z\s&-]{3,}$|Section\s+\d+)", candidate):
            return candidate
    return None


def extract_and_validate_pdf(
    file_bytes: bytes,
    min_pages: Optional[int] = None,
    max_pages: Optional[int] = None,
) -> ProcessedPDF:
    min_p = min_pages if min_pages is not None else settings.MIN_PAGES
    max_p = max_pages if max_pages is not None else settings.MAX_PAGES

    if not file_bytes or not file_bytes.startswith(b"%PDF"):
        raise PDFValidationError("Invalid file: content does not appear to be a valid PDF.")

    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise PDFValidationError(
            f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB."
        )

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFValidationError(f"Malformed or unreadable PDF file: {exc}") from exc

    try:
        if doc.is_encrypted:
            raise PDFValidationError(
                "Encrypted or password-protected PDFs are not supported. Please upload an unlocked PDF."
            )

        page_count = doc.page_count
        if page_count < min_p or page_count > max_p:
            raise PDFValidationError(
                f"Policy PDF must be between {min_p} and {max_p} pages long (received {page_count} pages)."
            )

        pages: List[ExtractedPage] = []
        total_chars = 0
        for idx in range(page_count):
            page = doc.load_page(idx)
            raw = page.get_text("text") or ""
            cleaned = clean_page_text(raw)
            total_chars += len(cleaned)
            pages.append(
                ExtractedPage(
                    page_number=idx + 1,
                    section_name=detect_section_heading(cleaned),
                    text=cleaned,
                )
            )

        if total_chars < 50:
            raise PDFValidationError(
                "No extractable text found in PDF. A text-based PDF is required (scanned image PDFs without OCR are not supported)."
            )

        return ProcessedPDF(
            page_count=page_count,
            content_hash=compute_sha256(file_bytes),
            pages=pages,
        )
    finally:
        doc.close()
