from __future__ import annotations

import numpy as np
from qiskit.quantum_info import DensityMatrix, Statevector, partial_trace

from models.circuit import BlochVector

_PAULI_X = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
_PAULI_Y = np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=np.complex128)
_PAULI_Z = np.array([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)


def _clean_float(value: float, tol: float = 1e-12) -> float:
    val = float(value)
    return 0.0 if abs(val) < tol else round(val, 10)


def statevector_to_pairs(sv: Statevector | np.ndarray) -> list[tuple[float, float]]:
    arr = np.asarray(sv, dtype=np.complex128)
    return [(_clean_float(z.real), _clean_float(z.imag)) for z in arr]


def statevector_to_probabilities(
    sv: Statevector | np.ndarray,
    num_qubits: int,
) -> dict[str, float]:
    """Return little-endian bitstring probabilities ('q_{n-1}...q_0')."""
    arr = np.asarray(sv, dtype=np.complex128)
    probs = np.abs(arr) ** 2
    return {
        format(idx, f"0{num_qubits}b"): _clean_float(prob)
        for idx, prob in enumerate(probs)
    }


def compute_bloch_vectors(
    sv: Statevector | np.ndarray,
    num_qubits: int,
) -> list[BlochVector]:
    """
    Compute per-qubit Bloch vectors (x, y, z) by tracing out all other qubits
    from the full density matrix.
    """
    dm = DensityMatrix(np.asarray(sv, dtype=np.complex128))
    vectors: list[BlochVector] = []

    for qubit in range(num_qubits):
        if num_qubits == 1:
            rho = dm
        else:
            trace_out = [q for q in range(num_qubits) if q != qubit]
            rho = partial_trace(dm, trace_out)

        rho_mat = np.asarray(rho.data, dtype=np.complex128)
        x = _clean_float(np.real(np.trace(rho_mat @ _PAULI_X)))
        y = _clean_float(np.real(np.trace(rho_mat @ _PAULI_Y)))
        z = _clean_float(np.real(np.trace(rho_mat @ _PAULI_Z)))
        vectors.append(BlochVector(qubit=qubit, x=x, y=y, z=z))

    return vectors