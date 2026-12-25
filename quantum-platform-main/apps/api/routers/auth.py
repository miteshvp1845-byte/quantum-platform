from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/auth", tags=["auth"])


class SessionStatus(BaseModel):
    authenticated: bool
    provider: str = "none"


@router.get("/session", response_model=SessionStatus)
def get_session() -> SessionStatus:
    return SessionStatus(authenticated=False, provider="none")