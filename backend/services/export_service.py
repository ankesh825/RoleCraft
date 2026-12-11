"""PDF and plain-text export services for built resumes and ATS analysis reports."""

from __future__ import annotations

import io
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer


def _escape(text: str) -> str:
    return (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


RESUME_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "minimal_ats": {
        "name": "Minimal ATS-Friendly",
        "description": "Single-column, plain black-and-white structure engineered for strict ATS parsers.",
        "accent": "#111827",
        "serif": False,
        "summary_heading": "PROFESSIONAL SUMMARY",
        "section_order": ["summary", "skills", "experience", "projects", "education", "certifications"],
    },
    "minimal": {
        "name": "Minimal ATS-Friendly",
        "description": "Alias for Minimal ATS-Friendly layout.",
        "accent": "#111827",
        "serif": False,
        "summary_heading": "PROFESSIONAL SUMMARY",
        "section_order": ["summary", "skills", "experience", "projects", "education", "certifications"],
    },
    "modern": {
        "name": "Modern Professional",
        "description": "Clean contemporary hierarchy with crisp indigo accents.",
        "accent": "#4F46E5",
        "serif": False,
        "summary_heading": "PROFESSIONAL SUMMARY",
        "section_order": ["summary", "experience", "projects", "education", "skills", "certifications"],
    },
    "software_developer": {
        "name": "Software Developer",
        "description": "Technical skills & engineering projects highlighted upfront for developer roles.",
        "accent": "#2563EB",
        "serif": False,
        "summary_heading": "ENGINEERING SUMMARY",
        "section_order": ["summary", "skills", "experience", "projects", "education", "certifications"],
    },
    "data_scientist": {
        "name": "Data Scientist",
        "description": "Highlights modeling projects, analytical stack, and quantitative research.",
        "accent": "#0891B2",
        "serif": False,
        "summary_heading": "DATA & ANALYTICS PROFILE",
        "section_order": ["summary", "skills", "projects", "experience", "education", "certifications"],
    },
    "academic": {
        "name": "Academic",
        "description": "Classic serif typography with education and research projects prioritized.",
        "accent": "#0F766E",
        "serif": True,
        "summary_heading": "RESEARCH & ACADEMIC PROFILE",
        "section_order": ["summary", "education", "projects", "experience", "skills", "certifications"],
    },
    "fresher": {
        "name": "Fresher / Entry-Level",
        "description": "Prioritizes career objective, education, projects, and technical skills.",
        "accent": "#4F46E5",
        "serif": False,
        "summary_heading": "CAREER OBJECTIVE",
        "section_order": ["summary", "education", "skills", "projects", "experience", "certifications"],
    },
    "experienced": {
        "name": "Experienced Professional",
        "description": "Leads with professional summary and detailed work history.",
        "accent": "#1E293B",
        "serif": False,
        "summary_heading": "EXECUTIVE SUMMARY",
        "section_order": ["summary", "experience", "skills", "projects", "education", "certifications"],
    },
    "internship": {
        "name": "Internship Applicant",
        "description": "Compact layout emphasizing objective, coursework/education, and hands-on projects.",
        "accent": "#7C3AED",
        "serif": False,
        "summary_heading": "CAREER OBJECTIVE",
        "section_order": ["summary", "education", "projects", "skills", "experience", "certifications"],
    },
    "management": {
        "name": "Management & Business",
        "description": "Executive serif-accented styling highlighting leadership and delivery outcomes.",
        "accent": "#0F172A",
        "serif": True,
        "summary_heading": "LEADERSHIP SUMMARY",
        "section_order": ["summary", "experience", "education", "skills", "projects", "certifications"],
    },
}


