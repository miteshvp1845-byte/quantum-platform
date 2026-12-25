from __future__ import annotations

import ast
import json
import subprocess
import sys

from models.circuit import CircuitSpec
from models.common import TutorErrorDetail

ALLOWED_IMPORT_ROOTS = frozenset({"qiskit", "math", "cmath", "numpy"})
FORBIDDEN_CALLS = frozenset(
    {
        "open",
        "eval",
        "exec",
        "compile",
        "__import__",
        "getattr",
        "setattr",
        "delattr",
        "globals",
        "locals",
        "vars",
        "dir",
        "breakpoint",
        "input",
        "exit",
        "quit",
    }
)


class SandboxExecutionError(Exception):
    def __init__(self, detail: TutorErrorDetail) -> None:
        super().__init__(detail.message)
        self.detail = detail


def _validate_ast(code: str) -> None:
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        raise SandboxExecutionError(
            TutorErrorDetail(
                error_type="SyntaxError",
                message=exc.msg or "Invalid Python syntax.",
                line=exc.lineno,
                column=exc.offset,
                hint="Check parentheses, colons, and indentation near the highlighted line.",
            )
        ) from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in ALLOWED_IMPORT_ROOTS:
                    raise SandboxExecutionError(
                        TutorErrorDetail(
                            error_type="SecurityViolation",
                            message=f"Import '{alias.name}' is not allowed in the circuit sandbox.",
                            line=node.lineno,
                            hint=f"Only imports from {', '.join(sorted(ALLOWED_IMPORT_ROOTS))} are permitted.",
                        )
                    )
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            root = module.split(".")[0]
            if root not in ALLOWED_IMPORT_ROOTS:
                raise SandboxExecutionError(
                    TutorErrorDetail(
                        error_type="SecurityViolation",
                        message=f"Import from '{module}' is not allowed in the circuit sandbox.",
                        line=node.lineno,
                        hint=f"Only imports from {', '.join(sorted(ALLOWED_IMPORT_ROOTS))} are permitted.",
                    )
                )
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_CALLS:
            raise SandboxExecutionError(
                TutorErrorDetail(
                    error_type="SecurityViolation",
                    message=f"Builtin '{node.id}' is disabled in the circuit sandbox.",
                    line=node.lineno,
                    hint="Build your circuit using QuantumCircuit methods without file, shell, or dynamic eval calls.",
                )
            )
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise SandboxExecutionError(
                TutorErrorDetail(
                    error_type="SecurityViolation",
                    message=f"Access to dunder attribute '{node.attr}' is not allowed.",
                    line=node.lineno,
                    hint="Avoid double-underscore attributes in circuit code.",
                )
            )


_RUNNER_SCRIPT = r"""
import builtins
import cmath
import io
import json
import math
import sys

import numpy
import qiskit
import qiskit.circuit
import qiskit.circuit.library

try:
    import resource
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
except Exception:
    pass

ALLOWED_MODULES = {
    "qiskit",
    "qiskit.circuit",
    "qiskit.circuit.library",
    "math",
    "cmath",
    "numpy",
}

def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level != 0:
        raise ImportError("Relative imports are not allowed.")
    if name not in ALLOWED_MODULES:
        raise ImportError(f"Import of '{name}' is not allowed in the circuit sandbox.")
    return builtins.__import__(name, globals, locals, fromlist, level)

SAFE_BUILTINS = {
    "__import__": safe_import,
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "pow": pow,
    "print": print,
    "range": range,
    "reversed": reversed,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
    "ValueError": ValueError,
    "TypeError": TypeError,
    "IndexError": IndexError,
}

ALLOWED_GATES = {
    "h", "x", "y", "z", "s", "t",
    "rx", "ry", "rz", "cx", "cz", "swap", "ccx", "measure",
}

def emit(payload):
    sys.__stdout__.write(json.dumps(payload))
    sys.__stdout__.flush()

user_code = sys.stdin.read()
exec_globals = {"__builtins__": SAFE_BUILTINS, "__name__": "__sandbox__"}
stdout_capture = io.StringIO()

try:
    compiled = compile(user_code, "<user_circuit>", "exec")
    sys.stdout = stdout_capture
    exec(compiled, exec_globals, exec_globals)
finally:
    sys.stdout = sys.__stdout__

qc = None
for candidate_name in ("qc", "circuit"):
    obj = exec_globals.get(candidate_name)
    if isinstance(obj, qiskit.QuantumCircuit):
        qc = obj
        break

if qc is None:
    for obj in reversed(list(exec_globals.values())):
        if isinstance(obj, qiskit.QuantumCircuit):
            qc = obj
            break

if qc is None:
    emit({
        "ok": False,
        "error_type": "CircuitExtractionError",
        "message": "No QuantumCircuit instance was found.",
        "hint": "Assign your circuit to a variable named 'qc' (e.g. qc = QuantumCircuit(2)).",
    })
    sys.exit(0)

if qc.num_qubits < 1 or qc.num_qubits > 12:
    emit({
        "ok": False,
        "error_type": "ValidationError",
        "message": f"Circuit has {qc.num_qubits} qubits; supported range is 1 to 12.",
        "hint": "Use between 1 and 12 qubits in QuantumCircuit(...).",
    })
    sys.exit(0)

gates = []
for inst in qc.data:
    op = inst.operation
    name = op.name.lower()
    if name in ("barrier", "id"):
        continue
    if name not in ALLOWED_GATES:
        emit({
            "ok": False,
            "error_type": "UnsupportedGateError",
            "message": f"Gate '{op.name}' is not supported.",
            "hint": f"Supported gates: {', '.join(sorted(ALLOWED_GATES))}.",
        })
        sys.exit(0)

    q_indices = [qc.find_bit(q).index for q in inst.qubits]
    try:
        params = [float(p) for p in op.params]
    except Exception:
        emit({
            "ok": False,
            "error_type": "ValidationError",
            "message": f"Gate '{op.name}' contains non-numeric or unbound parameters.",
            "hint": "Provide concrete numeric angles (e.g., math.pi / 2).",
        })
        sys.exit(0)

    if name in ("h", "x", "y", "z", "s", "t"):
        gates.append({"gate": name, "targets": [q_indices[0]], "controls": [], "params": []})
    elif name in ("rx", "ry", "rz"):
        gates.append({"gate": name, "targets": [q_indices[0]], "controls": [], "params": [params[0]]})
    elif name in ("cx", "cz"):
        gates.append({"gate": name, "targets": [q_indices[1]], "controls": [q_indices[0]], "params": []})
    elif name == "swap":
        gates.append({"gate": "swap", "targets": [q_indices[0], q_indices[1]], "controls": [], "params": []})
    elif name == "ccx":
        gates.append({"gate": "ccx", "targets": [q_indices[2]], "controls": [q_indices[0], q_indices[1]], "params": []})
    elif name == "measure":
        gates.append({"gate": "measure", "targets": q_indices, "controls": [], "params": []})

emit({
    "ok": True,
    "num_qubits": qc.num_qubits,
    "gates": gates,
    "stdout": stdout_capture.getvalue()[:4000],
})
"""

