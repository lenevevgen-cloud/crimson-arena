import { useRef } from 'react';
import { cn } from '@/utils/cn';

/** Top-down placeholder of the player character, drawn exactly 68x68 in arena pixels. */
export function HeroGlyph({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 68 68" className={cn('h-full w-full overflow-visible', className)} aria-hidden>
      <circle cx="34" cy="34" r="33" fill="rgba(236,227,205,0.07)" stroke="#ece3cd" strokeWidth="1.4" strokeDasharray="4 3" />
      <ellipse cx="37" cy="40" rx="17" ry="12" fill="rgba(0,0,0,0.38)" />
      {/* rifle */}
      <rect x="37" y="31" width="27" height="5" rx="1.6" fill="#24211c" stroke="#0e0c09" strokeWidth="1" />
      <rect x="45" y="29.5" width="7" height="8" rx="1.2" fill="#3a352d" stroke="#0e0c09" strokeWidth="0.8" />
      <circle cx="63" cy="33.5" r="1.3" fill="#e1a05a" />
      {/* cloak */}
      <path d="M17 36c0-9 7-15 16-15s15 6 15 14-7 14-16 14-15-5-15-13z" fill="#4c5947" stroke="#13110c" strokeWidth="1.6" />
      <path d="M21 33c5-6 15-7 22-1" fill="none" stroke="#6f7d5c" strokeWidth="2" strokeLinecap="round" />
      {/* hands */}
      <circle cx="42" cy="35.5" r="3.6" fill="#7a6248" stroke="#13110c" strokeWidth="1" />
      <circle cx="49" cy="34" r="3" fill="#7a6248" stroke="#13110c" strokeWidth="1" />
      {/* hood */}
      <circle cx="31" cy="34.5" r="8.6" fill="#38302a" stroke="#13110c" strokeWidth="1.6" />
      <path d="M26 31.5c2.5-3 7.5-3.5 10.5-.5" fill="none" stroke="#5a4c3f" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function HeroToken({
  x,
  y,
  arenaW,
  arenaH,
  size = 68,
  toArena,
  onMove,
}: {
  x: number;
  y: number;
  arenaW: number;
  arenaH: number;
  size?: number;
  toArena: (cx: number, cy: number) => { x: number; y: number };
  onMove: (p: { x: number; y: number }) => void;
}) {
  const drag = useRef(false);
  return (
    <div
      role="slider"
      aria-label="Герой 68 px — перетащите по арене"
      aria-valuetext={`x ${Math.round(x)}, y ${Math.round(y)}`}
      tabIndex={0}
      className="group absolute z-20 cursor-grab touch-none outline-none active:cursor-grabbing"
      style={{
        left: `${((x - size / 2) / arenaW) * 100}%`,
        top: `${((y - size / 2) / arenaH) * 100}%`,
        width: `${(size / arenaW) * 100}%`,
        aspectRatio: '1 / 1',
      }}
      onPointerDown={(e) => {
        drag.current = true;
        e.currentTarget.setPointerCapture(e.pointerId);
        e.stopPropagation();
      }}
      onPointerMove={(e) => {
        if (drag.current) onMove(toArena(e.clientX, e.clientY));
      }}
      onPointerUp={() => (drag.current = false)}
      onPointerCancel={() => (drag.current = false)}
      onKeyDown={(e) => {
        const step = e.shiftKey ? 32 : 8;
        if (e.key === 'ArrowLeft') onMove({ x: x - step, y });
        if (e.key === 'ArrowRight') onMove({ x: x + step, y });
        if (e.key === 'ArrowUp') onMove({ x, y: y - step });
        if (e.key === 'ArrowDown') onMove({ x, y: y + step });
      }}
    >
      <HeroGlyph className="drop-shadow-[0_0_6px_rgba(0,0,0,0.6)] transition-transform group-hover:scale-105" />
      <span className="pointer-events-none absolute left-1/2 top-full mt-1 -translate-x-1/2 whitespace-nowrap rounded bg-ink-950/85 px-1.5 py-0.5 text-[10px] font-medium text-bone-100 ring-1 ring-bone-200/20">
        герой · 68 px
      </span>
    </div>
  );
}

/** Static 68px reference ring for sprite cards. */
export function HeroRing({ scale = 1 }: { scale?: number }) {
  const s = 68 * scale;
  return (
    <div className="flex shrink-0 flex-col items-center gap-1" title="Размер героя — 68 px">
      <div style={{ width: s, height: s }} className="opacity-80">
        <HeroGlyph />
      </div>
      <span className="text-[10px] text-bone-500">герой 68</span>
    </div>
  );
}
