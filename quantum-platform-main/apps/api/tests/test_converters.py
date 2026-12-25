import math

import pytest

from models.circuit import CircuitSpec, GateInstruction
from quantum.converters import (
    CircuitConversionError,
    circuit_spec_to_python,
    circuit_spec_to_qasm3,
    qasm3_to_circuit_spec,
)


def test_qasm3_roundtrip():
    original = CircuitSpec(
        num_qubits=2,
        gates=[
            GateInstruction(gate="h", targets=[0]),
            GateInstruction(gate="rx", targets=[1], params=[math.pi / 2]),
            GateInstruction(gate="cx", controls=[0], targets=[1]),
            GateInstruction(gate="measure", targets=[0]),
            GateInstruction(gate="measure", targets=[1]),
        ],
        shots=512,
    )
    qasm = circuit_spec_to_qasm3(original)
    assert "OPENQASM 3.0;" in qasm

    restored = qasm3_to_circuit_spec(qasm, shots=512)
    assert restored.num_qubits == original.num_qubits
    assert restored.shots == 512
    assert len(restored.gates) == len(original.gates)
    assert [g.gate for g in restored.gates] == ["h", "rx", "cx", "measure", "measure"]
    assert restored.gates[1].params[0] == pytest.approx(math.pi / 2, abs=1e-6)


def test_python_code_generation():
    circuit = CircuitSpec(
        num_qubits=2,
        gates=[
            GateInstruction(gate="h", targets=[0]),
            GateInstruction(gate="cx", controls=[0], targets=[1]),
        ],
    )
    py_src = circuit_spec_to_python(circuit)
    assert "QuantumCircuit(2)" in py_src
    assert "qc.h(0)" in py_src
    assert "qc.cx(0, 1)" in py_src


def test_invalid_qasm3_raises_conversion_error():
    with pytest.raises(CircuitConversionError):
        qasm3_to_circuit_spec("NOT VALID QASM;")