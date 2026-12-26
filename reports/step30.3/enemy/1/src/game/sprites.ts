import { makeShapes, renderFrame } from '../engine/pixel';
import type { AnimDef, EnemyDef } from './enemies/helpers';

interface Raw {
  w: number;
  h: number;
  data: Uint8ClampedArray;
}

const frameCache = new Map<string, Raw>();
const urlCache = new Map<string, string>();

/** Рендер одного кадра анимации в RGBA-буфер. */
function rawFrame(enemy: EnemyDef, anim: AnimDef, i: number, noShadow = false): Raw {
  const key = `${enemy.id}:${anim.key}:${i}:${noShadow ? 'n' : 's'}`;
  const hit = frameCache.get(key);
  if (hit) return hit;
  const s = makeShapes(enemy.size);
  const d = anim.draw(s, i);
  const data = renderFrame(noShadow ? { parts: d.parts } : d, enemy.size, enemy.size);
  const raw = { w: enemy.size, h: enemy.size, data };
  frameCache.set(key, raw);
  return raw;
}

function toCanvas(r: Raw): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = r.w;
  c.height = r.h;
  const ctx = c.getContext('2d');
  if (!ctx) throw new Error('2d context unavailable');
  const img = ctx.createImageData(r.w, r.h);
  img.data.set(r.data);
  ctx.putImageData(img, 0, 0);
  return c;
}

/** Data-URL одного кадра (с тенью, прозрачный фон). */
export function frameURL(enemy: EnemyDef, anim: AnimDef, i: number): string {
  const key = `f:${enemy.id}:${anim.key}:${i}`;
  const cached = urlCache.get(key);
  if (cached) return cached;
  const url = toCanvas(rawFrame(enemy, anim, i)).toDataURL('image/png');
  urlCache.set(key, url);
  return url;
}

/** Иконка для кодекса: idle-кадр без тени, обрезан по силуэту и вписан в квадрат с отступом. */
export function iconCanvas(enemy: EnemyDef): HTMLCanvasElement {
  const r = rawFrame(enemy, enemy.anims[0], 0, true);
  let minX = r.w, minY = r.h, maxX = -1, maxY = -1;
  for (let y = 0; y < r.h; y++) {
    for (let x = 0; x < r.w; x++) {
      if (r.data[(y * r.w + x) * 4 + 3] > 0) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
      }
    }
  }
  const bw = maxX - minX + 1, bh = maxY - minY + 1;
  const pad = 2;
  const side = Math.max(bw, bh) + pad * 2;
  const offX = Math.floor((side - bw) / 2), offY = Math.floor((side - bh) / 2);
  const out = new Uint8ClampedArray(side * side * 4);
  for (let y = 0; y < bh; y++) {
    for (let x = 0; x < bw; x++) {
      const si = ((minY + y) * r.w + (minX + x)) * 4;
      const di = ((y + offY) * side + (x + offX)) * 4;
      out[di] = r.data[si];
      out[di + 1] = r.data[si + 1];
      out[di + 2] = r.data[si + 2];
      out[di + 3] = r.data[si + 3];
    }
  }
  return toCanvas({ w: side, h: side, data: out });
}

const iconUrlCache = new Map<string, string>();
export function iconURL(enemy: EnemyDef): string {
  const hit = iconUrlCache.get(enemy.id);
  if (hit) return hit;
  const url = iconCanvas(enemy).toDataURL('image/png');
  iconUrlCache.set(enemy.id, url);
  return url;
}

/** Лист спрайтов: строки = состояния, столбцы = кадры. Прозрачный фон, без подписей. */
export function sheetCanvas(enemy: EnemyDef): HTMLCanvasElement {
  const cols = Math.max(...enemy.anims.map((a) => a.labels.length));
  const size = enemy.size;
  const c = document.createElement('canvas');
  c.width = cols * size;
  c.height = enemy.anims.length * size;
  const ctx = c.getContext('2d');
  if (!ctx) throw new Error('2d context unavailable');
  ctx.imageSmoothingEnabled = false;
  enemy.anims.forEach((anim, row) => {
    anim.labels.forEach((_, i) => {
      ctx.drawImage(toCanvas(rawFrame(enemy, anim, i)), i * size, row * size);
    });
  });
  return c;
}

/** Масштабирование canvas по целому коэффициенту (nearest). */
export function scaleCanvas(src: HTMLCanvasElement, factor: number): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = src.width * factor;
  c.height = src.height * factor;
  const ctx = c.getContext('2d');
  if (!ctx) throw new Error('2d context unavailable');
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(src, 0, 0, c.width, c.height);
  return c;
}

export function downloadCanvas(canvas: HTMLCanvasElement, name: string) {
  canvas.toBlob((blob) => {
    if (!blob) return;
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, 'image/png');
}
