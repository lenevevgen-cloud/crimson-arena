import { useEffect, useRef, useState } from "react";
import { createPainter } from "../lib/pixel";
import type { EnemyDef, Mode } from "../lib/types";
import { framesOf } from "../lib/types";

export type BgMode = "dark" | "checker" | "grid";

export const BG_CLASS: Record<BgMode, string> = {
  dark: "bg-[#101218]",
  checker: "checker",
  grid: "gridbg bg-[#101218]",
};

/** Один кадр спрайта */
export function FrameCanvas({
  enemy,
  mode,
  frame,
  scale = 3,
  displaySize,
  bg = "dark",
  className = "",
}: {
  enemy: EnemyDef;
  mode: Mode;
  frame: number;
  scale?: number;
  displaySize?: number;
  bg?: BgMode;
  className?: string;
}) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const cv = ref.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, enemy.size, enemy.size);
    enemy.draw(createPainter(ctx), mode, frame);
  }, [enemy, mode, frame]);

  const w = displaySize ?? enemy.size * scale;
  return (
    <canvas
      ref={ref}
      width={enemy.size}
      height={enemy.size}
      className={`pixelated ${BG_CLASS[bg]} ${className}`}
      style={{ width: w, height: w }}
    />
  );
}

/** Анимированный спрайт: сам крутит кадры состояния (или управляется снаружи) */
export function AnimCanvas({
  enemy,
  mode = "walk",
  scale = 3,
  displaySize,
  bg = "dark",
  speed = 170,
  playing = true,
  className = "",
  frame: controlledFrame,
  onFrame,
}: {
  enemy: EnemyDef;
  mode?: Mode;
  scale?: number;
  displaySize?: number;
  bg?: BgMode;
  speed?: number;
  playing?: boolean;
  className?: string;
  frame?: number;
  onFrame?: (f: number) => void;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [internalFrame, setInternalFrame] = useState(0);
  const count = framesOf(enemy, mode).length;
  const frame = controlledFrame ?? internalFrame;

  // сброс при смене состояния/врага
  useEffect(() => {
    setInternalFrame(0);
    onFrame?.(0);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mode, enemy.id]);

  useEffect(() => {
    if (!playing) return;
    const id = setInterval(() => {
      setInternalFrame((f) => {
        const next = (f + 1) % count;
        onFrame?.(next);
        return next;
      });
    }, speed);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, speed, count, mode, enemy.id]);

  useEffect(() => {
    const cv = ref.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, enemy.size, enemy.size);
    enemy.draw(createPainter(ctx), mode, frame);
  }, [enemy, mode, frame]);

  const w = displaySize ?? enemy.size * scale;
  return (
    <canvas
      ref={ref}
      width={enemy.size}
      height={enemy.size}
      className={`pixelated ${BG_CLASS[bg]} ${className}`}
      style={{ width: w, height: w }}
    />
  );
}

/** Полный лист спрайтов: сетка кадров */
export function SheetCanvas({
  enemy,
  cols = 5,
  scale = 2,
  bg = "dark",
}: {
  enemy: EnemyDef;
  cols?: number;
  scale?: number;
  bg?: BgMode;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  const rows = Math.ceil(enemy.frames.length / cols);

  useEffect(() => {
    const cv = ref.current;
    if (!cv) return;
    const ctx = cv.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, cv.width, cv.height);
    enemy.frames.forEach((spec, i) => {
      const cx = (i % cols) * enemy.size;
      const cy = Math.floor(i / cols) * enemy.size;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.beginPath();
      ctx.rect(0, 0, enemy.size, enemy.size);
      ctx.clip();
      enemy.draw(createPainter(ctx), spec.mode, spec.frame);
      ctx.restore();
    });
  }, [enemy, cols]);

  return (
    <canvas
      ref={ref}
      width={cols * enemy.size}
      height={rows * enemy.size}
      className={`pixelated ${BG_CLASS[bg]}`}
      style={{ width: cols * enemy.size * scale, height: rows * enemy.size * scale }}
    />
  );
}

/* ---------------- экспорт PNG ---------------- */

function upscale(src: HTMLCanvasElement, scale: number): string {
  const out = document.createElement("canvas");
  out.width = src.width * scale;
  out.height = src.height * scale;
  const ctx = out.getContext("2d");
  if (!ctx) return "";
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(src, 0, 0, out.width, out.height);
  return out.toDataURL("image/png");
}

function download(dataUrl: string, filename: string) {
  const a = document.createElement("a");
  a.href = dataUrl;
  a.download = filename;
  a.click();
}

/** Скачать лист спрайтов PNG (сетка кадров, прозрачный фон) */
export function exportSheet(enemy: EnemyDef, cols = 5) {
  const rows = Math.ceil(enemy.frames.length / cols);
  const cv = document.createElement("canvas");
  cv.width = cols * enemy.size;
  cv.height = rows * enemy.size;
  const ctx = cv.getContext("2d");
  if (!ctx) return;
  enemy.frames.forEach((spec, i) => {
    const cx = (i % cols) * enemy.size;
    const cy = Math.floor(i / cols) * enemy.size;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.beginPath();
    ctx.rect(0, 0, enemy.size, enemy.size);
    ctx.clip();
    enemy.draw(createPainter(ctx), spec.mode, spec.frame);
    ctx.restore();
  });
  download(upscale(cv, 4), `${enemy.id}_spritesheet.png`);
}

/** Скачать иконку кодекса PNG (крупный силуэт, прозрачный фон) */
export function exportIcon(enemy: EnemyDef) {
  const cv = document.createElement("canvas");
  cv.width = enemy.size;
  cv.height = enemy.size;
  const ctx = cv.getContext("2d");
  if (!ctx) return;
  enemy.draw(createPainter(ctx), "idle", 0);
  download(upscale(cv, 8), `${enemy.id}_icon.png`);
}
