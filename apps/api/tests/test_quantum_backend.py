import math

import pytest

from models.circuit import CircuitSpec, GateInstruction
from quantum import MockBackend, QiskitAerBackend


@pytest.fixture(params=[QiskitAerBackend, MockBackend])
def backend(request):
    return request.param()


def test_single_hadamard(backend):
    circuit = CircuitSpec(
        num_qubits=1,
        gates=[GateInstruction(gate="h", targets=[0])],
        shots=1000,
    )
    res = backend.run(circuit)

    inv_s2 = 1.0 / math.sqrt(2.0)
    assert res.statevector[0] == pytest.approx((inv_s2, 0.0), abs=1e-6)
    assert res.statevector[1] == pytest.approx((inv_s2, 0.0), abs=1e-6)
    assert res.probabilities == pytest.approx({"0": 0.5, "1": 0.5}, abs=1e-6)
    assert res.bloch_vectors[0].x == pytest.approx(1.0, abs=1e-6)
    assert res.bloch_vectors[0].y == pytest.approx(0.0, abs=1e-6)
    assert res.bloch_vectors[0].z == pytest.approx(0.0, abs=1e-6)
    assert res.depth == 1
    assert res.gate_count == 1
    assert sum(res.counts.values()) == 1000


def test_bell_state(backend):
    circuit = CircuitSpec(
        num_qubits=2,
        gates=[
            GateInstruction(gate="h", targets=[0]),
            GateInstruction(gate="cx", controls=[0], targets=[1]),
        ],
        shots=1024,
    )
    res = backend.run(circuit)

    inv_s2 = 1.0 / math.sqrt(2.0)
    assert res.statevector[0] == pytest.approx((inv_s2, 0.0), abs=1e-6)
    assert res.statevector[1] == pytest.approx((0.0, 0.0), abs=1e-6)
    assert res.statevector[2] == pytest.approx((0.0, 0.0), abs=1e-6)
    assert res.statevector[3] == pytest.approx((inv_s2, 0.0), abs=1e-6)

    assert res.probabilities == pytest.approx(
        {"00": 0.5, "01": 0.0, "10": 0.0, "11": 0.5}, abs=1e-6
    )
    assert set(res.counts.keys()).issubset({"00", "11"})
    assert sum(res.counts.values()) == 1024

    for bv in res.bloch_vectors:
        assert bv.x == pytest.approx(0.0, abs=1e-6)
        assert bv.y == pytest.approx(0.0, abs=1e-6)
        assert bv.z == pytest.approx(0.0, abs=1e-6)

    assert res.depth == 2
    assert res.gate_count == 2


def test_ghz_state(backend):
    circuit = CircuitSpec(
        num_qubits=3,
        gates=[
            GateInstruction(gate="h", targets=[0]),
            GateInstruction(gate="cx", controls=[0], targets=[1]),
            GateInstruction(gate="cx", controls=[1], targets=[2]),
        ],
        shots=512,
    )
    res = backend.run(circuit)

    inv_s2 = 1.0 / math.sqrt(2.0)
    assert res.statevector[0] == pytest.approx((inv_s2, 0.0), abs=1e-6)
    assert res.statevector[7] == pytest.approx((inv_s2, 0.0), abs=1e-6)
    for idx in range(1, 7):
        assert res.statevector[idx] == pytest.approx((0.0, 0.0), abs=1e-6)

    assert res.probabilities["000"] == pytest.approx(0.5, abs=1e-6)
    assert res.probabilities["111"] == pytest.approx(0.5, abs=1e-6)
    assert set(res.counts.keys()).issubset({"000", "111"})
    assert res.depth == 3
    assert res.gate_count == 3


def test_little_endian_bit_ordering(backend):
    circuit = CircuitSpec(
        num_qubits=2,
        gates=[GateInstruction(gate="x", targets=[0])],
        shots=200,
    )
    res = backend.run(circuit)

    assert res.bit_order == "little_endian"
    assert res.counts == {"01": 200}
    assert res.probabilities["01"] == pytest.approx(1.0, abs=1e-6)
    assert res.statevector[1] == pytest.approx((1.0, 0.0), abs=1e-6)
    assert res.statevector[2] == pytest.approx((0.0, 0.0), abs=1e-6)
    assert res.bloch_vectors[0].z == pytest.approx(-1.0, abs=1e-6)
    assert res.bloch_vectors[1].z == pytest.approx(1.0, abs=1e-6)