import { useEffect, useMemo, useState } from "react";
import type { RowCfg } from "../data/enemies";
import { ICONS_SHEET } from "../data/enemies";

/* ------------------------------------------------------------------ */
/*  Sprite — анимирует кадры одной строки листа                        */
/* ------------------------------------------------------------------ */

interface SpriteProps {
  row: RowCfg;
  frames: number[];
  fps?: number;
  height?: number; // css px height of the sprite
  playing?: boolean;
  className?: string;
}

export function Sprite({ row, frames, fps = 6, height = 160, playing = true, className }: SpriteProps) {
  const [tick, setTick] = useState(() => Math.floor(Math.random() * 40));

  useEffect(() => {
    if (!playing || frames.length < 2) return;
    const id = window.setInterval(() => setTick((t) => t + 1), 1000 / fps);
    return () => window.clearInterval(id);
  }, [playing, fps, frames.length]);

  const frame = frames[tick % frames.length];
  return <Frame row={row} frame={frame} height={height} className={className} />;
}

/* ------------------------------------------------------------------ */
/*  Frame — один статичный кадр из строки                              */
/* ------------------------------------------------------------------ */

export function Frame({
  row,
  frame,
  height = 160,
  className,
}: {
  row: RowCfg;
  frame: number;
  height?: number;
  className?: string;
}) {
  const fw = row.w / row.count;
  const k = height / row.rh;
  return (
    <div
      className={className}
      style={{
        width: fw * k,
        height,
        backgroundImage: `url(${row.src})`,
        backgroundSize: `${row.w * k}px ${row.h * k}px`,
        backgroundPosition: `-${frame * fw * k}px -${row.y * k}px`,
        imageRendering: "pixelated",
      }}
    />
  );
}

/* ------------------------------------------------------------------ */
/*  Icon — иконка кодекса, нарезка из icons.png (сетка 6×3)            */
/* ------------------------------------------------------------------ */

export function Icon({
  index,
  size = 96,
  className,
}: {
  index: number;
  size?: number; // height in css px; cell aspect preserved
  className?: string;
}) {
  const { src, w, h, cols, rows } = ICONS_SHEET;
  const cw = w / cols;
  const ch = h / rows;
  const k = size / ch;
  const col = index % cols;
  const row = Math.floor(index / cols);
  return (
    <div
      className={className}
      style={{
        width: cw * k,
        height: size,
        backgroundImage: `url(${src})`,
        backgroundSize: `${w * k}px ${h * k}px`,
        backgroundPosition: `-${col * cw * k}px -${row * ch * k}px`,
        imageRendering: "pixelated",
      }}
    />
  );
}

/* ------------------------------------------------------------------ */
/*  SpriteBox — подиум с контактной тенью и сеткой                    */
/* ------------------------------------------------------------------ */

export function SpriteBox({
  children,
  height = 200,
  accent = "#d4483b",
}: {
  children: React.ReactNode;
  height?: number;
  accent?: string;
}) {
  const bg = useMemo(
    () => ({
      background: `radial-gradient(ellipse 70% 55% at 50% 78%, ${accent}14 0%, transparent 60%),
        repeating-linear-gradient(to bottom, transparent 0 3px, rgba(217,207,174,0.025) 3px 4px),
        #05060a`,
    }),
    [accent]
  );
  return (
    <div className="relative flex items-end justify-center overflow-hidden" style={{ height, ...bg }}>
      {children}
      <div
        className="pointer-events-none absolute bottom-[26px] left-1/2 h-[10px] w-24 -translate-x-1/2 rounded-[100%] bg-black/70 blur-[3px]"
        style={{ width: 96 }}
      />
    </div>
  );
}
