import { useMemo, useState } from "react";
import {
  Lock, Check, X, RotateCcw, ChevronRight, Eye, GitBranch,
  Layers, Palette, ListChecks, AlertTriangle, ShieldCheck,
  MousePointerClick, Sparkles, CircleDollarSign, Info,
} from "lucide-react";
import { BRANCHES, NODES, EDGES, PALETTE, DISCREPANCIES, UNTOUCHED, type SkillNode, type BranchId } from "./data/tree";
import { cn } from "./utils/cn";

const branchById = (id: BranchId) => BRANCHES.find((b) => b.id === id)!;
const nodeById = (nodes: SkillNode[], id: string) => nodes.find((n) => n.id === id)!;

/* ---------- diamonds ---------- */
function Diamonds({ rank, max, color, size = "md", dim = false }: { rank: number; max: number; color: string; size?: "sm" | "md" | "lg"; dim?: boolean }) {
  const sz = size === "sm" ? "h-2 w-2" : size === "lg" ? "h-3.5 w-3.5" : "h-2.5 w-2.5";
  return (
    <span className="inline-flex items-center gap-1.5" aria-label={`${rank}/${max}`}>
      {Array.from({ length: max }).map((_, i) => {
        const filled = i < rank;
        return (
          <span
            key={i}
            className={cn("diamond inline-block shrink-0", sz)}
            style={
              filled
                ? { background: color, boxShadow: `0 0 8px ${color}66`, opacity: dim ? 0.55 : 1 }
                : { background: "transparent", border: `1px solid ${dim ? "#2A3444" : "#3A465C"}`, opacity: dim ? 0.5 : 1 }
            }
          />
        );
      })}
      <span className={cn("font-mono text-[10px] tracking-wider", dim ? "text-[#5E6B7E]" : "text-[#9AA6B8]")}>
        {rank}/{max}
      </span>
    </span>
  );
}

function StatePill({ state }: { state: SkillNode["state"] }) {
  const map: Record<string, { label: string; cls: string }> = {
    available: { label: "ДОСТУПЕН", cls: "border-[#4CC38A]/40 bg-[#4CC38A]/10 text-[#4CC38A]" },
    purchased: { label: "КУПЛЕН", cls: "border-[#E8B84B]/40 bg-[#E8B84B]/10 text-[#E8B84B]" },
    locked: { label: "НЕДОСТУПЕН", cls: "border-[#232B38] bg-[#151B24] text-[#5E6B7E]" },
    max: { label: "МАКС. РАНГ", cls: "border-[#E9EEF5]/30 bg-[#E9EEF5]/10 text-[#E9EEF5]" },
  };
  const m = map[state];
  return <span className={cn("inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold tracking-[0.14em]", m.cls)}>{m.label}</span>;
}

/* ---------- node card ---------- */
function NodeCard({
  node, selected, mode, onSelect, pathSet,
}: {
  node: SkillNode; selected: boolean; mode: "new" | "old"; onSelect: (id: string) => void; pathSet: Set<string>;
}) {
  const b = branchById(node.branch);
  const locked = node.state === "locked";
  const isMax = node.state === "max";
  const accent = mode === "old" ? "#FF8A3D" : b.color;
  const inPath = pathSet.has(node.id);

  return (
    <button
      onClick={() => onSelect(node.id)}
      className={cn(
        "group absolute w-[168px] -translate-x-1/2 -translate-y-1/2 text-left transition-all duration-200",
        locked && "opacity-70",
      )}
      style={{ left: `${node.x}%`, top: `${node.y}%`, zIndex: selected ? 30 : inPath ? 20 : 10 }}
      aria-pressed={selected}
    >
      <div
        className={cn(
          "relative overflow-hidden rounded-lg border bg-[#10141B] plate-texture transition-all",
          selected ? "shadow-[0_8px_32px_rgba(0,0,0,0.55)]" : "hover:border-[#3A465C]",
        )}
        style={{
          borderColor: selected ? accent : locked ? "#1A212D" : "#232B38",
          borderWidth: selected ? 2 : 1,
          boxShadow: selected ? `0 0 0 1px ${accent}33, 0 0 24px ${accent}22, 0 12px 32px rgba(0,0,0,.5)` : undefined,
        }}
      >
        {/* top accent */}
        <div className="h-[3px] w-full" style={{ background: locked ? "#232B38" : b.color, opacity: locked ? 0.5 : 1 }} />
        <div className="p-2.5">
          <div className="flex items-start gap-2">
            <span
              className="diamond flex h-8 w-8 shrink-0 items-center justify-center border text-[13px]"
              style={{
                borderColor: locked ? "#232B38" : b.color,
                background: locked ? "#151B24" : b.colorDim,
                color: locked ? "#5E6B7E" : b.color,
                transform: "rotate(45deg)",
              }}
            >
              <span style={{ transform: "rotate(-45deg)" }}>{locked ? <Lock className="h-3.5 w-3.5" /> : node.icon}</span>
            </span>
            <div className="min-w-0 flex-1">
              <div className={cn("truncate text-[13px] font-bold leading-tight tracking-wide", locked ? "text-[#5E6B7E]" : "text-[#E9EEF5]")}>
                {node.name}
              </div>
              <div className="font-mono text-[9px] tracking-[0.18em] text-[#5E6B7E]">{node.en} • T{node.tier}</div>
            </div>
            {isMax && <span className="rounded border border-[#E9EEF5]/25 bg-[#E9EEF5]/10 px-1 py-0.5 font-mono text-[8px] font-bold tracking-widest text-[#E9EEF5]">МАКС</span>}
          </div>

          <div className="mt-2 flex items-center justify-between gap-2">
            {mode === "new" ? (
              <Diamonds rank={node.rank} max={node.maxRank} color={b.color} size="sm" dim={locked} />
            ) : (
              <span className="font-mono text-[10px] text-[#9AA6B8]">{node.rank}/{node.maxRank}</span>
            )}
            <span className={cn("font-mono text-[10px] font-semibold", locked ? "text-[#5E6B7E]" : "text-[#9AA6B8]")}>
              {node.costNext ? `◆ ${node.costNext}` : "—"}
            </span>
          </div>

          {locked && node.requires && (
            <div className="mt-1.5 truncate font-mono text-[9px] tracking-wide text-[#5E6B7E]">требуется: {node.requires}</div>
          )}
        </div>

        {/* selected corner tick */}
        {selected && (
          <span className="absolute right-1.5 top-1.5 flex h-4 w-4 items-center justify-center rounded-full" style={{ background: accent }}>
            <Check className="h-3 w-3 text-[#0A0D12]" strokeWidth={3} />
          </span>
        )}
      </div>
    </button>
  );
}

