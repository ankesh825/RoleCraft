"""Resume & Job Description file parsing and structured section extraction."""

from __future__ import annotations

import io
import re
from typing import Any, Dict, List

import docx
from pypdf import PdfReader

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,24}")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[-.\s]?)?(?:\(\d{2,4}\)|\d{2,4})[-.\s]?\d{3,4}[-.\s]?\d{3,4}")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+/?", re.IGNORECASE)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[a-zA-Z0-9_-]+/?", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)

SECTION_ALIASES: Dict[str, List[str]] = {
    "summary": [
        "summary", "profile", "profile summary", "professional summary",
        "objective", "career objective", "about", "about me",
    ],
    "experience": [
        "experience", "work experience", "professional experience", "employment",
        "employment history", "work history", "internships",
    ],
    "education": [
        "education", "academic background", "academics", "qualifications",
    ],
    "skills": [
        "skills", "technical skills", "core competencies", "technologies",
        "tech stack", "tools & technologies",
    ],
    "projects": [
        "projects", "key projects", "personal projects", "academic projects",
        "notable projects",
    ],
    "certifications": [
        "certifications", "licenses & certifications", "certificates",
        "awards", "achievements", "workshops & extracurricular activities",
    ],
}

HEADER_TO_SECTION: Dict[str, str] = {
    alias: canonical
    for canonical, aliases in SECTION_ALIASES.items()
    for alias in aliases
}

BULLET_PREFIX_RE = re.compile(r"^\s*(?:[•\-\*\u2022\u25e6\u2023\u25aa]|(?:\d+\.))\s+")


def extract_text_from_bytes(content: bytes, ext: str) -> Dict[str, Any]:
    """Extract raw text and document metadata from PDF, DOCX, or TXT bytes."""
    ext = ext.lower().lstrip(".")
    if ext == "pdf":
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise ValueError("Encrypted PDF documents cannot be parsed without unlocking first.")
        pages: List[str] = []
        for page in reader.pages:
            pages.append((page.extract_text() or "").strip())
        raw_text = "\n\n".join(p for p in pages if p).strip()
        return {"raw_text": raw_text, "page_count": len(reader.pages)}

    if ext == "docx":
        document = docx.Document(io.BytesIO(content))
        lines: List[str] = []
        for para in document.paragraphs:
            text = para.text.strip()
            if text:
                lines.append(text)
        for table in document.tables:
            for row in table.rows:
                row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_vals:
                    lines.append(" | ".join(row_vals))
        raw_text = "\n".join(lines).strip()
        estimated_pages = max(1, (len(raw_text.split()) + 399) // 400)
        return {"raw_text": raw_text, "page_count": estimated_pages}

    if ext == "txt":
        raw_text = content.decode("utf-8", errors="replace").strip()
        estimated_pages = max(1, (len(raw_text.split()) + 399) // 400)
        return {"raw_text": raw_text, "page_count": estimated_pages}

    raise ValueError(f"Unsupported file type: {ext}")


def _normalize_header(line: str) -> str:
    cleaned = re.sub(r"[:\-_|]+$", "", line.strip()).strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def _guess_candidate_name(lines: List[str]) -> str:
    for line in lines[:5]:
        stripped = line.strip()
        if not stripped or "@" in stripped or "http" in stripped.lower():
            continue
        if any(ch.isdigit() for ch in stripped):
            continue
        words = stripped.split()
        if 1 <= len(words) <= 4 and all(len(w) <= 24 for w in words):
            if _normalize_header(stripped) not in HEADER_TO_SECTION:
                return stripped.title() if stripped.isupper() else stripped
    return ""


def parse_resume_structure(raw_text: str) -> Dict[str, Any]:
    """Extract contact info, canonical sections, bullets, education, experience, and projects."""
    lines = [ln.rstrip() for ln in raw_text.splitlines()]
    non_empty_lines = [ln.strip() for ln in lines if ln.strip()]

    emails = sorted(set(EMAIL_RE.findall(raw_text)))
    phones: List[str] = []
    for match in PHONE_RE.findall(raw_text):
        digits = re.sub(r"\D", "", match)
        if 7 <= len(digits) <= 15:
            cleaned_phone = match.strip()
            if cleaned_phone not in phones:
                phones.append(cleaned_phone)

    linkedin_urls = sorted(set(LINKEDIN_RE.findall(raw_text)))
    github_urls = sorted(set(GITHUB_RE.findall(raw_text)))
    other_urls = [
        u for u in sorted(set(URL_RE.findall(raw_text)))
        if "linkedin.com" not in u.lower() and "github.com" not in u.lower()
    ]

    sections: Dict[str, List[str]] = {
        "summary": [],
        "experience": [],
        "education": [],
        "skills": [],
        "projects": [],
        "certifications": [],
    }
    current_section: str | None = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        norm = _normalize_header(line)
        if norm in HEADER_TO_SECTION:
            current_section = HEADER_TO_SECTION[norm]
            continue
        # Detect uppercase or short section headers containing known keywords
        if len(line) <= 45 and line.isupper():
            matched_section = next(
                (canon for alias, canon in HEADER_TO_SECTION.items() if alias in norm),
                None,
            )
            if matched_section:
                current_section = matched_section
                continue
        if current_section:
            sections[current_section].append(line)

    bullets = [
        BULLET_PREFIX_RE.sub("", ln).strip()
        for ln in non_empty_lines
        if BULLET_PREFIX_RE.match(ln)
    ]

    detected_sections = [k for k, v in sections.items() if v]
    missing_sections = [
        sec for sec in ("summary", "skills", "experience", "education", "projects")
        if not sections[sec]
    ]

    return {
        "candidate_name": _guess_candidate_name(non_empty_lines),
        "contact": {
            "emails": emails,
            "phones": phones,
            "linkedin": linkedin_urls,
            "github": github_urls,
            "websites": other_urls,
        },
        "sections": {k: "\n".join(v) for k, v in sections.items()},
        "experience_items": sections["experience"],
        "education_items": sections["education"],
        "project_items": sections["projects"],
        "certification_items": sections["certifications"],
        "bullets": bullets,
        "detected_sections": detected_sections,
        "missing_sections": missing_sections,
    }
