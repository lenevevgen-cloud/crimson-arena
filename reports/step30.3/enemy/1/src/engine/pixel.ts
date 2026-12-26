// Процедурный пиксельный рендерер в стиле пререндеренных спрайтов.
// Формы задаются signed-distance функциями, а освещение, ступени теней,
// ambient occlusion, rim-light, тёмный контур и контактная тень считаются
// на уровне каждого пикселя сетки.

export type SDF = (x: number, y: number) => number;

export interface Part {
  f: SDF;
  /** ключ материала из PALETTE */
  m: string;
  /** группа: части одного объекта не получают швов и AO между собой */
  g?: number;
}

export interface Drawing {
  parts: Part[];
  shadow?: SDF;
}

/** Палитра: 4 ступени от тени к свету (dark, mid, light, hi). Приглушённые землистые/костяные/багровые тона. */
export const PALETTE: Record<string, string[]> = {
  flesh: ['#2b1c1b', '#5a3b33', '#8a5c4c', '#b58069'],
  coral: ['#2a1119', '#5e1f2e', '#9a3a3e', '#cf6a5b'],
  bone: ['#25211d', '#554c42', '#8f8270', '#c9bca2'],
  rag: ['#1f1b17', '#43392f', '#6e5d4a', '#9e8a6a'],
  moss: ['#171c14', '#333d2a', '#56643f', '#7f8f5e'],
  dark: ['#0c0d14', '#1a1d2c', '#2e3247', '#474d68'],
  eye: ['#14070a', '#4a1119', '#86241f', '#c4593f'],
  slime: ['#1f2216', '#434a26', '#6c7437', '#9aa052'],
  stone: ['#17181f', '#33363f', '#5a5f6b', '#838896'],
  chitin: ['#1a0e14', '#3a1f2b', '#5f3345', '#88506a'],
  wax: ['#2e261b', '#62523a', '#927c58', '#c2ad80'],
  wing: ['#202329', '#4a515b', '#7b8790', '#b8c2c8'],
  sinew: ['#22100f', '#4f1d1d', '#7d2f2b', '#a9543f'],
  ember: ['#1d1310', '#4a2a1f', '#7a4a2c', '#a3703f'],
};

export interface Shapes {
  /** размер кадра в пикселях */
  size: number;
  /** масштаб: дизайн-координаты заданы в сетке 64×64 */
  k: number;
  P: (f: SDF, m: string, g?: number) => Part;
  E: (cx: number, cy: number, rx: number, ry: number, rot?: number) => SDF;
  C: (x1: number, y1: number, r1: number, x2: number, y2: number, r2: number) => SDF;
  B: (cx: number, cy: number, hw: number, hh: number, r?: number) => SDF;
  Pg: (pts: number[][]) => SDF;
  ring: (cx: number, cy: number, rx: number, ry: number, t: number) => SDF;
  clip: (f: SDF, yMax: number) => SDF;
  limb: (js: number[][], m: string) => Part[];
  ik: (ax: number, ay: number, tx: number, ty: number, l1: number, l2: number, side?: number) => [number, number];
}

let GROUP_ID = 1;

export function makeShapes(size: number): Shapes {
  const k = size / 64;

  const E = (cx: number, cy: number, rx: number, ry: number, rot = 0): SDF => {
    const X = cx * k, Y = cy * k, RX = rx * k, RY = ry * k;
    const c = Math.cos(rot), s = Math.sin(rot), m = Math.min(RX, RY);
    return (x, y) => {
      const dx = x - X, dy = y - Y;
      const px = c * dx + s * dy, py = -s * dx + c * dy;
      return (Math.sqrt((px / RX) ** 2 + (py / RY) ** 2) - 1) * m;
    };
  };

  const C = (x1: number, y1: number, r1: number, x2: number, y2: number, r2: number): SDF => {
    const ax = x1 * k, ay = y1 * k, bx = x2 * k, by = y2 * k, A = r1 * k, Bv = r2 * k;
    const ex = bx - ax, ey = by - ay, l2 = ex * ex + ey * ey || 1e-6;
    return (x, y) => {
      const px = x - ax, py = y - ay;
      const h = Math.min(1, Math.max(0, (px * ex + py * ey) / l2));
      const dx = px - ex * h, dy = py - ey * h;
      return Math.sqrt(dx * dx + dy * dy) - (A + (Bv - A) * h);
    };
  };

  const B = (cx: number, cy: number, hw: number, hh: number, r = 0): SDF => {
    const X = cx * k, Y = cy * k, IW = (hw - r) * k, IH = (hh - r) * k, R = r * k;
    return (x, y) => {
      const qx = Math.abs(x - X) - IW, qy = Math.abs(y - Y) - IH;
      const ox = Math.max(qx, 0), oy = Math.max(qy, 0);
      return Math.sqrt(ox * ox + oy * oy) + Math.min(Math.max(qx, qy), 0) - R;
    };
  };

  const Pg = (pts: number[][]): SDF => {
    const Q = pts.map(([x, y]) => [x * k, y * k]);
    const n = Q.length;
    return (x, y) => {
      let d = Infinity, inside = false;
      for (let i = 0, j = n - 1; i < n; j = i++) {
        const [xi, yi] = Q[i], [xj, yj] = Q[j];
        const ex = xj - xi, ey = yj - yi, px = x - xi, py = y - yi;
        const h = Math.min(1, Math.max(0, (px * ex + py * ey) / (ex * ex + ey * ey || 1e-6)));
        const dx = px - ex * h, dy = py - ey * h;
        d = Math.min(d, dx * dx + dy * dy);
        if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
      }
      const dist = Math.sqrt(d);
      return inside ? -dist : dist;
    };
  };

  const ring = (cx: number, cy: number, rx: number, ry: number, t: number): SDF => {
    const outer = E(cx, cy, rx, ry);
    const inner = E(cx, cy, Math.max(0.5, rx - t), Math.max(0.5, ry - t));
    return (x, y) => Math.max(outer(x, y), -inner(x, y));
  };

  const clip = (f: SDF, yMax: number): SDF => {
    const Y = yMax * k;
    return (x, y) => Math.max(f(x, y), y - Y);
  };

  const P = (f: SDF, m: string, g?: number): Part => ({ f, m, g });

  const limb = (js: number[][], m: string): Part[] => {
    const g = GROUP_ID++;
    const out: Part[] = [];
    for (let i = 0; i < js.length - 1; i++) {
      const [x1, y1, r1] = js[i], [x2, y2, r2] = js[i + 1];
      out.push({ f: C(x1, y1, r1, x2, y2, r2), m, g });
    }
    return out;
  };

  const ik = (ax: number, ay: number, tx: number, ty: number, l1: number, l2: number, side = 1): [number, number] => {
    const dx = tx - ax, dy = ty - ay;
    let d = Math.hypot(dx, dy);
    d = Math.min(Math.max(d, Math.abs(l1 - l2) + 0.01), l1 + l2 - 0.01);
    const cosA = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d);
    const a = Math.acos(Math.max(-1, Math.min(1, cosA)));
    const ang = Math.atan2(dy, dx) + side * a;
    return [ax + Math.cos(ang) * l1, ay + Math.sin(ang) * l1];
  };

  return { size, k, P, E, C, B, Pg, ring, clip, limb, ik };
}

