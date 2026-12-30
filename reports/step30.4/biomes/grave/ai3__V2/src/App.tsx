import { useState } from "react";
import ArenaView, { type ArenaLayers } from "@/components/ArenaView";
import BackgroundView from "@/components/BackgroundView";
import InfoPanel from "@/components/InfoPanel";
import SpriteGrid from "@/components/SpriteGrid";
import { ARENA_H, ARENA_W, PLACEMENTS, STATS } from "@/data/props";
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
const ZIP_HREF = "downloads/grave_arena_1280x720.zip";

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

function Action({
  onClick,
  href,
  children,
  primary = false,
}: {
  onClick?: () => void;
  href?: string;
  children: React.ReactNode;
  primary?: boolean;
}) {
  const cls = cn(
    "rounded-full border px-3.5 py-1.5 text-[12px] leading-none no-underline transition-colors",
    primary
      ? "border-amber-200/35 bg-amber-100/10 text-amber-50 hover:border-amber-200/60 hover:bg-amber-200/15"
      : "border-amber-100/15 bg-black/20 text-amber-100/70 hover:border-amber-200/40 hover:text-amber-50",
  );
  return href ? (
    <a href={href} download className={cls}>
      {children}
    </a>
  ) : (
    <button type="button" onClick={onClick} className={cls}>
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

  const handleExport = async (scale: number) => {
    setBusy(true);
    setNote(null);
    try {
      await exportArena(scale);
      setNote(`PNG ${ARENA_W * scale}×${ARENA_H * scale} сохранён`);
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
            <h1 className="mt-1 font-serif text-[21px] leading-tight text-[#f2e9d7] sm:text-[26px]">
              Кладбище: арена {ARENA_W}×{ARENA_H}, фон и спрайты предметов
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
                  герой · {STATS.hero} px
                </Chip>
                <Chip active={layers.center} onClick={() => toggle("center")}>
                  свободный центр
                </Chip>
                <Chip active={layers.boxes} onClick={() => toggle("boxes")}>
                  габариты предметов
                </Chip>

                <span className="mx-1 hidden h-4 w-px bg-amber-100/10 sm:block" />

                <span className="text-[11.5px] text-amber-50/35">
                  {PLACEMENTS.length} предмета · 16 видов · кластеры по 2–4 у стен и в средней
                  зоне
                </span>

                <div className="ml-auto flex flex-wrap items-center gap-2">
                  {note && <span className="text-[11.5px] text-amber-100/60">{note}</span>}
                  <Action onClick={() => handleExport(1)}>
                    {busy ? "…" : `↓ PNG ${ARENA_W}×${ARENA_H}`}
                  </Action>
                  <Action onClick={() => handleExport(2)}>
                    {busy ? "…" : `↓ PNG ${STATS.masterW}×${STATS.masterH}`}
                  </Action>
                  <Action href={ZIP_HREF} primary>
                    ↓ ZIP со всем набором
                  </Action>
                </div>
              </div>

              <p className="mt-3 max-w-3xl text-[12px] leading-relaxed text-amber-50/35">
                Арена целиком: фон со стеной по периметру и {PLACEMENTS.length} предмета из 16
                видов. Центр кадра разрежен — там всего три предмета, остальное занимает фактура
                пола. Маркер героя {STATS.hero} px можно перетаскивать, чтобы проверить масштаб.
              </p>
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
          <span>
            поле {ARENA_W}×{ARENA_H} ед.
          </span>
          <span>
            мастер-фон {STATS.masterW}×{STATS.masterH} px
          </span>
          <span>предметы 320 px (WebP lossless, альфа) + силуэты</span>
          <span>герой {STATS.hero} px</span>
        </div>
      </footer>
    </div>
  );
}
