from __future__ import annotations

import math
from typing import Literal

from pydantic import BaseModel, Field, model_validator

AllowedGate = Literal[
    "h",
    "x",
    "y",
    "z",
    "s",
    "t",
    "rx",
    "ry",
    "rz",
    "cx",
    "cz",
    "swap",
    "ccx",
    "measure",
]

ALLOWED_GATES: frozenset[str] = frozenset(
    {
        "h",
        "x",
        "y",
        "z",
        "s",
        "t",
        "rx",
        "ry",
        "rz",
        "cx",
        "cz",
        "swap",
        "ccx",
        "measure",
    }
)

SINGLE_QUBIT_GATES = frozenset({"h", "x", "y", "z", "s", "t"})
ROTATION_GATES = frozenset({"rx", "ry", "rz"})
TWO_QUBIT_CONTROLLED_GATES = frozenset({"cx", "cz"})


class GateInstruction(BaseModel):
    gate: AllowedGate
    targets: list[int] = Field(..., min_length=1)
    controls: list[int] = Field(default_factory=list)
    params: list[float] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_gate_shape(self) -> GateInstruction:
        all_qubits = self.targets + self.controls
        if any(q < 0 for q in all_qubits):
            raise ValueError("Qubit indices must be non-negative.")

        if len(set(self.targets)) != len(self.targets):
            raise ValueError(f"Gate '{self.gate}' contains duplicate target qubit indices.")

        if len(set(self.controls)) != len(self.controls):
            raise ValueError(f"Gate '{self.gate}' contains duplicate control qubit indices.")

        if set(self.targets) & set(self.controls):
            raise ValueError(
                f"Gate '{self.gate}' cannot use the same qubit as both control and target."
            )

        if any(not math.isfinite(p) for p in self.params):
            raise ValueError(f"Gate '{self.gate}' parameters must be finite numbers.")

        if self.gate in SINGLE_QUBIT_GATES:
            if len(self.targets) != 1 or len(self.controls) != 0 or len(self.params) != 0:
                raise ValueError(
                    f"Gate '{self.gate}' requires 1 target, 0 controls, and 0 params."
                )
        elif self.gate in ROTATION_GATES:
            if len(self.targets) != 1 or len(self.controls) != 0 or len(self.params) != 1:
                raise ValueError(
                    f"Gate '{self.gate}' requires 1 target, 0 controls, and 1 angle param (radians)."
                )
        elif self.gate in TWO_QUBIT_CONTROLLED_GATES:
            if len(self.targets) != 1 or len(self.controls) != 1 or len(self.params) != 0:
                raise ValueError(
                    f"Gate '{self.gate}' requires 1 target, 1 control, and 0 params."
                )
        elif self.gate == "swap":
            if len(self.targets) != 2 or len(self.controls) != 0 or len(self.params) != 0:
                raise ValueError("Gate 'swap' requires 2 targets, 0 controls, and 0 params.")
        elif self.gate == "ccx":
            if len(self.targets) != 1 or len(self.controls) != 2 or len(self.params) != 0:
                raise ValueError("Gate 'ccx' requires 1 target, 2 controls, and 0 params.")
        elif self.gate == "measure":
            if len(self.targets) < 1 or len(self.controls) != 0 or len(self.params) != 0:
                raise ValueError(
                    "Gate 'measure' requires at least 1 target, 0 controls, and 0 params."
                )

        return self


class CircuitSpec(BaseModel):
    num_qubits: int = Field(..., ge=1, le=12)
    gates: list[GateInstruction] = Field(default_factory=list)
    shots: int = Field(default=1024, ge=1, le=8192)

    @model_validator(mode="after")
    def validate_qubit_bounds(self) -> CircuitSpec:
        for idx, gate in enumerate(self.gates):
            for q in gate.targets + gate.controls:
                if q < 0 or q >= self.num_qubits:
                    raise ValueError(
                        f"Gate #{idx} ('{gate.gate}') references qubit {q}, "
                        f"which is out of range [0, {self.num_qubits - 1}]."
                    )
        return self


class ExecuteRequest(CircuitSpec):
    backend: Literal["aer", "mock"] = "aer"


class BlochVector(BaseModel):
    qubit: int
    x: float
    y: float
    z: float


class ExecutionResult(BaseModel):
    backend: str
    num_qubits: int
    shots: int
    bit_order: Literal["little_endian"] = "little_endian"
    bit_order_note: str = (
        "Qubit 0 (top row) is the rightmost bit in bitstrings and bit 0 in statevector indices."
    )
    statevector: list[tuple[float, float]]
    probabilities: dict[str, float]
    counts: dict[str, int]
    bloch_vectors: list[BlochVector]
    depth: int
    gate_count: int
    measurement_count: int


class ToQasmResponse(BaseModel):
    qasm: str
    python_code: str


class FromQasmRequest(BaseModel):
    qasm: str = Field(..., min_length=1)
    shots: int = Field(default=1024, ge=1, le=8192)


class FromCodeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=20000)
    shots: int = Field(default=1024, ge=1, le=8192)


class FromCodeResponse(BaseModel):
    circuit: CircuitSpec
    qasm: str
    stdout: str = ""