import { useCallback, useEffect, useState } from "react";
import { GameScreen } from "./components/GameScreen";
import { Scaled } from "./components/Scaled";
import { NODES, NODE_BY_ID } from "./data/tree";
import { FRAMES, buy, type Build } from "./logic";

/** "live" — интерактив, "all" — все кадры, число — номер кадра (с 1). */
type View = "live" | "all" | number;

function readHash(): { view: View; clean: boolean } {
  const params = new URLSearchParams(window.location.hash.slice(1));
  const frame = Number(params.get("frame"));
  const view: View = params.has("all") ? "all" : FRAMES[frame - 1] ? frame : "live";
  return { view, clean: params.has("clean") };
}

const presetFor = (view: View) => FRAMES[typeof view === "number" ? view - 1 : 0];

export default function App() {
  const [{ view, clean }, setRoute] = useState(readHash);
  const [build, setBuild] = useState<Build>(() => presetFor(view).build);
  const [selected, setSelected] = useState(() => presetFor(view).selected);
  const [flash, setFlash] = useState({ id: "", n: 0 });

  const load = useCallback((v: View) => {
    setBuild(presetFor(v).build);
    setSelected(presetFor(v).selected);
    setFlash({ id: "", n: 0 });
  }, []);

  useEffect(() => {
    const onHash = () => {
      const next = readHash();
      setRoute(next);
      load(next.view);
    };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [load]);

  const go = (v: View) => {
    const hash = v === "live" ? "" : v === "all" ? "all" : `frame=${v}`;
    if (window.location.hash.slice(1) === hash) load(v);
    else window.location.hash = hash;
  };

  const onBuy = useCallback(() => {
    const next = buy(NODE_BY_ID[selected], build);
    if (next === build) return;
    setBuild(next);
    setFlash((f) => ({ id: selected, n: f.n + 1 }));
  }, [selected, build]);

  // Стрелки — переход к ближайшему узлу по направлению, Enter — купить.
  useEffect(() => {
    if (view === "all") return;
    const onKey = (e: KeyboardEvent) => {
      const dir = {
        ArrowLeft: [-1, 0],
        ArrowRight: [1, 0],
        ArrowUp: [0, -1],
        ArrowDown: [0, 1],
      }[e.key];
      if (dir) {
        e.preventDefault();
        const from = NODE_BY_ID[selected];
        const best = NODES.map((n) => {
          const dx = n.x - from.x;
          const dy = n.y - from.y;
          const along = dx * dir[0] + dy * dir[1];
          const across = Math.abs(dx * dir[1]) + Math.abs(dy * dir[0]);
          return { id: n.id, along, score: along + across * 2 };
        })
          .filter((c) => c.along > 0)
          .sort((a, b) => a.score - b.score)[0];
        if (best) {
          setSelected(best.id);
          document.querySelector<HTMLElement>(`[data-node="${best.id}"]`)?.focus();
        }
      } else if (e.key === "Enter" && (e.target as HTMLElement).closest("[data-node], body")) {
        e.preventDefault();
        onBuy();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [view, selected, onBuy]);

  const tabs: { v: View; label: string }[] = [
    { v: "live", label: "Интерактив" },
    ...FRAMES.map((f, i) => ({ v: i + 1, label: `${i + 1}. ${f.title}` })),
    { v: "all", label: "Все кадры" },
  ];

  return (
    <div className="flex h-dvh flex-col bg-black">
      {!clean && (
        <nav className="flex shrink-0 items-center gap-1 overflow-x-auto border-b border-white/10 bg-[#15171a] px-3 py-2 whitespace-nowrap">
          <span className="mr-2 text-[11px] tracking-widest text-white/35 uppercase">Демо</span>
          {tabs.map((t) => (
            <button key={String(t.v)} type="button" onClick={() => go(t.v)} className={`tab ${view === t.v ? "tab-on" : ""}`}>
              {t.label}
            </button>
          ))}
          {view !== "all" && (
            <span className="ml-auto flex gap-1 pl-4">
              <button type="button" className="tab" onClick={() => setBuild((b) => ({ ...b, points: b.points + 1 }))}>
                +1 очко
              </button>
              <button type="button" className="tab" onClick={() => load(view)}>
                Сброс
              </button>
            </span>
          )}
        </nav>
      )}

      {view === "all" ? (
        <main className="min-h-0 flex-1 overflow-y-auto p-6">
          <div className="mx-auto grid max-w-[1800px] gap-8 xl:grid-cols-2">
            {FRAMES.map((f, i) => (
              <figure key={f.title}>
                <figcaption className="font-head mb-2 flex items-center justify-between text-[14px] tracking-[.2em] text-[#cfc9ba] uppercase">
                  Кадр {i + 1} · {f.title}
                  <button type="button" className="tab" onClick={() => go(i + 1)}>
                    Открыть
                  </button>
                </figcaption>
                <div inert>
                  <Scaled fit="width">
                    <GameScreen build={f.build} selected={f.selected} onSelect={() => {}} onBuy={() => {}} />
                  </Scaled>
                </div>
              </figure>
            ))}
          </div>
        </main>
      ) : (
        <main className="min-h-0 flex-1">
          <Scaled>
            <GameScreen
              build={build}
              selected={selected}
              flash={flash}
              onSelect={setSelected}
              onBuy={onBuy}
              onBack={() => go("live")}
            />
          </Scaled>
        </main>
      )}
    </div>
  );
}
