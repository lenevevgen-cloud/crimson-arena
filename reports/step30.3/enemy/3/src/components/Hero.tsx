import { useCallback, useRef, useState } from "react";
import { ChevronDown, Swords, Skull } from "lucide-react";
import { Sprite } from "./Sprite";
import { ENEMIES, BOSSES, TOTAL_FRAMES } from "../data/enemies";

const byId = (id: string) => ENEMIES.find((e) => e.id === id)!;

export default function Hero() {
  const ref = useRef<HTMLDivElement>(null);
  const [par, setPar] = useState({ x: 0, y: 0 });

  const onMove = useCallback((e: React.MouseEvent) => {
    const r = ref.current?.getBoundingClientRect();
    if (!r) return;
    setPar({
      x: (e.clientX - r.left) / r.width - 0.5,
      y: (e.clientY - r.top) / r.height - 0.5,
    });
  }, []);

  const layer = (depth: number) => ({
    transform: `translate(${par.x * depth}px, ${par.y * depth}px)`,
    transition: "transform 0.6s cubic-bezier(0.22,1,0.36,1)",
  });

  return (
    <header
      ref={ref}
      onMouseMove={onMove}
      className="relative flex min-h-screen flex-col overflow-hidden"
    >
      {/* backdrop grid */}
      <div
        className="pointer-events-none absolute inset-0 opacity-[0.35]"
        style={{
          background:
            "repeating-linear-gradient(to right, rgba(30,37,52,0.5) 0 1px, transparent 1px 56px), repeating-linear-gradient(to bottom, rgba(30,37,52,0.5) 0 1px, transparent 1px 56px)",
          maskImage: "radial-gradient(ellipse 80% 70% at 50% 40%, black 30%, transparent 75%)",
          WebkitMaskImage: "radial-gradient(ellipse 80% 70% at 50% 40%, black 30%, transparent 75%)",
        }}
      />
      {/* ember haze */}
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "radial-gradient(ellipse 55% 40% at 50% 88%, rgba(212,72,59,0.13) 0%, transparent 65%), radial-gradient(ellipse 40% 30% at 82% 12%, rgba(201,150,60,0.06) 0%, transparent 70%)",
        }}
      />

      {/* boss ghost — giant background sprite */}
      <div className="pointer-events-none absolute -right-16 bottom-0 opacity-[0.13] md:right-4" style={layer(-14)}>
        <Sprite row={BOSSES[4].row} frames={BOSSES[4].states[0].frames} fps={2} height={520} />
      </div>
      <div className="pointer-events-none absolute -left-24 top-24 opacity-[0.09]" style={layer(-20)}>
        <Sprite row={BOSSES[0].row} frames={BOSSES[0].states[0].frames} fps={2} height={420} />
      </div>

      {/* floating swarm */}
      <div className="pointer-events-none absolute left-[7%] top-[30%] hidden animate-floaty lg:block" style={layer(26)}>
        <Sprite row={byId("wasp").row} frames={byId("wasp").states[1].frames} fps={8} height={120} />
      </div>
      <div className="pointer-events-none absolute right-[10%] top-[24%] hidden animate-floaty lg:block" style={{ ...layer(18), animationDelay: "-2s" }}>
        <Sprite row={byId("bomber").row} frames={byId("bomber").states[1].frames} fps={7} height={110} />
      </div>
      <div className="pointer-events-none absolute bottom-[16%] left-[13%] hidden animate-floaty lg:block" style={{ ...layer(12), animationDelay: "-3.5s" }}>
        <Sprite row={byId("sprinter").row} frames={byId("sprinter").states[1].frames} fps={9} height={110} />
      </div>

      {/* center content */}
      <div className="relative z-10 mx-auto flex w-full max-w-6xl flex-1 flex-col items-center justify-center px-6 pb-24 pt-32 text-center">
        <div className="mb-8 inline-flex items-center gap-3 border border-line bg-panel/80 px-4 py-2 backdrop-blur-sm animate-flicker">
          <Skull className="h-3.5 w-3.5 text-ember" strokeWidth={2.2} />
          <span className="font-pixel text-[8px] tracking-[0.3em] text-dim">
            БЕСТИАРИЙ · ТЁМНЫЙ ЭКШН-РОГЛАЙК · SURVIVORS
          </span>
        </div>

        <h1 className="font-display font-black uppercase leading-[0.88] tracking-tight">
          <span className="block text-[13vw] text-bone md:text-[7.5rem]" style={{ textShadow: "0 6px 0 rgba(0,0,0,0.6)" }}>
            Кодекс
          </span>
          <span
            className="block text-[13vw] text-ember md:text-[7.5rem]"
            style={{ textShadow: "0 6px 0 rgba(0,0,0,0.6), 0 0 42px rgba(212,72,59,0.35)" }}
          >
            Роя
          </span>
        </h1>

        <p className="mt-8 max-w-xl text-sm leading-relaxed text-dim md:text-base">
          Тринадцать тварей и пять исполинов. Каждый кадр выстроен по законам
          пререндера конца девяностых: один свет сверху-слева, две–три ступени
          светотени, контактная тень — и ни одного повторяющегося кадра.
        </p>

        <div className="mt-10 flex flex-wrap items-center justify-center gap-3">
          <a
            href="#swarm"
            className="group relative inline-flex items-center gap-3 bg-ember px-7 py-4 font-pixel text-[9px] tracking-widest text-ink transition-transform hover:-translate-y-0.5 hard-shadow"
          >
            <Swords className="h-4 w-4" strokeWidth={2.4} />
            СМОТРЕТЬ РОЙ
          </a>
          <a
            href="#bosses"
            className="inline-flex items-center gap-3 border border-line bg-panel px-7 py-4 font-pixel text-[9px] tracking-widest text-bone transition-colors hover:border-ember hover:text-ember"
          >
            ИСПОЛИНЫ · Б1–Б5
          </a>
        </div>

        {/* stats */}
        <div className="mt-16 grid w-full max-w-3xl grid-cols-2 gap-px border border-line bg-line md:grid-cols-4">
          {[
            ["13", "тварей роя"],
            ["05", "исполинов"],
            [String(TOTAL_FRAMES), "кадров анимации"],
            ["18", "иконок кодекса"],
          ].map(([v, l]) => (
            <div key={l} className="bg-panel px-4 py-5">
              <div className="font-display text-3xl font-black text-bone">{v}</div>
              <div className="mt-2 font-pixel text-[7px] tracking-[0.25em] text-faint">{l}</div>
            </div>
          ))}
        </div>
      </div>

      <a
        href="#swarm"
        className="absolute bottom-8 left-1/2 z-10 -translate-x-1/2 text-dim transition-colors hover:text-ember"
        aria-label="Вниз"
      >
        <ChevronDown className="h-6 w-6 animate-bounce" />
      </a>
    </header>
  );
}
