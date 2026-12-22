import { useEffect, useRef, useState, type ReactNode } from "react";
import { checksumBuffer, createBuffer, type Buffer } from "@/font/engine";
import { bufferToImageData } from "@/font/dom";

/* ── базовый канвас: рисует только через детерминированный буфер ────── */

export function PixelCanvas({
  w,
  h,
  draw,
  drawKey,
  onChecksum,
  canvasRef,
  className = "",
  title,
}: {
  w: number;
  h: number;
  draw: (buf: Buffer) => void;
  drawKey?: string | number;
  onChecksum?: (sum: string) => void;
  canvasRef?: React.RefObject<HTMLCanvasElement | null>;
  className?: string;
  title?: string;
}) {
  const localRef = useRef<HTMLCanvasElement>(null);
  const ref = canvasRef ?? localRef;
  const drawRef = useRef(draw);
  drawRef.current = draw;

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ctx = el.getContext("2d");
    if (!ctx) return;
    const buf = createBuffer(w, h);
    drawRef.current(buf);
    ctx.putImageData(bufferToImageData(buf), 0, 0);
    onChecksum?.(checksumBuffer(buf));
    // drawRef гарантирует актуальность отрисовки; перерисовка — по drawKey
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [w, h, drawKey]);

  return (
    <canvas
      ref={ref}
      width={w}
      height={h}
      title={title}
      className={`block w-full ${className}`}
      style={{ imageRendering: "pixelated", height: "auto" }}
    />
  );
}

/* ── экспорт PNG ─────────────────────────────────────────────────────── */

export function ExportPng({ canvasRef, name }: { canvasRef: React.RefObject<HTMLCanvasElement | null>; name: string }) {
  return (
    <button
      type="button"
      onClick={() => {
        const el = canvasRef.current;
        if (!el) return;
        const a = document.createElement("a");
        a.download = `${name}.png`;
        a.href = el.toDataURL("image/png");
        a.click();
      }}
      className="border border-[#4b5876] bg-[#1c1f2e] px-2 py-[3px] font-mono text-[10px] tracking-[0.18em] text-[#8c96ad] uppercase transition-colors hover:border-[#e2653f] hover:bg-[#262b3c] hover:text-[#f2f6ff] focus:outline-none focus-visible:border-[#9fd8f0] focus-visible:text-[#f2f6ff]"
    >
      PNG ↓
    </button>
  );
}

/* ── артефакт: рамка + шапка + чексум + экспорт ─────────────────────── */

export function Artifact({
  code,
  label,
  note,
  w,
  h,
  draw,
  drawKey,
  pad = 12,
  surface = "#1c1f2e",
  className = "",
  footer,
}: {
  code: string;
  label: string;
  note?: string;
  w: number;
  h: number;
  draw: (buf: Buffer) => void;
  drawKey?: string | number;
  pad?: number;
  surface?: string;
  className?: string;
  footer?: ReactNode;
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [sum, setSum] = useState("0x00000000");
  return (
    <figure className={`border border-[#262b3c] bg-[#141018] ${className}`}>
      <figcaption className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-[#262b3c] px-3 py-2">
        <span className="font-mono text-[10px] tracking-[0.22em] text-[#e2653f]">{code}</span>
        <span className="font-display text-[12px] tracking-[0.18em] text-[#dfe7f5] uppercase">{label}</span>
        {note && <span className="font-mono text-[10px] text-[#8c96ad]">{note}</span>}
        <span className="ml-auto flex items-center gap-2">
          <span className="font-mono text-[10px] text-[#8c96ad] tabular-nums">FNV-1a {sum}</span>
          <ExportPng canvasRef={canvasRef} name={`${code}-${label}`.replace(/\s+/g, "-").toLowerCase()} />
        </span>
      </figcaption>
      <div style={{ background: surface, padding: pad }}>
        <PixelCanvas w={w} h={h} draw={draw} drawKey={drawKey} onChecksum={setSum} canvasRef={canvasRef} />
      </div>
      {footer && <div className="border-t border-[#262b3c] px-3 py-2">{footer}</div>}
    </figure>
  );
}

/* ── ячейка глифа ───────────────────────────────────────────────────── */

export function GlyphCell({
  ch,
  active,
  onEnter,
}: {
  ch: string;
  active: boolean;
  onEnter: (ch: string) => void;
}) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ctx = el.getContext("2d");
    if (!ctx) return;
    const buf = createBuffer(5, 9);
    drawGlyphInto(buf, ch, active ? "#f2f6ff" : "#8c96ad");
    ctx.putImageData(bufferToImageData(buf), 0, 0);
  }, [ch, active]);

  return (
    <button
      type="button"
      onMouseEnter={() => onEnter(ch)}
      onFocus={() => onEnter(ch)}
      onClick={() => onEnter(ch)}
      className={`group flex flex-col items-center gap-1 border px-1 py-1 transition-colors ${
        active
          ? "border-[#e2653f] bg-[#262b3c]"
          : "border-[#1c1f2e] bg-[#181823] hover:border-[#4b5876] hover:bg-[#1c1f2e]"
      }`}
    >
      <canvas
        ref={ref}
        width={5}
        height={9}
        style={{ imageRendering: "pixelated", width: 30, height: 54 }}
      />
      <span className="font-mono text-[8px] leading-none text-[#8c96ad] tabular-nums">
        {ch.codePointAt(0)!.toString(16).toUpperCase().padStart(4, "0")}
      </span>
    </button>
  );
}

import { getGlyph } from "@/font/glyphs";

export function drawGlyphInto(buf: Buffer, ch: string, color: string) {
  const g = getGlyph(ch);
  for (let r = 0; r < 9; r++) {
    const row = g.mask[r] ?? ".....";
    for (let c = 0; c < 5; c++) {
      if (row[c] === "#") {
        const i = (r * 5 + c) * 4;
        buf.data[i] = parseInt(color.slice(1, 3), 16);
        buf.data[i + 1] = parseInt(color.slice(3, 5), 16);
        buf.data[i + 2] = parseInt(color.slice(5, 7), 16);
        buf.data[i + 3] = 255;
      }
    }
  }
}
