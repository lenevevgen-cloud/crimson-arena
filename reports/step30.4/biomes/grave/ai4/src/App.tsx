import { useMemo, useState } from "react";
import manifest from "@/data/manifest.json";
import { cn } from "@/utils/cn";
import GamePreview from "@/components/GamePreview";

type Item = { id: string; label: string; w: number; h: number; sprite: string; silhouette: string };
type Tab = "arena" | "floor" | "sprites" | "silhouettes" | "game";

const TABS: { id: Tab; label: string }[] = [
  { id: "arena", label: "1 · Арена целиком" },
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
  const [arenaView, setArenaView] = useState<"render" | "composited">("render");

  const items = manifest.items as Item[];
  const placements = manifest.placements as { item: string }[];
  const usage = useMemo(() => {
    const m: Record<string, number> = {};
    for (const p of placements) m[p.item] = (m[p.item] ?? 0) + 1;
    return m;
  }, [placements]);

  const arenaSrc = arenaView === "render" ? manifest.arena : manifest.arenaComposited;
  const arenaName = arenaView === "render" ? "grave-arena.png" : "grave-arena-composited.png";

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
              <p className="text-xs text-zinc-500">биом-арена для top-down шутера · ассет-пак по референсу</p>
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
        {/* tabs */}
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
          <Chip>Арена 1536×1536 px</Chip>
          <Chip>24 предмета · 12 видов</Chip>
          <Chip>Спрайты 60–120 px</Chip>
          <Chip>Герой 68 px</Chip>
          <Chip>12 силуетов</Chip>
          <Chip>Оранжевый — только блик фонаря (&lt;3%)</Chip>
        </div>

        {/* 1 · ARENA */}
        {tab === "arena" && (
          <section>
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <div className="flex overflow-hidden rounded-lg border border-zinc-800">
                <button
                  onClick={() => setArenaView("render")}
                  className={cn(
                    "px-3 py-1.5 text-xs",
                    arenaView === "render" ? "bg-amber-900/40 text-amber-200" : "bg-zinc-900 text-zinc-400"
                  )}
                >
                  Рендер арены (painterly)
                </button>
                <button
                  onClick={() => setArenaView("composited")}
                  className={cn(
                    "px-3 py-1.5 text-xs",
                    arenaView === "composited" ? "bg-amber-900/40 text-amber-200" : "bg-zinc-900 text-zinc-400"
                  )}
                >
                  Игровая сборка (фон + 24 спрайта)
                </button>
              </div>
              <div className="ml-auto">
                <DownloadBtn href={arenaSrc} name={arenaName} big />
              </div>
            </div>

            <div className="rounded-xl border border-zinc-800 bg-black p-2 sm:p-3">
              <img
                src={arenaSrc}
                alt="Арена кладбища целиком"
                className="w-full rounded-lg"
                draggable={false}
              />
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              <Chip>Стена — рельефная полоса по периметру, ярче пола</Chip>
              <Chip>Кластеры по 2–4 предмета у стен и в средней зоне</Chip>
              <Chip>Центр ~70% свободен, но заполнен фактурой пола</Chip>
              <Chip>Пол: трещины, пятна, мох, лужа, обломки — без сетки</Chip>
              <Chip>Виньетка: затемнение к углам и краям</Chip>
            </div>
          </section>
        )}

        {/* 2 · FLOOR */}
        {tab === "floor" && (
          <section>
            <div className="mb-4 flex flex-wrap items-center gap-2">
              <h2 className="font-display text-lg text-zinc-100">Фон арены без предметов: пол + стена по периметру</h2>
              <div className="ml-auto">
                <DownloadBtn href={manifest.floor} name="grave-floor.png" big />
              </div>
            </div>
            <div className="rounded-xl border border-zinc-800 bg-black p-2 sm:p-3">
              <img src={manifest.floor} alt="Фон: пол со стенами" className="w-full rounded-lg" draggable={false} />
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Chip>1536×1536 px, бесшовная фактура</Chip>
              <Chip>Тёмная земля с зелёным мхом по всей площади</Chip>
              <Chip>Пятна света/тени, трещины, каменная крошка, лужа</Chip>
              <Chip>Стена отличается от пола яркостью и рельефом</Chip>
            </div>
          </section>
        )}

        {/* 3 · SPRITES */}
        {tab === "sprites" && (
          <section>
            <div className="mb-4 flex flex-wrap items-end gap-3">
              <div>
                <h2 className="font-display text-lg text-zinc-100">Спрайты предметов — прозрачный фон, вид сверху, без тени</h2>
                <p className="text-xs text-zinc-500">Каждый предмет — отдельный PNG, 60–120 px (герой 68 px). Показаны ×2.</p>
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
              <h2 className="font-display text-lg text-zinc-100">Силуэты (хитбоксы) — отдельная картинка на каждый предмет</h2>
              <p className="text-xs text-zinc-500">Чёрный силуэт на прозрачном фоне, совпадает со спрайтом по альфа-каналу. Показаны ×2.</p>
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
                      <div className="text-xs text-zinc-500">
                        силуэт {it.w}×{it.h} px
                      </div>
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
              <h2 className="font-display text-lg text-zinc-100">In-game превью: фон + спрайты в игровом масштабе</h2>
              <p className="text-xs text-zinc-500">
                Поле 1024 px, предметы 60–120 px, герой 68 px, сортировка по Y. Перетащите героя.
              </p>
            </div>
            <GamePreview />
          </section>
        )}
      </main>

      <footer className="border-t border-zinc-800/80 py-6">
        <div className="mx-auto max-w-6xl px-4 text-xs leading-relaxed text-zinc-500">
          <p className="mb-2 font-medium text-zinc-400">Файлы пакета (public/assets/):</p>
          <p>
            arena.png (1536×1536) · arena-composited.png (сборка из фона + спрайтов) · floor.png (фон со стеной) ·
            sprites/ — 12 PNG 60–120 px · silhouettes/ — 12 PNG
          </p>
          <p className="mt-2">
            Палитра с референса: тёмная земля с зелёным мхом, серый потёртый камень, мягкие тени; оранжевый —
            только точечный блик фонаря (&lt;3% площади).
          </p>
        </div>
      </footer>
    </div>
  );
}
