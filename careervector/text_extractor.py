"""Extract plain text from uploaded resume and job description files."""

from __future__ import annotations

import io
import re
from pathlib import Path

import docx
from PyPDF2 import PdfReader


def normalize_whitespace(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[\t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def extract_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return normalize_whitespace("\n".join(pages))


def extract_from_docx(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    return normalize_whitespace("\n".join(paragraphs))


def extract_from_txt(file_bytes: bytes) -> str:
    for encoding in ("utf-8", "utf-16", "latin-1"):
        try:
            return normalize_whitespace(file_bytes.decode(encoding))
        except UnicodeDecodeError:
            continue
    return normalize_whitespace(file_bytes.decode("utf-8", errors="replace"))


def extract_text(file_bytes: bytes, filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return extract_from_pdf(file_bytes)
    if suffix in {".docx", ".doc"}:
        if suffix == ".doc":
            raise ValueError("Legacy .doc files are not supported. Please convert to .docx or PDF.")
        return extract_from_docx(file_bytes)
    if suffix in {".txt", ".md"}:
        return extract_from_txt(file_bytes)
    raise ValueError(f"Unsupported file type: {suffix}. Use PDF, DOCX, or TXT.")


def validate_text(text: str, label: str, min_chars: int = 100) -> str:
    cleaned = normalize_whitespace(text)
    if len(cleaned) < min_chars:
        raise ValueError(f"{label} is too short ({len(cleaned)} chars). Provide at least {min_chars} characters.")
    return cleaned
