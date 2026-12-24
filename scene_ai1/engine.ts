import { hex, mix, rgb, CORE, type Hex } from './palette';

/** Детерминированный ГПСЧ (mulberry32). Один сид — один результат. */
export function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Сид строки: стабилен между перезагрузками (FNV-1a). */
export function seedOf(s: string): number {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

const pxCache = new Map<string, [number, number, number]>();
function px(hexs: Hex): [number, number, number] {
  let v = pxCache.get(hexs);
  if (!v) {
    v = rgb(hexs);
    pxCache.set(hexs, v);
  }
  return v;
}

export class Pix {
  readonly w: number;
  readonly h: number;
  readonly buf: Uint8ClampedArray;

  constructor(w: number, h: number) {
    this.w = w;
    this.h = h;
    this.buf = new Uint8ClampedArray(w * h * 4);
  }

  set(x: number, y: number, c: Hex): this {
    x |= 0;
    y |= 0;
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return this;
    const i = (y * this.w + x) * 4;
    const [r, g, b] = px(c);
    this.buf[i] = r;
    this.buf[i + 1] = g;
    this.buf[i + 2] = b;
    this.buf[i + 3] = 255;
    return this;
  }

  get(x: number, y: number): Hex | null {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return null;
    const i = (y * this.w + x) * 4;
    if (this.buf[i + 3] === 0) return null;
    return hex(this.buf[i], this.buf[i + 1], this.buf[i + 2]);
  }

  alpha(x: number, y: number): number {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return 0;
    return this.buf[(y * this.w + x) * 4 + 3];
  }

  rect(x: number, y: number, w: number, h: number, c: Hex): this {
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.set(x + i, y + j, c);
    return this;
  }

  frame(x: number, y: number, w: number, h: number, c: Hex): this {
    this.hline(x, y, w, c);
    this.hline(x, y + h - 1, w, c);
    this.vline(x, y, h, c);
    this.vline(x + w - 1, y, h, c);
    return this;
  }

  hline(x: number, y: number, len: number, c: Hex): this {
    for (let i = 0; i < len; i++) this.set(x + i, y, c);
    return this;
  }

  vline(x: number, y: number, len: number, c: Hex): this {
    for (let i = 0; i < len; i++) this.set(x, y + i, c);
    return this;
  }

  /** 1px контур вокруг всех непрозрачных пикселей (4-связность). */
  outline(c: Hex, diag = false): this {
    const { w, h } = this;
    const add = new Uint8Array(w * h);
    const dirs = diag
      ? [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]
      : [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        if (this.buf[(y * w + x) * 4 + 3] === 0) continue;
        for (const [dx, dy] of dirs) {
          const nx = x + dx;
          const ny = y + dy;
          if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
          if (this.buf[(ny * w + nx) * 4 + 3] === 0) add[ny * w + nx] = 1;
        }
      }
    }
    const [r, g, b] = px(c);
    for (let i = 0; i < add.length; i++) {
      if (!add[i]) continue;
      const o = i * 4;
      this.buf[o] = r;
      this.buf[o + 1] = g;
      this.buf[o + 2] = b;
      this.buf[o + 3] = 255;
    }
    return this;
  }

  /** Смесь существующего пикселя с цветом (для полутонов и дымки). */
  blend(x: number, y: number, c: Hex, t: number): this {
    const cur = this.get(x, y);
    if (!cur) return this;
    return this.set(x, y, mix(cur, c, t));
  }

  /** Равномерная россыпь пикселей внутри прямоугольника (детерминированная). */
  dither(x: number, y: number, w: number, h: number, c: Hex, p: number, r: () => number): this {
    for (let j = 0; j < h; j++)
      for (let i = 0; i < w; i++) if (r() < p) this.set(x + i, y + j, c);
    return this;
  }

  /** Кластеры «пыли»: n пятнышек по 1–3 px. */
  speckle(x: number, y: number, w: number, h: number, c: Hex, n: number, r: () => number): this {
    for (let k = 0; k < n; k++) {
      const cx = x + Math.floor(r() * w);
      const cy = y + Math.floor(r() * h);
      const s = r() < 0.35 ? 2 : 1;
      for (let j = 0; j < s; j++) for (let i = 0; i < s; i++) this.set(cx + i, cy + j, c);
    }
    return this;
  }

  disc(cx: number, cy: number, rad: number, c: Hex): this {
    for (let y = -rad; y <= rad; y++)
      for (let x = -rad; x <= rad; x++)
        if (x * x + y * y <= rad * rad) this.set(cx + x, cy + y, c);
    return this;
  }

  ring(cx: number, cy: number, r0: number, r1: number, c: Hex): this {
    for (let y = -r1; y <= r1; y++)
      for (let x = -r1; x <= r1; x++) {
        const d = x * x + y * y;
        if (d >= r0 * r0 && d <= r1 * r1) this.set(cx + x, cy + y, c);
      }
    return this;
  }

  /** Накладываемый спрайт: копируются только непрозрачные пиксели. */
  blit(src: Pix, ox: number, oy: number): this {
    for (let y = 0; y < src.h; y++)
      for (let x = 0; x < src.w; x++) {
        if (src.alpha(x, y) === 0) continue;
        this.set(ox + x, oy + y, src.get(x, y)!);
      }
    return this;
  }

  /** Силуэт: все непрозрачные пиксели — одной заливкой. */
  silhouette(c: Hex): Pix {
    const out = new Pix(this.w, this.h);
    for (let i = 0; i < this.w * this.h; i++) {
      if (this.buf[i * 4 + 3] === 0) continue;
      const [r, g, b] = px(c);
      const o = i * 4;
      out.buf[o] = r;
      out.buf[o + 1] = g;
      out.buf[o + 2] = b;
      out.buf[o + 3] = 255;
    }
    return out;
  }

  imageData(): ImageData {
    const id = new ImageData(this.w, this.h);
    id.data.set(this.buf);
    return id;
  }

  /** Контрольный список цветов: hex + счётчик пикселей. */
  audit(): { hex: Hex; count: number }[] {
    const m = new Map<string, number>();
    for (let i = 0; i < this.w * this.h; i++) {
      if (this.buf[i * 4 + 3] === 0) continue;
      const k = hex(this.buf[i * 4], this.buf[i * 4 + 1], this.buf[i * 4 + 2]);
      m.set(k, (m.get(k) ?? 0) + 1);
    }
    return [...m.entries()]
      .map(([h, count]) => ({ hex: h, count }))
      .sort((a, b) => b.count - a.count || a.hex.localeCompare(b.hex));
  }

  /** Проверка: ни одного тона вне списка разрешённых (ядро + смеси). */
  check(allowed: Set<string>): { hex: Hex; count: number }[] {
    return this.audit().filter((e) => !allowed.has(e.hex));
  }
}