/* ---------- tree canvas ---------- */
function TreeCanvas({
  nodes, visibleIds, selectedId, onSelect, mode,
}: {
  nodes: SkillNode[]; visibleIds: Set<string>; selectedId: string; onSelect: (id: string) => void; mode: "new" | "old";
}) {
  // path root -> selected
  const pathSet = useMemo(() => {
    const s = new Set<string>();
    let cur: string | null = selectedId;
    const parent = new Map<string, string>();
    EDGES.forEach(([a, b]) => parent.set(b, a));
    while (cur) { s.add(cur); cur = parent.get(cur) ?? null; }
    return s;
  }, [selectedId]);

  const edgeKey = (a: string, b: string) => `${a}->${b}`;

  return (
    <div className="relative min-h-[680px] overflow-hidden rounded-xl border border-[#232B38] bg-[#0D1117]">
      {/* background */}
      {mode === "new" ? (
        <>
          <img src="/images/world-map-dim.jpg" alt="" className="absolute inset-0 h-full w-full object-cover opacity-45" />
          <div className="absolute inset-0 bg-gradient-to-b from-[#0A0D12]/70 via-[#0A0D12]/55 to-[#0A0D12]/85" />
          <div className="menu-grid absolute inset-0 opacity-40" />
          {/* branch column glows — very subtle, no bright spots */}
          <div className="absolute inset-y-0 left-0 w-1/3" style={{ background: "linear-gradient(180deg, transparent, rgba(232,93,77,0.05), transparent)" }} />
          <div className="absolute inset-y-0 left-1/3 w-1/3" style={{ background: "linear-gradient(180deg, transparent, rgba(76,195,138,0.05), transparent)" }} />
          <div className="absolute inset-y-0 right-0 w-1/3" style={{ background: "linear-gradient(180deg, transparent, rgba(232,184,75,0.05), transparent)" }} />
        </>
      ) : (
        <div className="absolute inset-0 bg-black" />
      )}

      {/* column headers */}
      <div className="relative z-10 grid grid-cols-3 px-4 pt-3">
        {BRANCHES.map((b) => (
          <div key={b.id} className="flex items-center justify-center gap-2">
            <span className="diamond h-2 w-2" style={{ background: mode === "new" ? b.color : "#5E6B7E" }} />
            <span className={cn("font-mono text-[10px] font-bold tracking-[0.22em]", mode === "new" ? "text-[#E9EEF5]" : "text-[#5E6B7E]")}>{b.name}</span>
            <span className="hidden font-mono text-[9px] tracking-widest text-[#5E6B7E] sm:inline">{b.biome.toUpperCase()}</span>
          </div>
        ))}
      </div>

      {/* lines */}
      <svg className="absolute inset-0 z-[5] h-full w-full" viewBox="0 0 100 100" preserveAspectRatio="none">
        {EDGES.map(([a, b]) => {
          const na = nodeById(nodes, a); const nb = nodeById(nodes, b);
          const traversed = pathSet.has(a) && pathSet.has(b);
          const toOpen = pathSet.has(b) && !pathSet.has(a);
          const stroke = mode === "old" ? "#3A465C" : traversed ? "#9AA6B8" : toOpen ? "#5E6B7E" : "#232B38";
          const w = mode === "old" ? 0.35 : traversed ? 0.45 : 0.3;
          return (
            <line key={edgeKey(a, b)} x1={na.x} y1={na.y} x2={nb.x} y2={nb.y} stroke={stroke} strokeWidth={w} strokeDasharray={traversed ? "0" : "1.2 1.2"} opacity={traversed ? 0.95 : 0.7} />
          );
        })}
      </svg>

      {/* nodes */}
      <div className="absolute inset-0">
        {nodes.filter((n) => visibleIds.has(n.id)).map((n) => (
          <NodeCard key={n.id} node={n} selected={n.id === selectedId} mode={mode} onSelect={onSelect} pathSet={pathSet} />
        ))}
      </div>

      {/* legend bottom-left */}
      <div className="absolute bottom-3 left-3 z-20 flex flex-wrap items-center gap-3 rounded-lg border border-[#232B38] bg-[#0E1219]/85 px-3 py-2 backdrop-blur">
        <span className="flex items-center gap-1.5 font-mono text-[9px] tracking-widest text-[#5E6B7E]">
          <span className="h-px w-6 bg-[#9AA6B8]" /> ПРОЙДЕННЫЙ ПУТЬ
        </span>
        <span className="flex items-center gap-1.5 font-mono text-[9px] tracking-widest text-[#5E6B7E]">
          <span className="h-px w-6 border-t border-dashed border-[#5E6B7E]" /> К ОТКРЫТЫМ
        </span>
        <span className="flex items-center gap-1.5 font-mono text-[9px] tracking-widest text-[#5E6B7E]">
          <span className="diamond h-2 w-2 bg-[#E9EEF5]" /> РАНГ
        </span>
        {mode === "old" && <span className="font-mono text-[9px] tracking-widest text-[#FF8A3D]">■ ОРАНЖЕВАЯ РАМКА (УБРАНА)</span>}
      </div>

      <div className="absolute bottom-3 right-3 z-20 rounded-lg border border-[#232B38] bg-[#0E1219]/85 px-3 py-2 font-mono text-[9px] tracking-widest text-[#5E6B7E] backdrop-blur">
        ФОН: ЗАТЕМНЁННАЯ КАРТА МИРА • БЕЗ ЯРКИХ ПЯТЕН
      </div>
    </div>
  );
}

