from __future__ import annotations

import numpy as np
from qiskit.quantum_info import Operator, Statevector, state_fidelity

from models.challenge import CheckResult, GradeResult, GradingCriteria
from models.circuit import CircuitSpec

from .analysis import statevector_to_probabilities
from .converters import circuit_spec_to_qiskit


def _pairs_to_complex_array(pairs: list[tuple[float, float]]) -> np.ndarray:
    return np.array([complex(re, im) for re, im in pairs], dtype=np.complex128)


def _matrix_pairs_to_complex_array(
    matrix: list[list[tuple[float, float]]],
) -> np.ndarray:
    return np.array(
        [[complex(re, im) for re, im in row] for row in matrix],
        dtype=np.complex128,
    )


def total_variation_distance(
    p: dict[str, float],
    q: dict[str, float],
) -> float:
    keys = set(p.keys()) | set(q.keys())
    return 0.5 * sum(abs(p.get(k, 0.0) - q.get(k, 0.0)) for k in keys)


def grade_circuit(circuit: CircuitSpec, criteria: GradingCriteria) -> GradeResult:
    """
    Grade a student's CircuitSpec against challenge criteria:
    - Constraint checks (allowed_gates, max_gates, max_depth)
    - Statevector equivalence up to global phase (Statevector.equiv)
    - Measurement distribution Total Variation Distance (TVD)
    - Unitary equivalence up to global phase (Operator.equiv)
    """
    checks: list[CheckResult] = []
    qc_no_meas = circuit_spec_to_qiskit(circuit, include_measurements=False)
    gate_count = int(qc_no_meas.size())
    depth = int(qc_no_meas.depth())

    if criteria.allowed_gates is not None:
        allowed = set(criteria.allowed_gates) | {"measure"}
        disallowed = sorted({g.gate for g in circuit.gates if g.gate not in allowed})
        if disallowed:
            checks.append(
                CheckResult(
                    name="allowed_gates",
                    passed=False,
                    message=(
                        f"Disallowed gate(s) used: {', '.join(disallowed)}. "
                        f"Allowed: {', '.join(criteria.allowed_gates)}."
                    ),
                )
            )
        else:
            checks.append(
                CheckResult(
                    name="allowed_gates",
                    passed=True,
                    message="All gates comply with the allowed gate set.",
                )
            )

    if criteria.max_gates is not None:
        passed_gates = gate_count <= criteria.max_gates
        checks.append(
            CheckResult(
                name="max_gates",
                passed=passed_gates,
                metric=float(gate_count),
                message=(
                    f"Gate count {gate_count} <= {criteria.max_gates}."
                    if passed_gates
                    else f"Gate count {gate_count} exceeds maximum {criteria.max_gates}."
                ),
            )
        )

    if criteria.max_depth is not None:
        passed_depth = depth <= criteria.max_depth
        checks.append(
            CheckResult(
                name="max_depth",
                passed=passed_depth,
                metric=float(depth),
                message=(
                    f"Circuit depth {depth} <= {criteria.max_depth}."
                    if passed_depth
                    else f"Circuit depth {depth} exceeds maximum {criteria.max_depth}."
                ),
            )
        )

    target_qc = (
        circuit_spec_to_qiskit(criteria.target_circuit, include_measurements=False)
        if criteria.target_circuit is not None
        else None
    )

    student_sv = Statevector.from_instruction(qc_no_meas)

    if criteria.check_statevector:
        target_sv: Statevector | None = None
        if criteria.target_statevector is not None:
            target_sv = Statevector(_pairs_to_complex_array(criteria.target_statevector))
        elif target_qc is not None:
            target_sv = Statevector.from_instruction(target_qc)

        if target_sv is not None:
            if student_sv.dim != target_sv.dim:
                checks.append(
                    CheckResult(
                        name="statevector_match",
                        passed=False,
                        metric=0.0,
                        message=(
                            f"Qubit count mismatch: expected {target_sv.num_qubits}, "
                            f"got {student_sv.num_qubits}."
                        ),
                    )
                )
            else:
                equiv = bool(student_sv.equiv(target_sv, atol=criteria.atol))
                fidelity = float(state_fidelity(student_sv, target_sv))
                checks.append(
                    CheckResult(
                        name="statevector_match",
                        passed=equiv,
                        metric=round(fidelity, 8),
                        message=(
                            f"Statevector matches target (fidelity={fidelity:.6f})."
                            if equiv
                            else f"Statevector does not match target (fidelity={fidelity:.6f})."
                        ),
                    )
                )

    if criteria.check_distribution:
        target_dist = criteria.target_distribution
        if target_dist is None and target_qc is not None:
            ref_sv = Statevector.from_instruction(target_qc)
            target_dist = statevector_to_probabilities(ref_sv, criteria.target_circuit.num_qubits)

        if target_dist is not None:
            student_dist = statevector_to_probabilities(student_sv, circuit.num_qubits)
            tvd = total_variation_distance(student_dist, target_dist)
            passed_tvd = tvd <= criteria.tvd_tolerance
            checks.append(
                CheckResult(
                    name="distribution_match",
                    passed=passed_tvd,
                    metric=round(tvd, 8),
                    message=(
                        f"Total variation distance {tvd:.6f} <= {criteria.tvd_tolerance}."
                        if passed_tvd
                        else f"Total variation distance {tvd:.6f} exceeds tolerance {criteria.tvd_tolerance}."
                    ),
                )
            )

    if criteria.check_unitary:
        target_op: Operator | None = None
        if criteria.target_unitary is not None:
            target_op = Operator(_matrix_pairs_to_complex_array(criteria.target_unitary))
        elif target_qc is not None:
            target_op = Operator(target_qc)

        if target_op is not None:
            student_op = Operator(qc_no_meas)
            if student_op.dim != target_op.dim:
                checks.append(
                    CheckResult(
                        name="unitary_match",
                        passed=False,
                        message=(
                            f"Unitary dimension mismatch: expected {target_op.dim}, "
                            f"got {student_op.dim}."
                        ),
                    )
                )
            else:
                equiv_op = bool(student_op.equiv(target_op, atol=criteria.atol))
                checks.append(
                    CheckResult(
                        name="unitary_match",
                        passed=equiv_op,
                        message=(
                            "Circuit unitary matches target up to global phase."
                            if equiv_op
                            else "Circuit unitary does not match target."
                        ),
                    )
                )

    if not checks:
        return GradeResult(
            passed=True,
            score=100.0,
            checks=[],
            feedback="No grading checks configured; circuit accepted.",
        )

    passed_count = sum(1 for c in checks if c.passed)
    all_passed = passed_count == len(checks)
    score = round(100.0 * passed_count / len(checks), 2)
    failed_msgs = [c.message for c in checks if not c.passed]
    feedback = (
        "All checks passed!"
        if all_passed
        else "Some checks failed: " + " ".join(failed_msgs)
    )

    return GradeResult(
        passed=all_passed,
        score=score,
        checks=checks,
        feedback=feedback,
    )