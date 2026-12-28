import { useMemo, useState } from "react";

/*
 * ПРЕВЬЮ «не финал». Палитра и данные — ЗАГЛУШКИ: в проекте нет ui2/hud_text
 * и данных улучшений. Логика (цены, требования, эффекты) здесь не перенесена.
 */

type Branch = {
  id: string;
  title: string;
  accent: string; // placeholder biome accent
};

type Node = {
  id: string;
  branch: string;
  name: string;
  desc: string;
  price: number; // placeholder price of next rank
  maxRank: number; // placeholder: 2
  requires?: string[];
  x: number; // position in 0..100 grid
  y: number;
};

const BRANCHES: Branch[] = [
  { id: "combat", title: "Бой", accent: "#c8553d" },
  { id: "vitality", title: "Живучесть", accent: "#5a9e6f" },
  { id: "loot", title: "Добыча", accent: "#d9a441" },
];

const NODES: Node[] = [
  { id: "c1", branch: "combat", name: "Острота", desc: "Урон ближнего боя +10% за ранг.", price: 2, maxRank: 2, x: 18, y: 18 },
  { id: "c2", branch: "combat", name: "Выпад", desc: "Шанс критического удара +5% за ранг.", price: 3, maxRank: 2, requires: ["c1"], x: 18, y: 42 },
  { id: "c3", branch: "combat", name: "Ярость", desc: "Скорость атаки +8% за ранг.", price: 4, maxRank: 2, requires: ["c2"], x: 18, y: 66 },
  { id: "v1", branch: "vitality", name: "Крепость", desc: "Максимум здоровья +15 за ранг.", price: 2, maxRank: 2, x: 50, y: 18 },
  { id: "v2", branch: "vitality", name: "Регенерация", desc: "Восстановление здоровья +1/с за ранг.", price: 3, maxRank: 2, requires: ["v1"], x: 50, y: 42 },
  { id: "v3", branch: "vitality", name: "Стойкость", desc: "Снижение получаемого урона 5% за ранг.", price: 5, maxRank: 2, requires: ["v2"], x: 50, y: 66 },
  { id: "l1", branch: "loot", name: "Чутьё", desc: "Радиус подбора предметов +10% за ранг.", price: 2, maxRank: 2, x: 82, y: 18 },
  { id: "l2", branch: "loot", name: "Старатель", desc: "Шанс редкого дропа +4% за ранг.", price: 3, maxRank: 2, requires: ["l1"], x: 82, y: 42 },
  { id: "l3", branch: "loot", name: "Казна", desc: "Золото с врагов +12% за ранг.", price: 4, maxRank: 2, requires: ["l2"], x: 82, y: 66 },
];

const INITIAL_RANKS: Record<string, number> = { c1: 2, c2: 1, v1: 1 };

function Diamonds({ value, max, accent }: { value: number; max: number; accent: string }) {
  return (
    <div className="flex items-center gap-1.5" aria-label={`ранг ${value} из ${max}`}>
      {Array.from({ length: max }).map((_, i) => (
        <span
          key={i}
          className="inline-block h-2.5 w-2.5 rotate-45 border"
          style={{
            borderColor: accent,
            background: i < value ? accent : "transparent",
            boxShadow: i < value ? `0 0 6px ${accent}80` : "none",
          }}
        />
      ))}
      <span className="ml-1 font-mono text-[10px] tabular-nums text-slate-400">
        {value}/{max}
      </span>
    </div>
  );
}

