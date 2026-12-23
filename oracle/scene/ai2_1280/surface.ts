/**
 * Индексный растровый слой для пиксель-арта.
 *
 * Хранит ИНДЕКС палитры в каждом пикселе + карту глубины (0 — пол, 1 — объект),
 * что позволяет: (а) гарантировать попадание только в документированные цвета,
 * (б) корректно светить объекты иначе, чем грунт.
 *
 * Все примитивы — целочисленные, без сглаживания (anti-aliasing запрещён).
 */

export class Surface {
  /** Размер холста в пикселях (RGBA-буфер). */
  readonly W: number;
  readonly H: number;
  /**
   * Смещение дизайнерских координат на холсте: канвас = дизайн + (ox, oy).
   * Все примитивы рисуют в дизайнерских координатах; область рисования —
   * [X0, X1) × [Y0, Y1) в дизайне, т.е. весь холст.
   */
  readonly ox: number;
  readonly oy: number;
  readonly X0: number;
  readonly X1: number;
  readonly Y0: number;
  readonly Y1: number;
  /** Индекс палитры по пикселю (холст). */
  readonly data: Uint8Array;
  /** 0 — пол (грунт), 1 — объект (металл, камень, обломок). */
  readonly depth: Uint8Array;

  constructor(W: number, H: number, ox = 0, oy = 0) {
    this.W = W;
    this.H = H;
    this.ox = ox;
    this.oy = oy;
    this.X0 = -ox;
    this.X1 = W - ox;
    this.Y0 = -oy;
    this.Y1 = H - oy;
    this.data = new Uint8Array(W * H);
    this.depth = new Uint8Array(W * H);
  }

  /** Индекс пикселя холста для дизайнерской точки (без проверки границ). */
  idx(x: number, y: number): number {
    return (y + this.oy) * this.W + (x + this.ox);
  }

  /** Точка внутри холста (дизайнерские координаты). */
  inside(x: number, y: number): boolean {
    return x >= this.X0 && y >= this.Y0 && x < this.X1 && y < this.Y1;
  }

  set(x: number, y: number, v: number, depth = 1): void {
    const px = x | 0;
    const py = y | 0;
    if (px < this.X0 || py < this.Y0 || px >= this.X1 || py >= this.Y1) return;
    const i = this.idx(px, py);
    this.data[i] = v;
    this.depth[i] = depth;
  }

  /** Записать цвет, не меняя карту глубины (для «подкраски» готовых форм). */
  paint(x: number, y: number, v: number): void {
    const px = x | 0;
    const py = y | 0;
    if (px < this.X0 || py < this.Y0 || px >= this.X1 || py >= this.Y1) return;
    this.data[this.idx(px, py)] = v;
  }

  get(x: number, y: number): number {
    const px = x | 0;
    const py = y | 0;
    if (px < this.X0 || py < this.Y0 || px >= this.X1 || py >= this.Y1) return 0;
    return this.data[this.idx(px, py)];
  }

  isFloor(x: number, y: number): boolean {
    const px = x | 0;
    const py = y | 0;
    if (px < this.X0 || py < this.Y0 || px >= this.X1 || py >= this.Y1) return true;
    return this.depth[this.idx(px, py)] === 0;
  }

  clear(x: number, y: number): void {
    const px = x | 0;
    const py = y | 0;
    if (px < this.X0 || py < this.Y0 || px >= this.X1 || py >= this.Y1) return;
    const i = this.idx(px, py);
    this.data[i] = 0;
    this.depth[i] = 0;
  }

  rect(x: number, y: number, w: number, h: number, v: number, depth = 1): void {
    const x0 = Math.round(x);
    const y0 = Math.round(y);
    for (let yy = y0; yy < y0 + Math.round(h); yy++) {
      for (let xx = x0; xx < x0 + Math.round(w); xx++) this.set(xx, yy, v, depth);
    }
  }

  rectOutline(x: number, y: number, w: number, h: number, v: number, depth = 1): void {
    const x0 = Math.round(x);
    const y0 = Math.round(y);
    const x1 = x0 + Math.round(w) - 1;
    const y1 = y0 + Math.round(h) - 1;
    for (let xx = x0; xx <= x1; xx++) {
      this.set(xx, y0, v, depth);
      this.set(xx, y1, v, depth);
    }
    for (let yy = y0; yy <= y1; yy++) {
      this.set(x0, yy, v, depth);
      this.set(x1, yy, v, depth);
    }
  }

  /** Линия Брезенхэма (1px, без сглаживания). */
  line(x0: number, y0: number, x1: number, y1: number, v: number, depth = 1): void {
    let x = Math.round(x0);
    let y = Math.round(y0);
    const xe = Math.round(x1);
    const ye = Math.round(y1);
    const dx = Math.abs(xe - x);
    const dy = -Math.abs(ye - y);
    const sx = x < xe ? 1 : -1;
    const sy = y < ye ? 1 : -1;
    let err = dx + dy;
    let guard = 0;
    while (guard++ < 4000) {
      this.set(x, y, v, depth);
      if (x === xe && y === ye) break;
      const e2 = 2 * err;
      if (e2 >= dy) {
        err += dy;
        x += sx;
      }
      if (e2 <= dx) {
        err += dx;
        y += sy;
      }
    }
  }

