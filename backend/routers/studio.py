"""AI Resume Improvement Studio routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from backend.deps import AppState, enforce_rate_limit, get_current_user, get_state

router = APIRouter(prefix="/api/studio", tags=["AI Improvement Studio"])


class ImproveRequest(BaseModel):
    mode: str = Field(..., pattern="^(bullet|summary|objective|project)$")
    text: str = Field(..., min_length=5, max_length=4000)
    target_role: str = Field("Software Engineer", max_length=120)
    context: str = Field("", max_length=500)


@router.get("/status")
def studio_status(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return state.ai_service.provider_status()


@router.post("/improve")
def improve_resume_text(
    payload: ImproveRequest,
    request: Request,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    enforce_rate_limit(request, "studio", 40)
    try:
        return state.ai_service.improve_content(
            mode=payload.mode,
            text=payload.text,
            target_role=payload.target_role,
            context=payload.context,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
