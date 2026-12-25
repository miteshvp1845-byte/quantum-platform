export type AllowedGate =
  | "h" | "x" | "y" | "z" | "s" | "t"
  | "rx" | "ry" | "rz"
  | "cx" | "cz" | "swap" | "ccx" | "measure";
export interface GateInstruction {
  gate: AllowedGate;
  targets: number[];
  controls: number[];
  params: number[];
}
export interface CircuitSpec {
  num_qubits: number;
  gates: GateInstruction[];
  shots: number;
}
export interface BlochVector {
  qubit: number;
  x: number;
  y: number;
  z: number;
}
export interface ExecutionResult {
  backend: string;
  num_qubits: number;
  shots: number;
  bit_order: "little_endian";
  bit_order_note: string;
  statevector: [number, number][];
  probabilities: Record<string, number>;
  counts: Record<string, number>;
  bloch_vectors: BlochVector[];
  depth: number;
  gate_count: number;
  measurement_count: number;
}
export interface TutorErrorDetail {
  error_type: string;
  message: string;
  line?: number | null;
  column?: number | null;
  hint?: string | null;
}
export interface ChallengeSummary {
  id: string;
  title: string;
  difficulty: string;
  num_qubits: number;
  description: string;
}
export interface ChallengeDetail extends ChallengeSummary {
  starter_circuit: CircuitSpec;
}
export interface GradeResult {
  passed: boolean;
  score: number;
  checks: { name: string; passed: boolean; message: string; metric?: number | null }[];
  feedback: string;
}
export interface TutorHintResponse {
  summary: string;
  suggestions: string[];
  next_step?: string | null;
}
const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  const data = await res.json();
  if (!res.ok) {
    throw data.detail ?? { error_type: "ApiError", message: "Request failed" };
  }
  return data as T;
}
export const quantumApi = {
  execute: (circuit: CircuitSpec, backend: "aer" | "mock" = "aer") =>
    requestJson<ExecutionResult>("/api/circuits/execute", {
      method: "POST",
      body: JSON.stringify({ ...circuit, backend }),
    }),
  toQasm: (circuit: CircuitSpec) =>
    requestJson<{ qasm: string; python_code: string }>("/api/circuits/to-qasm", {
      method: "POST",
      body: JSON.stringify(circuit),
    }),
  fromQasm: (qasm: string, shots = 1024) =>
    requestJson<CircuitSpec>("/api/circuits/from-qasm", {
      method: "POST",
      body: JSON.stringify({ qasm, shots }),
    }),
  fromCode: (code: string, shots = 1024) =>
    requestJson<{ circuit: CircuitSpec; qasm: string; stdout: string }>(
      "/api/circuits/from-code",
      { method: "POST", body: JSON.stringify({ code, shots }) }
    ),
  listChallenges: () => requestJson<ChallengeSummary[]>("/api/challenges"),
  getChallenge: (id: string) => requestJson<ChallengeDetail>(`/api/challenges/${id}`),
  gradeChallenge: (id: string, circuit: CircuitSpec) =>
    requestJson<GradeResult>(`/api/challenges/${id}/grade`, {
      method: "POST",
      body: JSON.stringify({ circuit }),
    }),
  askTutor: (payload: {
    circuit: CircuitSpec;
    question?: string;
    error?: TutorErrorDetail | null;
    challenge_id?: string | null;
  }) =>
    requestJson<TutorHintResponse>("/api/tutor/hint", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
