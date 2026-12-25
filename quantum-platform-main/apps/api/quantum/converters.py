from __future__ import annotations

import math

from qiskit import QuantumCircuit, qasm3
from qiskit.circuit import ParameterExpression

from models.circuit import ALLOWED_GATES, CircuitSpec, GateInstruction


class CircuitConversionError(Exception):
    """Raised when converting between CircuitSpec, Qiskit, and OpenQASM 3 fails."""

    def __init__(self, message: str, *, line: int | None = None, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.line = line
        self.hint = hint


def circuit_spec_to_qiskit(
    circuit: CircuitSpec,
    *,
    include_measurements: bool = True,
) -> QuantumCircuit:
    """Convert canonical CircuitSpec into a Qiskit QuantumCircuit (little-endian)."""
    has_measures = include_measurements and any(g.gate == "measure" for g in circuit.gates)
    qc = (
        QuantumCircuit(circuit.num_qubits, circuit.num_qubits)
        if has_measures
        else QuantumCircuit(circuit.num_qubits)
    )

    for inst in circuit.gates:
        g = inst.gate
        t = inst.targets
        c = inst.controls
        p = inst.params

        if g == "h":
            qc.h(t[0])
        elif g == "x":
            qc.x(t[0])
        elif g == "y":
            qc.y(t[0])
        elif g == "z":
            qc.z(t[0])
        elif g == "s":
            qc.s(t[0])
        elif g == "t":
            qc.t(t[0])
        elif g == "rx":
            qc.rx(p[0], t[0])
        elif g == "ry":
            qc.ry(p[0], t[0])
        elif g == "rz":
            qc.rz(p[0], t[0])
        elif g == "cx":
            qc.cx(c[0], t[0])
        elif g == "cz":
            qc.cz(c[0], t[0])
        elif g == "swap":
            qc.swap(t[0], t[1])
        elif g == "ccx":
            qc.ccx(c[0], c[1], t[0])
        elif g == "measure":
            if include_measurements:
                for q in t:
                    qc.measure(q, q)

    return qc


def qiskit_to_circuit_spec(qc: QuantumCircuit, shots: int = 1024) -> CircuitSpec:
    """Convert a Qiskit QuantumCircuit into the canonical CircuitSpec."""
    if qc.num_qubits < 1 or qc.num_qubits > 12:
        raise CircuitConversionError(
            f"Circuit has {qc.num_qubits} qubits; supported range is 1 to 12.",
            hint="Adjust QuantumCircuit(num_qubits) to between 1 and 12 qubits.",
        )

    gates: list[GateInstruction] = []
    for inst in qc.data:
        op = inst.operation
        name = op.name.lower()
        q_indices = [qc.find_bit(q).index for q in inst.qubits]

        if name in {"barrier", "id"}:
            continue

        if name not in ALLOWED_GATES:
            raise CircuitConversionError(
                f"Gate '{op.name}' is not supported by the canonical circuit schema.",
                hint=f"Use only supported gates: {', '.join(sorted(ALLOWED_GATES))}.",
            )

        params: list[float] = []
        for raw_param in op.params:
            if isinstance(raw_param, ParameterExpression):
                raise CircuitConversionError(
                    f"Gate '{op.name}' has an unbound symbolic parameter '{raw_param}'.",
                    hint="Bind all symbolic parameters to numeric floats before converting.",
                )
            val = float(raw_param)
            if not math.isfinite(val):
                raise CircuitConversionError(f"Gate '{op.name}' has a non-finite parameter.")
            params.append(val)

        if name in {"h", "x", "y", "z", "s", "t"}:
            gates.append(GateInstruction(gate=name, targets=[q_indices[0]]))
        elif name in {"rx", "ry", "rz"}:
            gates.append(GateInstruction(gate=name, targets=[q_indices[0]], params=[params[0]]))
        elif name in {"cx", "cz"}:
            gates.append(GateInstruction(gate=name, controls=[q_indices[0]], targets=[q_indices[1]]))
        elif name == "swap":
            gates.append(GateInstruction(gate="swap", targets=[q_indices[0], q_indices[1]]))
        elif name == "ccx":
            gates.append(
                GateInstruction(
                    gate="ccx",
                    controls=[q_indices[0], q_indices[1]],
                    targets=[q_indices[2]],
                )
            )
        elif name == "measure":
            gates.append(GateInstruction(gate="measure", targets=q_indices))

    try:
        return CircuitSpec(num_qubits=qc.num_qubits, gates=gates, shots=shots)
    except Exception as exc:
        raise CircuitConversionError(
            f"Converted circuit failed schema validation: {exc}",
            hint="Verify qubit indices and gate parameters.",
        ) from exc


def circuit_spec_to_qasm3(circuit: CircuitSpec) -> str:
    """Serialize CircuitSpec to OpenQASM 3.0."""
    qc = circuit_spec_to_qiskit(circuit, include_measurements=True)
    return qasm3.dumps(qc)


def qasm3_to_circuit_spec(qasm: str, shots: int = 1024) -> CircuitSpec:
    """Parse OpenQASM 3.0 source into canonical CircuitSpec."""
    try:
        qc = qasm3.loads(qasm)
    except Exception as exc:
        raise CircuitConversionError(
            f"Failed to parse OpenQASM 3 source: {exc}",
            hint="Ensure the code starts with 'OPENQASM 3.0;', includes 'stdgates.inc', and uses valid qubit declarations.",
        ) from exc

    return qiskit_to_circuit_spec(qc, shots=shots)


def circuit_spec_to_python(circuit: CircuitSpec) -> str:
    """Generate clean Qiskit Python source representing the CircuitSpec."""
    has_measures = any(g.gate == "measure" for g in circuit.gates)
    lines = [
        "from qiskit import QuantumCircuit",
        "",
        "# Convention: qubit 0 is the rightmost bit in Qiskit bitstrings (little-endian).",
        (
            f"qc = QuantumCircuit({circuit.num_qubits}, {circuit.num_qubits})"
            if has_measures
            else f"qc = QuantumCircuit({circuit.num_qubits})"
        ),
    ]

    for inst in circuit.gates:
        g = inst.gate
        t = inst.targets
        c = inst.controls
        p = inst.params

        if g in {"h", "x", "y", "z", "s", "t"}:
            lines.append(f"qc.{g}({t[0]})")
        elif g in {"rx", "ry", "rz"}:
            lines.append(f"qc.{g}({p[0]:.6g}, {t[0]})")
        elif g in {"cx", "cz"}:
            lines.append(f"qc.{g}({c[0]}, {t[0]})")
        elif g == "swap":
            lines.append(f"qc.swap({t[0]}, {t[1]})")
        elif g == "ccx":
            lines.append(f"qc.ccx({c[0]}, {c[1]}, {t[0]})")
        elif g == "measure":
            for q in t:
                lines.append(f"qc.measure({q}, {q})")

    return "\n".join(lines) + "\n"