  /** Заливка полигона (even-odd, без сглаживания). */
  fillPoly(pts: number[][], v: number, depth = 1): void {
    if (pts.length < 3) return;
    let minY = Infinity;
    let maxY = -Infinity;
    for (const p of pts) {
      if (p[1] < minY) minY = p[1];
      if (p[1] > maxY) maxY = p[1];
    }
    const y0 = Math.max(this.Y0, Math.floor(minY));
    const y1 = Math.min(this.Y1 - 1, Math.ceil(maxY));
    for (let py = y0; py <= y1; py++) {
      const yc = py + 0.5;
      const xs: number[] = [];
      for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
        const yi = pts[i][1];
        const yj = pts[j][1];
        if (yi > yc !== yj > yc) {
          xs.push(pts[i][0] + ((yc - yi) * (pts[j][0] - pts[i][0])) / (yj - yi));
        }
      }
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2) {
        const xa = Math.max(this.X0, Math.ceil(xs[k] - 0.5));
        const xb = Math.min(this.X1 - 1, Math.ceil(xs[k + 1] - 0.5) - 1);
        for (let px = xa; px <= xb; px++) this.set(px, py, v, depth);
      }
    }
  }

  /** Обводка полигона (1px, рёбра замкнуты). */
  strokePoly(pts: number[][], v: number, closed = true, depth = 1): void {
    for (let i = 0; i < pts.length - 1; i++) {
      this.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], v, depth);
    }
    if (closed && pts.length > 2) {
      const a = pts[pts.length - 1];
      const b = pts[0];
      this.line(a[0], a[1], b[0], b[1], v, depth);
    }
  }

  fillEllipse(cx: number, cy: number, rx: number, ry: number, v: number, depth = 1): void {
    const x0 = Math.max(this.X0, Math.floor(cx - rx));
    const x1 = Math.min(this.X1 - 1, Math.ceil(cx + rx));
    const y0 = Math.max(this.Y0, Math.floor(cy - ry));
    const y1 = Math.min(this.Y1 - 1, Math.ceil(cy + ry));
    for (let py = y0; py <= y1; py++) {
      const dy = (py + 0.5 - cy) / ry;
      for (let px = x0; px <= x1; px++) {
        const dx = (px + 0.5 - cx) / rx;
        if (dx * dx + dy * dy <= 1) this.set(px, py, v, depth);
      }
    }
  }

  strokeEllipse(cx: number, cy: number, rx: number, ry: number, v: number, depth = 1): void {
    const steps = Math.max(16, Math.round((rx + ry) * 1.4));
    let prevX = cx + rx;
    let prevY = cy;
    for (let i = 1; i <= steps; i++) {
      const a = (i / steps) * Math.PI * 2;
      const x = cx + Math.cos(a) * rx;
      const y = cy + Math.sin(a) * ry;
      this.line(prevX, prevY, x, y, v, depth);
      prevX = x;
      prevY = y;
    }
  }

  /** Кольцо (эллипс) — обод штурвала, воронки и т.п. */
  fillAnnulus(
    cx: number,
    cy: number,
    rx: number,
    ry: number,
    irx: number,
    iry: number,
    v: number,
    depth = 1
  ): void {
    const x0 = Math.max(this.X0, Math.floor(cx - rx));
    const x1 = Math.min(this.X1 - 1, Math.ceil(cx + rx));
    const y0 = Math.max(this.Y0, Math.floor(cy - ry));
    const y1 = Math.min(this.Y1 - 1, Math.ceil(cy + ry));
    for (let py = y0; py <= y1; py++) {
      const dy = (py + 0.5 - cy) / ry;
      for (let px = x0; px <= x1; px++) {
        const dx = (px + 0.5 - cx) / rx;
        const d = dx * dx + dy * dy;
        if (d <= 1 && d >= (irx / rx) ** 2 * (iry / ry) ** 2 * 0.85) this.set(px, py, v, depth);
      }
    }
  }

  /** Рассыпать одиночные пиксели (шероховатые края, мусор, ржавчина). */
  speckle(
    x: number,
    y: number,
    w: number,
    h: number,
    v: number,
    rng: () => number,
    prob: number,
    depth = 1
  ): void {
    const x0 = Math.max(this.X0, Math.round(x));
    const y0 = Math.max(this.Y0, Math.round(y));
    const x1 = Math.min(this.X1 - 1, Math.round(x + w));
    const y1 = Math.min(this.Y1 - 1, Math.round(y + h));
    for (let py = y0; py <= y1; py++) {
      for (let px = x0; px <= x1; px++) {
        if (rng() < prob) this.set(px, py, v, depth);
      }
    }
  }

  /** Конвертация индексов в финальный RGBA-буфер. */
  toRGBA(paletteHex: string[]): Uint8ClampedArray {
    const out = new Uint8ClampedArray(this.W * this.H * 4);
    const rgb = paletteHex.map((h) => {
      const n = parseInt(h.slice(1), 16);
      return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
    });
    for (let i = 0; i < this.W * this.H; i++) {
      const c = rgb[this.data[i]] ?? rgb[0];
      const o = i * 4;
      out[o] = c[0];
      out[o + 1] = c[1];
      out[o + 2] = c[2];
      out[o + 3] = 255;
    }
    return out;
  }
}

/** Тест «точка внутри полигона» (even-odd). */
export function pointInPoly(pts: number[][], x: number, y: number): boolean {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const xi = pts[i][0];
    const yi = pts[i][1];
    const xj = pts[j][0];
    const yj = pts[j][1];
    if (yi > y !== yj > y) {
      const xc = xi + ((y - yi) * (xj - xi)) / (yj - yi);
      if (x < xc) inside = !inside;
    }
  }
  return inside;
}
