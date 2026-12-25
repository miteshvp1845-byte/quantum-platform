"use client";
import { Sparkles } from "lucide-react";
import { useState } from "react";
import { CircuitSpec, quantumApi, TutorErrorDetail, TutorHintResponse } from "@/lib/quantumApi";
export default function TutorPanel({
  circuit,
  error,
}: {
  circuit: CircuitSpec;
  error: TutorErrorDetail | null;
}) {
  const [question, setQuestion] = useState("");
  const [reply, setReply] = useState<TutorHintResponse | null>(null);
  const [loading, setLoading] = useState(false);
  async function ask(customQuestion?: string) {
    setLoading(true);
    try {
      const res = await quantumApi.askTutor({
        circuit,
        question: customQuestion ?? (question || undefined),
        error,
      });
      setReply(res);
    } finally {
      setLoading(false);
    }
  }
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-200 flex items-center gap-2">
          <Sparkles className="w-4 h-4 text-amber-400" /> AI Quantum Tutor
        </h2>
        <button
          type="button"
          onClick={() => ask("Explain what my current circuit does.")}
          disabled={loading}
          className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs text-slate-200"
        >
          Explain Circuit
        </button>
      </div>
      <div className="flex gap-2">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about superposition, entanglement, or an error..."
          className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-white placeholder:text-slate-500"
        />
        <button
          type="button"
          onClick={() => ask()}
          disabled={loading}
          className="px-3 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-xs font-semibold text-white disabled:opacity-50"
        >
          {loading ? "Thinking..." : "Ask"}
        </button>
      </div>
      {reply && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-950/20 p-3 space-y-2 text-xs text-slate-200">
          <p className="font-medium">{reply.summary}</p>
          <ul className="list-disc pl-4 space-y-1 text-slate-300">
            {reply.suggestions.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
          {reply.next_step && (
            <p className="text-amber-300">Next step: {reply.next_step}</p>
          )}
        </div>
      )}
    </div>
  );
}
