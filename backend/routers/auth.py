"""Authentication routes: register, login, and profile inspection."""

from __future__ import annotations

import re
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from backend.core.security import create_access_token, hash_password, verify_password
from backend.deps import AppState, enforce_rate_limit, get_current_user, get_state

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

EMAIL_VALID_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,24}$")


class RegisterRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    full_name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    state: AppState = Depends(get_state),
):
    enforce_rate_limit(request, "auth", state.settings.rate_limit_auth_per_minute)

    email = payload.email.strip().lower()
    if not EMAIL_VALID_RE.match(email):
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    if state.db.get_user_by_email(email):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    try:
        pw_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    user = state.db.create_user(email=email, full_name=payload.full_name, password_hash=pw_hash)
    token = create_access_token(
        user_id=user["id"],
        email=user["email"],
        secret_key=state.settings.secret_key,
        ttl_hours=state.settings.token_ttl_hours,
    )
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    state: AppState = Depends(get_state),
):
    enforce_rate_limit(request, "auth", state.settings.rate_limit_auth_per_minute)

    user_row = state.db.get_user_by_email(payload.email)
    if not user_row or not verify_password(payload.password, user_row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(
        user_id=user_row["id"],
        email=user_row["email"],
        secret_key=state.settings.secret_key,
        ttl_hours=state.settings.token_ttl_hours,
    )
    user = {
        "id": user_row["id"],
        "email": user_row["email"],
        "full_name": user_row["full_name"],
        "created_at": user_row["created_at"],
    }
    return {"access_token": token, "token_type": "bearer", "user": user}


@router.get("/me")
def me(
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    return {"user": user, "ai_status": state.ai_service.provider_status()}


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    target_role: str = Field("Software Engineer", min_length=2, max_length=120)
    experience_level: str = Field("fresher", pattern="^(fresher|experienced)$")


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    updated = state.db.update_user_profile(
        user_id=user["id"],
        full_name=payload.full_name,
        target_role=payload.target_role,
        experience_level=payload.experience_level,
    )
    return {"user": updated}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    user=Depends(get_current_user),
    state: AppState = Depends(get_state),
):
    user_row = state.db.get_user_by_email(user["email"])
    if not user_row or not verify_password(payload.current_password, user_row["password_hash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    new_hash = hash_password(payload.new_password)
    state.db.update_user_password(user["id"], new_hash)
    return {"updated": True}
