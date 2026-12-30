import { useMemo, useRef, useState } from "react";
import manifest from "@/data/manifest.json";

/**
 * In-game preview: floor + wall background with all 24 sprite placements
 * rendered at native game scale (sprites 60-120px, hero 68px) on a 1024px
 * logical field, y-sorted. Draggable hero token, optional silhouette
 * hitboxes and 68px grid.
 */
const LOGICAL = 1024;

type Item = { id: string; label: string; w: number; h: number; sprite: string; silhouette: string };
type Placement = { item: string; x: number; y: number; s: number; rot: number };

export default function GamePreview() {
  const items = manifest.items as Item[];
  const placements = manifest.placements as Placement[];
  const heroSize = manifest.heroSize;

  const [hitboxes, setHitboxes] = useState(true);
  const [grid, setGrid] = useState(false);
  const [hero, setHero] = useState({ x: 50, y: 62 });
  const boxRef = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);

  const byId = useMemo(() => Object.fromEntries(items.map((i) => [i.id, i])), [items]);
  const placed = useMemo(() => [...placements].sort((a, b) => a.y - b.y), [placements]);

  const heroPct = (heroSize / LOGICAL) * 100;

  const setFromEvent = (e: React.PointerEvent) => {
    const r = boxRef.current?.getBoundingClientRect();
    if (!r) return;
    const x = Math.min(97, Math.max(3, ((e.clientX - r.left) / r.width) * 100));
    const y = Math.min(97, Math.max(3, ((e.clientY - r.top) / r.height) * 100));
    setHero({ x, y });
  };

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <button
          onClick={() => setHitboxes((v) => !v)}
          className={`rounded-full border px-3 py-1 text-xs transition ${
            hitboxes
              ? "border-red-500/60 bg-red-500/15 text-red-300"
              : "border-zinc-700 bg-zinc-900 text-zinc-400 hover:text-zinc-200"
          }`}
        >
          Хитбоксы (силуэты)
        </button>
        <button
          onClick={() => setGrid((v) => !v)}
          className={`rounded-full border px-3 py-1 text-xs transition ${
            grid
              ? "border-amber-500/60 bg-amber-500/15 text-amber-300"
              : "border-zinc-700 bg-zinc-900 text-zinc-400 hover:text-zinc-200"
          }`}
        >
          Сетка 68 px
        </button>
        <span className="ml-auto text-xs text-zinc-500">
          Герой {heroSize}×{heroSize} px — тяните мышкой по арене
        </span>
      </div>

      <div
        ref={boxRef}
        className="relative aspect-square w-full touch-none select-none overflow-hidden rounded-xl border border-zinc-800 bg-black"
        style={{ backgroundImage: `url(${manifest.floor})`, backgroundSize: "100% 100%" }}
        onPointerMove={(e) => dragging.current && setFromEvent(e)}
        onPointerUp={() => (dragging.current = false)}
        onPointerLeave={() => (dragging.current = false)}
      >
        {grid && (
          <div
            className="pointer-events-none absolute inset-0"
            style={{
              backgroundImage:
                "linear-gradient(rgba(255,255,255,0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.08) 1px, transparent 1px)",
              backgroundSize: `${heroPct}% ${heroPct}%`,
            }}
          />
        )}

        {placed.map((p, i) => {
          const it = byId[p.item];
          return (
            <div
              key={`${p.item}-${i}`}
              className="pointer-events-none absolute"
              style={{
                left: `${p.x * 100}%`,
                top: `${p.y * 100}%`,
                width: `${(it.w / LOGICAL) * 100}%`,
                transform: "translate(-50%, -50%)",
              }}
            >
              <img
                src={it.sprite}
                alt={it.label}
                draggable={false}
                className="w-full"
                style={{ transform: `rotate(${p.rot}deg)` }}
              />
              {hitboxes && (
                <div
                  className="absolute inset-0"
                  style={{
                    background: "rgba(239,68,68,0.55)",
                    WebkitMaskImage: `url(${it.silhouette})`,
                    maskImage: `url(${it.silhouette})`,
                    WebkitMaskSize: "contain",
                    maskSize: "contain",
                    WebkitMaskRepeat: "no-repeat",
                    maskRepeat: "no-repeat",
                    WebkitMaskPosition: "center",
                    maskPosition: "center",
                  }}
                />
              )}
            </div>
          );
        })}

        {/* hero token, draggable */}
        <div
          className="absolute z-10 cursor-grab active:cursor-grabbing"
          style={{
            left: `${hero.x}%`,
            top: `${hero.y}%`,
            width: `${heroPct}%`,
            transform: "translate(-50%, -50%)",
          }}
          onPointerDown={(e) => {
            dragging.current = true;
            (e.target as HTMLElement).setPointerCapture(e.pointerId);
            setFromEvent(e);
          }}
        >
          <div
            className="aspect-square w-full rounded-full border-2 border-amber-200/90 shadow-[0_0_18px_rgba(251,191,36,0.55)]"
            style={{
              background:
                "radial-gradient(circle at 35% 30%, #fde68a, #f59e0b 45%, #92400e 75%, #451a03)",
            }}
          >
            <div className="flex h-full w-full items-center justify-center text-[clamp(8px,1.6vw,16px)]">
              ⚔️
            </div>
          </div>
          <div className="absolute -bottom-4 left-1/2 -translate-x-1/2 rounded bg-black/70 px-1 text-[9px] whitespace-nowrap text-amber-200">
            герой {heroSize}px
          </div>
        </div>
      </div>

      <p className="mt-3 text-xs leading-relaxed text-zinc-500">
        Спрайты расставлены в игровом масштабе (60–120 px против героя 68 px) и отсортированы по Y —
        перекрытие как в движке. Красная маска — силуеты-хитбоксы из пакета 4.
      </p>
    </div>
  );
}
