"use client";

import { useState } from "react";
import {
  quantumApi,
  CircuitSpec,
  ExecutionResult,
  TutorErrorDetail,
  TutorHintResponse,
} from "@/lib/quantumApi";

export default function WorkbenchPage() {
  const [circuit, setCircuit] = useState<CircuitSpec>({
    num_qubits: 2,
    gates: [
      { gate: "h", targets: [0], controls: [], params: [] },
      { gate: "cx", targets: [1], controls: [0], params: [] },
    ],
    shots: 1024,
  });
  const [pythonCode, setPythonCode] = useState("");
  const [result, setResult] = useState<ExecutionResult | null>(null);
  const [error, setError] = useState<TutorErrorDetail | null>(null);
  const [tutorReply, setTutorReply] = useState<TutorHintResponse | null>(null);

  // 1. Composer (@dnd-kit) -> Execute on Aer
  async function handleRunCircuit(updatedCircuit: CircuitSpec = circuit) {
    try {
      setError(null);
      setCircuit(updatedCircuit);
      const simResult = await quantumApi.execute(updatedCircuit, "aer");
      setResult(simResult);

      // Sync Monaco code editor when composer changes
      const { python_code } = await quantumApi.toQasm(updatedCircuit);
      setPythonCode(python_code);
    } catch (err) {
      setError(err as TutorErrorDetail);
    }
  }

  // 2. Monaco Editor -> Convert Python code -> Circuit JSON -> Execute
  async function handleRunCode(codeFromMonaco: string) {
    try {
      setError(null);
      const { circuit: parsedCircuit } = await quantumApi.fromCode(codeFromMonaco, circuit.shots);
      setCircuit(parsedCircuit);
      const simResult = await quantumApi.execute(parsedCircuit, "aer");
      setResult(simResult);
    } catch (err) {
      // Structured error from sandbox (SyntaxError / SecurityViolation / TimeoutError)
      setError(err as TutorErrorDetail);
    }
  }

  // 3. AI Tutor button (sends circuit + any error + student question)
  async function handleAskTutor(question: string) {
    const reply = await quantumApi.askTutor({ circuit, question, error });
    setTutorReply(reply);
  }

  // 4. Data formatting for Recharts & Three.js
  const histogramData = result
    ? Object.entries(result.counts).map(([state, count]) => ({ state, count }))
    : [];

  return (
    <main className="p-6 space-y-4">
      <button onClick={() => handleRunCircuit()}>Run Simulation</button>
      <button onClick={() => handleAskTutor("Why are qubits 0 and 1 entangled?")}>
        Ask AI Tutor
      </button>

      {/* Pass `histogramData` to Recharts <BarChart data={histogramData}> */}
      {/* Pass `result?.bloch_vectors` to your Three.js Bloch sphere component */}
      {/* Show `error` banner if sandbox/validation failed */}
      {error && (
        <div className="p-3 bg-red-100 text-red-800 rounded">
          <strong>{error.error_type}:</strong> {error.message}
          {error.hint && <p className="text-sm">{error.hint}</p>}
        </div>
      )}
      {tutorReply && (
        <div className="p-3 bg-blue-50 rounded">
          <p>{tutorReply.summary}</p>
        </div>
      )}
    </main>
  );
}