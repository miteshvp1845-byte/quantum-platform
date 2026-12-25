from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/progress", tags=["progress"])


class ProgressRecord(BaseModel):
    user_id: str
    completed_challenges: list[str]
    total_score: float


_PROGRESS_STORE: dict[str, ProgressRecord] = {}


@router.get("/{user_id}", response_model=ProgressRecord)
def get_progress(user_id: str) -> ProgressRecord:
    return _PROGRESS_STORE.get(
        user_id,
        ProgressRecord(user_id=user_id, completed_challenges=[], total_score=0.0),
    )


@router.post("/{user_id}", response_model=ProgressRecord)
def save_progress(user_id: str, record: ProgressRecord) -> ProgressRecord:
    stored = ProgressRecord(
        user_id=user_id,
        completed_challenges=record.completed_challenges,
        total_score=record.total_score,
    )
    _PROGRESS_STORE[user_id] = stored
    return stored