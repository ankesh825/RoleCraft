"""Cover Letter Generator routes: generate, edit, save, list, delete, and export PDF."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.deps import AppState, get_current_user, get_state
from backend.services.cover_letter_service import export_cover_letter_pdf, generate_cover_letter_text

router = APIRouter(prefix="/api/cover-letters", tags=["Cover Letters"])


class GenerateCoverLetterRequest(BaseModel):
    analysis_id: Optional[str] = None
    job_title: str = Field(..., min_length=2, max_length=140)
    company: str = Field(..., min_length=1, max_length=140)
    job_description: str = Field("", max_length=8000)
    tone: str = Field("professional", pattern="^(professional|enthusiastic|concise|executive)$")
    letter_format: str = Field("standard", pattern="^(standard|email_pitch|technical_highlight)$")
    experience_level: str = Field("fresher", pattern="^(fresher|experienced)$")
    custom_notes: str = Field("", max_length=1200)


class SaveCoverLetterRequest(BaseModel):
    id: Optional[str] = None
    analysis_id: Optional[str] = None
    job_title: str = Field(..., min_length=1, max_length=140)
    company: str = Field(..., min_length=1, max_length=140)
    tone: str = Field("professional", pattern="^(professional|enthusiastic|concise|executive)$")
    letter_format: str = Field("standard", pattern="^(standard|email_pitch|technical_highlight)$")
    content_text: str = Field(..., min_length=20, max_length=12000)


class ExportCoverLetterPdfRequest(BaseModel):
    job_title: str = Field("Application", max_length=140)
    company: str = Field("Company", max_length=140)
    content_text: str = Field(..., min_length=10, max_length=12000)


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_cover_letter(
    payload: GenerateCoverLetterRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    structured = {}
    resolved_id = None
    if payload.analysis_id:
        analysis = state.db.get_analysis(user["id"], payload.analysis_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Selected resume analysis not found.")
        structured = analysis["structured"]
        resolved_id = analysis["id"]
    else:
        recent = state.db.list_analyses(user["id"], limit=1)
        if recent:
            structured = recent[0]["structured"]
            resolved_id = recent[0]["id"]
        else:
            structured = {
                "candidate_name": user["full_name"],
                "contact": {"emails": [user["email"]], "phones": [], "linkedin": [], "github": []},
                "skills": {"all_skills": []},
                "project_items": [],
                "experience_items": [],
                "education_items": [],
                "bullets": [],
            }

    generated = generate_cover_letter_text(
        structured_resume=structured,
        job_title=payload.job_title.strip(),
        company=payload.company.strip(),
        job_description=payload.job_description,
        tone=payload.tone,
        letter_format=payload.letter_format,
        experience_level=payload.experience_level,
        custom_notes=payload.custom_notes,
    )
    saved = state.db.save_cover_letter(
        user_id=user["id"],
        job_title=payload.job_title.strip(),
        company=payload.company.strip(),
        tone=payload.tone,
        letter_format=payload.letter_format,
        content_text=generated["content_text"],
        analysis_id=resolved_id,
    )
    saved["verified_skills_referenced"] = generated["verified_skills_referenced"]
    saved["truthfulness_note"] = generated["truthfulness_note"]
    return saved


@router.get("")
def list_cover_letters(
    search: str = Query(""),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_cover_letters(user["id"], search=search)}


@router.post("", status_code=status.HTTP_201_CREATED)
def save_cover_letter(
    payload: SaveCoverLetterRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    try:
        return state.db.save_cover_letter(
            user_id=user["id"],
            job_title=payload.job_title.strip(),
            company=payload.company.strip(),
            tone=payload.tone,
            letter_format=payload.letter_format,
            content_text=payload.content_text.strip(),
            analysis_id=payload.analysis_id,
            letter_id=payload.id,
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Cover letter not found.")


@router.delete("/{letter_id}")
def delete_cover_letter(
    letter_id: str,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    if not state.db.delete_cover_letter(user["id"], letter_id):
        raise HTTPException(status_code=404, detail="Cover letter not found.")
    return {"deleted": True, "id": letter_id}


@router.post("/export-pdf")
def export_pdf(
    payload: ExportCoverLetterPdfRequest,
    user=Depends(get_current_user),
):
    pdf_bytes = export_cover_letter_pdf(payload.job_title, payload.company, payload.content_text)
    safe_company = "".join(c if c.isalnum() or c in "-_" else "_" for c in payload.company)[:40] or "cover_letter"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="cover_letter_{safe_company}.pdf"'},
    )
