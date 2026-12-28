import { useState, type CSSProperties } from "react";
import map from "./assets/map.jpg";
import {
  BRANCHES,
  NODE_H,
  SCENARIOS,
  SKILLS,
  TREE_H,
  byId,
  stateOf,
  type BranchId,
  type NodeState,
  type Ranks,
} from "./tree";

const accent = (branch: BranchId) => ({ "--a": BRANCHES[branch].color }) as CSSProperties;

const STATE_NAMES: Record<NodeState, string> = {
  locked: "Недоступен",
  available: "Доступен",
  owned: "Куплен ранг",
  max: "Максимальный ранг",
};

function points(n: number) {
  const d = n % 10;
  const h = n % 100;
  if (d === 1 && h !== 11) return `${n} очко`;
  if (d >= 2 && d <= 4 && (h < 12 || h > 14)) return `${n} очка`;
  return `${n} очков`;
}

function Pips({ rank, max, locked, size = 1 }: { rank: number; max: number; locked?: boolean; size?: number }) {
  return (
    <span className="flex gap-1" aria-hidden="true">
      {Array.from({ length: max }, (_, i) => (
        <svg key={i} width={20 * size} height={11 * size} viewBox="0 0 20 11">
          <path
            d="M1 5.5 6 1h8l5 4.5-5 4.5H6z"
            fill={i < rank ? "var(--a)" : "var(--color-ink)"}
            stroke={locked ? "#59656c" : "var(--a)"}
            strokeWidth="1.3"
          />
        </svg>
      ))}
    </span>
  );
}

function Lock() {
  return (
    <svg width="13" height="15" viewBox="0 0 13 15" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
      <path d="M1 6.5h11v7.5H1zM3.5 6.5V4a3 3 0 0 1 6 0v2.5" />
    </svg>
  );
}

function Plate(props: { name: string; rank: number; max: number; state: NodeState; selected: boolean }) {
  const { name, rank, max, state, selected } = props;
  return (
    <span className="plate" data-state={state} data-selected={selected}>
      <span className="font-cond text-[17px] leading-[1.05] font-semibold">{name}</span>
      <span className="flex items-center justify-between">
        <Pips rank={rank} max={max} locked={state === "locked"} />
        <span className="flex items-center gap-1.5 font-cond text-[13px] tabular-nums">
          {state === "locked" && <Lock />}
          {rank}/{max}
        </span>
      </span>
    </span>
  );
}

function Edges({ ranks }: { ranks: Ranks }) {
  const edges = SKILLS.flatMap((to) =>
    to.requires.map((id) => {
      const from = byId(id);
      const level = !(ranks[id] ?? 0) ? 0 : (ranks[to.id] ?? 0) ? 2 : 1;
      return { from, to, level };
    }),
  ).sort((a, b) => a.level - b.level);

  return (
    <svg className="absolute inset-0 h-full w-full" viewBox={`0 0 100 ${TREE_H}`} preserveAspectRatio="none" aria-hidden="true">
      {edges.map(({ from, to, level }) => {
        const top = from.y + NODE_H / 2;
        const bottom = to.y - NODE_H / 2;
        return (
          <path
            key={from.id + to.id}
            d={`M${from.x} ${top}V${(top + bottom) / 2}H${to.x}V${bottom}`}
            fill="none"
            vectorEffect="non-scaling-stroke"
            stroke={level ? BRANCHES[to.branch].color : "#3a454c"}
            strokeOpacity={level === 1 ? 0.55 : 1}
            strokeWidth={level === 2 ? 4 : level === 1 ? 2 : 1.5}
          />
        );
      })}
    </svg>
  );
}

