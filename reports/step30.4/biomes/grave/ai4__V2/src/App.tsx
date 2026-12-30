import { useMemo, useState } from "react";
import manifest from "@/data/manifest.json";
import { cn } from "@/utils/cn";
import GamePreview from "@/components/GamePreview";

type Item = { id: string; label: string; w: number; h: number; sprite: string; silhouette: string };
type Tab = "arena" | "floor" | "sprites" | "silhouettes" | "game";

const TABS: { id: Tab; label: string }[] = [
  { id: "arena", label: "1 · Арена 1280×720" },
  { id: "floor", label: "2 · Фон: пол + стены" },
  { id: "sprites", label: "3 · Спрайты (12)" },
  { id: "silhouettes", label: "4 · Силуэты (12)" },
  { id: "game", label: "In-game превью" },
];

const PALETTE: { hex: string; name: string }[] = [
  { hex: "#060504", name: "void" },
  { hex: "#241b10", name: "земля" },
  { hex: "#3d3a20", name: "мох" },
  { hex: "#5c5c54", name: "камень тёмный" },
  { hex: "#8f8f86", name: "камень" },
  { hex: "#b9b9ac", name: "блик камня" },
  { hex: "#ff9a3c", name: "огонь фонаря" },
];

function Chip({ children }: { children: React.ReactNode }) {
  return (
    <span className="rounded-full border border-zinc-800 bg-zinc-900/80 px-3 py-1 text-xs text-zinc-300">
      {children}
    </span>
  );
}

function DownloadBtn({ href, name, big = false }: { href: string; name: string; big?: boolean }) {
  return (
    <a
      href={href}
      download={name}
      className={cn(
        "inline-flex items-center gap-2 rounded-lg border border-amber-700/50 bg-amber-900/30 font-medium text-amber-200 transition hover:bg-amber-800/40 hover:text-amber-100",
        big ? "px-4 py-2 text-sm" : "px-2.5 py-1 text-xs"
      )}
    >
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={big ? "h-4 w-4" : "h-3.5 w-3.5"}>
        <path d="M12 3v12m0 0 4-4m-4 4-4-4M4 21h16" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      {name}
    </a>
  );
}

