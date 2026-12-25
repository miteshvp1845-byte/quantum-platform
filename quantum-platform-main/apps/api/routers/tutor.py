from __future__ import annotations

import json
import os

from dotenv import load_dotenv
from fastapi import APIRouter
from google import genai
from google.genai import types
from pydantic import BaseModel

from models.circuit import CircuitSpec
from models.common import TutorErrorDetail
from quantum import QiskitAerBackend

load_dotenv()

router = APIRouter(prefix="/api/tutor", tags=["tutor"])
_backend = QiskitAerBackend()

_SYSTEM_INSTRUCTION = """
You are an interactive quantum computing tutor for students learning quantum algorithms.
Use the provided circuit JSON, simulation metrics (statevector probabilities, Bloch vectors, depth),
and any error details to give clear, accurate, encouraging guidance.
Convention: qubit 0 is the rightmost bit in Qiskit bitstrings (little-endian).
Do not invent simulation numbers that contradict the provided metrics.
Keep explanations concise and actionable.
""".strip()


class TutorHintRequest(BaseModel):
    circuit: CircuitSpec
    error: TutorErrorDetail | None = None
    question: str | None = None
    challenge_id: str | None = None


class TutorHintResponse(BaseModel):
    summary: str
    suggestions: list[str]
    next_step: str | None = None


def _fallback_hint(
    circuit: CircuitSpec,
    error: TutorErrorDetail | None,
    sim_summary: dict | None,
) -> TutorHintResponse:
    if error is not None:
        return TutorHintResponse(
            summary=f"{error.error_type}: {error.message}",
            suggestions=[error.hint] if error.hint else ["Check your gate syntax and qubit indices."],
            next_step="Fix the highlighted error and run the circuit again.",
        )

    gate_count = sim_summary["gate_count"] if sim_summary else len(circuit.gates)
    depth = sim_summary["depth"] if sim_summary else 0
    entangling = sum(1 for g in circuit.gates if g.gate in {"cx", "cz", "swap", "ccx"})

    suggestions: list[str] = []
    if gate_count == 0:
        suggestions.append("Your circuit is empty. Try placing an H gate on qubit 0 to create superposition.")
    if circuit.num_qubits > 1 and entangling == 0:
        suggestions.append("No two-qubit gates detected yet. Add a CX gate to entangle qubits.")

    return TutorHintResponse(
        summary=f"Simulated {circuit.num_qubits} qubit(s) with {gate_count} gate(s) and depth {depth}.",
        suggestions=suggestions or ["Circuit structure is valid. Inspect the histogram and Bloch spheres."],
        next_step="Experiment with adding a measurement or comparing Bloch vectors.",
    )


@router.post("/hint", response_model=TutorHintResponse)
def get_circuit_hint(payload: TutorHintRequest) -> TutorHintResponse:
    sim_context: dict | None = None
    if payload.error is None:
        try:
            sim_result = _backend.run(payload.circuit)
            non_zero_probs = {
                k: v for k, v in sim_result.probabilities.items() if v > 1e-4
            }
            sim_context = {
                "gate_count": sim_result.gate_count,
                "depth": sim_result.depth,
                "non_zero_probabilities": non_zero_probs,
                "bloch_vectors": [bv.model_dump() for bv in sim_result.bloch_vectors],
            }
        except Exception:
            sim_context = None

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _fallback_hint(payload.circuit, payload.error, sim_context)

    prompt_payload = {
        "student_question": payload.question or "Explain what this circuit does and what to try next.",
        "challenge_id": payload.challenge_id,
        "circuit": payload.circuit.model_dump(),
        "simulation_metrics": sim_context,
        "error": payload.error.model_dump() if payload.error else None,
    }

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=json.dumps(prompt_payload, indent=2),
            config=types.GenerateContentConfig(
                system_instruction=_SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=TutorHintResponse,
                temperature=0.3,
            ),
        )
        if response.parsed is not None:
            return response.parsed
        return TutorHintResponse.model_validate_json(response.text)
    except Exception:
        return _fallback_hint(payload.circuit, payload.error, sim_context)