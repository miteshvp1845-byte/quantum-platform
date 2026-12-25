"use client";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ExecutionResult } from "@/lib/quantumApi";
export default function HistogramChart({ result }: { result: ExecutionResult | null }) {
  const [mode, setMode] = useState<"counts" | "probabilities">("counts");
  const data = result
    ? Object.keys(result.probabilities).map((bitstring) => ({
        bitstring,
        value:
          mode === "counts"
            ? result.counts[bitstring] ?? 0
            : Number((result.probabilities[bitstring] * 100).toFixed(2)),
      }))
    : [];
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-200">
          Measurement Histogram <span className="text-xs text-slate-400">(q0 = rightmost bit)</span>
        </h2>
        <div className="flex rounded-lg overflow-hidden border border-slate-700 text-xs">
          <button
            type="button"
            onClick={() => setMode("counts")}
            className={`px-2.5 py-1 ${mode === "counts" ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-400"}`}
          >
            Counts
          </button>
          <button
            type="button"
            onClick={() => setMode("probabilities")}
            className={`px-2.5 py-1 ${mode === "probabilities" ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-400"}`}
          >
            Prob (%)
          </button>
        </div>
      </div>
      <div className="h-56 w-full">
        {data.length === 0 ? (
          <div className="h-full flex items-center justify-center text-xs text-slate-500">
            Run a simulation to view counts and probabilities.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="bitstring" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} />
              <Tooltip
                contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", color: "#f8fafc" }}
              />
              <Bar dataKey="value" fill="#6366f1" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
