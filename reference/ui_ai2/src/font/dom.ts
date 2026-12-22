/**
 * DOM-обвязка ядра. НЕ входит в переносимый пакет: этот модуль — только
 * мост к браузерному canvas, чтобы графическое ядро (src/font/engine,
 * glyphs, plates, screens, artifacts) оставалось чистым кодом над данными.
 */

import { type Buffer, fnv1aRGBA } from "./engine";

export function bufferToImageData(buf: Buffer): ImageData {
  return new ImageData(buf.data, buf.width, buf.height);
}

/** Вывод логического буфера на canvas кратным увеличением (без сглаживания). */
export function blitBuffer(
  ctx: CanvasRenderingContext2D,
  buf: Buffer,
  x: number,
  y: number,
  scale = 1,
) {
  const tmp = document.createElement("canvas");
  tmp.width = buf.width;
  tmp.height = buf.height;
  const tctx = tmp.getContext("2d");
  if (!tctx) return;
  tctx.putImageData(new ImageData(buf.data, buf.width, buf.height), 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(tmp, x, y, buf.width * scale, buf.height * scale);
}

export function checksumCanvas(canvas: HTMLCanvasElement): string {
  const ctx = canvas.getContext("2d");
  if (!ctx) return "0x00000000";
  return fnv1aRGBA(ctx.getImageData(0, 0, canvas.width, canvas.height).data);
}
