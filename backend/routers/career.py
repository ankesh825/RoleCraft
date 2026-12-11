"""Career Intelligence Dashboard, Skills Gap Analyzer, and Career Recommendation routes."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.deps import AppState, get_current_user, get_state
from backend.services.career_service import analyze_skills_gap, recommend_careers
from backend.services.taxonomy import ROLE_PROFILES, SKILL_CATEGORIES, SKILL_TO_CATEGORY

router = APIRouter(prefix="/api/career", tags=["Career Intelligence"])


class SkillsGapRequest(BaseModel):
    target_role: str = Field("Software Engineer", max_length=120)
    analysis_id: Optional[str] = None
    jd_match_id: Optional[str] = None


class SkillProgressRequest(BaseModel):
    skill_name: str = Field(..., min_length=1, max_length=80)
    status: str = Field(..., pattern="^(completed|in_progress|pending)$")


@router.get("/roles")
def list_roles():
    return {
        "roles": list(ROLE_PROFILES.keys()),
        "skill_categories": SKILL_CATEGORIES,
    }


@router.get("/dashboard")
def get_dashboard(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    analyses = state.db.list_analyses(user["id"], limit=30)
    jd_matches = state.db.list_jd_matches(user["id"], limit=20)
    built_resumes = state.db.list_built_resumes(user["id"])
    skill_progress = state.db.list_skill_progress(user["id"])

    total_analyzed = len(analyses)
    latest = analyses[0] if analyses else None
    latest_ats = latest["ats_score"] if latest else None
    latest_quality = latest["quality_score"] if latest else None

    detected_skills = latest["structured"]["skills"]["all_skills"] if latest else []
    missing_skills = latest["scores"]["missing_required_skills"] if latest else []
    skill_by_category = {
        cat: len(items)
        for cat, items in (latest["structured"]["skills"].get("by_category", {}) if latest else {}).items()
    }

    score_history = [
        {
            "id": a["id"],
            "filename": a["filename"],
            "target_role": a["target_role"],
            "ats_score": a["ats_score"],
            "quality_score": a["quality_score"],
            "created_at": a["created_at"],
        }
        for a in reversed(analyses[:10])
    ]

    improvement_delta = None
    if len(analyses) >= 2:
        improvement_delta = analyses[0]["ats_score"] - analyses[-1]["ats_score"]

    next_actions: List[str] = []
    if not analyses:
        next_actions.append("Upload your PDF or DOCX resume in the AI Resume Analyzer to generate your baseline ATS & quality breakdown.")
    else:
        if missing_skills:
            next_actions.append(f"Review {len(missing_skills)} missing required skills for '{latest['target_role']}' in the Skills Gap Analyzer.")
        if not jd_matches:
            next_actions.append("Paste or upload a target Job Description in JD Intelligence to measure role-specific keyword alignment.")
        if latest and latest["scores"].get("recommendations"):
            next_actions.append(latest["scores"]["recommendations"][0])
        if not built_resumes:
            next_actions.append("Create a tailored, ATS-clean layout in the AI Resume Builder and export a print-ready PDF.")

    return {
        "kpis": {
            "total_resumes_analyzed": total_analyzed,
            "latest_ats_score": latest_ats,
            "latest_quality_score": latest_quality,
            "detected_skills_count": len(detected_skills),
            "missing_skills_count": len(missing_skills),
            "jd_matches_count": len(jd_matches),
            "saved_drafts_count": len(built_resumes),
            "completed_skills_count": sum(1 for s in skill_progress if s["status"] == "completed"),
            "improvement_delta": improvement_delta,
        },
        "latest_analysis": latest,
        "detected_skills": detected_skills,
        "missing_skills": missing_skills,
        "skill_category_distribution": skill_by_category,
        "score_history": score_history,
        "recent_analyses": analyses[:6],
        "recent_jd_matches": jd_matches[:6],
        "next_actions": next_actions,
    }


@router.post("/skills-gap")
def compute_skills_gap(
    payload: SkillsGapRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    detected_skills: List[str] = []
    if payload.analysis_id:
        analysis = state.db.get_analysis(user["id"], payload.analysis_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Selected analysis not found.")
        detected_skills = analysis["structured"]["skills"]["all_skills"]
    else:
        recent = state.db.list_analyses(user["id"], limit=1)
        if recent:
            detected_skills = recent[0]["structured"]["skills"]["all_skills"]

    custom_req = None
    custom_pref = None
    role_label = payload.target_role
    if payload.jd_match_id:
        matches = state.db.list_jd_matches(user["id"], limit=30)
        matched = next((m for m in matches if m["id"] == payload.jd_match_id), None)
        if matched:
            custom_req = matched["extracted_jd"].get("required_skills", [])
            custom_pref = matched["extracted_jd"].get("preferred_skills", [])
            role_label = matched["job_title"]

    completed = {
        s["skill_name"]
        for s in state.db.list_skill_progress(user["id"])
        if s["status"] == "completed"
    }

    return analyze_skills_gap(
        detected_skills=detected_skills,
        target_role=role_label,
        completed_skills=completed,
        custom_required=custom_req,
        custom_preferred=custom_pref,
    )


@router.get("/skill-progress")
def get_skill_progress(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"items": state.db.list_skill_progress(user["id"])}


@router.post("/skill-progress")
def update_skill_progress(
    payload: SkillProgressRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    skill = payload.skill_name.strip()
    category = SKILL_TO_CATEGORY.get(skill, "Other")
    return state.db.set_skill_progress(user["id"], skill, category, payload.status)


@router.get("/recommendations")
def get_career_recommendations(
    analysis_id: Optional[str] = Query(None),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    if analysis_id:
        analysis = state.db.get_analysis(user["id"], analysis_id)
        if not analysis:
            raise HTTPException(status_code=404, detail="Selected analysis not found.")
    else:
        recent = state.db.list_analyses(user["id"], limit=1)
        if not recent:
            return {"has_resume": False, "recommendations": []}
        analysis = state.db.get_analysis(user["id"], recent[0]["id"])

    assert analysis is not None
    recs = recommend_careers(
        detected_skills=analysis["structured"]["skills"]["all_skills"],
        structured=analysis["structured"],
        raw_text=analysis["raw_text"],
    )
    return {
        "has_resume": True,
        "analysis_id": analysis["id"],
        "filename": analysis["filename"],
        "recommendations": recs,
    }


@router.get("/downloads")
def get_download_center(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    analyses = state.db.list_analyses(user["id"], limit=30)
    resumes = state.db.list_built_resumes(user["id"])
    cover_letters = state.db.list_cover_letters(user["id"])
    portfolios = state.db.list_portfolios(user["id"])
    return {
        "analyses": [
            {
                "id": a["id"],
                "name": a["filename"],
                "subtitle": f"{a['target_role']} • {a.get('version_label', 'v1')} • ATS {a['ats_score']}/100",
                "created_at": a["created_at"],
            }
            for a in analyses
        ],
        "built_resumes": resumes,
        "cover_letters": cover_letters,
        "portfolios": portfolios,
    }


@router.get("/notifications")
def get_notifications(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    notifications = []
    apps = state.db.list_applications(user["id"])
    for a in apps:
        if a.get("interview_date"):
            notifications.append(
                {
                    "type": "interview",
                    "title": f"Interview scheduled: {a['company']} ({a['role']})",
                    "detail": f"Interview date: {a['interview_date']}",
                    "date": a["interview_date"],
                }
            )
        if a.get("follow_up_date"):
            notifications.append(
                {
                    "type": "follow_up",
                    "title": f"Follow-up reminder: {a['company']} ({a['role']})",
                    "detail": f"Follow-up date: {a['follow_up_date']} • Status: {a['status']}",
                    "date": a["follow_up_date"],
                }
            )

    analyses = state.db.list_analyses(user["id"], limit=3)
    if not analyses:
        notifications.append(
            {
                "type": "onboarding",
                "title": "Upload your first resume",
                "detail": "Get your explainable 6-factor ATS score, grammar review, and career roadmap.",
                "date": "",
            }
        )
    else:
        latest = analyses[0]
        if latest["scores"].get("missing_required_skills"):
            notifications.append(
                {
                    "type": "gap",
                    "title": f"{len(latest['scores']['missing_required_skills'])} missing required skills for {latest['target_role']}",
                    "detail": ", ".join(latest["scores"]["missing_required_skills"][:5]),
                    "date": latest["created_at"],
                }
            )

    return {"items": notifications[:15]}
