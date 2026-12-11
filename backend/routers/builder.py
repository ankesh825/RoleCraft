"""AI Resume Builder CRUD and PDF export routes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.deps import AppState, get_current_user, get_state
from backend.services.export_service import RESUME_TEMPLATES, export_built_resume_pdf

router = APIRouter(prefix="/api/builder", tags=["Resume Builder"])

TEMPLATE_PATTERN = "^(minimal_ats|minimal|modern|software_developer|data_scientist|academic|fresher|experienced|internship|management)$"


class PersonalInfo(BaseModel):
    full_name: str = Field("", max_length=120)
    headline: str = Field("", max_length=160)
    email: str = Field("", max_length=160)
    phone: str = Field("", max_length=60)
    location: str = Field("", max_length=120)
    linkedin: str = Field("", max_length=200)
    github: str = Field("", max_length=200)


class ExperienceItem(BaseModel):
    role: str = Field("", max_length=140)
    company: str = Field("", max_length=140)
    period: str = Field("", max_length=80)
    bullets: List[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    degree: str = Field("", max_length=160)
    institution: str = Field("", max_length=160)
    year: str = Field("", max_length=60)
    details: str = Field("", max_length=240)


class ProjectItem(BaseModel):
    name: str = Field("", max_length=140)
    tech: str = Field("", max_length=200)
    description: str = Field("", max_length=1000)


class ResumeCustomization(BaseModel):
    accent_color: str = Field("", max_length=20)
    font_scale: float = Field(1.0, ge=0.85, le=1.15)
    summary_heading: str = Field("", max_length=60)
    section_order: List[str] = Field(default_factory=list)


class ResumeContent(BaseModel):
    personal: PersonalInfo = Field(default_factory=PersonalInfo)
    summary: str = Field("", max_length=2000)
    experience: List[ExperienceItem] = Field(default_factory=list)
    education: List[EducationItem] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    customization: ResumeCustomization = Field(default_factory=ResumeCustomization)


class SaveResumeRequest(BaseModel):
    id: Optional[str] = None
    title: str = Field("My Resume", min_length=1, max_length=120)
    template: str = Field("modern", pattern=TEMPLATE_PATTERN)
    content: ResumeContent


class ExportPdfRequest(BaseModel):
    title: str = Field("Resume", max_length=120)
    template: str = Field("modern", pattern=TEMPLATE_PATTERN)
    content: ResumeContent


@router.get("/templates")
def list_templates():
    ordered_ids = [
        "minimal_ats",
        "modern",
        "software_developer",
        "data_scientist",
        "academic",
        "fresher",
        "experienced",
        "internship",
        "management",
    ]
    return {
        "templates": [
            {"id": tid, **RESUME_TEMPLATES[tid]}
            for tid in ordered_ids
        ]
    }


@router.get("")
def list_built_resumes(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_built_resumes(user["id"])}


@router.post("", status_code=status.HTTP_201_CREATED)
def save_built_resume(
    payload: SaveResumeRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    try:
        return state.db.save_built_resume(
            user_id=user["id"],
            title=payload.title.strip(),
            template=payload.template,
            content=payload.content.model_dump(),
            resume_id=payload.id,
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Resume draft not found.")


@router.get("/{resume_id}")
def get_built_resume(
    resume_id: str,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    item = state.db.get_built_resume(user["id"], resume_id)
    if not item:
        raise HTTPException(status_code=404, detail="Resume draft not found.")
    return item


@router.delete("/{resume_id}")
def delete_built_resume(
    resume_id: str,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    if not state.db.delete_built_resume(user["id"], resume_id):
        raise HTTPException(status_code=404, detail="Resume draft not found.")
    return {"deleted": True, "id": resume_id}


@router.post("/export-pdf")
def export_resume_pdf(
    payload: ExportPdfRequest,
    user=Depends(get_current_user),
):
    dumped = payload.content.model_dump()
    pdf_bytes = export_built_resume_pdf(
        dumped,
        template=payload.template,
        customization=dumped.get("customization"),
    )
    safe_title = "".join(c if c.isalnum() or c in "-_" else "_" for c in payload.title)[:60] or "resume"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.pdf"'},
    )
