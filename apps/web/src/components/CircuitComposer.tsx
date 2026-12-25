"use client";
import { DndContext, DragEndEvent, useDraggable, useDroppable } from "@dnd-kit/core";
import { Trash2 } from "lucide-react";
import { AllowedGate, CircuitSpec, GateInstruction } from "@/lib/quantumApi";
const PALETTE: { gate: AllowedGate; label: string; color: string }[] = [
  { gate: "h", label: "H", color: "bg-indigo-600" },
  { gate: "x", label: "X", color: "bg-rose-600" },
  { gate: "y", label: "Y", color: "bg-amber-600" },
  { gate: "z", label: "Z", color: "bg-emerald-600" },
  { gate: "s", label: "S", color: "bg-teal-600" },
  { gate: "t", label: "T", color: "bg-cyan-600" },
  { gate: "rx", label: "RX", color: "bg-fuchsia-600" },
  { gate: "ry", label: "RY", color: "bg-pink-600" },
  { gate: "rz", label: "RZ", color: "bg-purple-600" },
  { gate: "cx", label: "CX", color: "bg-sky-600" },
  { gate: "cz", label: "CZ", color: "bg-blue-600" },
  { gate: "swap", label: "SWAP", color: "bg-orange-600" },
  { gate: "ccx", label: "CCX", color: "bg-red-700" },
  { gate: "measure", label: "M", color: "bg-slate-600" },
];
function DraggableGate({ gate, label, color }: { gate: AllowedGate; label: string; color: string }) {
  const { attributes, listeners, setNodeRef, transform } = useDraggable({
    id: `palette-${gate}`,
    data: { gate },
  });
  const style = transform
    ? { transform: `translate3d(${transform.x}px, ${transform.y}px, 0)` }
    : undefined;
  return (
    <button
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      type="button"
      title={`Drag ${label} onto a qubit wire`}
      className={`${color} px-3 py-1.5 rounded-md text-xs font-bold text-white shadow cursor-grab active:cursor-grabbing hover:brightness-110`}
    >
      {label}
    </button>
  );
}
function QubitWire({
  qubit,
  gates,
  onQuickAdd,
  onRemoveGate,
}: {
  qubit: number;
  gates: { inst: GateInstruction; index: number }[];
  onQuickAdd: (q: number) => void;
  onRemoveGate: (idx: number) => void;
}) {
  const { isOver, setNodeRef } = useDroppable({ id: `wire-${qubit}`, data: { qubit } });
  return (
    <div
      ref={setNodeRef}
      className={`flex items-center gap-3 px-3 py-2.5 rounded-lg border transition-colors ${
        isOver ? "border-indigo-400 bg-indigo-950/40" : "border-slate-800 bg-slate-900/70"
      }`}
    >
      <span className="w-12 text-xs font-mono text-slate-400 shrink-0">q[{qubit}]</span>
      <div className="relative flex-1 flex items-center gap-2 min-h-[36px] overflow-x-auto">
        <div className="absolute inset-x-0 top-1/2 h-px bg-slate-700 -z-0" />
        {gates.map(({ inst, index }) => {
          const isControl = inst.controls.includes(qubit);
          return (
            <button
              key={`${index}-${qubit}`}
              type="button"
              onClick={() => onRemoveGate(index)}
              title="Click to remove this gate"
              className={`relative z-10 px-2.5 py-1 rounded text-xs font-bold border ${
                isControl
                  ? "bg-slate-950 border-sky-400 text-sky-300"
                  : "bg-indigo-600 border-indigo-400 text-white"
              } hover:bg-rose-700 hover:border-rose-400`}
            >
              {isControl ? "●" : inst.gate.toUpperCase()}
              {!isControl && inst.params.length > 0 ? `(${inst.params[0].toFixed(2)})` : ""}
            </button>
          );
        })}
        <button
          type="button"
          onClick={() => onQuickAdd(qubit)}
          className="relative z-10 ml-auto px-2 py-0.5 text-[11px] rounded border border-slate-700 bg-slate-900 text-slate-400 hover:text-white hover:border-slate-500"
        >
          + H
        </button>
      </div>
    </div>
  );
}
function buildInstruction(gate: AllowedGate, targetQubit: number, numQubits: number): GateInstruction | null {
  const other = (targetQubit + 1) % numQubits;
  if (["h", "x", "y", "z", "s", "t", "measure"].includes(gate)) {
    return { gate, targets: [targetQubit], controls: [], params: [] };
  }
  if (["rx", "ry", "rz"].includes(gate)) {
    return { gate, targets: [targetQubit], controls: [], params: [Number((Math.PI / 2).toFixed(4))] };
  }
  if (gate === "cx" || gate === "cz") {
    if (numQubits < 2) return null;
    return { gate, controls: [other], targets: [targetQubit], params: [] };
  }
  if (gate === "swap") {
    if (numQubits < 2) return null;
    return { gate, targets: [targetQubit, other], controls: [], params: [] };
  }
  if (gate === "ccx") {
    if (numQubits < 3) return null;
    const c1 = (targetQubit + 1) % numQubits;
    const c2 = (targetQubit + 2) % numQubits;
    return { gate, controls: [c1, c2], targets: [targetQubit], params: [] };
  }
  return null;
}
export default function CircuitComposer({
  circuit,
  onChange,
}: {
  circuit: CircuitSpec;
  onChange: (next: CircuitSpec) => void;
}) {
  function handleDragEnd(event: DragEndEvent) {
    const gate = event.active.data.current?.gate as AllowedGate | undefined;
    const qubit = event.over?.data.current?.qubit as number | undefined;
    if (!gate || qubit === undefined) return;
    const inst = buildInstruction(gate, qubit, circuit.num_qubits);
    if (!inst) return;
    onChange({ ...circuit, gates: [...circuit.gates, inst] });
  }
  function addGateClick(gate: AllowedGate) {
    const target = gate === "cx" || gate === "cz" ? Math.min(1, circuit.num_qubits - 1) : 0;
    const inst = buildInstruction(gate, target, circuit.num_qubits);
    if (inst) onChange({ ...circuit, gates: [...circuit.gates, inst] });
  }
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-slate-200">
          Circuit Composer <span className="text-xs text-slate-400">(drag onto wire or click)</span>
        </h2>
        <div className="flex items-center gap-2 text-xs">
          <button
            type="button"
            onClick={() =>
              onChange({
                num_qubits: 2,
                shots: circuit.shots,
                gates: [
                  { gate: "h", targets: [0], controls: [], params: [] },
                  { gate: "cx", targets: [1], controls: [0], params: [] },
                ],
              })
            }
            className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200"
          >
            Bell State
          </button>
          <button
            type="button"
            onClick={() =>
              onChange({
                num_qubits: 3,
                shots: circuit.shots,
                gates: [
                  { gate: "h", targets: [0], controls: [], params: [] },
                  { gate: "cx", targets: [1], controls: [0], params: [] },
                  { gate: "cx", targets: [2], controls: [1], params: [] },
                ],
              })
            }
            className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200"
          >
            GHZ-3
          </button>
          <button
            type="button"
            onClick={() => onChange({ ...circuit, gates: [] })}
            className="flex items-center gap-1 px-2.5 py-1 rounded bg-rose-950/70 hover:bg-rose-900 text-rose-200"
          >
            <Trash2 className="w-3.5 h-3.5" /> Clear
          </button>
        </div>
      </div>
      <DndContext onDragEnd={handleDragEnd}>
        <div className="flex flex-wrap gap-2">
          {PALETTE.map((item) => (
            <div key={item.gate} onDoubleClick={() => addGateClick(item.gate)}>
              <DraggableGate {...item} />
            </div>
          ))}
        </div>
        <div className="space-y-2">
          {Array.from({ length: circuit.num_qubits }, (_, q) => {
            const wireGates = circuit.gates
              .map((inst, index) => ({ inst, index }))
              .filter(({ inst }) => inst.targets.includes(q) || inst.controls.includes(q));
            return (
              <QubitWire
                key={q}
                qubit={q}
                gates={wireGates}
                onQuickAdd={(target) =>
                  onChange({
                    ...circuit,
                    gates: [...circuit.gates, { gate: "h", targets: [target], controls: [], params: [] }],
                  })
                }
                onRemoveGate={(idx) =>
                  onChange({
                    ...circuit,
                    gates: circuit.gates.filter((_, i) => i !== idx),
                  })
                }
              />
            );
          })}
        </div>
      </DndContext>
    </div>
  );
}
