import { useRef, useState } from "react";
import {
  ARENA_H,
  ARENA_W,
  CENTER_ZONE,
  FLOOR,
  HERO_SIZE,
  HERO_START,
  PLACEMENTS,
} from "@/data/props";
import { cn } from "@/utils/cn";

const px = (v: number, total: number) => `${(v / total) * 100}%`;
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

export type ArenaLayers = {
  center: boolean;
  hero: boolean;
  boxes: boolean;
};

type Props = ArenaLayers & {
  onHeroChange?: (pos: [number, number]) => void;
};

export default function ArenaView({ center, hero: showHero, boxes, onHeroChange }: Props) {
  const [hero, setHero] = useState<[number, number]>(HERO_START);
  const [hovered, setHovered] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const hostRef = useRef<HTMLDivElement>(null);
  const grab = useRef<[number, number] | null>(null);

  const toUnits = (clientX: number, clientY: number): [number, number] => {
    const r = hostRef.current?.getBoundingClientRect();
    if (!r) return hero;
    return [((clientX - r.left) / r.width) * ARENA_W, ((clientY - r.top) / r.height) * ARENA_H];
  };

  const onDown = (e: React.PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    const [ux, uy] = toUnits(e.clientX, e.clientY);
    grab.current = [ux - hero[0], uy - hero[1]];
    setDragging(true);
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const onMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!grab.current) return;
    const [ux, uy] = toUnits(e.clientX, e.clientY);
    const next: [number, number] = [
      clamp(ux - grab.current[0], 46, ARENA_W - 46),
      clamp(uy - grab.current[1], 40, ARENA_H - 40),
    ];
    setHero(next);
    onHeroChange?.(next);
  };

  const onUp = (e: React.PointerEvent<HTMLDivElement>) => {
    grab.current = null;
    setDragging(false);
    if (e.currentTarget.hasPointerCapture(e.pointerId)) {
      e.currentTarget.releasePointerCapture(e.pointerId);
    }
  };

  const hoveredItem = PLACEMENTS.find((p) => p.uid === hovered);
  const [c0, c1, c2, c3] = CENTER_ZONE;
  const labelBelow = hero[1] < 120;

  return (
    <div className="relative rounded-2xl border border-amber-100/10 bg-[#0d0b08] p-2 shadow-[0_36px_90px_-36px_rgba(0,0,0,0.95)] sm:p-3">
      <div
        ref={hostRef}
        className="relative w-full overflow-hidden rounded-xl bg-black select-none"
        style={{ aspectRatio: `${ARENA_W} / ${ARENA_H}` }}
      >
        <img
          src={FLOOR}
          alt="Фон арены: тёмная земля, оливковый мох, битый камень и стена по периметру"
          draggable={false}
          className="absolute inset-0 h-full w-full object-cover"
        />

        {center && (
          <div
            className="pointer-events-none absolute border border-dashed border-emerald-200/45"
            style={{
              left: px(c0, ARENA_W),
              top: px(c1, ARENA_H),
              width: px(c2 - c0, ARENA_W),
              height: px(c3 - c1, ARENA_H),
            }}
          >
            <span className="absolute left-1 top-1 rounded bg-black/60 px-1.5 py-0.5 text-[10px] leading-none tracking-wide text-emerald-100/80">
              центр · свободнее
            </span>
          </div>
        )}

        {PLACEMENTS.map((p) => (
          <div key={p.uid}>
            <img
              src={p.sprite}
              alt={p.title}
              draggable={false}
              onPointerEnter={() => setHovered(p.uid)}
              onPointerLeave={() => setHovered((h) => (h === p.uid ? null : h))}
              className={cn(
                "absolute cursor-help drop-shadow-[0_6px_10px_rgba(0,0,0,0.55)] transition-[filter] duration-150",
                hovered === p.uid && "brightness-110 saturate-110",
              )}
              style={{
                left: px(p.x, ARENA_W),
                top: px(p.y, ARENA_H),
                width: p.aspect >= 1 ? px(p.w, ARENA_W) : "auto",
                height: p.aspect >= 1 ? "auto" : px(p.h, ARENA_H),
                transform: `translate(-50%, -50%) rotate(${p.rot}deg) scaleX(${p.flip ? -1 : 1})`,
              }}
            />
            {boxes && (
              <div
                className="pointer-events-none absolute border border-amber-300/40"
                style={{
                  left: px(p.x, ARENA_W),
                  top: px(p.y, ARENA_H),
                  width: px(p.w, ARENA_W),
                  height: px(p.h, ARENA_H),
                  transform: `translate(-50%, -50%) rotate(${p.rot}deg)`,
                }}
              />
            )}
          </div>
        ))}

        {showHero && (
          <div
            className="absolute touch-none"
            style={{
              left: px(hero[0], ARENA_W),
              top: px(hero[1], ARENA_H),
              width: px(HERO_SIZE, ARENA_W),
              height: px(HERO_SIZE, ARENA_H),
              transform: "translate(-50%, -50%)",
              cursor: dragging ? "grabbing" : "grab",
            }}
            onPointerDown={onDown}
            onPointerMove={onMove}
            onPointerUp={onUp}
            onPointerCancel={onUp}
          >
            <div className="relative h-full w-full">
              <div className="absolute inset-0 rounded-full border-2 border-[#dfe6cd]/85 bg-[radial-gradient(circle_at_34%_28%,#9aa585_0%,#4e5644_46%,#1d211a_78%,#101208_100%)] shadow-[0_0_0_2px_rgba(0,0,0,0.6),0_12px_24px_rgba(0,0,0,0.7)]" />
              <div className="absolute left-1/2 top-[46%] h-[34%] w-[34%] -translate-x-1/2 -translate-y-1/2 rounded-full bg-[radial-gradient(circle_at_38%_32%,#f6efdc_0%,#d8c9a6_55%,#8d7f62_100%)] shadow-[0_2px_6px_rgba(0,0,0,0.55)]" />
              <div className="absolute left-1/2 top-[6%] h-[10%] w-[15%] -translate-x-1/2 rounded-full bg-[#dfe6cd]/75" />
              <div
                className={cn(
                  "pointer-events-none absolute left-1/2 -translate-x-1/2 whitespace-nowrap rounded border border-amber-200/25 bg-black/75 px-1.5 py-0.5 text-[10px] leading-none tracking-wide text-amber-100/90",
                  labelBelow ? "top-full mt-1.5" : "bottom-full mb-1.5",
                )}
              >
                герой · {HERO_SIZE} px
              </div>
            </div>
          </div>
        )}

        <div className="pointer-events-none absolute inset-x-0 bottom-3 flex justify-center px-3">
          <span
            className={cn(
              "rounded-full border px-3 py-1 text-[11px] tracking-wide backdrop-blur-sm transition-colors",
              hoveredItem
                ? "border-amber-200/30 bg-black/70 text-amber-100"
                : "border-white/10 bg-black/45 text-white/45",
            )}
          >
            {hoveredItem
              ? `${hoveredItem.title} · ${hoveredItem.size} px по длинной стороне`
              : "наведите курсор на предмет · героя можно перетаскивать"}
          </span>
        </div>
      </div>
    </div>
  );
}
