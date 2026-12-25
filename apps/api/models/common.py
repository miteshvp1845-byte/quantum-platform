from __future__ import annotations

from pydantic import BaseModel


class TutorErrorDetail(BaseModel):
    """Structured error payload designed for both the UI and the AI tutor."""

    error_type: str
    message: str
    line: int | None = None
    column: int | None = None
    hint: str | None = None