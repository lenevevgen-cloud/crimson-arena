import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Axe,
  Backpack,
  Check,
  Crosshair,
  Feather,
  Flame,
  Footprints,
  Gauge,
  Hammer,
  Heart,
  HeartPulse,
  Lock,
  Maximize,
  Minus,
  Pickaxe,
  Plus,
  RotateCcw,
  Shield,
  ShieldCheck,
  ShieldHalf,
  Sparkles,
  Star,
  Stethoscope,
  Swords,
  Target,
  Wind,
  Wrench,
  Zap,
  Cog,
  type LucideIcon,
} from "lucide-react";
import {
  BRANCHES,
  INITIAL_RANKS,
  NODE_MAP,
  NODES,
  TOTAL_POINTS,
  nodeStatus,
  spentPoints,
  type BranchId,
} from "./data/skillTree";

const WORLD_W = 1600;
const WORLD_H = 1100;

const ICONS: Record<string, LucideIcon> = {
  Star,
  HeartPulse,
  Stethoscope,
  Heart,
  Wrench,
  Hammer,
  Cog,
  Shield,
  ShieldCheck,
  ShieldHalf,
  Crosshair,
  Target,
  Sparkles,
  Swords,
  Flame,
  Pickaxe,
  Axe,
  Backpack,
  Footprints,
  Wind,
  Feather,
  Zap,
  Gauge,
};

function plural(n: number, forms: [string, string, string]) {
  const mod10 = n % 10;
  const mod100 = n % 100;
  if (mod10 === 1 && mod100 !== 11) return forms[0];
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 10 || mod100 >= 20)) return forms[1];
  return forms[2];
}

function edgePath(a: { x: number; y: number }, b: { x: number; y: number }) {
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  if (Math.abs(dx) >= Math.abs(dy)) {
    return `M ${a.x} ${a.y} C ${a.x + dx * 0.5} ${a.y}, ${b.x - dx * 0.5} ${b.y}, ${b.x} ${b.y}`;
  }
  return `M ${a.x} ${a.y} C ${a.x} ${a.y + dy * 0.5}, ${b.x} ${b.y - dy * 0.5}, ${b.x} ${b.y}`;
}

type Transform = { x: number; y: number; k: number };

const STATE_DEMOS: { key: string; label: string; nodeId: string; hint: string }[] = [
  { key: "available", label: "Доступно", nodeId: "gathering", hint: "не куплен" },
  { key: "partial", label: "Частично", nodeId: "healing", hint: "ранг 2 из 3" },
  { key: "max", label: "Максимум", nodeId: "walking", hint: "ранг 3 из 3" },
  { key: "locked", label: "Недоступно", nodeId: "field-master", hint: "нужен «Инструментарий»" },
  { key: "unaffordable", label: "Не хватает очков", nodeId: "precise-shot", hint: "нужно 3, есть 2" },
];

