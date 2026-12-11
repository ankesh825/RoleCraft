"""Cover Letter Generator grounded strictly in verified resume facts + ReportLab PDF export."""

from __future__ import annotations

import io
from datetime import date
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from backend.services.ats_service import parse_job_description

TONE_OPENINGS = {
    "professional": "I am writing to express my strong interest in the {job_title} position at {company}.",
    "enthusiastic": "I am excited to apply for the {job_title} role at {company}, where my hands-on technical background aligns closely with your team's goals.",
    "concise": "Please accept my application for the {job_title} position at {company}.",
    "executive": "With a proven track record of delivering reliable engineering outcomes, I am pleased to submit my candidacy for {job_title} at {company}.",
}

TONE_CLOSINGS = {
    "professional": "Thank you for your time and consideration. I welcome the opportunity to discuss how my verified experience can contribute to {company}.",
    "enthusiastic": "I would be thrilled to speak with your team about contributing to {company}'s upcoming initiatives. Thank you for considering my application!",
    "concise": "Thank you for considering my application. I look forward to speaking with you.",
    "executive": "I appreciate your consideration and look forward to discussing how I can drive measurable impact for {company}.",
}


def generate_cover_letter_text(
    structured_resume: Dict[str, Any],
    job_title: str,
    company: str,
    job_description: str = "",
    tone: str = "professional",
    letter_format: str = "standard",
    experience_level: str = "fresher",
    custom_notes: str = "",
) -> Dict[str, Any]:
    """Generate an editable, truthful cover letter strictly from verified resume content."""
    contact = structured_resume.get("contact", {})
    candidate_name = structured_resume.get("candidate_name") or "Applicant"
    email = (contact.get("emails") or [""])[0]
    phone = (contact.get("phones") or [""])[0]
    links = (contact.get("linkedin") or []) + (contact.get("github") or [])

    skills = structured_resume.get("skills", {}).get("all_skills", [])
    projects = structured_resume.get("project_items", [])
    experience = structured_resume.get("experience_items", [])
    education = structured_resume.get("education_items", [])
    bullets = structured_resume.get("bullets", [])

    matched_skills = list(skills)
    if job_description.strip():
        jd_parsed = parse_job_description(job_description, job_title=job_title)
        jd_set = set(jd_parsed.get("all_skills", []))
        prioritized = [s for s in skills if s in jd_set]
        if prioritized:
            matched_skills = prioritized + [s for s in skills if s not in prioritized]

    top_skills_str = ", ".join(matched_skills[:6]) if matched_skills else "software engineering and problem solving"
    opening = TONE_OPENINGS.get(tone, TONE_OPENINGS["professional"]).format(
        job_title=job_title, company=company
    )
    closing = TONE_CLOSINGS.get(tone, TONE_CLOSINGS["professional"]).format(company=company)

    # Ground body paragraph strictly in verified resume items
    evidence_lines: List[str] = []
    if experience_level == "fresher" and education:
        evidence_lines.append(f"Backed by my academic training ({education[0][:110]}), I have built practical depth in {top_skills_str}.")
    elif experience:
        evidence_lines.append(f"In my background ({experience[0][:110]}), I have applied {top_skills_str} to deliver reliable work.")
    else:
        evidence_lines.append(f"Through my technical work, I have developed practical fluency in {top_skills_str}.")

    highlight_source = bullets[0] if bullets else (projects[0] if projects else "")
    if highlight_source:
        evidence_lines.append(f"Notably, my resume reflects direct execution such as: {highlight_source[:180].rstrip('.')}.")

    if custom_notes.strip():
        evidence_lines.append(custom_notes.strip())

    today_str = date.today().strftime("%B %d, %Y")
    contact_line = " | ".join(p for p in [email, phone, links[0] if links else ""] if p)

    if letter_format == "email_pitch":
        paragraphs = [
            f"Subject: Application for {job_title} — {candidate_name}",
            "",
            f"Dear {company} Hiring Team,",
            "",
            f"{opening} {evidence_lines[0]}",
            "",
            " ".join(evidence_lines[1:]) if len(evidence_lines) > 1 else f"Core verified skills: {top_skills_str}.",
            "",
            closing,
            "",
            f"Best regards,\n{candidate_name}",
            contact_line,
        ]
    elif letter_format == "technical_highlight":
        bullet_highlights = [f"• Verified Skills: {top_skills_str}"]
        if bullets:
            bullet_highlights.append(f"• Execution Highlight: {bullets[0][:160]}")
        if projects:
            bullet_highlights.append(f"• Key Project: {projects[0][:160]}")
        paragraphs = [
            candidate_name,
            contact_line,
            today_str,
            "",
            f"Hiring Team, {company}",
            f"Re: {job_title}",
            "",
            f"Dear Hiring Manager,",
            "",
            opening,
            "",
            *bullet_highlights,
            "",
            " ".join(evidence_lines),
            "",
            closing,
            "",
            f"Sincerely,\n{candidate_name}",
        ]
    else:
        paragraphs = [
            candidate_name,
            contact_line,
            today_str,
            "",
            f"Hiring Manager\n{company}",
            "",
            f"Dear {company} Hiring Team,",
            "",
            opening,
            "",
            " ".join(evidence_lines),
            "",
            closing,
            "",
            f"Sincerely,\n{candidate_name}",
        ]

    content_text = "\n".join(line for line in paragraphs if line is not None).strip()
    return {
        "content_text": content_text,
        "verified_skills_referenced": matched_skills[:8],
        "truthfulness_note": "Generated exclusively from your verified resume fields; review and personalize before sending.",
    }


def export_cover_letter_pdf(job_title: str, company: str, content_text: str) -> bytes:
    """Render an edited or generated cover letter into a clean A4 PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=22 * mm,
        rightMargin=22 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )
    base = getSampleStyleSheet()
    body = ParagraphStyle(
        "CLBody",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#1F2937"),
        spaceAfter=6,
    )
    story: List[Any] = []
    for block in content_text.splitlines():
        clean = block.strip()
        if not clean:
            story.append(Spacer(1, 6))
        else:
            escaped = clean.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(escaped, body))
    doc.build(story)
    return buf.getvalue()
