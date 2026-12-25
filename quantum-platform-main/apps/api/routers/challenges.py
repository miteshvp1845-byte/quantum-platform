from __future__ import annotations

import math

from fastapi import APIRouter, HTTPException

from models.challenge import (
    ChallengeDetail,
    ChallengeSummary,
    GradeRequest,
    GradeResult,
    GradingCriteria,
)
from models.circuit import CircuitSpec, GateInstruction
from quantum.grading import grade_circuit

router = APIRouter(prefix="/api/challenges", tags=["challenges"])

_INV_SQRT2 = 1.0 / math.sqrt(2.0)

_CHALLENGES: dict[str, ChallengeDetail] = {
    "bell-state": ChallengeDetail(
        id="bell-state",
        title="Create a Bell State (|Φ+⟩)",
        difficulty="beginner",
        num_qubits=2,
        description="Entangle 2 qubits into (|00⟩ + |11⟩) / √2 using at most 2 gates.",
        starter_circuit=CircuitSpec(num_qubits=2, gates=[], shots=1024),
        criteria=GradingCriteria(
            target_statevector=[
                (_INV_SQRT2, 0.0),
                (0.0, 0.0),
                (0.0, 0.0),
                (_INV_SQRT2, 0.0),
            ],
            check_statevector=True,
            check_distribution=True,
            target_distribution={"00": 0.5, "01": 0.0, "10": 0.0, "11": 0.5},
            max_gates=2,
            allowed_gates=["h", "cx"],
        ),
    ),
    "ghz-3": ChallengeDetail(
        id="ghz-3",
        title="3-Qubit GHZ State",
        difficulty="intermediate",
        num_qubits=3,
        description="Prepare (|000⟩ + |111⟩) / √2 across 3 qubits.",
        starter_circuit=CircuitSpec(
            num_qubits=3,
            gates=[GateInstruction(gate="h", targets=[0])],
            shots=1024,
        ),
        criteria=GradingCriteria(
            target_circuit=CircuitSpec(
                num_qubits=3,
                gates=[
                    GateInstruction(gate="h", targets=[0]),
                    GateInstruction(gate="cx", controls=[0], targets=[1]),
                    GateInstruction(gate="cx", controls=[1], targets=[2]),
                ],
            ),
            check_statevector=True,
            max_gates=3,
            max_depth=3,
        ),
    ),
}


@router.get("", response_model=list[ChallengeSummary])
def list_challenges() -> list[ChallengeSummary]:
    return [
        ChallengeSummary(
            id=c.id,
            title=c.title,
            difficulty=c.difficulty,
            num_qubits=c.num_qubits,
            description=c.description,
        )
        for c in _CHALLENGES.values()
    ]


@router.get("/{challenge_id}", response_model=ChallengeDetail)
def get_challenge(challenge_id: str) -> ChallengeDetail:
    challenge = _CHALLENGES.get(challenge_id)
    if challenge is None:
        raise HTTPException(status_code=404, detail=f"Challenge '{challenge_id}' not found.")
    return challenge


@router.post("/{challenge_id}/grade", response_model=GradeResult)
def submit_challenge(challenge_id: str, payload: GradeRequest) -> GradeResult:
    challenge = _CHALLENGES.get(challenge_id)
    if challenge is None:
        raise HTTPException(status_code=404, detail=f"Challenge '{challenge_id}' not found.")
    return grade_circuit(payload.circuit, challenge.criteria)