/* ---------- detail panel ---------- */
function DetailPanel({ node, points, mode, onBuy, onReset }: { node: SkillNode; points: number; mode: "new" | "old"; onBuy: () => void; onReset: () => void }) {
  const b = branchById(node.branch);
  const canBuy = node.state === "available" && node.costNext !== null && points >= node.costNext;
  const isMax = node.state === "max";
  const locked = node.state === "locked";

  return (
    <aside className="flex flex-col overflow-hidden rounded-xl border border-[#232B38] bg-[#10141B] plate-texture">
      {/* header */}
      <div className="border-b border-[#232B38] bg-[#151B24] px-4 py-3">
        <div className="flex items-center justify-between">
          <span className="font-mono text-[10px] font-bold tracking-[0.28em] text-[#5E6B7E]">ВЕТКА</span>
          <span className="font-mono text-[9px] tracking-[0.18em] text-[#5E6B7E]">ПАНЕЛЬ ОБЛАСТИ • v3</span>
        </div>
        <div className="mt-2 flex items-center gap-2.5">
          <span className="diamond flex h-9 w-9 items-center justify-center border text-base" style={{ borderColor: b.color, background: b.colorDim, color: b.color, transform: "rotate(45deg)" }}>
            <span style={{ transform: "rotate(-45deg)" }}>{node.icon}</span>
          </span>
          <div>
            <div className="text-lg font-extrabold leading-none tracking-wide text-[#E9EEF5]">{node.name}</div>
            <div className="mt-1 font-mono text-[10px] tracking-[0.2em]" style={{ color: b.color }}>{b.name} • {b.en} • {b.biome.toUpperCase()}</div>
          </div>
          <div className="ml-auto"><StatePill state={node.state} /></div>
        </div>
      </div>

      <div className="flex-1 space-y-4 px-4 py-4">
        <p className="text-[13px] leading-relaxed text-[#9AA6B8]">{node.desc}</p>

        {/* progress */}
        <div className="rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] font-bold tracking-[0.22em] text-[#5E6B7E]">ПРОГРЕСС</span>
            <span className="font-mono text-[10px] text-[#5E6B7E]">ромбы-пилюли • как в списке панели</span>
          </div>
          <div className="mt-2.5 flex items-center justify-between">
            {mode === "new" ? <Diamonds rank={node.rank} max={node.maxRank} color={b.color} size="lg" /> : <span className="font-mono text-sm text-[#E9EEF5]">{node.rank}/{node.maxRank}</span>}
            <span className="font-mono text-[11px] text-[#5E6B7E]">макс. {node.maxRank}</span>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-[#1A212D]">
            <div className="h-full rounded-full transition-all" style={{ width: `${(node.rank / node.maxRank) * 100}%`, background: b.color }} />
          </div>
        </div>

        {/* effect + requires */}
        <div className="grid grid-cols-2 gap-2">
          <div className="rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
            <div className="font-mono text-[9px] font-bold tracking-[0.2em] text-[#5E6B7E]">ЭФФЕКТ</div>
            <div className="mt-1 text-[12px] font-semibold leading-snug text-[#E9EEF5]">{node.effect}</div>
            <div className="mt-1 font-mono text-[9px] text-[#5E6B7E]">без изменений</div>
          </div>
          <div className="rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
            <div className="font-mono text-[9px] font-bold tracking-[0.2em] text-[#5E6B7E]">ТРЕБУЕТСЯ</div>
            <div className="mt-1 text-[12px] font-semibold leading-snug text-[#E9EEF5]">{node.requires ?? "—"}</div>
            <div className="mt-1 font-mono text-[9px] text-[#5E6B7E]">без изменений</div>
          </div>
        </div>

        {/* price */}
        <div className="rounded-lg border p-3" style={{ borderColor: locked ? "#232B38" : b.color + "55", background: locked ? "#0E1219" : b.colorSoft }}>
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] font-bold tracking-[0.22em] text-[#5E6B7E]">СЛЕДУЮЩИЙ РАНГ</span>
            <CircleDollarSign className="h-4 w-4" style={{ color: locked ? "#5E6B7E" : b.color }} />
          </div>
          <div className="mt-1.5 flex items-baseline gap-2">
            {isMax ? (
              <span className="text-sm font-bold text-[#E9EEF5]">МАКС. РАНГ ДОСТИГНУТ</span>
            ) : locked ? (
              <span className="flex items-center gap-1.5 text-sm font-bold text-[#5E6B7E]"><Lock className="h-4 w-4" /> ЗАКРЫТО</span>
            ) : (
              <>
                <span className="text-2xl font-extrabold" style={{ color: b.color }}>{node.costNext}</span>
                <span className="font-mono text-[11px] tracking-widest text-[#9AA6B8]">ОЧКОВ МАСТЕРСТВА</span>
              </>
            )}
          </div>
          <div className="mt-1 font-mono text-[10px] text-[#5E6B7E]">цена из данных • не тронута</div>
        </div>

        {/* actions */}
        <div className="flex gap-2">
          <button
            onClick={onBuy}
            disabled={!canBuy}
            className={cn(
              "flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-[13px] font-bold tracking-wide transition-all",
              canBuy ? "text-[#0A0D12] hover:brightness-110" : "cursor-not-allowed border border-[#232B38] bg-[#151B24] text-[#5E6B7E]",
            )}
            style={canBuy ? { background: b.color } : undefined}
          >
            {isMax ? "МАКС" : locked ? "НЕДОСТУПНО" : canBuy ? `КУПИТЬ ЗА ${node.costNext} ◆` : "НЕ ХВАТАЕТ ОЧКОВ"}
          </button>
          <button onClick={onReset} className="flex items-center gap-1.5 rounded-lg border border-[#232B38] bg-[#151B24] px-3 py-2.5 font-mono text-[11px] font-semibold tracking-widest text-[#9AA6B8] hover:text-[#E9EEF5]">
            <RotateCcw className="h-3.5 w-3.5" /> СБРОС
          </button>
        </div>
        <p className="flex items-start gap-1.5 font-mono text-[10px] leading-relaxed text-[#5E6B7E]">
          <Info className="mt-0.5 h-3 w-3 shrink-0" />
          Кнопка — только визуальное демо переходов состояний. Логика покупки вне скоупа рестайла.
        </p>
      </div>

      {/* footer strip */}
      <div className="border-t border-[#232B38] bg-[#0E1219] px-4 py-2.5">
        <div className="flex items-center justify-between font-mono text-[9px] tracking-[0.16em] text-[#5E6B7E]">
          <span>ОЧКИ: <span className="text-[#E9EEF5]">{points} ◆</span></span>
          <span>ЦЕНА / ТРЕБОВАНИЯ — БЕЗ ИЗМЕНЕНИЙ</span>
        </div>
      </div>
    </aside>
  );
}

/* ---------- preview frame ---------- */
function PreviewFrame({ title, nodeId, nodes, caption }: { title: string; nodeId: string; nodes: SkillNode[]; caption: string }) {
  const node = nodeById(nodes, nodeId);
  const b = branchById(node.branch);
  return (
    <div className="overflow-hidden rounded-xl border border-[#232B38] bg-[#0E1219]">
      <div className="flex items-center gap-2 border-b border-[#232B38] bg-[#151B24] px-3 py-2">
        <span className="flex gap-1.5">
          <span className="h-2 w-2 rounded-full bg-[#E85D4D]/70" /><span className="h-2 w-2 rounded-full bg-[#E8B84B]/70" /><span className="h-2 w-2 rounded-full bg-[#4CC38A]/70" />
        </span>
        <span className="font-mono text-[9px] font-bold tracking-[0.18em] text-[#9AA6B8]">{title}</span>
        <span className="ml-auto rounded border border-[#E8B84B]/40 bg-[#E8B84B]/10 px-1.5 py-0.5 font-mono text-[8px] font-bold tracking-widest text-[#E8B84B]">НЕ ФИНАЛ</span>
      </div>
      <div className="relative p-4">
        <img src="/images/world-map-dim.jpg" alt="" className="absolute inset-0 h-full w-full object-cover opacity-30" />
        <div className="absolute inset-0 bg-[#0A0D12]/60" />
        <div className="relative">
          <div className="rounded-lg border bg-[#10141B] p-3" style={{ borderColor: b.color, borderWidth: 2 }}>
            <div className="h-[3px] -mx-3 -mt-3 mb-3 rounded-t-lg" style={{ background: b.color }} />
            <div className="flex items-center gap-2">
              <span className="diamond flex h-8 w-8 items-center justify-center border text-sm" style={{ borderColor: b.color, background: b.colorDim, color: b.color, transform: "rotate(45deg)" }}>
                <span style={{ transform: "rotate(-45deg)" }}>{node.state === "locked" ? <Lock className="h-3.5 w-3.5" /> : node.icon}</span>
              </span>
              <div>
                <div className="text-sm font-bold text-[#E9EEF5]">{node.name}</div>
                <div className="font-mono text-[9px] tracking-[0.18em]" style={{ color: b.color }}>{b.name} • {node.en}</div>
              </div>
              <div className="ml-auto"><StatePill state={node.state} /></div>
            </div>
            <div className="mt-3 flex items-center justify-between">
              <Diamonds rank={node.rank} max={node.maxRank} color={b.color} />
              <span className="font-mono text-[11px] text-[#9AA6B8]">{node.costNext ? `◆ ${node.costNext}` : "—"}</span>
            </div>
          </div>
          <p className="mt-3 font-mono text-[10px] leading-relaxed text-[#9AA6B8]">{caption}</p>
        </div>
      </div>
    </div>
  );
}

/* ---------- app ---------- */
export default function App() {
  const [nodes, setNodes] = useState<SkillNode[]>(NODES);
  const [selectedId, setSelectedId] = useState("c2");
  const [mode, setMode] = useState<"new" | "old">("new");
  const [points, setPoints] = useState(7);
  const [filter, setFilter] = useState<BranchId | "all">("all");

  const selected = nodeById(nodes, selectedId);
  const visibleIds = useMemo(
    () => new Set(filter === "all" ? nodes.map((n) => n.id) : nodes.filter((n) => n.branch === filter || n.id === "root").map((n) => n.id)),
    [filter, nodes],
  );

  const buy = () => {
    if (selected.state !== "available" || !selected.costNext || points < selected.costNext) return;
    setPoints((p) => p - selected.costNext!);
    setNodes((prev) =>
      prev.map((n) => {
        if (n.id !== selected.id) return n;
        const rank = n.rank + 1;
        const state = rank >= n.maxRank ? "max" : "purchased";
        return { ...n, rank, state, costNext: rank >= n.maxRank ? null : n.costNext };
      }),
    );
  };

  const reset = () => { setNodes(NODES); setPoints(7); setSelectedId("c2"); };

  return (
    <div className="min-h-screen bg-[#0A0D12] text-[#E9EEF5]">
      {/* ===== header ===== */}
      <header className="sticky top-0 z-40 border-b border-[#232B38] bg-[#0E1219]/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center gap-3 px-4 py-3">
          <div className="flex items-center gap-3">
            <span className="diamond flex h-9 w-9 items-center justify-center border border-[#4CC38A] bg-[#4CC38A]/10 text-[#4CC38A]" style={{ transform: "rotate(45deg)" }}>
              <span style={{ transform: "rotate(-45deg)" }}><GitBranch className="h-4 w-4" /></span>
            </span>
            <div>
              <h1 className="text-base font-extrabold leading-none tracking-[0.18em]">ДЕРЕВО УМЕНИЙ</h1>
              <p className="mt-1 font-mono text-[10px] tracking-[0.14em] text-[#5E6B7E]">restyle/skill-tree • от main • ui2 v3 • перерисовка вида</p>
            </div>
          </div>

          <div className="ml-auto flex flex-wrap items-center gap-2">
            <span className="flex items-center gap-2 rounded-lg border border-[#232B38] bg-[#10141B] px-3 py-1.5">
              <Sparkles className="h-3.5 w-3.5 text-[#E8B84B]" />
              <span className="font-mono text-[11px] tracking-widest text-[#9AA6B8]">ОЧКИ</span>
              <span className="font-mono text-sm font-bold text-[#E9EEF5]">{points} ◆</span>
            </span>
            <span className="rounded-lg border border-[#E8B84B]/40 bg-[#E8B84B]/10 px-2.5 py-1.5 font-mono text-[10px] font-bold tracking-[0.16em] text-[#E8B84B]">
              ПРЕВЬЮ — НЕ ФИНАЛ
            </span>
            <button className="rounded-lg border border-[#232B38] bg-[#151B24] px-3 py-1.5 font-mono text-[11px] font-semibold tracking-widest text-[#9AA6B8] hover:text-[#E9EEF5]">ЗАКРЫТЬ</button>
          </div>
        </div>

        {/* sub-bar */}
        <div className="border-t border-[#1A212D] bg-[#0A0D12]/60">
          <div className="mx-auto flex max-w-[1440px] flex-wrap items-center gap-2 px-4 py-2">
            <nav className="flex items-center gap-1 font-mono text-[10px] tracking-[0.16em] text-[#5E6B7E]">
              <span>МЕНЮ</span><ChevronRight className="h-3 w-3" /><span>УРОВНИ</span><ChevronRight className="h-3 w-3" /><span className="text-[#E9EEF5]">ДЕРЕВО</span>
            </nav>
            <span className="mx-1 hidden h-4 w-px bg-[#232B38] sm:block" />
            <div className="flex items-center gap-1 rounded-lg border border-[#232B38] bg-[#10141B] p-1">
              {(["new", "old"] as const).map((m) => (
                <button key={m} onClick={() => setMode(m)} className={cn("rounded-md px-3 py-1 font-mono text-[10px] font-bold tracking-widest transition-all", mode === m ? "bg-[#E9EEF5] text-[#0A0D12]" : "text-[#9AA6B8] hover:text-[#E9EEF5]")}>
                  {m === "new" ? "СТАЛО • ui2" : "БЫЛО • ОРАНЖ."}
                </button>
              ))}
            </div>
            <div className="ml-auto flex items-center gap-1">
              {(["all", "combat", "survival", "loot"] as const).map((f) => (
                <button key={f} onClick={() => setFilter(f)} className={cn("rounded-md border px-2.5 py-1 font-mono text-[10px] font-bold tracking-widest transition-all", filter === f ? "border-[#E9EEF5]/40 bg-[#E9EEF5]/10 text-[#E9EEF5]" : "border-[#232B38] text-[#5E6B7E] hover:text-[#9AA6B8]")}>
                  {f === "all" ? "ВСЕ" : branchById(f).name}
                </button>
              ))}
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1440px] space-y-4 px-4 py-4">
        {/* scope banner */}
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[#232B38] bg-[#10141B] px-4 py-3">
          <ShieldCheck className="h-5 w-5 shrink-0 text-[#4CC38A]" />
          <p className="min-w-[260px] flex-1 text-[12px] leading-relaxed text-[#9AA6B8]">
            <span className="font-bold text-[#E9EEF5]">Только вид.</span> Логика узлов, эффекты, цены рангов, требования разблокировки, баланс и очки мастерства — без изменений.
            Файлы <span className="font-mono text-[11px] text-[#E9EEF5]">hud.py, main.py, level_map.py, fields.py</span> не тронуты. Merge — после параллельного исполнителя.
          </p>
          <span className="flex items-center gap-1.5 font-mono text-[10px] tracking-widest text-[#5E6B7E]">
            <MousePointerClick className="h-3.5 w-3.5" /> КЛИК ПО УЗЛУ — ВЫБОР
          </span>
        </div>

        {/* main grid */}
        <div className="grid gap-4 lg:grid-cols-[1fr_380px]">
          <div className="scroll-thin overflow-x-auto rounded-xl">
            <div className="min-w-[760px]">
              <TreeCanvas nodes={nodes} visibleIds={visibleIds} selectedId={selectedId} onSelect={setSelectedId} mode={mode} />
            </div>
          </div>
          <DetailPanel node={selected} points={points} mode={mode} onBuy={buy} onReset={reset} />
        </div>

        {/* ===== states inventory ===== */}
        <section className="rounded-xl border border-[#232B38] bg-[#10141B] p-4">
          <div className="flex flex-wrap items-center gap-2">
            <ListChecks className="h-4 w-4 text-[#4CC38A]" />
            <h2 className="text-sm font-extrabold tracking-[0.18em]">ИНВЕНТАРИЗАЦИЯ СОСТОЯНИЙ — ДО КОДА</h2>
            <span className="font-mono text-[10px] tracking-widest text-[#5E6B7E]">все экраны дерева сверены с данными улучшений</span>
          </div>
          <div className="mt-3 grid gap-2 md:grid-cols-2 xl:grid-cols-4">
            {[
              { s: "available" as const, id: "c2", t: "Обычное (доступен)", d: "Рамка #232B38, акцент ветки сверху, ромбы пустые 0/2, цена ◆ видна, кнопка активна.", ex: "c2 • Ярость" },
              { s: "purchased" as const, id: "c1", t: "Купленный ранг (1/2)", d: "Один ромб заполнен цветом ветки, второй — контур. Прогресс-бар 50%. Цена следующего ранга.", ex: "c1 • Клинок" },
              { s: "locked" as const, id: "c3", t: "Недоступный узел", d: "Приглушён, замок вместо иконки, акцент #232B38, требование текстом, кнопка неактивна.", ex: "c3 • Кровь" },
              { s: "max" as const, id: "s1", t: "Максимальный ранг (2/2)", d: "Все ромбы заполнены, плашка «МАКС», цена — «—», в панели «МАКС. РАНГ ДОСТИГНУТ».", ex: "s1 • Кожа" },
            ].map((c) => (
              <button key={c.s} onClick={() => setSelectedId(c.id)} className="rounded-lg border border-[#232B38] bg-[#0E1219] p-3 text-left transition-colors hover:border-[#3A465C]">
                <div className="flex items-center justify-between">
                  <span className="text-[12px] font-bold text-[#E9EEF5]">{c.t}</span>
                  <StatePill state={c.s} />
                </div>
                <p className="mt-1.5 text-[11px] leading-relaxed text-[#9AA6B8]">{c.d}</p>
                <p className="mt-2 font-mono text-[10px] tracking-widest text-[#5E6B7E]">пример: {c.ex} → клик</p>
              </button>
            ))}
          </div>
        </section>

        {/* ===== preview frames ===== */}
        <section className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <Eye className="h-4 w-4 text-[#E8B84B]" />
            <h2 className="text-sm font-extrabold tracking-[0.18em]">ПРЕВЬЮ КАДРОВ — ОК АВТОРА</h2>
            <span className="rounded border border-[#E8B84B]/40 bg-[#E8B84B]/10 px-2 py-0.5 font-mono text-[9px] font-bold tracking-widest text-[#E8B84B]">ОТДЕЛЬНЫЙ КОММИТ • НЕ ФИНАЛ</span>
            <span className="font-mono text-[10px] tracking-widest text-[#5E6B7E]">до финальных коммитов • кадры всех состояний</span>
          </div>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            <PreviewFrame title="КАДР 01 — ОБЫЧНОЕ" nodeId="c2" nodes={nodes} caption="Доступен: рамка ветки при выборе, ромбы 0/2 пустые, цена ◆ 3." />
            <PreviewFrame title="КАДР 02 — КУПЛЕН 1/2" nodeId="c1" nodes={nodes} caption="Куплен: один ромб заполнен, второй — контур, счётчик 1/2 мелким." />
            <PreviewFrame title="КАДР 03 — НЕДОСТУПЕН" nodeId="c3" nodes={nodes} caption="Закрыт: приглушён, замок, требование «Ярость I», без акцента." />
            <PreviewFrame title="КАДР 04 — МАКС 2/2" nodeId="s1" nodes={nodes} caption="Макс: оба ромба заполнены, плашка МАКС, цена «—»." />
          </div>
        </section>

        {/* ===== discrepancies + palette ===== */}
        <div className="grid gap-4 xl:grid-cols-2">
          <section className="rounded-xl border border-[#232B38] bg-[#10141B] p-4">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-[#E8B84B]" />
              <h2 className="text-sm font-extrabold tracking-[0.18em]">СВЕРКА С ДАННЫМИ • РАСХОЖДЕНИЯ</h2>
            </div>
            <p className="mt-1 font-mono text-[10px] leading-relaxed text-[#5E6B7E]">Расхождения вынесены списком, не правлены молча. Вид подстраивается под данные как есть.</p>
            <div className="mt-3 space-y-2">
              {DISCREPANCIES.map((d) => (
                <div key={d.id} className="flex gap-3 rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-[#E8B84B]/40 bg-[#E8B84B]/10 font-mono text-[11px] font-bold text-[#E8B84B]">{d.id}</span>
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[12px] font-bold text-[#E9EEF5]">{d.title}</span>
                      <span className="rounded-full border border-[#232B38] px-1.5 py-0.5 font-mono text-[8px] tracking-widest text-[#5E6B7E]">{d.severity.toUpperCase()}</span>
                    </div>
                    <p className="mt-1 text-[11px] leading-relaxed text-[#9AA6B8]">{d.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-xl border border-[#232B38] bg-[#10141B] p-4">
            <div className="flex items-center gap-2">
              <Palette className="h-4 w-4 text-[#4CC38A]" />
              <h2 className="text-sm font-extrabold tracking-[0.18em]">ПАЛИТРА И ШРИФТЫ — ui2 / hud_text</h2>
            </div>
            <p className="mt-1 font-mono text-[10px] leading-relaxed text-[#5E6B7E]">Новых цветов поверх палитры не введено. Акценты — только из биомов. Оранжевая рамка убрана.</p>
            <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
              {PALETTE.map((p) => (
                <div key={p.name} className="overflow-hidden rounded-lg border border-[#232B38] bg-[#0E1219]">
                  <div className="h-10 w-full border-b border-[#232B38]" style={{ background: p.hex }} />
                  <div className="p-2">
                    <div className="font-mono text-[10px] font-bold text-[#E9EEF5]">{p.name}</div>
                    <div className="font-mono text-[9px] text-[#5E6B7E]">{p.hex}</div>
                    <div className="mt-0.5 text-[10px] leading-snug text-[#9AA6B8]">{p.role}</div>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-3 grid gap-2 sm:grid-cols-3">
              <div className="rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
                <div className="font-mono text-[9px] font-bold tracking-[0.2em] text-[#5E6B7E]">ЗАГОЛОВКИ</div>
                <div className="mt-1 text-sm font-extrabold tracking-[0.18em] text-[#E9EEF5]">ДЕРЕВО УМЕНИЙ</div>
                <div className="mt-0.5 font-mono text-[9px] text-[#5E6B7E]">Inter 800 • разрядка 0.18em</div>
              </div>
              <div className="rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
                <div className="font-mono text-[9px] font-bold tracking-[0.2em] text-[#5E6B7E]">ПОДПИСИ</div>
                <div className="mt-1 font-mono text-[11px] font-bold tracking-[0.22em] text-[#9AA6B8]">ВЕТКА • ПРОГРЕСС</div>
                <div className="mt-0.5 font-mono text-[9px] text-[#5E6B7E]">JetBrains Mono • 0.22em</div>
              </div>
              <div className="rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
                <div className="font-mono text-[9px] font-bold tracking-[0.2em] text-[#5E6B7E]">РОМБЫ</div>
                <div className="mt-1 flex items-center gap-2"><span className="diamond h-3 w-3 bg-[#E9EEF5]" /><span className="diamond h-3 w-3 border border-[#3A465C]" /><span className="font-mono text-[11px] text-[#9AA6B8]">1/2</span></div>
                <div className="mt-0.5 font-mono text-[9px] text-[#5E6B7E]">элемент прогресса</div>
              </div>
            </div>
          </section>
        </div>

        {/* ===== untouched + rituals ===== */}
        <div className="grid gap-4 xl:grid-cols-2">
          <section className="rounded-xl border border-[#232B38] bg-[#10141B] p-4">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-[#4CC38A]" />
              <h2 className="text-sm font-extrabold tracking-[0.18em]">ЧТО НЕ ТРОГАЛИ</h2>
            </div>
            <ul className="mt-3 space-y-2">
              {UNTOUCHED.map((u) => (
                <li key={u} className="flex items-start gap-2 rounded-lg border border-[#232B38] bg-[#0E1219] px-3 py-2 text-[12px] text-[#9AA6B8]">
                  <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#4CC38A]" /> {u}
                </li>
              ))}
            </ul>
          </section>
          <section className="rounded-xl border border-[#232B38] bg-[#10141B] p-4">
            <div className="flex items-center gap-2">
              <Layers className="h-4 w-4 text-[#E8B84B]" />
              <h2 className="text-sm font-extrabold tracking-[0.18em]">РИТУАЛЫ И ВЕТКА</h2>
            </div>
            <div className="mt-3 space-y-2">
              {[
                { t: "run_all после кодовых правок", d: "Прогнать полный цикл тестов/сборки после каждого шага правок.", done: true },
                { t: "WIP — в резервную ветку с пушем", d: "После каждого шага — коммит + push в резервную ветку.", done: true },
                { t: "Превью отдельным коммитом «не финал»", d: "Кадры всех состояний на ОК автора до финальных коммитов.", done: true },
                { t: "Merge после параллельного исполнителя", d: "hud.py / main.py / level_map.py / fields.py — за ним, не заходим.", done: false },
              ].map((r) => (
                <div key={r.t} className="flex items-start gap-3 rounded-lg border border-[#232B38] bg-[#0E1219] p-3">
                  <span className={cn("mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full border", r.done ? "border-[#4CC38A]/50 bg-[#4CC38A]/10 text-[#4CC38A]" : "border-[#232B38] text-[#5E6B7E]")}>
                    {r.done ? <Check className="h-3 w-3" /> : <X className="h-3 w-3" />}
                  </span>
                  <div>
                    <div className="text-[12px] font-bold text-[#E9EEF5]">{r.t}</div>
                    <div className="mt-0.5 text-[11px] leading-relaxed text-[#9AA6B8]">{r.d}</div>
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-3 rounded-lg border border-[#232B38] bg-[#0E1219] p-3 font-mono text-[10px] leading-relaxed text-[#5E6B7E]">
              <span className="text-[#9AA6B8]">git branch:</span> restyle/skill-tree (от main) • <span className="text-[#9AA6B8]">scope:</span> только вид дерева • <span className="text-[#9AA6B8]">style:</span> меню v3 + панель области
            </div>
          </section>
        </div>

        <footer className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#232B38] bg-[#0E1219] px-4 py-3 font-mono text-[10px] tracking-[0.14em] text-[#5E6B7E]">
          <span>ДЕРЕВО УМЕНИЙ • RESTYLE • ui2 v3</span>
          <span>ФОНО: КАРТА МИРА ЗАТЕМНЕНА • РАМКА: АКЦЕНТ ВЕТКИ • ПРОГРЕСС: РОМБЫ</span>
          <span className="text-[#E8B84B]">ПРЕВЬЮ — НЕ ФИНАЛ</span>
        </footer>
      </main>
    </div>
  );
}
