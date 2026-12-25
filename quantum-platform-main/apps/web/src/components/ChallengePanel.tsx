"use client";
import { CheckCircle2, Trophy, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { ChallengeSummary, CircuitSpec, GradeResult, quantumApi } from "@/lib/quantumApi";
export default function ChallengePanel({
  circuit,
  onLoadStarter,
}: {
  circuit: CircuitSpec;
  onLoadStarter: (c: CircuitSpec) => void;
}) {
  const [challenges, setChallenges] = useState<ChallengeSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>("bell-state");
  const [grade, setGrade] = useState<GradeResult | null>(null);
  useEffect(() => {
    quantumApi.listChallenges().then(setChallenges).catch(() => {});
  }, []);
  async function handleLoad() {
    const detail = await quantumApi.getChallenge(selectedId);
    setGrade(null);
    onLoadStarter(detail.starter_circuit);
  }
  async function handleGrade() {
    const res = await quantumApi.gradeChallenge(selectedId, circuit);
    setGrade(res);
  }
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
          <Trophy className="w-4 h-4 text-emerald-400" /> Challenges
        </h2>
        <div className="flex items-center gap-2">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-white"
          >
            {challenges.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleLoad}
            className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-slate-200"
          >
            Starter
          </button>
          <button
            type="button"
            onClick={handleGrade}
            className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
          >
            Grade
          </button>
        </div>
      </div>
      {grade && (
        <div
          className={`rounded-lg border p-3 text-xs space-y-1.5 ${
            grade.passed ? "border-emerald-500/40 bg-emerald-950/30" : "border-rose-500/40 bg-rose-950/30"
          }`}
        >
          <div className="flex items-center justify-between font-semibold">
            <span className="flex items-center gap-1.5">
              {grade.passed ? <CheckCircle2 className="w-4 h-4 text-emerald-400" /> : <XCircle className="w-4 h-4 text-rose-400" />}
              {grade.passed ? "Passed!" : "Needs Work"}
            </span>
            <span>Score: {grade.score}%</span>
          </div>
          {grade.checks.map((chk) => (
            <div key={chk.name} className="text-slate-300">
              • <strong>{chk.name}:</strong> {chk.message}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
