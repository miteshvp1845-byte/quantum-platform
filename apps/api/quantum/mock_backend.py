from __future__ import annotations

import math

import numpy as np

from models.circuit import BlochVector, CircuitSpec, ExecutionResult

from .base import QuantumBackend

_SINGLE_GATES: dict[str, np.ndarray] = {
    "h": np.array([[1.0, 1.0], [1.0, -1.0]], dtype=np.complex128) / math.sqrt(2.0),
    "x": np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128),
    "y": np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=np.complex128),
    "z": np.array([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128),
    "s": np.array([[1.0, 0.0], [0.0, 1.0j]], dtype=np.complex128),
    "t": np.array([[1.0, 0.0], [0.0, np.exp(1.0j * math.pi / 4.0)]], dtype=np.complex128),
}


def _rot_gate(name: str, theta: float) -> np.ndarray:
    c = math.cos(theta / 2.0)
    s = math.sin(theta / 2.0)
    if name == "rx":
        return np.array([[c, -1.0j * s], [-1.0j * s, c]], dtype=np.complex128)
    if name == "ry":
        return np.array([[c, -s], [s, c]], dtype=np.complex128)
    return np.array(
        [[np.exp(-0.5j * theta), 0.0], [0.0, np.exp(0.5j * theta)]],
        dtype=np.complex128,
    )


class MockBackend(QuantumBackend):
    """Lightweight pure-NumPy backend (no Qiskit dependency) for frontend development."""

    name = "mock"

    def __init__(self, seed: int = 42) -> None:
        self._rng = np.random.default_rng(seed)

    def run(self, circuit: CircuitSpec) -> ExecutionResult:
        n = circuit.num_qubits
        state = np.zeros(1 << n, dtype=np.complex128)
        state[0] = 1.0

        qubit_layers = [0] * n
        gate_count = 0
        measurement_count = 0

        for inst in circuit.gates:
            g = inst.gate
            if g == "measure":
                measurement_count += len(inst.targets)
                continue

            gate_count += 1
            involved = inst.targets + inst.controls
            layer = max(qubit_layers[q] for q in involved) + 1
            for q in involved:
                qubit_layers[q] = layer

            if g in _SINGLE_GATES:
                state = self._apply_controlled(state, _SINGLE_GATES[g], [], inst.targets[0])
            elif g in {"rx", "ry", "rz"}:
                state = self._apply_controlled(
                    state, _rot_gate(g, inst.params[0]), [], inst.targets[0]
                )
            elif g == "cx":
                state = self._apply_controlled(
                    state, _SINGLE_GATES["x"], inst.controls, inst.targets[0]
                )
            elif g == "cz":
                state = self._apply_controlled(
                    state, _SINGLE_GATES["z"], inst.controls, inst.targets[0]
                )
            elif g == "ccx":
                state = self._apply_controlled(
                    state, _SINGLE_GATES["x"], inst.controls, inst.targets[0]
                )
            elif g == "swap":
                state = self._apply_swap(state, inst.targets[0], inst.targets[1])

        probs = np.abs(state) ** 2
        probs /= probs.sum()

        bitstrings = [format(i, f"0{n}b") for i in range(1 << n)]
        sampled = self._rng.multinomial(circuit.shots, probs)
        counts = {
            bitstrings[i]: int(sampled[i]) for i in range(1 << n) if int(sampled[i]) > 0
        }

        bloch_vectors = [self._bloch_for_qubit(state, n, q) for q in range(n)]

        return ExecutionResult(
            backend=self.name,
            num_qubits=n,
            shots=circuit.shots,
            statevector=[(round(float(z.real), 10), round(float(z.imag), 10)) for z in state],
            probabilities={bitstrings[i]: round(float(probs[i]), 10) for i in range(1 << n)},
            counts=counts,
            bloch_vectors=bloch_vectors,
            depth=max(qubit_layers, default=0),
            gate_count=gate_count,
            measurement_count=measurement_count,
        )

    @staticmethod
    def _apply_controlled(
        state: np.ndarray,
        mat: np.ndarray,
        controls: list[int],
        target: int,
    ) -> np.ndarray:
        out = state.copy()
        t_mask = 1 << target
        c_mask = 0
        for c in controls:
            c_mask |= 1 << c

        for i in range(len(state)):
            if (i & t_mask) == 0 and (i & c_mask) == c_mask:
                j = i | t_mask
                a0, a1 = state[i], state[j]
                out[i] = mat[0, 0] * a0 + mat[0, 1] * a1
                out[j] = mat[1, 0] * a0 + mat[1, 1] * a1
        return out

    @staticmethod
    def _apply_swap(state: np.ndarray, q0: int, q1: int) -> np.ndarray:
        out = state.copy()
        m0, m1 = 1 << q0, 1 << q1
        for i in range(len(state)):
            b0 = (i & m0) != 0
            b1 = (i & m1) != 0
            if not b0 and b1:
                j = (i | m0) & ~m1
                out[i], out[j] = state[j], state[i]
        return out

    @staticmethod
    def _bloch_for_qubit(state: np.ndarray, n: int, qubit: int) -> BlochVector:
        bit = 1 << qubit
        rho01 = 0.0j
        rho00 = 0.0
        rho11 = 0.0
        for i in range(1 << n):
            if (i & bit) == 0:
                j = i | bit
                a0, a1 = state[i], state[j]
                rho00 += float(abs(a0) ** 2)
                rho11 += float(abs(a1) ** 2)
                rho01 += a0 * np.conj(a1)
        x = round(float(2.0 * rho01.real), 10)
        y = round(float(-2.0 * rho01.imag), 10)
        z = round(float(rho00 - rho11), 10)
        return BlochVector(qubit=qubit, x=x, y=y, z=z)