from __future__ import annotations

from qiskit import ClassicalRegister, transpile
from qiskit_aer import AerSimulator

from models.circuit import CircuitSpec, ExecutionResult

from .analysis import (
    compute_bloch_vectors,
    statevector_to_pairs,
    statevector_to_probabilities,
)
from .base import QuantumBackend
from .converters import circuit_spec_to_qiskit


class QiskitAerBackend(QuantumBackend):
    """Quantum simulation backend powered by Qiskit AerSimulator."""

    name = "qiskit_aer"

    def __init__(self) -> None:
        self._sv_sim = AerSimulator(method="statevector")
        self._counts_sim = AerSimulator()

    def run(self, circuit: CircuitSpec) -> ExecutionResult:
        qc_sv = circuit_spec_to_qiskit(circuit, include_measurements=False)
        depth = int(qc_sv.depth())
        gate_count = int(qc_sv.size())
        measurement_count = sum(1 for g in circuit.gates if g.gate == "measure")

        qc_sv.save_statevector()
        t_sv = transpile(qc_sv, self._sv_sim, optimization_level=0)
        sv_res = self._sv_sim.run(t_sv).result()
        statevector = sv_res.get_statevector(t_sv)

        qc_counts = circuit_spec_to_qiskit(circuit, include_measurements=True)
        if qc_counts.num_clbits == 0:
            qc_counts.add_register(ClassicalRegister(circuit.num_qubits, "c"))
            qc_counts.measure(range(circuit.num_qubits), range(circuit.num_qubits))

        t_counts = transpile(qc_counts, self._counts_sim, optimization_level=0)
        counts_res = self._counts_sim.run(t_counts, shots=circuit.shots).result()
        raw_counts = counts_res.get_counts(t_counts)
        counts = {str(k): int(v) for k, v in sorted(raw_counts.items())}

        return ExecutionResult(
            backend=self.name,
            num_qubits=circuit.num_qubits,
            shots=circuit.shots,
            statevector=statevector_to_pairs(statevector),
            probabilities=statevector_to_probabilities(statevector, circuit.num_qubits),
            counts=counts,
            bloch_vectors=compute_bloch_vectors(statevector, circuit.num_qubits),
            depth=depth,
            gate_count=gate_count,
            measurement_count=measurement_count,
        )