def export_built_resume_pdf(
    content: Dict[str, Any],
    template: str = "modern",
    customization: Dict[str, Any] | None = None,
) -> bytes:
    """Render a structured Resume Builder document into a customizable, print-ready A4 PDF."""
    tpl = RESUME_TEMPLATES.get(template, RESUME_TEMPLATES["modern"])
    custom = customization or {}
    raw_hex = str(custom.get("accent_color") or tpl["accent"]).strip()
    try:
        accent = colors.HexColor(raw_hex if raw_hex.startswith("#") else f"#{raw_hex}")
    except Exception:
        accent = colors.HexColor(tpl["accent"])

    font_scale = float(custom.get("font_scale") or 1.0)
    font_scale = max(0.85, min(1.15, font_scale))
    use_serif = bool(custom.get("serif")) if "serif" in custom else bool(tpl["serif"])

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    font_family = "Times-Roman" if use_serif else "Helvetica"
    font_bold = "Times-Bold" if use_serif else "Helvetica-Bold"

    base = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "ResumeName",
        parent=base["Heading1"],
        fontName=font_bold,
        fontSize=round(19 * font_scale, 1),
        leading=round(23 * font_scale, 1),
        textColor=colors.HexColor("#111827") if template in ("minimal_ats", "minimal") else accent,
        spaceAfter=3,
    )
    meta_style = ParagraphStyle(
        "ResumeMeta",
        parent=base["Normal"],
        fontName=font_family,
        fontSize=round(9.5 * font_scale, 1),
        leading=round(13 * font_scale, 1),
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=base["Heading2"],
        fontName=font_bold,
        fontSize=round(11 * font_scale, 1),
        leading=round(14 * font_scale, 1),
        textColor=accent,
        spaceBefore=8,
        spaceAfter=3,
    )
    item_title_style = ParagraphStyle(
        "ItemTitle",
        parent=base["Normal"],
        fontName=font_bold,
        fontSize=round(10 * font_scale, 1),
        leading=round(13 * font_scale, 1),
        textColor=colors.HexColor("#111827"),
        spaceBefore=3,
        spaceAfter=1,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=base["Normal"],
        fontName=font_family,
        fontSize=round(9.5 * font_scale, 1),
        leading=round(13 * font_scale, 1),
        textColor=colors.HexColor("#1F2937"),
        spaceAfter=2,
    )

    personal = content.get("personal", {})
    story: List[Any] = []

    full_name = personal.get("full_name") or "Candidate Name"
    story.append(Paragraph(_escape(full_name), name_style))

    if personal.get("headline"):
        story.append(Paragraph(_escape(personal["headline"]), meta_style))

    contact_parts = [
        personal.get("email", ""),
        personal.get("phone", ""),
        personal.get("location", ""),
        personal.get("linkedin", ""),
        personal.get("github", ""),
    ]
    contact_line = "  |  ".join(p.strip() for p in contact_parts if p and p.strip())
    if contact_line:
        story.append(Paragraph(_escape(contact_line), meta_style))

    story.append(HRFlowable(width="100%", thickness=1, color=accent, spaceAfter=6))

    summary_heading = str(custom.get("summary_heading") or tpl["summary_heading"])
    section_order = custom.get("section_order") or tpl["section_order"]

    def add_summary() -> None:
        if content.get("summary"):
            story.append(Paragraph(_escape(summary_heading), section_style))
            story.append(Paragraph(_escape(content["summary"]), body_style))

    def add_experience() -> None:
        experience = content.get("experience", [])
        if experience:
            story.append(Paragraph("EXPERIENCE", section_style))
            for item in experience:
                header = f"{item.get('role', '')} — {item.get('company', '')}".strip(" —")
                if item.get("period"):
                    header += f" ({item['period']})"
                if header:
                    story.append(Paragraph(_escape(header), item_title_style))
                for bullet in item.get("bullets", []):
                    if str(bullet).strip():
                        story.append(Paragraph(f"• {_escape(str(bullet).strip())}", body_style))

    def add_projects() -> None:
        projects = content.get("projects", [])
        if projects:
            story.append(Paragraph("PROJECTS", section_style))
            for proj in projects:
                header = proj.get("name", "")
                if proj.get("tech"):
                    header += f" | {proj['tech']}"
                if header:
                    story.append(Paragraph(_escape(header), item_title_style))
                if proj.get("description"):
                    story.append(Paragraph(_escape(proj["description"]), body_style))

    def add_education() -> None:
        education = content.get("education", [])
        if education:
            story.append(Paragraph("EDUCATION", section_style))
            for edu in education:
                line = f"{edu.get('degree', '')} — {edu.get('institution', '')}".strip(" —")
                if edu.get("year"):
                    line += f" ({edu['year']})"
                if edu.get("details"):
                    line += f" | {edu['details']}"
                if line:
                    story.append(Paragraph(_escape(line), body_style))

    def add_skills() -> None:
        skills = [s.strip() for s in content.get("skills", []) if str(s).strip()]
        if skills:
            story.append(Paragraph("TECHNICAL SKILLS", section_style))
            story.append(Paragraph(_escape(", ".join(skills)), body_style))

    def add_certifications() -> None:
        certs = [c.strip() for c in content.get("certifications", []) if str(c).strip()]
        if certs:
            story.append(Paragraph("CERTIFICATIONS & ACHIEVEMENTS", section_style))
            for cert in certs:
                story.append(Paragraph(f"• {_escape(cert)}", body_style))

    renderers = {
        "summary": add_summary,
        "experience": add_experience,
        "projects": add_projects,
        "education": add_education,
        "skills": add_skills,
        "certifications": add_certifications,
    }
    for sec_key in section_order:
        fn = renderers.get(sec_key)
        if fn:
            fn()

    doc.build(story)
    return buf.getvalue()