export default function App() {
  const [tab, setTab] = useState<Tab>("arena");
  const [arenaView, setArenaView] = useState<"render" | "composited">("composited");

  const items = manifest.items as Item[];
  const placements = manifest.placements as { item: string }[];
  const m = manifest.metrics;
  const usage = useMemo(() => {
    const u: Record<string, number> = {};
    for (const p of placements) u[p.item] = (u[p.item] ?? 0) + 1;
    return u;
  }, [placements]);

  const arenaSrc = arenaView === "render" ? manifest.arena : manifest.arenaComposited;
  const heroPct = ((manifest.heroSize / manifest.field.w) * 100).toFixed(1);

  return (
    <div className="min-h-screen bg-[#0a0908] text-zinc-200">
      {/* header */}
      <header className="sticky top-0 z-20 border-b border-zinc-800/80 bg-[#0c0b09]/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-4 px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-zinc-700 bg-zinc-900 text-lg">
              🪦
            </div>
            <div>
              <h1 className="font-display text-xl leading-tight tracking-wide text-zinc-100">
                GRAVE <span className="text-amber-500/90">//</span> Кладбище
              </h1>
              <p className="text-xs text-zinc-500">
                биом-арена {manifest.field.w}×{manifest.field.h} для top-down шутера · ассет-пак по референсу
              </p>
            </div>
          </div>
          <div className="ml-auto flex items-center gap-1.5">
            {PALETTE.map((c) => (
              <span
                key={c.hex}
                title={`${c.name} ${c.hex}`}
                className="h-5 w-5 rounded-full border border-white/15"
                style={{ backgroundColor: c.hex }}
              />
            ))}
          </div>
        </div>
        <nav className="mx-auto flex max-w-6xl flex-wrap gap-1 px-4 pb-2">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={cn(
                "rounded-full border px-3 py-1 text-xs transition",
                tab === t.id
                  ? "border-amber-600/60 bg-amber-900/30 text-amber-200"
                  : "border-zinc-800 bg-zinc-900/60 text-zinc-400 hover:text-zinc-100"
              )}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        {/* stats strip */}
        <div className="mb-6 flex flex-wrap gap-2">
          <Chip>
            Арена {manifest.field.w}×{manifest.field.h} · фон 2560×1440 (2x суперсэмпл)
          </Chip>
          <Chip>
            {placements.length} расстановки · {items.length} видов спрайтов
          </Chip>
          <Chip>
            Спрайты 60–120 px · герой {manifest.heroSize} px ≈ {heroPct}% ширины
          </Chip>
          <Chip>Центр заполнен фактурой: {m.arenaComposited.centerFillPct}%</Chip>
          <Chip>Оранжевого: {m.arenaComposited.orangeSharePct}% (лимит 3%)</Chip>
          <Chip>
            Разброс тона p5–p95: {m.arenaComposited.toneP5}–{m.arenaComposited.toneP95}
          </Chip>
          <span className="ml-auto">
            <DownloadBtn href={manifest.packZip} name="grave-biome-pack.zip" big />
          </span>
        </div>

        {/* 1 · ARENA */}
        {tab === "arena" && (
          <section>
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <div className="flex overflow-hidden rounded-lg border border-zinc-800">
                <button
                  onClick={() => setArenaView("composited")}
                  className={cn(
                    "px-3 py-1.5 text-xs",
                    arenaView === "composited" ? "bg-amber-900/40 text-amber-200" : "bg-zinc-900 text-zinc-400"
                  )}
                >
                  Арена 1280×720 (сборка: фон + спрайты)
                </button>
                <button
                  onClick={() => setArenaView("render")}
                  className={cn(
                    "px-3 py-1.5 text-xs",
                    arenaView === "render" ? "bg-amber-900/40 text-amber-200" : "bg-zinc-900 text-zinc-400"
                  )}
                >
                  Painterly-рендер
                </button>
              </div>
              <div className="ml-auto flex flex-wrap gap-2">
                <DownloadBtn href={manifest.arena} name="arena.png" />
                <DownloadBtn href={manifest.arenaComposited} name="arena-composited.png" />
                <DownloadBtn href={manifest.arena2x} name="arena-2x.png" />
                <DownloadBtn href={manifest.placementsDoc} name="placements.json" />
                <DownloadBtn href={manifest.metricsDoc} name="metrics.json" />
              </div>
            </div>

            <div className="rounded-xl border border-zinc-800 bg-black p-2 sm:p-3">
              <img src={arenaSrc} alt="Арена кладбища 1280×720" className="aspect-video w-full rounded-lg" draggable={false} />
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              <Chip>Стена — прямая полоса по периметру прямоугольника, прямые углы</Chip>
              <Chip>Кластеры по 2–4 предмета у стен и в средней зоне</Chip>
              <Chip>Центральная полоса ~70% свободна, но с фактурой пола</Chip>
              <Chip>Лужи тёмные, почти чёрно-зелёные</Chip>
              <Chip>Без крупных охристых крон; виньетка к углам</Chip>
            </div>
          </section>
        )}

        {/* 2 · FLOOR */}
        {tab === "floor" && (
          <section>
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <h2 className="font-display text-lg text-zinc-100">Фон арены без предметов: пол + стена по периметру</h2>
              <div className="ml-auto flex flex-wrap gap-2">
                <DownloadBtn href={manifest.floor} name="floor.png" big />
                <DownloadBtn href={manifest.floor1280} name="floor-1280.png" />
              </div>
            </div>
            <div className="rounded-xl border border-zinc-800 bg-black p-2 sm:p-3">
              <img src={manifest.floor1280} alt="Фон 1280×720" className="aspect-video w-full rounded-lg" draggable={false} />
              <p className="mt-2 text-center text-xs text-zinc-500">
                превью 1280×720 · <span className="text-zinc-300">floor.png</span> — 2560×1440 (2x суперсэмпл)
              </p>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Chip>Прямоугольник 1280×720, стена-полоса по периметру</Chip>
              <Chip>Тёмная земля + оливковый мох + серый камень по всей площади</Chip>
              <Chip>Трещины, пятна, крошка, 2 тёмные лужи, виньетка</Chip>
              <Chip>Без сетки плитки и без предметов</Chip>
            </div>
          </section>
        )}

        {/* 3 · SPRITES */}
        {tab === "sprites" && (
          <section>
            <div className="mb-4 flex flex-wrap items-end gap-3">
              <div>
                <h2 className="font-display text-lg text-zinc-100">Спрайты предметов — lossless PNG, прозрачный фон, вид сверху, без тени</h2>
                <p className="text-xs text-zinc-500">12 видов, каждый 60–120 px (герой 68 px). Показаны ×2.</p>
              </div>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {items.map((it) => (
                <div key={it.id} className="overflow-hidden rounded-xl border border-zinc-800 bg-zinc-950">
                  <div className="checker flex h-44 items-center justify-center p-3">
                    <img
                      src={it.sprite}
                      alt={it.label}
                      draggable={false}
                      style={{ width: it.w * 2, height: it.h * 2, maxWidth: "90%", maxHeight: "100%", objectFit: "contain" }}
                    />
                  </div>
                  <div className="flex items-center justify-between gap-2 border-t border-zinc-800 px-3 py-2.5">
                    <div className="min-w-0">
                      <div className="truncate text-sm text-zinc-100">{it.label}</div>
                      <div className="text-xs text-zinc-500">
                        {it.w}×{it.h} px · на арене ×{usage[it.id] ?? 0}
                      </div>
                    </div>
                    <DownloadBtn href={it.sprite} name={`grave-${it.id}.png`} />
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* 4 · SILHOUETTES */}
        {tab === "silhouettes" && (
          <section>
            <div className="mb-4">
              <h2 className="font-display text-lg text-zinc-100">Силуэты (хитбоксы) — отдельный lossless PNG на каждый предмет</h2>
              <p className="text-xs text-zinc-500">Чёрный силуэт на прозрачном фоне, снят по альфа-каналу спрайта. Показаны ×2.</p>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {items.map((it) => (
                <div key={it.id} className="overflow-hidden rounded-xl border border-zinc-800 bg-zinc-950">
                  <div className="checker-light flex h-44 items-center justify-center p-3">
                    <img
                      src={it.silhouette}
                      alt={`Силуэт: ${it.label}`}
                      draggable={false}
                      style={{ width: it.w * 2, height: it.h * 2, maxWidth: "90%", maxHeight: "100%", objectFit: "contain" }}
                    />
                  </div>
                  <div className="flex items-center justify-between gap-2 border-t border-zinc-800 px-3 py-2.5">
                    <div className="min-w-0">
                      <div className="truncate text-sm text-zinc-100">{it.label}</div>
                      <div className="text-xs text-zinc-500">силуэт {it.w}×{it.h} px</div>
                    </div>
                    <DownloadBtn href={it.silhouette} name={`grave-${it.id}-silhouette.png`} />
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* in-game preview */}
        {tab === "game" && (
          <section>
            <div className="mb-4">
              <h2 className="font-display text-lg text-zinc-100">In-game превью: арена {manifest.field.w}×{manifest.field.h} с героем {manifest.heroSize}px</h2>
              <p className="text-xs text-zinc-500">
                Фон + все {placements.length} расстановки из placements.json в игровом масштабе, сортировка по Y. Героя можно перетаскивать.
              </p>
            </div>
            <GamePreview />
          </section>
        )}
      </main>

      <footer className="border-t border-zinc-800/80 py-6">
        <div className="mx-auto max-w-6xl px-4 text-xs leading-relaxed text-zinc-500">
          <p className="mb-2 font-medium text-zinc-400">ZIP-пакет (grave-biome-pack.zip) содержит:</p>
          <p>
            arena.png (1280×720) · arena-2x.png · arena-composited.png · floor.png (2560×1440, 2x) · floor-1280.png ·
            placements.json (координаты 1280×720) · metrics.json · sprites/ (12 lossless PNG, 60–120 px) · silhouettes/ (12 lossless PNG)
          </p>
          <p className="mt-2">
            Метрики (арена-сборка): заполнение центра {m.arenaComposited.centerFillPct}%, доля оранжевого{" "}
            {m.arenaComposited.orangeSharePct}% (лимит 3%), разброс тона p5–p95 = {m.arenaComposited.toneP5}–
            {m.arenaComposited.toneP95} (среднее p50 = {m.arenaComposited.toneP50}). Палитра с референса: тёмная
            земля + оливковый мох + серый потёртый камень, оранжевый — только блик фонаря.
          </p>
        </div>
      </footer>
    </div>
  );
}
