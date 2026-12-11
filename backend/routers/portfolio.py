"""Portfolio Generator routes: build from verified resume, preview, save, and export HTML."""

from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.deps import AppState, get_current_user, get_state
from backend.services.portfolio_service import portfolio_from_resume, render_portfolio_html

router = APIRouter(prefix="/api/portfolio", tags=["Portfolio Generator"])


class PortfolioProject(BaseModel):
    name: str = Field("", max_length=140)
    tech: str = Field("", max_length=200)
    description: str = Field("", max_length=1200)
    link: str = Field("", max_length=300)


class PortfolioContent(BaseModel):
    name: str = Field("", max_length=120)
    headline: str = Field("", max_length=180)
    about: str = Field("", max_length=2500)
    email: str = Field("", max_length=160)
    linkedin: str = Field("", max_length=240)
    github: str = Field("", max_length=240)
    skills_by_category: Dict[str, List[str]] = Field(default_factory=dict)
    projects: List[PortfolioProject] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)


class SavePortfolioRequest(BaseModel):
    id: Optional[str] = None
    title: str = Field("My Portfolio", min_length=1, max_length=120)
    layout: str = Field("clean_developer", pattern="^(clean_developer|minimal_editorial|dark_showcase)$")
    content: PortfolioContent


class ExportPortfolioHtmlRequest(BaseModel):
    title: str = Field("portfolio", max_length=120)
    layout: str = Field("clean_developer", pattern="^(clean_developer|minimal_editorial|dark_showcase)$")
    content: PortfolioContent


@router.post("/from-resume")
def generate_from_resume(
    analysis_id: Optional[str] = None,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    if analysis_id:
        analysis = state.db.get_analysis(user["id"], analysis_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Selected analysis not found.")
        return portfolio_from_resume(analysis["structured"], target_role=analysis["target_role"])

    recent = state.db.list_analyses(user["id"], limit=1)
    if not recent:
        return {
            "name": user["full_name"],
            "headline": user.get("target_role", "Software Engineer"),
            "about": "Upload a resume first or customize your portfolio details below.",
            "email": user["email"],
            "linkedin": "",
            "github": "",
            "skills_by_category": {},
            "projects": [],
            "education": [],
        }
    return portfolio_from_resume(recent[0]["structured"], target_role=recent[0]["target_role"])


@router.get("")
def list_portfolios(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_portfolios(user["id"])}


@router.post("", status_code=status.HTTP_201_CREATED)
def save_portfolio(
    payload: SavePortfolioRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    try:
        return state.db.save_portfolio(
            user_id=user["id"],
            title=payload.title.strip(),
            layout=payload.layout,
            content=payload.content.model_dump(),
            portfolio_id=payload.id,
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Portfolio not found.")


@router.delete("/{portfolio_id}")
def delete_portfolio(
    portfolio_id: str,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    if not state.db.delete_portfolio(user["id"], portfolio_id):
        raise HTTPException(status_code=404, detail="Portfolio not found.")
    return {"deleted": True, "id": portfolio_id}


@router.post("/export-html")
def export_html(
    payload: ExportPortfolioHtmlRequest,
    user=Depends(get_current_user),
):
    html_doc = render_portfolio_html(payload.content.model_dump(), layout=payload.layout)
    safe_title = "".join(c if c.isalnum() or c in "-_" else "_" for c in payload.title)[:50] or "portfolio"
    return Response(
        content=html_doc.encode("utf-8"),
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.html"'},
    )
