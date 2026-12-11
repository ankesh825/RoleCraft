"""LinkedIn & Public GitHub Profile Review routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from backend.deps import AppState, enforce_rate_limit, get_current_user, get_state
from backend.services.profile_review_service import analyze_profiles

router = APIRouter(prefix="/api/profile-review", tags=["LinkedIn & GitHub Review"])


class ProfileReviewRequest(BaseModel):
    github_url: str = Field("", max_length=300)
    linkedin_url: str = Field("", max_length=300)
    linkedin_headline: str = Field("", max_length=400)
    linkedin_about: str = Field("", max_length=4000)
    linkedin_experience: str = Field("", max_length=6000)
    analysis_id: Optional[str] = None


@router.post("", status_code=status.HTTP_201_CREATED)
def run_profile_review(
    payload: ProfileReviewRequest,
    request: Request,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    enforce_rate_limit(request, "profile_review", 20)
    if not any([
        payload.github_url.strip(),
        payload.linkedin_url.strip(),
        payload.linkedin_headline.strip(),
        payload.linkedin_about.strip(),
        payload.linkedin_experience.strip(),
    ]):
        raise HTTPException(status_code=400, detail="Provide at least a GitHub profile URL or LinkedIn profile details.")

    resume_skills = []
    if payload.analysis_id:
        analysis = state.db.get_analysis(user["id"], payload.analysis_id)
        if analysis:
            resume_skills = analysis["structured"]["skills"]["all_skills"]
    else:
        recent = state.db.list_analyses(user["id"], limit=1)
        if recent:
            resume_skills = recent[0]["structured"]["skills"]["all_skills"]

    review = analyze_profiles(
        github_url=payload.github_url,
        linkedin_url=payload.linkedin_url,
        linkedin_headline=payload.linkedin_headline,
        linkedin_about=payload.linkedin_about,
        linkedin_experience=payload.linkedin_experience,
        resume_skills=resume_skills,
    )
    return state.db.save_profile_review(
        user_id=user["id"],
        github_url=payload.github_url.strip(),
        linkedin_url=payload.linkedin_url.strip(),
        review_data=review,
    )


@router.get("")
def list_reviews(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_profile_reviews(user["id"])}
