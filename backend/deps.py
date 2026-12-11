"""Shared FastAPI dependencies, authentication guard, and rate-limit helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.core.config import Settings
from backend.core.security import SlidingWindowRateLimiter, decode_access_token
from backend.db.database import Database
from backend.services.ai_service import AIService

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AppState:
    settings: Settings
    db: Database
    ai_service: AIService
    rate_limiter: SlidingWindowRateLimiter


def get_state(request: Request) -> AppState:
    return request.app.state.container


def enforce_rate_limit(request: Request, bucket: str, limit: int) -> None:
    state = get_state(request)
    client_host = request.client.host if request.client else "unknown"
    allowed, retry_after = state.rate_limiter.allow(f"{bucket}:{client_host}", limit=limit)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Please retry in {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> Dict[str, Any]:
    state = get_state(request)
    enforce_rate_limit(request, "api", state.settings.rate_limit_api_per_minute)

    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
        )

    payload = decode_access_token(credentials.credentials, state.settings.secret_key)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token.",
        )

    user = state.db.get_user_by_id(str(payload["sub"]))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account no longer exists.",
        )
    return user
