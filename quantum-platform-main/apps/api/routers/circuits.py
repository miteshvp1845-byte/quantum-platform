from __future__ import annotations

from fastapi import APIRouter, HTTPException

from models.circuit import (
    CircuitSpec,
    ExecuteRequest,
    ExecutionResult,
    FromCodeRequest,
    FromCodeResponse,
    FromQasmRequest,
    ToQasmResponse,
)
from quantum import MockBackend, QiskitAerBackend
from quantum.converters import (
    CircuitConversionError,
    circuit_spec_to_python,
    circuit_spec_to_qasm3,
    qasm3_to_circuit_spec,
)
from quantum.sandbox import SandboxExecutionError, execute_qiskit_code_safely

router = APIRouter(prefix="/api/circuits", tags=["circuits"])

_aer_backend = QiskitAerBackend()
_mock_backend = MockBackend()


@router.post("/execute", response_model=ExecutionResult)
def execute_circuit(payload: ExecuteRequest) -> ExecutionResult:
    circuit = CircuitSpec(
        num_qubits=payload.num_qubits,
        gates=payload.gates,
        shots=payload.shots,
    )
    backend = _mock_backend if payload.backend == "mock" else _aer_backend
    try:
        return backend.run(circuit)
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error_type": type(exc).__name__,
                "message": str(exc),
                "hint": "Check qubit indices, gate parameters, and shot count.",
            },
        ) from exc


@router.post("/to-qasm", response_model=ToQasmResponse)
def circuit_to_qasm(circuit: CircuitSpec) -> ToQasmResponse:
    try:
        return ToQasmResponse(
            qasm=circuit_spec_to_qasm3(circuit),
            python_code=circuit_spec_to_python(circuit),
        )
    except CircuitConversionError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error_type": "CircuitConversionError",
                "message": exc.message,
                "hint": exc.hint,
            },
        ) from exc


@router.post("/from-qasm", response_model=CircuitSpec)
def circuit_from_qasm(payload: FromQasmRequest) -> CircuitSpec:
    try:
        return qasm3_to_circuit_spec(payload.qasm, shots=payload.shots)
    except CircuitConversionError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error_type": "QASM3ParseError",
                "message": exc.message,
                "line": exc.line,
                "hint": exc.hint,
            },
        ) from exc


@router.post("/from-code", response_model=FromCodeResponse)
def circuit_from_code(payload: FromCodeRequest) -> FromCodeResponse:
    try:
        circuit, stdout = execute_qiskit_code_safely(
            payload.code,
            shots=payload.shots,
            timeout_seconds=5.0,
        )
        qasm = circuit_spec_to_qasm3(circuit)
        return FromCodeResponse(circuit=circuit, qasm=qasm, stdout=stdout)
    except SandboxExecutionError as exc:
        raise HTTPException(status_code=400, detail=exc.detail.model_dump()) from exc
    except CircuitConversionError as exc:
        raise HTTPException(
            status_code=400,
            detail={
                "error_type": "CircuitConversionError",
                "message": exc.message,
                "hint": exc.hint,
            },
        ) from exc