/** Растровые цифры 3×5 — без шрифтов, чтобы аудит оставался чистым. */
const DIGITS: string[][] = [
  ['111', '101', '101', '101', '111'],
  ['010', '110', '010', '010', '111'],
  ['111', '001', '111', '100', '111'],
  ['111', '001', '111', '001', '111'],
  ['101', '101', '111', '001', '001'],
  ['111', '100', '111', '001', '111'],
  ['111', '100', '111', '101', '111'],
  ['111', '001', '010', '010', '010'],
  ['111', '101', '111', '101', '111'],
  ['111', '101', '111', '001', '111'],
];

export function drawNumber(p: Pix, n: number, x: number, y: number, c: Hex, s = 1): Pix {
  const str = String(Math.max(0, Math.min(99, n)));
  let ox = x;
  for (const ch of str) {
    const g = DIGITS[+ch];
    for (let j = 0; j < 5; j++)
      for (let i = 0; i < 3; i++) if (g[j][i] === '1') p.rect(ox + i * s, y + j * s, s, s, c);
    ox += 4 * s;
  }
  return p;
}

/** Пунктир: только непрозрачные пиксели базовой линии (пропуски по шагу). */
export function dashedRect(p: Pix, x: number, y: number, w: number, h: number, c: Hex, step = 4) {
  for (let i = 0; i < w; i += step) {
    p.set(x + i, y, c);
    p.set(x + i, y + h - 1, c);
  }
  for (let i = 0; i < h; i += step) {
    p.set(x, y + i, c);
    p.set(x + w - 1, y + i, c);
  }
}

export function dashedCircle(p: Pix, cx: number, cy: number, rad: number, c: Hex, step = 6) {
  const n = Math.max(24, Math.round(rad * 1.6));
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    if (i % 2) continue;
    p.set(Math.round(cx + Math.cos(a) * rad), Math.round(cy + Math.sin(a) * rad), c);
    if (step > 6) continue;
  }
}

export const PALETTE_CHECK = new Set<string>([
  ...Object.values(CORE),
]);