_WRAPPER_SCRIPT = (
    "import json, sys, traceback\n"
    "try:\n"
    f"    exec({json.dumps(_RUNNER_SCRIPT)})\n"
    "except Exception as exc:\n"
    "    tb = traceback.extract_tb(exc.__traceback__)\n"
    "    line = next((f.lineno for f in reversed(tb) if f.filename == '<user_circuit>'), None)\n"
    "    sys.__stdout__.write(json.dumps({\n"
    "        'ok': False,\n"
    "        'error_type': type(exc).__name__,\n"
    "        'message': str(exc),\n"
    "        'line': line,\n"
    "        'hint': 'Check your Qiskit syntax, qubit indices, and gate arguments.'\n"
    "    }))\n"
)


def execute_qiskit_code_safely(
    code: str,
    *,
    shots: int = 1024,
    timeout_seconds: float = 5.0,
) -> tuple[CircuitSpec, str]:
    """
    Validate and execute user Qiskit Python code in an isolated subprocess
    with restricted imports, no filesystem writes, no network env, and a 5s timeout.
    """
    _validate_ast(code)

    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _WRAPPER_SCRIPT],
            input=code,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            env={"PATH": "", "OMP_NUM_THREADS": "1"},
        )
    except subprocess.TimeoutExpired as exc:
        raise SandboxExecutionError(
            TutorErrorDetail(
                error_type="TimeoutError",
                message=f"Code execution exceeded the {timeout_seconds:.0f}s limit.",
                hint="Remove infinite loops or reduce circuit construction iterations.",
            )
        ) from exc

    if not proc.stdout.strip():
        stderr_msg = proc.stderr.strip() or "Sandboxed execution terminated unexpectedly."
        raise SandboxExecutionError(
            TutorErrorDetail(
                error_type="RuntimeError",
                message=stderr_msg,
                hint="Ensure your code constructs a valid QuantumCircuit without exiting early.",
            )
        )

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise SandboxExecutionError(
            TutorErrorDetail(
                error_type="RuntimeError",
                message="Failed to parse sandbox output.",
                hint="Ensure your code does not corrupt standard output.",
            )
        ) from exc

    if not payload.get("ok"):
        raise SandboxExecutionError(
            TutorErrorDetail(
                error_type=payload.get("error_type", "RuntimeError"),
                message=payload.get("message", "Execution failed."),
                line=payload.get("line"),
                hint=payload.get("hint"),
            )
        )

    try:
        spec = CircuitSpec(
            num_qubits=payload["num_qubits"],
            gates=payload["gates"],
            shots=shots,
        )
    except Exception as exc:
        raise SandboxExecutionError(
            TutorErrorDetail(
                error_type="ValidationError",
                message=str(exc),
                hint="Verify qubit indices are within [0, num_qubits - 1].",
            )
        ) from exc

    return spec, payload.get("stdout", "")