export default function App() {
  const [ranks, setRanks] = useState<Record<string, number>>(INITIAL_RANKS);
  const [selectedId, setSelectedId] = useState("precise-shot");
  const [filter, setFilter] = useState<BranchId | "all">("all");
  const [transform, setTransform] = useState<Transform>({ x: 60, y: 40, k: 0.62 });
  const [dragging, setDragging] = useState(false);

  const canvasRef = useRef<HTMLDivElement>(null);
  const dragRef = useRef<{ sx: number; sy: number; ox: number; oy: number } | null>(null);

  const remaining = TOTAL_POINTS - spentPoints(ranks);
  const selected = NODE_MAP[selectedId] ?? NODES[0];
  const selectedRank = ranks[selected.id] ?? 0;
  const selectedStatus = nodeStatus(selected, ranks, remaining);
  const selectedBranch = BRANCHES[selected.branch];
  const nextCost = selectedRank < selected.maxRank ? selected.costs[selectedRank] : null;
  const deficit = nextCost !== null && remaining < nextCost ? nextCost - remaining : 0;
  const parentNode = selected.parent ? NODE_MAP[selected.parent] : undefined;
  const parentRank = parentNode ? ranks[parentNode.id] ?? 0 : 0;

  const fitView = useCallback(() => {
    const el = canvasRef.current;
    if (!el) return;
    const w = el.clientWidth;
    const h = el.clientHeight;
    const k = Math.min(w / (WORLD_W + 40), h / (WORLD_H + 40));
    const kk = Math.min(1, Math.max(0.35, k));
    setTransform({ x: (w - WORLD_W * kk) / 2, y: (h - WORLD_H * kk) / 2, k: kk });
  }, []);

  useEffect(() => {
    fitView();
    const onResize = () => fitView();
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const zoomAt = useCallback((clientX: number, clientY: number, factor: number) => {
    const el = canvasRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const px = clientX - rect.left;
    const py = clientY - rect.top;
    setTransform((t) => {
      const nk = Math.min(1.6, Math.max(0.35, t.k * factor));
      const wx = (px - t.x) / t.k;
      const wy = (py - t.y) / t.k;
      return { x: px - wx * nk, y: py - wy * nk, k: nk };
    });
  }, []);

  useEffect(() => {
    const el = canvasRef.current;
    if (!el) return;
    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      zoomAt(e.clientX, e.clientY, e.deltaY < 0 ? 1.12 : 1 / 1.12);
    };
    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [zoomAt]);

  const focusNode = useCallback(
    (id: string) => {
      const node = NODE_MAP[id];
      const el = canvasRef.current;
      if (!node || !el) return;
      setSelectedId(id);
      const k = Math.max(transform.k, 0.78);
      setTransform({
        x: el.clientWidth / 2 - node.x * k,
        y: el.clientHeight / 2 - node.y * k,
        k,
      });
    },
    [transform.k],
  );

  const onPointerDown = (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    dragRef.current = { sx: e.clientX, sy: e.clientY, ox: transform.x, oy: transform.y };
    setDragging(true);
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  };
  const onPointerMove = (e: React.PointerEvent) => {
    const d = dragRef.current;
    if (!d) return;
    setTransform((t) => ({ ...t, x: d.ox + (e.clientX - d.sx), y: d.oy + (e.clientY - d.sy) }));
  };
  const endDrag = () => {
    dragRef.current = null;
    setDragging(false);
  };

  const buyRank = () => {
    if (!nextCost || remaining < nextCost) return;
    if (parentNode && parentRank < 1) return;
    if (selectedRank >= selected.maxRank) return;
    setRanks((r) => ({ ...r, [selected.id]: (r[selected.id] ?? 0) + 1 }));
  };

  const respec = () => {
    setRanks(Object.fromEntries(NODES.map((n) => [n.id, 0])));
    setSelectedId("core");
  };

  const branchStats = useMemo(() => {
    const ids: BranchId[] = ["core", "survival", "combat", "gathering", "mobility"];
    return ids.map((id) => {
      const nodes = NODES.filter((n) => n.branch === id);
      const got = nodes.reduce((s, n) => s + (ranks[n.id] ?? 0), 0);
      const total = nodes.reduce((s, n) => s + n.maxRank, 0);
      return { id, got, total };
    });
  }, [ranks]);

  const selectedBranchStats = branchStats.find((b) => b.id === selected.branch)!;

  return (
    <div className="flex h-screen w-full flex-col overflow-hidden bg-[#070b0f] text-[#e8edf2]">
      {/* ── Верхняя плашка ─────────────────────────────── */}
      <header className="relative z-20 flex h-[68px] shrink-0 items-center gap-4 border-b border-[#94b2cd]/15 bg-gradient-to-b from-[#111a24] to-[#0a1017] px-4 sm:px-5">
        <div className="flex items-center gap-3">
          <div className="relative flex h-10 w-10 items-center justify-center">
            <div className="absolute inset-0 rotate-45 border border-[#e3d9bd]/60 bg-[#e3d9bd]/10 shadow-[0_0_18px_rgba(227,217,189,0.25)]" />
            <Star className="relative h-5 w-5 text-[#e3d9bd]" strokeWidth={1.8} />
          </div>
          <div className="leading-none">
            <h1 className="font-display text-[17px] tracking-[0.24em] text-[#eef2f6] sm:text-lg">ДЕРЕВО УМЕНИЙ</h1>
            <p className="mt-1.5 font-mono text-[10px] tracking-[0.28em] text-[#7d93a8]">ГЕРОЙ · УРОВЕНЬ 12 · РАНГ 7</p>
          </div>
        </div>

        <div className="mx-2 hidden h-9 w-px bg-[#94b2cd]/15 lg:block" />

        <p className="hidden max-w-[340px] text-[13px] leading-snug text-[#93a5b8] lg:block">
          Карта мира затемнена — на переднем плане только дерево. Линии показывают путь: тусклый, открытый и пройденный.
        </p>

        <div className="ml-auto flex items-center gap-2.5">
          {/* Очки */}
          <div className="panel-chip flex items-center gap-3 rounded-lg px-3.5 py-2">
            <div className="flex h-6 w-6 rotate-45 items-center justify-center border border-[#e3d9bd]/50 bg-[#e3d9bd]/10">
              <span className="-rotate-45 font-mono text-[11px] font-bold text-[#e3d9bd]">◆</span>
            </div>
            <div className="leading-none">
              <div className="flex items-baseline gap-1.5">
                <span className="font-display text-lg text-[#f2f5f8]">{remaining}</span>
                <span className="font-mono text-[10px] tracking-widest text-[#7d93a8]">/ {TOTAL_POINTS} ОЧКОВ</span>
              </div>
              <p className="mt-1 font-mono text-[9px] tracking-[0.22em] text-[#7d93a8]">ДОСТУПНО · ПОТРАЧЕНО {TOTAL_POINTS - remaining}</p>
            </div>
          </div>

          <button
            onClick={respec}
            className="flex items-center gap-2 rounded-lg border border-[#94b2cd]/15 bg-[#16202c] px-3.5 py-2.5 text-[12px] font-bold tracking-[0.14em] text-[#b8c6d6] transition hover:border-[#94b2cd]/40 hover:text-white active:scale-[0.98]"
          >
            <RotateCcw className="h-4 w-4" strokeWidth={1.8} />
            <span className="hidden sm:inline">СБРОСИТЬ</span>
          </button>
        </div>
      </header>

      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        {/* ── Карта дерева ──────────────────────────────── */}
        <main
          ref={canvasRef}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
          className={`relative min-h-[54vh] flex-1 touch-none overflow-hidden select-none lg:min-h-0 ${dragging ? "cursor-grabbing" : "cursor-grab"}`}
          style={{
            backgroundImage:
              "radial-gradient(ellipse 80% 60% at 50% 42%, rgba(70,110,150,0.12), transparent 70%), radial-gradient(rgba(180,205,225,0.07) 1px, transparent 1px)",
            backgroundSize: "100% 100%, 34px 34px",
          }}
        >
          {/* Фон: затемнённая карта мира */}
          <div className="pointer-events-none absolute inset-0">
            <img src="/images/world-map.jpg" alt="" className="h-full w-full scale-105 object-cover opacity-45" draggable={false} />
            <div className="absolute inset-0 bg-[#05090d]/62" />
            <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_30%,rgba(4,8,11,0.78)_88%)]" />
            <div className="absolute inset-0 bg-[linear-gradient(180deg,rgba(5,9,13,0.55),transparent_22%,transparent_72%,rgba(5,9,13,0.72))]" />
          </div>

          {/* Мировое пространство */}
          <div
            className="absolute top-0 left-0 will-change-transform"
            style={{ width: WORLD_W, height: WORLD_H, transform: `translate(${transform.x}px, ${transform.y}px) scale(${transform.k})`, transformOrigin: "0 0" }}
          >
            {/* Подписи веток на карте */}
            <span className="pointer-events-none absolute font-display text-[26px] tracking-[0.42em] text-[#5cc98d]/45" style={{ left: 52, top: 84 }}>ЖИВУЧЕСТЬ</span>
            <span className="pointer-events-none absolute font-display text-[26px] tracking-[0.42em] text-[#e0615f]/45" style={{ left: 1286, top: 108 }}>БОЙ</span>
            <span className="pointer-events-none absolute font-display text-[26px] tracking-[0.42em] text-[#62aadf]/45" style={{ left: 1290, top: 872 }}>ДОБЫЧА</span>
            <span className="pointer-events-none absolute font-display text-[26px] tracking-[0.42em] text-[#d3a95e]/45" style={{ left: 640, top: 1036 }}>ПЕРЕДВИЖЕНИЕ</span>

            {/* Связи */}
            <svg className="pointer-events-none absolute top-0 left-0" width={WORLD_W} height={WORLD_H} fill="none">
              {NODES.filter((n) => n.parent).map((n) => {
                const p = NODE_MAP[n.parent!];
                const childRank = ranks[n.id] ?? 0;
                const parentRankN = ranks[p.id] ?? 0;
                const passed = childRank > 0;
                const open = !passed && parentRankN >= 1;
                const isSelEdge = n.id === selectedId || n.parent === selectedId;
                const col = BRANCHES[n.branch].color;
                return (
                  <g key={n.id}>
                    <path
                      d={edgePath(p, n)}
                      fill="none"
                      strokeLinecap="round"
                      className={open ? "edge-open" : ""}
                      strokeDasharray={open ? "7 5" : passed ? undefined : "5 7"}
                      stroke={
                        passed
                          ? col
                          : open
                            ? col
                            : "#3a4652"
                      }
                      strokeWidth={passed ? (isSelEdge ? 4.5 : 3.5) : open ? 2 : 1.5}
                      strokeOpacity={passed ? 0.95 : open ? 0.42 : 0.65}
                      style={
                        passed
                          ? { filter: `drop-shadow(0 0 6px ${BRANCHES[n.branch].glow})` }
                          : isSelEdge
                            ? { opacity: 0.85 }
                            : undefined
                      }
                    />
                    {passed && (
                      <circle cx={n.x} cy={n.y} r={5} fill={col} opacity={0.9} style={{ filter: `drop-shadow(0 0 5px ${col})` }} />
                    )}
                  </g>
                );
              })}
            </svg>

            {/* Узлы */}
            {NODES.map((n) => {
              const Icon = ICONS[n.icon] ?? Star;
              const b = BRANCHES[n.branch];
              const rank = ranks[n.id] ?? 0;
              const status = nodeStatus(n, ranks, remaining);
              const isSelected = n.id === selectedId;
              const isCore = n.branch === "core";
              const dimmed = filter !== "all" && filter !== n.branch;
              const isLocked = status === "locked";

              return (
                <button
                  key={n.id}
                  onPointerDown={(e) => e.stopPropagation()}
                  onClick={() => setSelectedId(n.id)}
                  className={`group absolute z-10 flex -translate-x-1/2 -translate-y-1/2 flex-col items-center transition-[filter,opacity] duration-200 ${
                    isSelected ? "z-20" : ""
                  }`}
                  style={{
                    left: n.x,
                    top: n.y,
                    width: isCore ? 168 : 138,
                    opacity: dimmed ? 0.22 : isLocked ? 0.62 : 1,
                    filter: dimmed ? "saturate(0.3)" : isLocked ? "grayscale(0.55)" : undefined,
                  }}
                >
                  <span
                    className={`relative flex flex-col items-center rounded-[10px] border px-2.5 pt-3 pb-2.5 shadow-[0_14px_34px_rgba(0,0,0,0.5)] transition-all duration-200 group-hover:-translate-y-0.5 ${
                      isSelected ? "bg-[#1a2533]" : "bg-[#101922]"
                    }`}
                    style={{
                      borderColor: isSelected ? b.color : isLocked ? "rgba(120,135,150,0.25)" : b.dim,
                      borderWidth: isSelected ? 2 : 1,
                      boxShadow: isSelected
                        ? `0 0 0 1px ${b.color}, 0 0 30px ${b.glow}, 0 18px 40px rgba(0,0,0,0.6)`
                        : isLocked
                          ? "0 10px 26px rgba(0,0,0,0.45)"
                          : `0 0 0 1px rgba(0,0,0,0.35), inset 0 1px 0 rgba(255,255,255,0.04)`,
                      transform: isSelected ? "scale(1.06)" : undefined,
                      transformOrigin: "center",
                    }}
                  >
                    {/* Угловые метки выбранного узла */}
                    {isSelected && (
                      <>
                        <span className="absolute -top-[7px] -left-[7px] h-4 w-4 border-t-2 border-l-2" style={{ borderColor: b.color }} />
                        <span className="absolute -top-[7px] -right-[7px] h-4 w-4 border-t-2 border-r-2" style={{ borderColor: b.color }} />
                        <span className="absolute -bottom-[7px] -left-[7px] h-4 w-4 border-b-2 border-l-2" style={{ borderColor: b.color }} />
                        <span className="absolute -right-[7px] -bottom-[7px] h-4 w-4 border-r-2 border-b-2" style={{ borderColor: b.color }} />
                      </>
                    )}

                    {/* Значок-ромб */}
                    <span className="relative flex h-[52px] w-[52px] shrink-0 items-center justify-center">
                      <span
                        className="absolute inset-0 rotate-45 border transition-colors duration-200"
                        style={{
                          borderColor: isSelected || rank > 0 ? b.color : b.dim,
                          background: rank > 0 ? b.soft : "rgba(16,25,34,0.9)",
                          boxShadow: rank > 0 ? `0 0 16px ${b.glow}` : undefined,
                        }}
                      />
                      <Icon className={`relative h-[22px] w-[22px] transition group-hover:scale-110 ${isLocked ? "text-[#7d93a8]" : ""}`} style={{ color: isLocked ? undefined : rank > 0 || isSelected ? b.color : "#c7d3df" }} strokeWidth={1.7} />
                      {/* Замок */}
                      {isLocked && (
                        <span className="absolute -top-2 -right-2 z-10 flex h-5 w-5 rotate-45 items-center justify-center border border-[#5b6c7e] bg-[#131c26] shadow">
                          <Lock className="-rotate-45 h-3 w-3 text-[#9db0c4]" strokeWidth={2} />
                        </span>
                      )}
                      {/* MAX */}
                      {status === "max" && (
                        <span className="absolute -top-2.5 left-1/2 z-10 -translate-x-1/2 bg-[#131c26] px-1.5 py-px font-mono text-[9px] font-bold tracking-[0.2em] text-[#e3d9bd] ring-1 ring-[#e3d9bd]/40">
                          MAX
                        </span>
                      )}
                    </span>

                    {/* Название */}
                    <span
                      className={`mt-2.5 flex min-h-[30px] items-center justify-center text-center text-[11px] font-bold leading-[1.25] tracking-[0.06em] uppercase ${
                        isLocked ? "text-[#8194a7]" : "text-[#eef3f7]"
                      }`}
                    >
                      {n.name}
                    </span>

                    {/* Ромбы-пилюли рангов */}
                    <span className="mt-1.5 flex items-center gap-[7px]">
                      {Array.from({ length: n.maxRank }).map((_, i) => (
                        <span
                          key={i}
                          className="block h-[9px] w-[9px] rotate-45 transition-all duration-200"
                          style={
                            i < rank
                              ? { background: b.color, boxShadow: `0 0 7px ${b.glow}` }
                              : { border: `1px solid ${isLocked ? "#46566a" : b.dim}`, background: "transparent" }
                          }
                        />
                      ))}
                    </span>
                  </span>
                </button>
              );
            })}
          </div>

          {/* Легенда веток — верхний левый угол */}
          <div className="panel-chip absolute top-4 left-4 z-30 w-[218px] rounded-xl p-3.5">
            <p className="font-mono text-[10px] font-bold tracking-[0.3em] text-[#7d93a8]">ВЕТКИ</p>
            <div className="mt-3 space-y-1">
              {branchStats.map(({ id, got, total }) => {
                const b = BRANCHES[id];
                const active = filter === id;
                return (
                  <button
                    key={id}
                    onClick={() => setFilter(active ? "all" : id)}
                    className={`flex w-full items-center gap-2.5 rounded-md px-2 py-1.5 text-left transition hover:bg-white/[0.04] ${active ? "bg-white/[0.05] ring-1" : ""}`}
                    style={active ? { boxShadow: `inset 0 0 0 1px ${b.color}` } : undefined}
                  >
                    <span className="h-2.5 w-2.5 shrink-0 rotate-45 border" style={{ borderColor: b.color, background: active ? b.color : b.soft }} />
                    <span className="flex-1 text-[12px] font-bold tracking-[0.12em] text-[#dfe8f0]">{b.label}</span>
                    <span className="font-mono text-[11px] text-[#7d93a8]">
                      {got}/{total}
                    </span>
                  </button>
                );
              })}
            </div>
            {filter !== "all" && (
              <button onClick={() => setFilter("all")} className="mt-2.5 w-full rounded-md border border-[#94b2cd]/20 py-1.5 text-[11px] font-bold tracking-[0.14em] text-[#b8c6d6] transition hover:text-white">
                ПОКАЗАТЬ ВСЕ
              </button>
            )}
          </div>

          {/* Масштаб */}
          <div className="panel-chip absolute right-4 bottom-4 z-30 flex flex-col overflow-hidden rounded-lg" onPointerDown={(e) => e.stopPropagation()}>
            <button onClick={() => zoomAt(window.innerWidth / 2, window.innerHeight / 2, 1.25)} className="flex h-10 w-10 items-center justify-center text-[#c7d3df] transition hover:bg-white/[0.06] hover:text-white" aria-label="Приблизить">
              <Plus className="h-4.5 w-4.5" strokeWidth={1.8} />
            </button>
            <div className="h-px bg-[#94b2cd]/15" />
            <button onClick={() => zoomAt(window.innerWidth / 2, window.innerHeight / 2, 0.8)} className="flex h-10 w-10 items-center justify-center text-[#c7d3df] transition hover:bg-white/[0.06] hover:text-white" aria-label="Отдалить">
              <Minus className="h-4.5 w-4.5" strokeWidth={1.8} />
            </button>
            <div className="h-px bg-[#94b2cd]/15" />
            <button onClick={fitView} className="flex h-10 w-10 items-center justify-center text-[#c7d3df] transition hover:bg-white/[0.06] hover:text-white" aria-label="Вписать дерево">
              <Maximize className="h-4 w-4" strokeWidth={1.8} />
            </button>
          </div>

          {/* Подсказка */}
          <div className="pointer-events-none absolute bottom-4 left-1/2 z-20 hidden -translate-x-1/2 md:block">
            <p className="panel-chip rounded-full px-4 py-2 font-mono text-[10px] tracking-[0.2em] whitespace-nowrap text-[#7d93a8]">
              ТЯНИ ФОН — ПЕРЕМЕЩЕНИЕ · КОЛЕСО — МАСШТАБ · КЛИК ПО УЗЛУ — ОПИСАНИЕ
            </p>
          </div>

          {/* Кадры состояний — нижний левый угол */}
          <div className="panel-chip absolute bottom-4 left-4 z-30 hidden max-w-[calc(100%-220px)] rounded-xl p-3 md:block lg:max-w-none">
            <p className="font-mono text-[10px] font-bold tracking-[0.3em] text-[#7d93a8]">КАДРЫ СОСТОЯНИЙ · КЛИК — ПЕРЕЙТИ К ПРИМЕРУ</p>
            <div className="mt-2.5 flex flex-wrap gap-1.5">
              {STATE_DEMOS.map((d) => (
                <button
                  key={d.key}
                  onClick={() => focusNode(d.nodeId)}
                  className="group rounded-md border border-[#94b2cd]/15 bg-[#141e29] px-2.5 py-1.5 text-left transition hover:border-[#94b2cd]/40 hover:bg-[#1a2735]"
                >
                  <span className="block text-[11px] font-bold tracking-[0.08em] text-[#e2ebf2]">{d.label}</span>
                  <span className="mt-0.5 block text-[10px] text-[#7d93a8]">{d.hint}</span>
                </button>
              ))}
            </div>
          </div>
        </main>

        {/* ── Правая панель описания ─────────────────────── */}
        <aside className="panel-dark z-10 flex min-h-0 w-full shrink-0 flex-col border-t border-[#94b2cd]/15 lg:w-[392px] lg:border-t-0 lg:border-l">
          <div key={selected.id} className="anim-panel-in scroll-thin min-h-0 flex-1 overflow-y-auto">
            <div className="p-5">
              {/* Шапка панели: ВЕТКА */}
              <div className="flex items-center justify-between">
                <p className="font-mono text-[10px] font-bold tracking-[0.34em] text-[#7d93a8]">ВЕТКА</p>
                <p className="font-mono text-[10px] font-bold tracking-[0.24em]" style={{ color: selectedBranch.color }}>
                  {selectedBranch.label}
                </p>
              </div>
              <div className="mt-3 h-px bg-[#94b2cd]/15">
                <div className="h-full w-24 transition-all duration-300" style={{ background: selectedBranch.color }} />
              </div>

              {/* Иконка + название */}
              <div className="mt-5 flex items-start gap-4">
                <div className="relative flex h-[68px] w-[68px] shrink-0 items-center justify-center">
                  <div className="absolute inset-0 rotate-45 border-2 bg-[#111a24] shadow-[0_10px_28px_rgba(0,0,0,0.5)]" style={{ borderColor: selectedBranch.color, boxShadow: `0 0 26px ${selectedBranch.glow}` }} />
                  {(() => {
                    const Icon = ICONS[selected.icon] ?? Star;
                    return <Icon className="relative h-7 w-7" style={{ color: selectedBranch.color }} strokeWidth={1.6} />;
                  })()}
                </div>
                <div className="min-w-0 pt-1">
                  <h2 className="font-display text-[22px] leading-[1.12] tracking-[0.04em] text-[#f2f6fa] uppercase">{selected.name}</h2>
                  <p className="mt-2 flex items-center gap-2 font-mono text-[11px] tracking-[0.22em] text-[#8ea3b7]">
                    <span style={{ color: selectedBranch.color }}>◆</span>
                    РАНГ {selectedRank} / {selected.maxRank}
                    {statusLabel(selectedStatus)}
                  </p>
                  <div className="mt-2.5 flex gap-[7px]">
                    {Array.from({ length: selected.maxRank }).map((_, i) => (
                      <span
                        key={i}
                        className="block h-[11px] w-[11px] rotate-45"
                        style={
                          i < selectedRank
                            ? { background: selectedBranch.color, boxShadow: `0 0 9px ${selectedBranch.glow}` }
                            : { border: `1px solid ${selectedBranch.dim}` }
                        }
                      />
                    ))}
                  </div>
                </div>
              </div>

              {/* Описание */}
              <p className="mt-5 text-[14px] leading-relaxed text-[#c2d0dd]">{selected.desc}</p>

              {/* Эффекты по рангам */}
              <p className="mt-6 font-mono text-[10px] font-bold tracking-[0.3em] text-[#7d93a8]">ЭФФЕКТЫ ПО РАНГАМ</p>
              <div className="mt-3 space-y-1.5">
                {selected.effects.map((eff, i) => {
                  const applied = i < selectedRank;
                  const next = i === selectedRank && selectedStatus !== "max";
                  return (
                    <div
                      key={i}
                      className="flex items-center gap-3 rounded-md border px-3 py-2.5 transition"
                      style={{
                        borderColor: next ? selectedBranch.dim : "rgba(148,178,205,0.12)",
                        background: applied ? selectedBranch.soft : next ? "rgba(255,255,255,0.03)" : "transparent",
                      }}
                    >
                      <span
                        className="flex h-5 w-5 shrink-0 rotate-45 items-center justify-center border text-[10px] font-bold"
                        style={{
                          borderColor: applied ? selectedBranch.color : "#54667c",
                          background: applied ? selectedBranch.color : "transparent",
                          color: applied ? "#0a1017" : "#8ea3b7",
                        }}
                      >
                        <span className="-rotate-45 font-mono">{i + 1}</span>
                      </span>
                      <span className={`flex-1 text-[13px] ${applied ? "text-[#eef3f7]" : next ? "text-[#dbe5ee]" : "text-[#6d8298]"}`}>{eff}</span>
                      {applied && <Check className="h-4 w-4 shrink-0" style={{ color: selectedBranch.color }} strokeWidth={2.2} />}
                      {next && <span className="shrink-0 font-mono text-[9px] font-bold tracking-[0.18em]" style={{ color: selectedBranch.color }}>СЛЕД.</span>}
                    </div>
                  );
                })}
              </div>

              {/* Требование */}
              {parentNode && (
                <div className="mt-5 flex items-center gap-3 rounded-md border border-[#94b2cd]/12 bg-[#141e29] px-3.5 py-3">
                  {parentRank >= 1 ? (
                    <Check className="h-4.5 w-4.5 shrink-0" style={{ color: selectedBranch.color }} strokeWidth={2.2} />
                  ) : (
                    <Lock className="h-4.5 w-4.5 shrink-0 text-[#8ea3b7]" strokeWidth={1.8} />
                  )}
                  <p className="text-[13px] leading-snug text-[#c2d0dd]">
                    Требуется: <span className="font-bold text-[#eef3f7]">{parentNode.name}</span>{" "}
                    <span className="font-mono text-[11px] text-[#7d93a8]">· РАНГ {parentRank} / {parentNode.maxRank}</span>
                  </p>
                </div>
              )}

              {/* Цена следующего ранга */}
              <div className="mt-6 rounded-lg border border-[#94b2cd]/15 bg-[#0d141d] p-4">
                <p className="font-mono text-[10px] font-bold tracking-[0.3em] text-[#7d93a8]">ЦЕНА СЛЕДУЮЩЕГО РАНГА</p>
                {nextCost !== null ? (
                  <div className="mt-3 flex items-end justify-between">
                    <div className="flex items-center gap-2">
                      <span className="flex items-center gap-1.5">
                        {Array.from({ length: nextCost }).map((_, i) => (
                          <span key={i} className="block h-3.5 w-3.5 rotate-45 border border-[#e3d9bd]/70 bg-[#e3d9bd]" style={{ boxShadow: "0 0 10px rgba(227,217,189,0.35)" }} />
                        ))}
                      </span>
                      <span className="font-display text-2xl text-[#f2f5f8]">
                        {nextCost} <span className="text-sm tracking-[0.1em] text-[#8ea3b7]">{plural(nextCost, ["ОЧКО", "ОЧКА", "ОЧКОВ"])}</span>
                      </span>
                    </div>
                    <p className="font-mono text-[11px] tracking-[0.14em] text-[#7d93a8]">
                      ЕСТЬ: <span className={remaining < nextCost ? "font-bold text-[#e0615f]" : "font-bold text-[#dbe5ee]"}>{remaining}</span>
                    </p>
                  </div>
                ) : (
                  <p className="mt-3 flex items-center gap-2 text-[14px] font-bold tracking-[0.08em] text-[#e3d9bd]">
                    <Check className="h-4 w-4" strokeWidth={2.2} /> МАКСИМАЛЬНЫЙ РАНГ ДОСТИГНУТ
                  </p>
                )}
                {deficit > 0 && nextCost !== null && (
                  <p className="mt-2.5 text-[12px] font-semibold text-[#e0615f]">
                    Не хватает {deficit} {plural(deficit, ["очка", "очков", "очков"])} — вложите очки в другие узлы или верните свободные.
                  </p>
                )}
              </div>

              {/* Кнопка действия */}
              <div className="mt-4">
                {selectedStatus === "locked" ? (
                  <button disabled className="flex w-full cursor-not-allowed items-center justify-center gap-2 rounded-lg border border-[#3a4652]/60 bg-[#131c26] px-4 py-3.5 text-[13px] font-bold tracking-[0.16em] text-[#718396]">
                    <Lock className="h-4 w-4" strokeWidth={1.8} />
                    ЗАКРЫТО — СНАЧАЛА: {parentNode?.name.toUpperCase()}
                  </button>
                ) : selectedStatus === "max" ? (
                  <button disabled className="flex w-full cursor-not-allowed items-center justify-center gap-2 rounded-lg border border-[#e3d9bd]/25 bg-[#141b24] px-4 py-3.5 text-[13px] font-bold tracking-[0.16em] text-[#a89f83]">
                    <Check className="h-4 w-4" strokeWidth={2.2} />
                    МАКСИМАЛЬНЫЙ РАНГ
                  </button>
                ) : deficit > 0 ? (
                  <button disabled className="flex w-full cursor-not-allowed items-center justify-center gap-2 rounded-lg border border-[#3a4652]/60 bg-[#131c26] px-4 py-3.5 text-[13px] font-bold tracking-[0.16em] text-[#718396]">
                    <Lock className="h-4 w-4" strokeWidth={1.8} />
                    НЕ ХВАТАЕТ {deficit} {plural(deficit, ["ОЧКО", "ОЧКА", "ОЧКОВ"]).toUpperCase()}
                  </button>
                ) : (
                  <button
                    onClick={buyRank}
                    className="flex w-full items-center justify-center gap-2.5 rounded-lg border px-4 py-3.5 text-[13px] font-bold tracking-[0.16em] text-white transition active:scale-[0.99]"
                    style={{
                      borderColor: selectedBranch.dim,
                      background: `linear-gradient(180deg, ${selectedBranch.soft}, rgba(22,32,44,0.95))`,
                      boxShadow: `inset 0 1px 0 rgba(255,255,255,0.08), 0 0 22px ${selectedBranch.glow}`,
                    }}
                    onMouseEnter={(e) => ((e.currentTarget as HTMLButtonElement).style.filter = "brightness(1.25)")}
                    onMouseLeave={(e) => ((e.currentTarget as HTMLButtonElement).style.filter = "")}
                  >
                    {selectedRank === 0 ? "КУПИТЬ УМЕНИЕ" : `ПОВЫСИТЬ ДО РАНГА ${selectedRank + 1}`}
                    <span className="flex items-center gap-1 font-mono text-[11px] tracking-normal" style={{ color: selectedBranch.color }}>
                      ◆ {nextCost}
                    </span>
                  </button>
                )}
              </div>

              {/* Прогресс ветки */}
              <div className="mt-6 border-t border-[#94b2cd]/12 pt-4">
                <div className="flex items-baseline justify-between">
                  <p className="font-mono text-[10px] font-bold tracking-[0.3em] text-[#7d93a8]">ПРОГРЕСС ВЕТКИ</p>
                  <p className="font-mono text-[11px] text-[#8ea3b7]">
                    {selectedBranchStats.got} / {selectedBranchStats.total} РАНГОВ
                  </p>
                </div>
                <div className="mt-3 flex gap-[6px]">
                  {Array.from({ length: selectedBranchStats.total }).map((_, i) => (
                    <span
                      key={i}
                      className="h-[9px] flex-1 rotate-0 rounded-sm"
                      style={{ background: i < selectedBranchStats.got ? selectedBranch.color : "#22303f", boxShadow: i < selectedBranchStats.got ? `0 0 7px ${selectedBranch.glow}` : undefined }}
                    />
                  ))}
                </div>
                <p className="mt-3 text-[12px] leading-relaxed text-[#7d93a8]">{selectedBranch.blurb}</p>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

function statusLabel(s: ReturnType<typeof nodeStatus>): string {
  switch (s) {
    case "max":
      return "· МАКС";
    case "partial":
      return "· ВЛОЖЕНО";
    case "locked":
      return "· ЗАКРЫТО";
    case "unaffordable":
      return "· НЕ ХВАТАЕТ ОЧКОВ";
    default:
      return "· ДОСТУПНО";
  }
}