def export_analysis_txt(analysis: Dict[str, Any]) -> str:
    """Create a plain-text export compatible with the original application's report format."""
    scores = analysis.get("scores", {})
    structured = analysis.get("structured", {})
    skills = structured.get("skills", {})
    lines = [
        "=========================================",
        "   ROLECRAFT AI - RESUME ANALYSIS REPORT",
        "=========================================",
        "",
        f"Resume File:   {analysis.get('filename', '')}",
        f"Target Role:   {analysis.get('target_role', '')}",
        f"Analyzed At:   {analysis.get('created_at', '')}",
        "",
        "--- SCORES ---",
        f"ATS Compatibility Score: {scores.get('ats_score', 0)}/100",
        f"Resume Quality Score:    {scores.get('quality_score', 0)}/100",
        "",
        "--- SCORE BREAKDOWN ---",
    ]
    for comp in scores.get("components", []):
        lines.append(
            f"- {comp['name']}: {comp['score']}/100 (weight {int(comp['weight']*100)}%, +{comp['weighted_contribution']}) -> {comp['evidence']}"
        )
    lines.extend(
        [
            "",
            "--- SKILLS DETECTED ---",
            ", ".join(skills.get("all_skills", [])) or "None detected.",
            "",
            "--- MISSING REQUIRED SKILLS ---",
            ", ".join(scores.get("missing_required_skills", [])) or "None.",
            "",
            "--- RECOMMENDATIONS ---",
        ]
    )
    for rec in scores.get("recommendations", []):
        lines.append(f"- {rec}")
    lines.extend(["", f"Note: {scores.get('methodology_disclaimer', '')}"])
    return "\n".join(lines)


def export_analysis_pdf(analysis: Dict[str, Any]) -> bytes:
    """Render an ATS & Resume Quality analysis report as a clean PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm)
    base = getSampleStyleSheet()
    title_style = ParagraphStyle("RepTitle", parent=base["Heading1"], fontSize=17, textColor=colors.HexColor("#111827"))
    h2_style = ParagraphStyle("RepH2", parent=base["Heading2"], fontSize=11.5, textColor=colors.HexColor("#4F46E5"), spaceBefore=8)
    body = ParagraphStyle("RepBody", parent=base["Normal"], fontSize=9.5, leading=13)

    scores = analysis.get("scores", {})
    structured = analysis.get("structured", {})
    skills = structured.get("skills", {})

    story: List[Any] = [
        Paragraph("RoleCraft AI — Resume Analysis Report", title_style),
        Paragraph(
            _escape(f"File: {analysis.get('filename', '')} | Target Role: {analysis.get('target_role', '')}"),
            body,
        ),
        Spacer(1, 6),
        Paragraph(
            _escape(f"ATS Compatibility: {scores.get('ats_score', 0)}/100   |   Resume Quality: {scores.get('quality_score', 0)}/100"),
            h2_style,
        ),
        Paragraph("Score Breakdown", h2_style),
    ]
    for comp in scores.get("components", []):
        story.append(
            Paragraph(
                _escape(f"• {comp['name']}: {comp['score']}/100 ({int(comp['weight']*100)}% weight) — {comp['evidence']}"),
                body,
            )
        )

    story.append(Paragraph("Detected Skills", h2_style))
    story.append(Paragraph(_escape(", ".join(skills.get("all_skills", [])) or "None detected"), body))

    story.append(Paragraph("Missing Required Skills", h2_style))
    story.append(Paragraph(_escape(", ".join(scores.get("missing_required_skills", [])) or "None"), body))

    story.append(Paragraph("Actionable Recommendations", h2_style))
    for rec in scores.get("recommendations", []):
        story.append(Paragraph(_escape(f"• {rec}"), body))

    story.append(Spacer(1, 8))
    story.append(Paragraph(_escape(scores.get("methodology_disclaimer", "")), body))
    doc.build(story)
    return buf.getvalue()
