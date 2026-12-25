import math

from models.challenge import GradingCriteria
from models.circuit import CircuitSpec, GateInstruction
from quantum.grading import grade_circuit


def test_grader_statevector_equiv_ignores_global_phase():
    student = CircuitSpec(
        num_qubits=1,
        gates=[
            GateInstruction(gate="x", targets=[0]),
            GateInstruction(gate="z", targets=[0]),
        ],
    )
    criteria = GradingCriteria(
        target_statevector=[(0.0, 0.0), (1.0, 0.0)],
        check_statevector=True,
    )
    res = grade_circuit(student, criteria)
    assert res.passed is True
    assert res.score == 100.0


def test_grader_statevector_mismatch():
    student = CircuitSpec(
        num_qubits=1,
        gates=[GateInstruction(gate="h", targets=[0])],
    )
    criteria = GradingCriteria(
        target_statevector=[(0.0, 0.0), (1.0, 0.0)],
        check_statevector=True,
    )
    res = grade_circuit(student, criteria)
    assert res.passed is False
    assert res.checks[0].name == "statevector_match"
    assert res.checks[0].passed is False


def test_grader_distribution_tvd():
    student = CircuitSpec(
        num_qubits=2,
        gates=[
            GateInstruction(gate="h", targets=[0]),
            GateInstruction(gate="cx", controls=[0], targets=[1]),
        ],
    )
    passing_criteria = GradingCriteria(
        check_statevector=False,
        check_distribution=True,
        target_distribution={"00": 0.49, "01": 0.0, "10": 0.0, "11": 0.51},
        tvd_tolerance=0.05,
    )
    assert grade_circuit(student, passing_criteria).passed is True

    failing_criteria = GradingCriteria(
        check_statevector=False,
        check_distribution=True,
        target_distribution={"00": 1.0, "01": 0.0, "10": 0.0, "11": 0.0},
        tvd_tolerance=0.05,
    )
    assert grade_circuit(student, failing_criteria).passed is False


def test_grader_unitary_equiv_ignores_global_phase():
    student = CircuitSpec(
        num_qubits=1,
        gates=[GateInstruction(gate="rz", targets=[0], params=[math.pi])],
    )
    criteria = GradingCriteria(
        target_circuit=CircuitSpec(
            num_qubits=1,
            gates=[GateInstruction(gate="z", targets=[0])],
        ),
        check_statevector=False,
        check_unitary=True,
    )
    res = grade_circuit(student, criteria)
    assert res.passed is True


def test_grader_constraints():
    student = CircuitSpec(
        num_qubits=2,
        gates=[
            GateInstruction(gate="h", targets=[0]),
            GateInstruction(gate="x", targets=[1]),
            GateInstruction(gate="cx", controls=[0], targets=[1]),
        ],
    )
    criteria = GradingCriteria(
        check_statevector=False,
        max_gates=2,
        max_depth=1,
        allowed_gates=["h", "cx"],
    )
    res = grade_circuit(student, criteria)
    assert res.passed is False
    failed = {c.name for c in res.checks if not c.passed}
    assert failed == {"allowed_gates", "max_gates", "max_depth"}