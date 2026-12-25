"use client";
import Editor from "@monaco-editor/react";
import { Code2 } from "lucide-react";
import { useState } from "react";
export default function CodeEditorPanel({
  pythonCode,
  qasmCode,
  onPythonChange,
  onQasmChange,
  onApplyPython,
  onApplyQasm,
}: {
  pythonCode: string;
  qasmCode: string;
  onPythonChange: (v: string) => void;
  onQasmChange: (v: string) => void;
  onApplyPython: () => void;
  onApplyQasm: () => void;
}) {
  const [tab, setTab] = useState<"python" | "qasm">("python");
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Code2 className="w-4 h-4 text-indigo-400" />
          <div className="flex rounded-lg overflow-hidden border border-slate-700 text-xs">
            <button
              type="button"
              onClick={() => setTab("python")}
              className={`px-3 py-1 ${tab === "python" ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-400"}`}
            >
              Qiskit Python
            </button>
            <button
              type="button"
              onClick={() => setTab("qasm")}
              className={`px-3 py-1 ${tab === "qasm" ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-400"}`}
            >
              OpenQASM 3
            </button>
          </div>
        </div>
        <button
          type="button"
          onClick={tab === "python" ? onApplyPython : onApplyQasm}
          className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white"
        >
          Sync Code &amp; Run
        </button>
      </div>
      <div className="h-56 rounded-lg overflow-hidden border border-slate-800">
        <Editor
          height="100%"
          theme="vs-dark"
          language={tab === "python" ? "python" : "plaintext"}
          value={tab === "python" ? pythonCode : qasmCode}
          onChange={(val) => (tab === "python" ? onPythonChange(val ?? "") : onQasmChange(val ?? ""))}
          options={{ minimap: { enabled: false }, fontSize: 13 }}
        />
      </div>
    </div>
  );
}
