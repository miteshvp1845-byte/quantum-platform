from __future__ import annotations

from pydantic import BaseModel, Field

from .circuit import AllowedGate, CircuitSpec


class GradingCriteria(BaseModel):
    target_statevector: list[tuple[float, float]] | None = None
    target_distribution: dict[str, float] | None = None
    tvd_tolerance: float = Field(default=0.05, ge=0.0, le=1.0)
    target_unitary: list[list[tuple[float, float]]] | None = None
    target_circuit: CircuitSpec | None = None
    check_statevector: bool = True
    check_distribution: bool = False
    check_unitary: bool = False
    max_gates: int | None = Field(default=None, ge=0)
    max_depth: int | None = Field(default=None, ge=0)
    allowed_gates: list[AllowedGate] | None = None
    atol: float = Field(default=1e-6, gt=0.0)


class CheckResult(BaseModel):
    name: str
    passed: bool
    message: str
    metric: float | None = None


class GradeResult(BaseModel):
    passed: bool
    score: float
    checks: list[CheckResult]
    feedback: str


class GradeRequest(BaseModel):
    circuit: CircuitSpec


class ChallengeSummary(BaseModel):
    id: str
    title: str
    difficulty: str
    num_qubits: int
    description: str


class ChallengeDetail(ChallengeSummary):
    starter_circuit: CircuitSpec
    criteria: GradingCriteria