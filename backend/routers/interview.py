"""AI Interview Assistant routes: question generation, practice evaluation, and prep plans."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field

from backend.deps import AppState, enforce_rate_limit, get_current_user, get_state
from backend.services.interview_service import evaluate_interview_answer, generate_interview_session

router = APIRouter(prefix="/api/interview", tags=["AI Interview Assistant"])


class GenerateInterviewRequest(BaseModel):
    analysis_id: Optional[str] = None
    target_role: str = Field("Software Engineer", max_length=120)
    experience_level: str = Field("fresher", pattern="^(fresher|experienced)$")


class EvaluateAnswerRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    question_id: str = Field(..., min_length=1)
    user_answer: str = Field(..., min_length=15, max_length=6000)


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_questions(
    payload: GenerateInterviewRequest,
    request: Request,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    enforce_rate_limit(request, "interview", 30)
    structured_resume = {}
    resolved_id = None
    if payload.analysis_id:
        analysis = state.db.get_analysis(user["id"], payload.analysis_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Selected resume analysis not found.")
        resolved_id = analysis["id"]
        structured_resume = analysis["structured"]
    else:
        recent = state.db.list_analyses(user["id"], limit=1)
        if recent:
            resolved_id = recent[0]["id"]
            structured_resume = recent[0]["structured"]

    generated = generate_interview_session(
        structured_resume=structured_resume,
        target_role=payload.target_role.strip() or "Software Engineer",
        experience_level=payload.experience_level,
    )
    saved = state.db.create_interview_session(
        user_id=user["id"],
        analysis_id=resolved_id,
        target_role=generated["target_role"],
        experience_level=generated["experience_level"],
        questions=generated["questions"],
        prep_plan=generated["prep_plan"],
    )
    saved["grounding_note"] = generated["grounding_note"]
    return saved


@router.get("/sessions")
def list_sessions(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_interview_sessions(user["id"])}


@router.post("/evaluate")
def evaluate_answer(
    payload: EvaluateAnswerRequest,
    request: Request,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    enforce_rate_limit(request, "interview", 40)
    session = state.db.get_interview_session(user["id"], payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    question = next((q for q in session["questions"] if q["id"] == payload.question_id), None)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found in session.")

    try:
        evaluation = evaluate_interview_answer(question, payload.user_answer, session["target_role"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return state.db.save_interview_attempt(
        user_id=user["id"],
        session_id=session["id"],
        question_id=question["id"],
        question_text=question["question"],
        user_answer=payload.user_answer.strip(),
        evaluation=evaluation,
    )


@router.get("/attempts")
def list_attempts(
    session_id: Optional[str] = Query(None),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_interview_attempts(user["id"], session_id=session_id)}