const hexToRgb = (h: string): number[] => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const RAMPS: Record<string, number[][]> = {};
for (const key of Object.keys(PALETTE)) RAMPS[key] = PALETTE[key].map(hexToRgb);

const INK = [9, 9, 16];
const SHADOW = [3, 2, 6];
const DOME = 6;
const _L = [-0.55, -0.65, 0.75];
const _ll = Math.hypot(_L[0], _L[1], _L[2]);
const LIGHT = [_L[0] / _ll, _L[1] / _ll, _L[2] / _ll];

/** Рендер Drawing в RGBA-буфер W×H (без сглаживания). */
export function renderFrame(d: Drawing, W: number, H: number): Uint8ClampedArray {
  const N = W * H;
  const parts = d.parts;
  const id = new Int32Array(N).fill(-1);
  const dist = new Float32Array(N);

  // 1) маска: самая верхняя часть в каждом пикселе
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const px = x + 0.5, py = y + 0.5, idx = y * W + x;
      for (let j = parts.length - 1; j >= 0; j--) {
        const v = parts[j].f(px, py);
        if (v <= 0) {
          id[idx] = j;
          dist[idx] = v;
          break;
        }
      }
    }
  }

  const out = new Uint8ClampedArray(N * 4);
  const at = (x: number, y: number) => (x < 0 || y < 0 || x >= W || y >= H ? -1 : id[y * W + x]);
  const grp = (j: number) => parts[j].g ?? j;

  // 2) освещение, тени, контуры
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const idx = y * W + x, o = idx * 4, px = x + 0.5, py = y + 0.5;
      const j = id[idx];

      if (j < 0) {
        if (d.shadow) {
          const v = d.shadow(px, py);
          // контактная тень: плотная в центре, дизеринг по краю
          if (v <= -0.5 || (v <= 0 && ((x + y) & 1) === 0)) {
            out[o] = SHADOW[0]; out[o + 1] = SHADOW[1]; out[o + 2] = SHADOW[2]; out[o + 3] = 120;
          }
        }
        continue;
      }

      const f = parts[j].f;
      const v = dist[idx];
      const gx = f(px + 0.5, py) - f(px - 0.5, py);
      const gy = f(px, py + 0.5) - f(px, py - 0.5);
      const depth = Math.max(-v, 0.2);
      const t = Math.min(3, Math.sqrt(DOME / depth) * 0.5);
      let nx = gx * t, ny = gy * t;
      const nl = Math.sqrt(nx * nx + ny * ny + 1);
      nx /= nl; ny /= nl;
      const nz = 1 / nl;

      const lam = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2];
      let lvl = lam < 0.28 ? 0 : lam < 0.6 ? 1 : 2;

      // rim-light: тонкая кромка на освещённой стороне
      const facing = nx * LIGHT[0] + ny * LIGHT[1];
      if (depth > 0.9 && depth < 2.1 && facing > 0.3) lvl = 3;

      const up = at(x, y - 1), dn = at(x, y + 1), gj = grp(j);
      // ambient occlusion: затенение под перекрывающей частью
      if (up >= 0 && up > j && grp(up) !== gj) lvl = Math.max(0, lvl - 1);

      const ramp = RAMPS[parts[j].m];
      let c: number[];
      if (at(x - 1, y) < 0 || at(x + 1, y) < 0 || up < 0 || dn < 0) {
        c = INK; // внешний тёмный контур
      } else if (dn >= 0 && dn < j && grp(dn) !== gj) {
        c = ramp[0]; // нижняя кромка верхней части — шов
      } else {
        c = ramp[lvl];
      }
      out[o] = c[0]; out[o + 1] = c[1]; out[o + 2] = c[2]; out[o + 3] = 255;
    }
  }
  return out;
}
