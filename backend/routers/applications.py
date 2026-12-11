"""Job Application Tracker CRUD and pipeline analytics routes."""

from __future__ import annotations

from typing import Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from backend.deps import AppState, get_current_user, get_state

router = APIRouter(prefix="/api/applications", tags=["Job Application Tracker"])

VALID_STATUSES = ("saved", "applied", "screening", "interview", "offer", "rejected")


class SaveApplicationRequest(BaseModel):
    id: Optional[str] = None
    company: str = Field(..., min_length=1, max_length=140)
    role: str = Field(..., min_length=1, max_length=140)
    location: str = Field("", max_length=140)
    job_url: str = Field("", max_length=400)
    salary_range: str = Field("", max_length=100)
    status: str = Field("saved", pattern="^(saved|applied|screening|interview|offer|rejected)$")
    application_date: str = Field("", max_length=30)
    interview_date: str = Field("", max_length=30)
    follow_up_date: str = Field("", max_length=30)
    notes: str = Field("", max_length=2000)


@router.get("")
def list_applications(
    status_filter: str = Query(""),
    search: str = Query(""),
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    all_apps = state.db.list_applications(user["id"])
    filtered = state.db.list_applications(user["id"], status_filter=status_filter, search=search)

    counts: Dict[str, int] = {s: 0 for s in VALID_STATUSES}
    for app_item in all_apps:
        st = app_item.get("status", "saved")
        counts[st] = counts.get(st, 0) + 1

    submitted = sum(counts[s] for s in ("applied", "screening", "interview", "offer", "rejected"))
    progressed = sum(counts[s] for s in ("screening", "interview", "offer"))
    interviewed = sum(counts[s] for s in ("interview", "offer"))

    upcoming_reminders = [
        {
            "id": a["id"],
            "company": a["company"],
            "role": a["role"],
            "interview_date": a["interview_date"],
            "follow_up_date": a["follow_up_date"],
            "status": a["status"],
        }
        for a in all_apps
        if a.get("interview_date") or a.get("follow_up_date")
    ]

    return {
        "items": filtered,
        "analytics": {
            "total": len(all_apps),
            "by_status": counts,
            "response_rate_pct": round((progressed / submitted) * 100) if submitted else 0,
            "interview_rate_pct": round((interviewed / submitted) * 100) if submitted else 0,
            "upcoming_reminders": upcoming_reminders[:10],
        },
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def save_application(
    payload: SaveApplicationRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    try:
        return state.db.save_application(
            user_id=user["id"],
            company=payload.company.strip(),
            role=payload.role.strip(),
            status=payload.status,
            location=payload.location.strip(),
            job_url=payload.job_url.strip(),
            salary_range=payload.salary_range.strip(),
            application_date=payload.application_date.strip(),
            interview_date=payload.interview_date.strip(),
            follow_up_date=payload.follow_up_date.strip(),
            notes=payload.notes.strip(),
            app_id=payload.id,
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Job application not found.")


@router.delete("/{app_id}")
def delete_application(
    app_id: str,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    if not state.db.delete_application(user["id"], app_id):
        raise HTTPException(status_code=404, detail="Job application not found.")
    return {"deleted": True, "id": app_id}
