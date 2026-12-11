"""Job Description Intelligence and JD-to-Resume matching routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from backend.core.security import validate_uploaded_file
from backend.deps import AppState, get_current_user, get_state
from backend.services.ats_service import compute_ats_analysis, parse_job_description
from backend.services.nlp_service import analyze_grammar_and_readability, extract_skills
from backend.services.parser_service import extract_text_from_bytes, parse_resume_structure

router = APIRouter(prefix="/api/jd", tags=["Job Description Intelligence"])


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
async def analyze_jd_match(
    job_title: str = Form(""),
    company: str = Form(""),
    jd_text: str = Form(""),
    analysis_id: Optional[str] = Form(None),
    resume_text: str = Form(""),
    jd_file: Optional[UploadFile] = File(None),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    effective_jd_text = (jd_text or "").strip()
    if jd_file is not None and jd_file.filename:
        raw_bytes = await jd_file.read()
        try:
            _, ext = validate_uploaded_file(
                jd_file.filename, raw_bytes, state.settings.max_upload_size_bytes
            )
            effective_jd_text = extract_text_from_bytes(raw_bytes, ext)["raw_text"].strip()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    if len(effective_jd_text) < 30:
        raise HTTPException(
            status_code=400,
            detail="Please paste a job description (at least 30 characters) or upload a JD document.",
        )

    # Load resume either from saved analysis_id or direct text or user's most recent analysis
    resolved_analysis_id = None
    if analysis_id:
        analysis = state.db.get_analysis(user["id"], analysis_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Selected resume analysis was not found.")
        resolved_analysis_id = analysis["id"]
        target_resume_text = analysis["raw_text"]
        structured = analysis["structured"]
        skills_data = structured["skills"]
        readability = structured["readability"]
    elif resume_text.strip():
        target_resume_text = resume_text.strip()
        structured = parse_resume_structure(target_resume_text)
        skills_data = extract_skills(target_resume_text)
        readability = analyze_grammar_and_readability(target_resume_text, structured["bullets"])
    else:
        recent = state.db.list_analyses(user["id"], limit=1)
        if not recent:
            raise HTTPException(
                status_code=400,
                detail="No resume found to compare against. Upload a resume first or provide resume text.",
            )
        analysis = state.db.get_analysis(user["id"], recent[0]["id"])
        assert analysis is not None
        resolved_analysis_id = analysis["id"]
        target_resume_text = analysis["raw_text"]
        structured = analysis["structured"]
        skills_data = structured["skills"]
        readability = structured["readability"]

    parsed_jd = parse_job_description(effective_jd_text, job_title=job_title)
    match_result = compute_ats_analysis(
        raw_text=target_resume_text,
        structured=structured,
        skills_data=skills_data,
        readability=readability,
        target_role=parsed_jd["job_title"],
        jd_parsed=parsed_jd,
        jd_raw_text=effective_jd_text,
    )

    saved = state.db.create_jd_match(
        user_id=user["id"],
        analysis_id=resolved_analysis_id,
        job_title=parsed_jd["job_title"],
        company=company.strip() or "Unspecified",
        jd_text=effective_jd_text,
        extracted_jd=parsed_jd,
        match_result=match_result,
    )
    return saved


@router.get("/history")
def list_jd_history(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_jd_matches(user["id"])}
