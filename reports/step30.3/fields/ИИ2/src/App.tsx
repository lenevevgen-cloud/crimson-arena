import { useCallback, useEffect, useState } from "react";
import arenaLab from "./assets/arena-lab.png";
import arenaSwamp from "./assets/arena-swamp.png";
import arenaCemetery from "./assets/arena-cemetery.png";
import arenaHogg from "./assets/arena-hogg.png";

type Arena = {
  id: string;
  src: string;
  label: string;
};

const ARENAS: Arena[] = [
  { id: "lab", src: arenaLab, label: "Разрушенная лаборатория" },
  { id: "swamp", src: arenaSwamp, label: "Болото" },
  { id: "cemetery", src: arenaCemetery, label: "Кладбище" },
  { id: "hogg", src: arenaHogg, label: "Измерение Хогга" },
];

export default function App() {
  const [index, setIndex] = useState(0);
  const arena = ARENAS[index];

  const prev = useCallback(
    () => setIndex((i) => (i - 1 + ARENAS.length) % ARENAS.length),
    [],
  );
  const next = useCallback(() => setIndex((i) => (i + 1) % ARENAS.length), []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowLeft") prev();
      else if (e.key === "ArrowRight") next();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [prev, next]);

  return (
    <main className="fixed inset-0 overflow-hidden bg-[#0d0a08]">
      <h1 className="sr-only">Игровые арены для top-down арена-шутера</h1>

      <div className="flex h-full w-full items-center justify-center p-3 sm:p-6">
        <img
          key={arena.id}
          src={arena.src}
          alt={arena.label}
          draggable={false}
          className="max-h-full max-w-full select-none object-contain"
          style={{ width: "min(94vmin, 100%)", height: "min(94vmin, 100%)" }}
        />
      </div>

      <nav
        aria-label="Выбор биома арены"
        className="absolute bottom-4 left-1/2 flex -translate-x-1/2 items-center gap-2 rounded-full bg-black/40 p-2 ring-1 ring-white/10 backdrop-blur-sm sm:gap-3"
      >
        {ARENAS.map((a, i) => {
          const active = i === index;
          return (
            <button
              key={a.id}
              type="button"
              onClick={() => setIndex(i)}
              aria-label={a.label}
              aria-pressed={active}
              title={a.label}
              className={[
                "h-11 w-11 overflow-hidden rounded-full transition-all duration-200 sm:h-14 sm:w-14",
                active
                  ? "opacity-100 ring-2 ring-amber-100/90 ring-offset-2 ring-offset-black/60"
                  : "opacity-45 ring-1 ring-white/15 hover:opacity-85",
              ].join(" ")}
            >
              <img
                src={a.src}
                alt=""
                draggable={false}
                className="h-full w-full select-none object-cover"
              />
            </button>
          );
        })}
      </nav>
    </main>
  );
}
