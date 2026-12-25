from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_execute_endpoint_bell():
    resp = client.post(
        "/api/circuits/execute",
        json={
            "num_qubits": 2,
            "gates": [
                {"gate": "h", "targets": [0], "controls": [], "params": []},
                {"gate": "cx", "targets": [1], "controls": [0], "params": []},
            ],
            "shots": 256,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["backend"] == "qiskit_aer"
    assert data["depth"] == 2
    assert data["gate_count"] == 2
    assert set(data["counts"].keys()).issubset({"00", "11"})


def test_invalid_inputs_rejected():
    r1 = client.post("/api/circuits/execute", json={"num_qubits": 13, "gates": [], "shots": 100})
    assert r1.status_code == 422

    r2 = client.post("/api/circuits/execute", json={"num_qubits": 1, "gates": [], "shots": 9000})
    assert r2.status_code == 422

    r3 = client.post(
        "/api/circuits/execute",
        json={
            "num_qubits": 1,
            "gates": [{"gate": "u3", "targets": [0], "controls": [], "params": [0.1, 0.2, 0.3]}],
            "shots": 100,
        },
    )
    assert r3.status_code == 422

    r4 = client.post(
        "/api/circuits/execute",
        json={
            "num_qubits": 2,
            "gates": [{"gate": "h", "targets": [2], "controls": [], "params": []}],
            "shots": 100,
        },
    )
    assert r4.status_code == 422


def test_to_and_from_qasm_endpoints():
    circuit = {
        "num_qubits": 2,
        "gates": [
            {"gate": "h", "targets": [0], "controls": [], "params": []},
            {"gate": "cx", "targets": [1], "controls": [0], "params": []},
        ],
        "shots": 500,
    }
    to_resp = client.post("/api/circuits/to-qasm", json=circuit)
    assert to_resp.status_code == 200
    qasm = to_resp.json()["qasm"]
    assert "OPENQASM 3.0;" in qasm

    from_resp = client.post("/api/circuits/from-qasm", json={"qasm": qasm, "shots": 500})
    assert from_resp.status_code == 200
    parsed = from_resp.json()
    assert parsed["num_qubits"] == 2
    assert [g["gate"] for g in parsed["gates"]] == ["h", "cx"]


def test_from_code_valid_and_sandbox_blocks():
    valid_code = """
from qiskit import QuantumCircuit
qc = QuantumCircuit(2)
qc.h(0)
qc.cx(0, 1)
"""
    ok_resp = client.post("/api/circuits/from-code", json={"code": valid_code, "shots": 256})
    assert ok_resp.status_code == 200
    assert [g["gate"] for g in ok_resp.json()["circuit"]["gates"]] == ["h", "cx"]

    blocked_resp = client.post(
        "/api/circuits/from-code",
        json={"code": "import os\nos.listdir('.')", "shots": 256},
    )
    assert blocked_resp.status_code == 400
    assert blocked_resp.json()["detail"]["error_type"] == "SecurityViolation"

    timeout_resp = client.post(
        "/api/circuits/from-code",
        json={"code": "while True:\n    pass", "shots": 256},
    )
    assert timeout_resp.status_code == 400
    assert timeout_resp.json()["detail"]["error_type"] == "TimeoutError"