export default function App() {
  const [ranks, setRanks] = useState<Record<string, number>>(INITIAL_RANKS);
  const [selected, setSelected] = useState<string>("c2");

  const nodeById = useMemo(() => Object.fromEntries(NODES.map((n) => [n.id, n])), []);
  const branchById = useMemo(() => Object.fromEntries(BRANCHES.map((b) => [b.id, b])), []);

  const isUnlocked = (n: Node) => !n.requires || n.requires.every((r) => (ranks[r] ?? 0) > 0);
  const sel = nodeById[selected];
  const selBranch = branchById[sel.branch];
  const selRank = ranks[sel.id] ?? 0;
  const selUnlocked = isUnlocked(sel);
  const selMax = selRank >= sel.maxRank;

  const buy = () => {
    if (!selUnlocked || selMax) return;
    setRanks((r) => ({ ...r, [sel.id]: (r[sel.id] ?? 0) + 1 }));
  };

  // Lines: path is "lit" when both ends are unlocked (parent has rank).
  const lines = NODES.flatMap((n) =>
    (n.requires ?? []).map((p) => {
      const parent = nodeById[p];
      const lit = (ranks[p] ?? 0) > 0;
      const passed = lit && (ranks[n.id] ?? 0) > 0;
      return { key: `${p}-${n.id}`, from: parent, to: n, lit, passed, accent: branchById[n.branch].accent };
    }),
  );

  return (
    <div
      className="relative min-h-screen w-full overflow-hidden text-slate-200"
      style={{
        fontFamily: "ui-sans-serif, system-ui, sans-serif",
        background:
          "radial-gradient(ellipse at 30% 20%, #1a2330 0%, #0c1119 55%, #06080c 100%)",
      }}
    >
      {/* map-like texture */}
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.07]"
        style={{
          backgroundImage:
            "linear-gradient(#8fa3b8 1px, transparent 1px), linear-gradient(90deg, #8fa3b8 1px, transparent 1px)",
          backgroundSize: "48px 48px",
        }}
      />

      <div className="relative mx-auto flex min-h-screen max-w-6xl flex-col gap-6 p-6 lg:flex-row">
        {/* TREE */}
        <section className="flex-1">
          <header className="mb-4">
            <p className="text-[11px] uppercase tracking-[0.35em] text-slate-500">Умения</p>
            <h1 className="text-2xl font-semibold uppercase tracking-[0.2em] text-slate-100">Дерево умений</h1>
          </header>

          <div className="relative aspect-[5/4] w-full rounded-lg border border-slate-700/70 bg-slate-950/70 shadow-2xl shadow-black/60 backdrop-blur-sm">
            {/* branch column titles */}
            {BRANCHES.map((b, i) => (
              <div
                key={b.id}
                className="absolute top-3 text-center text-[11px] uppercase tracking-[0.3em]"
                style={{ left: `${[18, 50, 82][i]}%`, transform: "translateX(-50%)", color: b.accent }}
              >
                {b.title}
              </div>
            ))}

            <svg className="absolute inset-0 h-full w-full" viewBox="0 0 100 80" preserveAspectRatio="none">
              {lines.map((l) => (
                <line
                  key={l.key}
                  x1={l.from.x}
                  y1={l.from.y + 6}
                  x2={l.to.x}
                  y2={l.to.y - 2}
                  stroke={l.passed ? l.accent : l.lit ? l.accent : "#334155"}
                  strokeWidth={l.passed ? 0.7 : l.lit ? 0.45 : 0.3}
                  strokeOpacity={l.passed ? 1 : l.lit ? 0.6 : 0.5}
                  vectorEffect="non-scaling-stroke"
                  style={{ strokeWidth: l.passed ? 3 : l.lit ? 2 : 1 }}
                />
              ))}
            </svg>

            {NODES.map((n) => {
              const b = branchById[n.branch];
              const rank = ranks[n.id] ?? 0;
              const unlocked = isUnlocked(n);
              const maxed = rank >= n.maxRank;
              const isSel = n.id === selected;
              return (
                <button
                  key={n.id}
                  onClick={() => setSelected(n.id)}
                  className="absolute w-[24%] -translate-x-1/2 rounded-md border bg-slate-900/90 px-2.5 py-2 text-left transition hover:brightness-125"
                  style={{
                    left: `${n.x}%`,
                    top: `${(n.y / 80) * 100}%`,
                    borderColor: isSel ? b.accent : unlocked ? `${b.accent}55` : "#1e293b",
                    boxShadow: isSel ? `0 0 0 1px ${b.accent}, 0 0 18px ${b.accent}55` : "none",
                    opacity: unlocked ? 1 : 0.45,
                    filter: unlocked ? "none" : "grayscale(0.8)",
                  }}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-100">{n.name}</span>
                    {maxed && <span className="text-[10px]" style={{ color: b.accent }}>MAX</span>}
                  </div>
                  <div className="mt-1.5">
                    <Diamonds value={rank} max={n.maxRank} accent={b.accent} />
                  </div>
                </button>
              );
            })}
          </div>
          <p className="mt-3 text-[11px] text-slate-500">Превью · заглушки палитры и данных</p>
        </section>

        {/* DESCRIPTION PANEL */}
        <aside
          className="w-full rounded-lg border bg-slate-950/85 p-5 shadow-2xl shadow-black/60 lg:w-80"
          style={{ borderColor: `${selBranch.accent}88` }}
        >
          <p className="text-[10px] uppercase tracking-[0.35em]" style={{ color: selBranch.accent }}>
            Ветка · {selBranch.title}
          </p>
          <h2 className="mt-2 text-lg font-semibold uppercase tracking-[0.15em] text-slate-100">{sel.name}</h2>
          <div className="mt-3">
            <Diamonds value={selRank} max={sel.maxRank} accent={selBranch.accent} />
          </div>
          <p className="mt-4 text-sm leading-relaxed text-slate-300">{sel.desc}</p>

          {!selUnlocked && (
            <p className="mt-4 text-xs text-slate-500">
              Требуется: {sel.requires?.map((r) => nodeById[r].name).join(", ")}
            </p>
          )}

          <div className="mt-5 flex items-center justify-between border-t border-slate-800 pt-4">
            <span className="text-[10px] uppercase tracking-[0.3em] text-slate-500">Следующий ранг</span>
            <span className="font-mono text-sm tabular-nums" style={{ color: selMax ? "#64748b" : selBranch.accent }}>
              {selMax ? "—" : `${sel.price} очк.`}
            </span>
          </div>

          <button
            onClick={buy}
            disabled={!selUnlocked || selMax}
            className="mt-4 w-full rounded border py-2 text-xs uppercase tracking-[0.25em] transition enabled:hover:brightness-125 disabled:cursor-not-allowed disabled:opacity-40"
            style={{ borderColor: selBranch.accent, color: selBranch.accent, background: `${selBranch.accent}14` }}
          >
            {selMax ? "Максимум" : selUnlocked ? "Улучшить" : "Заблокировано"}
          </button>
        </aside>
      </div>
    </div>
  );
}
