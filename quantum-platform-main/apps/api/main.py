from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import auth, challenges, circuits, progress, tutor

app = FastAPI(
    title="Quantum Algorithm Learning Platform API",
    version="0.1.0",
    description="FastAPI + Qiskit Aer simulation, conversion, and grading backend.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(circuits.router)
app.include_router(challenges.router)
app.include_router(tutor.router)
app.include_router(progress.router)
app.include_router(auth.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}