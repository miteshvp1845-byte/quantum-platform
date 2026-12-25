"use client";
import { Cpu, Play } from "lucide-react";
import { useEffect, useState } from "react";
import BlochSphere from "@/components/BlochSphere";
import ChallengePanel from "@/components/ChallengePanel";
import CircuitComposer from "@/components/CircuitComposer";
import CodeEditorPanel from "@/components/CodeEditorPanel";
import HistogramChart from "@/components/HistogramChart";
import TutorPanel from "@/components/TutorPanel";
import { CircuitSpec, ExecutionResult, quantumApi, TutorErrorDetail } from "@/lib/quantumApi";
const INITIAL_CIRCUIT: CircuitSpec = {
  num_qubits: 2,
  gates: [
    { gate: "h", targets: [0], controls: [], params: [] },
    { gate: "cx", targets: [1], controls: [0], params: [] },
  ],
  shots: 1024,
};
export default function HomePage() {
  const [circuit, setCircuit] = useState<CircuitSpec>(INITIAL_CIRCUIT);
  const [backend, setBackend] = useState<"aer" | "mock">("aer");
  const [pythonCode, setPythonCode] = useState("");
  const [qasmCode, setQasmCode] = useState("");
  const [result, setResult] = useState<ExecutionResult | null>(null);
  const [error, setError] = useState<TutorErrorDetail | null>(null);
  const [running, setRunning] = useState(false);
  async function runCircuit(next: CircuitSpec = circuit, activeBackend: "aer" | "mock" = backend) {
    setRunning(true);
    setError(null);
    try {
      const [sim, conv] = await Promise.all([
        quantumApi.execute(next, activeBackend),
        quantumApi.toQasm(next),
      ]);
      setResult(sim);
      setPythonCode(conv.python_code);
      setQasmCode(conv.qasm);
    } catch (err) {
      setError(err as TutorErrorDetail);
    } finally {
      setRunning(false);
    }
  }
  useEffect(() => {
    runCircuit(INITIAL_CIRCUIT, "aer");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  async function handleFromPython() {
    setError(null);
    try {
      const res = await quantumApi.fromCode(pythonCode, circuit.shots);
      setCircuit(res.circuit);
      await runCircuit(res.circuit);
    } catch (err) {
      setError(err as TutorErrorDetail);
    }
  }
  async function handleFromQasm() {
    setError(null);
    try {
      const parsed = await quantumApi.fromQasm(qasmCode, circuit.shots);
      setCircuit(parsed);
      await runCircuit(parsed);
    } catch (err) {
      setError(err as TutorErrorDetail);
    }
  }
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6 space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div className="flex items-center gap-2.5">
          <Cpu className="w-6 h-6 text-indigo-400" />
          <h1 className="text-lg font-bold">Quantum Algorithm Studio</h1>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <label className="flex items-center gap-1.5">
            Qubits:
            <select
              value={circuit.num_qubits}
              onChange={(e) => {
                const n = Number(e.target.value);
                const filtered = circuit.gates.filter((g) =>
                  [...g.targets, ...g.controls].every((q) => q < n)
                );
                const next = { ...circuit, num_qubits: n, gates: filtered };
                setCircuit(next);
                runCircuit(next);
              }}
              className="rounded border border-slate-700 bg-slate-900 px-2 py-1"
            >
              {[1, 2, 3, 4, 5, 6].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-1.5">
            Backend:
            <select
              value={backend}
              onChange={(e) => {
                const b = e.target.value as "aer" | "mock";
                setBackend(b);
                runCircuit(circuit, b);
              }}
              className="rounded border border-slate-700 bg-slate-900 px-2 py-1"
            >
              <option value="aer">Qiskit Aer</option>
              <option value="mock">Mock (NumPy)</option>
            </select>
          </label>
          <button
            type="button"
            onClick={() => runCircuit()}
            disabled={running}
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 font-semibold text-white"
          >
            <Play className="w-3.5 h-3.5" /> {running ? "Running..." : "Simulate"}
          </button>
        </div>
      </header>
      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/50 px-4 py-2.5 text-xs text-rose-200">
          <strong>{error.error_type}:</strong> {error.message}
          {error.hint && <span className="ml-2 text-rose-300">Hint: {error.hint}</span>}
        </div>
      )}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 space-y-5">
          <CircuitComposer
            circuit={circuit}
            onChange={(next) => {
              setCircuit(next);
              runCircuit(next);
            }}
          />
          <CodeEditorPanel
            pythonCode={pythonCode}
            qasmCode={qasmCode}
            onPythonChange={setPythonCode}
            onQasmChange={setQasmCode}
            onApplyPython={handleFromPython}
            onApplyQasm={handleFromQasm}
          />
          <ChallengePanel
            circuit={circuit}
            onLoadStarter={(starter) => {
              setCircuit(starter);
              runCircuit(starter);
            }}
          />
        </div>
        <div className="lg:col-span-5 space-y-5">
          <HistogramChart result={result} />
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <h2 className="text-sm font-semibold text-slate-200">Bloch Spheres</h2>
              {result && <span>Depth: {result.depth} • Gates: {result.gate_count}</span>}
            </div>
            <div className="flex flex-wrap gap-3">
              {result?.bloch_vectors.map((bv) => (
                <BlochSphere key={bv.qubit} vector={bv} />
              ))}
            </div>
          </div>
          <TutorPanel circuit={circuit} error={error} />
        </div>
      </div>
    </div>
  );
}
