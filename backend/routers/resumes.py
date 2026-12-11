"""Resume upload, parsing, ATS analysis, history, and report export routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.core.security import validate_uploaded_file
from backend.deps import AppState, get_current_user, get_state
from backend.services.ats_service import compute_ats_analysis
from backend.services.export_service import export_analysis_pdf, export_analysis_txt
from backend.services.nlp_service import (
    analyze_grammar_and_readability,
    extract_skills,
    generate_section_feedback,
)
from backend.services.parser_service import extract_text_from_bytes, parse_resume_structure

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
async def analyze_resume(
    file: UploadFile = File(...),
    target_role: str = Form("Software Engineer"),
    version_label: str = Form("v1"),
    parent_analysis_id: Optional[str] = Form(None),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    content = await file.read()
    try:
        safe_name, ext = validate_uploaded_file(
            file.filename or "", content, state.settings.max_upload_size_bytes
        )
        extracted = extract_text_from_bytes(content, ext)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=400, detail="Could not parse the uploaded document. Ensure it is a valid, uncorrupted PDF, DOCX, or TXT file.")

    raw_text = extracted["raw_text"]
    if len(raw_text.strip()) < 25:
        raise HTTPException(
            status_code=400,
            detail="Very little readable text was found in this document. If it is a scanned image PDF, please upload a text-based PDF or DOCX.",
        )

    structured = parse_resume_structure(raw_text)
    skills_data = extract_skills(raw_text)
    readability = analyze_grammar_and_readability(raw_text, structured["bullets"])
    section_feedback = generate_section_feedback(structured, skills_data, readability)

    structured["skills"] = skills_data
    structured["readability"] = readability
    structured["section_feedback"] = section_feedback
    structured["page_count"] = extracted["page_count"]

    scores = compute_ats_analysis(
        raw_text=raw_text,
        structured=structured,
        skills_data=skills_data,
        readability=readability,
        target_role=target_role.strip() or "Software Engineer",
    )

    saved = state.db.create_analysis(
        user_id=user["id"],
        filename=safe_name,
        file_type=ext,
        target_role=target_role.strip() or "Software Engineer",
        raw_text=raw_text,
        structured_data=structured,
        score_data=scores,
        version_label=version_label.strip() or "v1",
        parent_analysis_id=parent_analysis_id,
    )
    return saved


@router.get("")
def list_resumes(
    search: str = Query(""),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_analyses(user["id"], search=search)}


@router.get("/compare")
def compare_resume_versions(
    base_id: str = Query(...),
    target_id: str = Query(...),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    base = state.db.get_analysis(user["id"], base_id)
    target = state.db.get_analysis(user["id"], target_id)
    if not base or not target:
        raise HTTPException(status_code=404, detail="One or both resume versions were not found.")

    base_skills = set(base["structured"]["skills"]["all_skills"])
    target_skills = set(target["structured"]["skills"]["all_skills"])

    comp_diffs = []
    base_comps = {c["name"]: c["score"] for c in base["scores"].get("components", [])}
    for comp in target["scores"].get("components", []):
        prev = base_comps.get(comp["name"], 0)
        comp_diffs.append(
            {
                "component": comp["name"],
                "before": prev,
                "after": comp["score"],
                "delta": comp["score"] - prev,
            }
        )

    return {
        "before": {
            "id": base["id"],
            "filename": base["filename"],
            "version_label": base.get("version_label", "v1"),
            "ats_score": base["ats_score"],
            "quality_score": base["quality_score"],
            "word_count": base["structured"]["readability"]["word_count"],
            "issues_count": len(base["structured"]["readability"].get("issues", [])),
        },
        "after": {
            "id": target["id"],
            "filename": target["filename"],
            "version_label": target.get("version_label", "v2"),
            "ats_score": target["ats_score"],
            "quality_score": target["quality_score"],
            "word_count": target["structured"]["readability"]["word_count"],
            "issues_count": len(target["structured"]["readability"].get("issues", [])),
        },
        "ats_delta": target["ats_score"] - base["ats_score"],
        "quality_delta": target["quality_score"] - base["quality_score"],
        "added_skills": sorted(target_skills - base_skills),
        "removed_skills": sorted(base_skills - target_skills),
        "component_diffs": comp_diffs,
    }


class VersionLabelRequest(BaseModel):
    version_label: str = Field(..., min_length=1, max_length=40)


@router.patch("/{analysis_id}/version")
def rename_version(
    analysis_id: str,
    payload: VersionLabelRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    if not state.db.update_analysis_version_label(user["id"], analysis_id, payload.version_label):
        raise HTTPException(status_code=404, detail="Resume analysis not found.")
    return {"updated": True, "id": analysis_id, "version_label": payload.version_label.strip()}


@router.get("/{analysis_id}")
def get_resume(
    analysis_id: str,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    item = state.db.get_analysis(user["id"], analysis_id)
    if not item:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")
    return item


@router.delete("/{analysis_id}")
def delete_resume(
    analysis_id: str,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    deleted = state.db.delete_analysis(user["id"], analysis_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")
    return {"deleted": True, "id": analysis_id}


@router.get("/{analysis_id}/export")
def export_resume_report(
    analysis_id: str,
    format: str = Query("pdf", pattern="^(pdf|txt)$"),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    item = state.db.get_analysis(user["id"], analysis_id)
    if not item:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")

    base_name = item["filename"].rsplit(".", 1)[0]
    if format == "txt":
        txt_data = export_analysis_txt(item)
        return Response(
            content=txt_data.encode("utf-8"),
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{base_name}_analysis.txt"'},
        )

    pdf_bytes = export_analysis_pdf(item)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{base_name}_analysis.pdf"'},
    )