export default function App() {
  const [scene, setScene] = useState(1);
  const [ranks, setRanks] = useState(SCENARIOS[1].ranks);
  const [balance, setBalance] = useState(SCENARIOS[1].points);
  const [selected, setSelected] = useState(SCENARIOS[1].selected);

  const show = (i: number) => {
    setScene(i);
    setRanks(SCENARIOS[i].ranks);
    setBalance(SCENARIOS[i].points);
    setSelected(SCENARIOS[i].selected);
  };

  const skill = byId(selected);
  const state = stateOf(skill, ranks);
  const rank = ranks[skill.id] ?? 0;
  const max = skill.costs.length;
  const cost = skill.costs[rank];
  const canBuy = (state === "available" || state === "owned") && balance >= cost;

  const buy = () => {
    if (!canBuy) return;
    setRanks({ ...ranks, [skill.id]: rank + 1 });
    setBalance(balance - cost);
  };

  return (
    <div className="mx-auto max-w-[1360px] px-4 py-5 sm:px-6">
      <header className="mb-4 flex flex-wrap items-center justify-between gap-x-8 gap-y-3">
        <p className="text-sm text-dim">Превью, не финал. Умения, цены и связи условные.</p>
        <nav className="flex flex-wrap gap-x-5 gap-y-1" aria-label="Состояния экрана">
          {SCENARIOS.map((s, i) => (
            <button
              key={s.name}
              onClick={() => show(i)}
              aria-pressed={scene === i}
              className={`min-h-10 border-b-2 text-[15px] ${
                scene === i ? "border-text text-text" : "border-transparent text-dim hover:text-text"
              }`}
            >
              {s.name}
            </button>
          ))}
        </nav>
      </header>

      <main
        className="border border-line bg-cover bg-center"
        style={{ backgroundImage: `linear-gradient(#0b0f1240, #0b0f1240), url(${map})` }}
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line bg-ink/70 px-5 py-4 sm:px-7">
          <h1 className="spaced text-xl sm:text-2xl">Дерево умений</h1>
          <p className="flex items-baseline gap-3 text-dim">
            Очки мастерства
            <span className="font-cond text-2xl font-bold text-text tabular-nums">{balance}</span>
          </p>
        </div>

        <div className="grid lg:grid-cols-[minmax(0,1fr)_330px]">
          <div className="overflow-x-auto px-3 pt-6 pb-7">
            <div className="min-w-[840px]">
              <div className="mb-5 grid grid-cols-3">
                {(Object.keys(BRANCHES) as BranchId[]).map((id) => (
                  <h2 key={id} className="spaced text-center text-base" style={{ color: BRANCHES[id].color }}>
                    {BRANCHES[id].name}
                  </h2>
                ))}
              </div>
              <div className="relative" style={{ height: TREE_H }}>
                <Edges ranks={ranks} />
                {SKILLS.map((s) => {
                  const st = stateOf(s, ranks);
                  const r = ranks[s.id] ?? 0;
                  return (
                    <button
                      key={s.id}
                      onClick={() => setSelected(s.id)}
                      aria-pressed={s.id === selected}
                      aria-label={`${s.name}, ранг ${r} из ${s.costs.length}, ${STATE_NAMES[st].toLowerCase()}`}
                      className="absolute w-[14%] -translate-x-1/2"
                      style={{ ...accent(s.branch), left: `${s.x}%`, top: s.y - NODE_H / 2 }}
                    >
                      <Plate name={s.name} rank={r} max={s.costs.length} state={st} selected={s.id === selected} />
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          <aside
            className="flex flex-col border-t border-line bg-plate/95 p-6 lg:border-t-0 lg:border-l"
            style={accent(skill.branch)}
            aria-live="polite"
          >
            <p className="spaced text-sm text-dim">Ветка</p>
            <p className="spaced mt-1 text-lg text-(--a)">{BRANCHES[skill.branch].name}</p>

            <h2 className="mt-7 font-cond text-[32px] leading-none font-bold">{skill.name}</h2>
            <div className="mt-4 flex items-center gap-3">
              <Pips rank={rank} max={max} locked={state === "locked"} size={1.35} />
              <span className="text-sm text-dim tabular-nums">
                Ранг {rank} из {max}
              </span>
            </div>
            <p className="mt-6 text-[17px] leading-relaxed">{skill.text}</p>

            <div className="mt-8 border-t border-line pt-5 lg:mt-auto">
              {state === "max" ? (
                <p className="font-cond text-xl font-semibold text-(--a)">Максимальный ранг</p>
              ) : (
                <>
                  <p className="flex items-baseline justify-between gap-3">
                    <span className="text-dim">Цена ранга {rank + 1}</span>
                    <span className="font-cond text-xl font-semibold">{points(cost)}</span>
                  </p>
                  {state === "locked" ? (
                    <div className="mt-4 flex gap-3 text-dim">
                      <span className="mt-1">
                        <Lock />
                      </span>
                      <p>
                        Сначала изучите: <span className="text-text">{skill.requires.map((id) => byId(id).name).join(" или ")}</span>
                      </p>
                    </div>
                  ) : (
                    <>
                      <button
                        onClick={buy}
                        disabled={!canBuy}
                        className="mt-4 min-h-12 w-full border border-(--a) bg-(--a)/20 px-4 font-cond text-lg font-semibold hover:bg-(--a)/35 disabled:cursor-not-allowed disabled:border-line disabled:bg-transparent disabled:text-dim"
                      >
                        {rank ? "Повысить ранг" : "Изучить"}
                      </button>
                      {!canBuy && <p className="mt-3 text-dim">Не хватает: {points(cost - balance)}</p>}
                    </>
                  )}
                </>
              )}
            </div>
          </aside>
        </div>
      </main>

      <section className="mt-12 mb-10" style={accent(skill.branch)}>
        <h2 className="font-cond text-2xl font-semibold">Состояния узла</h2>
        <p className="mt-1 text-dim">Сверху обычный вид, снизу выбранный. Цвет берётся от ветки выбранного умения.</p>
        <div className="mt-6 grid max-w-3xl grid-cols-2 gap-x-8 gap-y-10 sm:grid-cols-4">
          {(Object.keys(STATE_NAMES) as NodeState[]).map((st) => {
            const r = st === "max" ? 2 : st === "owned" ? 1 : 0;
            return (
              <div key={st}>
                <h3 className="mb-3 text-[15px]">{STATE_NAMES[st]}</h3>
                <Plate name="Умение" rank={r} max={2} state={st} selected={false} />
                <div className="h-6" />
                <Plate name="Умение" rank={r} max={2} state={st} selected />
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
