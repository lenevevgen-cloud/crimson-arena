import { useState } from "react";
import ArenaView, { type ArenaLayers } from "@/components/ArenaView";
import BackgroundView from "@/components/BackgroundView";
import InfoPanel from "@/components/InfoPanel";
import SpriteGrid from "@/components/SpriteGrid";
import { PLACEMENTS, STATS } from "@/data/props";
import { exportArena } from "@/utils/exportArena";
import { cn } from "@/utils/cn";

type View = "arena" | "bg" | "sprites" | "silhouettes";

const TABS: { id: View; label: string }[] = [
  { id: "arena", label: "Арена целиком" },
  { id: "bg", label: "Фон без предметов" },
  { id: "sprites", label: "Спрайты" },
  { id: "silhouettes", label: "Силуэты" },
];

const INITIAL_LAYERS: ArenaLayers = { center: false, hero: true, boxes: false };

function Chip({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={cn(
        "flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[12px] leading-none transition-colors",
        active
          ? "border-amber-200/35 bg-amber-100/10 text-amber-50"
          : "border-amber-100/12 bg-black/20 text-amber-50/45 hover:text-amber-50/75",
      )}
    >
      <span
        className={cn(
          "h-1.5 w-1.5 rounded-full transition-colors",
          active ? "bg-amber-300" : "bg-amber-50/20",
        )}
      />
      {children}
    </button>
  );
}

export default function App() {
  const [view, setView] = useState<View>("arena");
  const [layers, setLayers] = useState<ArenaLayers>(INITIAL_LAYERS);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<string | null>(null);

  const toggle = (key: keyof ArenaLayers) =>
    setLayers((prev) => ({ ...prev, [key]: !prev[key] }));

  const handleExport = async () => {
    setBusy(true);
    setNote(null);
    try {
      await exportArena(STATS.master);
      setNote("PNG сохранён");
    } catch {
      setNote("Не удалось собрать PNG");
    } finally {
      setBusy(false);
      window.setTimeout(() => setNote(null), 3500);
    }
  };

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-amber-100/10 bg-[#100d0a]/85 backdrop-blur">
        <div className="mx-auto flex max-w-[1500px] flex-wrap items-end justify-between gap-x-6 gap-y-3 px-4 py-3.5 sm:px-6">
          <div className="min-w-0">
            <div className="text-[10.5px] uppercase tracking-[0.3em] text-amber-200/45">
              grave · биом-арена для top-down шутера
            </div>
            <h1 className="mt-1 font-serif text-[22px] leading-tight text-[#f2e9d7] sm:text-[27px]">
              Кладбище: арена, фон и спрайты предметов
            </h1>
          </div>

          <nav className="flex flex-wrap gap-1 rounded-full border border-amber-100/10 bg-black/25 p-1">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setView(t.id)}
                className={cn(
                  "rounded-full border px-3.5 py-1.5 text-[12px] leading-none transition-colors",
                  view === t.id
                    ? "border-amber-200/25 bg-amber-100/12 text-amber-50"
                    : "border-transparent text-amber-50/50 hover:text-amber-50/85",
                )}
              >
                {t.label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-[1500px] px-4 pb-16 pt-5 sm:px-6">
        {view === "arena" && (
          <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_360px]">
            <div className="min-w-0">
              <ArenaView {...layers} />

              <div className="mt-3 flex flex-wrap items-center gap-2">
                <Chip active={layers.hero} onClick={() => toggle("hero")}>
                  герой · 68 px
                </Chip>
                <Chip active={layers.center} onClick={() => toggle("center")}>
                  свободный центр
                </Chip>
                <Chip active={layers.boxes} onClick={() => toggle("boxes")}>
                  габариты предметов
                </Chip>

                <span className="mx-1 hidden h-4 w-px bg-amber-100/10 sm:block" />

                <span className="text-[11.5px] text-amber-50/35">
                  {PLACEMENTS.length} предметов · 16 видов · кластеры по 2–4 у стен и в средней
                  зоне
                </span>

                <div className="ml-auto flex items-center gap-2">
                  {note && (
                    <span className="text-[11.5px] text-amber-100/60">{note}</span>
                  )}
                  <button
                    type="button"
                    onClick={handleExport}
                    disabled={busy}
                    className="rounded-full border border-amber-200/25 bg-amber-100/5 px-3.5 py-1.5 text-[12px] leading-none text-amber-100/85 transition-colors hover:border-amber-200/50 hover:bg-amber-200/10 disabled:opacity-50"
                  >
                    {busy ? "собираю…" : `↓ арена целиком · PNG ${STATS.master}²`}
                  </button>
                </div>
              </div>
            </div>

            <InfoPanel />
          </div>
        )}

        {view === "bg" && <BackgroundView />}
        {view === "sprites" && <SpriteGrid mode="sprite" />}
        {view === "silhouettes" && <SpriteGrid mode="silhouette" />}
      </main>

      <footer className="border-t border-amber-100/10">
        <div className="mx-auto flex max-w-[1500px] flex-wrap items-center gap-x-5 gap-y-1 px-4 py-5 text-[11px] tracking-wide text-amber-50/30 sm:px-6">
          <span>биом: grave / кладбище</span>
          <span>мастер-фон {STATS.master}×{STATS.master} px</span>
          <span>предметы 320 px (WebP, альфа) + силуэты</span>
          <span>герой 68 px</span>
          <span>поле {STATS.arena}×{STATS.arena} ед.</span>
        </div>
      </footer>
    </div>
  );
}
