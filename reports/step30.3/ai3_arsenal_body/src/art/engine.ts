// Deterministic indexed-color pixel art engine.
// Alpha is strictly binary (transparent or opaque), 1px crisp outlines, exact hex palette.

export const PALETTE_HEX = {
  INK: '#1c1f2e',
  SD: '#4a5b8c',
  SL: '#6b7fb0',
  OD: '#e2653f',
  OL: '#f2a25c',
  CY: '#9fd8f0',
  G: '#d4a437',
} as const;

// Index table (0 = transparent). Never emit any other color for characters.
export const C = {
  T: 0,
  INK: 1, // #1c1f2e darkest tone / outlines
  SD: 2, // #4a5b8c steel-blue base/shadow
  SL: 3, // #6b7fb0 steel-blue light
  OD: 4, // #e2653f warm orange base
  OL: 5, // #f2a25c warm orange highlight
  CY: 6, // #9fd8f0 cool cyan rim / glow
  G: 7, // #d4a437 premium gold
} as const;

export const INDEX_HEX: readonly string[] = [
  '',
  PALETTE_HEX.INK,
  PALETTE_HEX.SD,
  PALETTE_HEX.SL,
  PALETTE_HEX.OD,
  PALETTE_HEX.OL,
  PALETTE_HEX.CY,
  PALETTE_HEX.G,
];

export type Pt = [number, number];

export function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export class Painter {
  W: number;
  H: number;
  S: number;
  buf: Uint8Array;
  mask: Uint8Array | null = null;
  dist: Int16Array | null = null;
  minDist = 0;

  constructor(W: number, H: number, S: number, buf: Uint8Array) {
    this.W = W;
    this.H = H;
    this.S = S;
    this.buf = buf;
  }

  protected ok(px: number, py: number): boolean {
    if (px < 0 || py < 0 || px >= this.W || py >= this.H) return false;
    const i = py * this.W + px;
    if (this.mask && !this.mask[i]) return false;
    if (this.dist && this.dist[i] < this.minDist) return false;
    return true;
  }

  px(x: number, y: number, c: number) {
    const px = Math.round(x);
    const py = Math.round(y);
    if (this.ok(px, py)) this.buf[py * this.W + px] = c;
  }

  // Raw pixel square
  rawRect(x: number, y: number, w: number, h: number, c: number) {
    for (let yy = Math.round(y); yy < Math.round(y + h); yy++) {
      for (let xx = Math.round(x); xx < Math.round(x + w); xx++) {
        if (this.ok(xx, yy)) this.buf[yy * this.W + xx] = c;
      }
    }
  }

  // Design-unit rectangle (0..64 space). Covers [x*S, (x+w)*S)
  rect(x: number, y: number, w: number, h: number, c: number) {
    const x0 = Math.round(x * this.S);
    const y0 = Math.round(y * this.S);
    const x1 = Math.round((x + w) * this.S) - 1;
    const y1 = Math.round((y + h) * this.S) - 1;
    for (let yy = y0; yy <= y1; yy++) {
      for (let xx = x0; xx <= x1; xx++) {
        if (this.ok(xx, yy)) this.buf[yy * this.W + xx] = c;
      }
    }
  }

  poly(pts: Pt[], c: number) {
    let minY = Infinity;
    let maxY = -Infinity;
    for (const p of pts) {
      if (p[1] < minY) minY = p[1];
      if (p[1] > maxY) maxY = p[1];
    }
    const S = this.S;
    const pyStart = Math.max(0, Math.floor(minY * S - 0.5));
    const pyEnd = Math.min(this.H - 1, Math.ceil(maxY * S));
    for (let py = pyStart; py <= pyEnd; py++) {
      const yc = (py + 0.5) / S;
      const xs: number[] = [];
      for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
        const xi = pts[i][0];
        const yi = pts[i][1];
        const xj = pts[j][0];
        const yj = pts[j][1];
        if ((yi > yc) !== (yj > yc)) {
          xs.push(xi + ((yc - yi) * (xj - xi)) / (yj - yi));
        }
      }
      xs.sort((a, b) => a - b);
      for (let k = 0; k + 1 < xs.length; k += 2) {
        const x0 = Math.max(0, Math.ceil(xs[k] * S - 0.5));
        const x1 = Math.min(this.W - 1, Math.ceil(xs[k + 1] * S - 0.5) - 1);
        for (let px = x0; px <= x1; px++) this.putRaw(px, py, c);
      }
    }
  }

  protected putRaw(px: number, py: number, c: number) {
    if (this.ok(px, py)) this.buf[py * this.W + px] = c;
  }

  ellipse(cx: number, cy: number, rx: number, ry: number, c: number) {
    const S = this.S;
    const px0 = Math.max(0, Math.floor((cx - rx) * S));
    const px1 = Math.min(this.W - 1, Math.ceil((cx + rx) * S));
    const py0 = Math.max(0, Math.floor((cy - ry) * S));
    const py1 = Math.min(this.H - 1, Math.ceil((cy + ry) * S));
    for (let py = py0; py <= py1; py++) {
      const yc = (py + 0.5) / S;
      for (let px = px0; px <= px1; px++) {
        const xc = (px + 0.5) / S;
        const dx = (xc - cx) / rx;
        const dy = (yc - cy) / ry;
        if (dx * dx + dy * dy <= 1) this.putRaw(px, py, c);
      }
    }
  }

  disc(cx: number, cy: number, r: number, c: number) {
    this.ellipse(cx, cy, r, r, c);
  }

  // Thick capsule line in design units
  line(x0: number, y0: number, x1: number, y1: number, w: number, c: number) {
    const S = this.S;
    const r = w / 2;
    const px0 = Math.max(0, Math.floor((Math.min(x0, x1) - r - 0.5) * S));
    const px1 = Math.min(this.W - 1, Math.ceil((Math.max(x0, x1) + r + 0.5) * S));
    const py0 = Math.max(0, Math.floor((Math.min(y0, y1) - r - 0.5) * S));
    const py1 = Math.min(this.H - 1, Math.ceil((Math.max(y0, y1) + r + 0.5) * S));
    const dx = x1 - x0;
    const dy = y1 - y0;
    const len2 = dx * dx + dy * dy || 1;
    for (let py = py0; py <= py1; py++) {
      const yc = (py + 0.5) / S;
      for (let px = px0; px <= px1; px++) {
        const xc = (px + 0.5) / S;
        let t = ((xc - x0) * dx + (yc - y0) * dy) / len2;
        t = Math.max(0, Math.min(1, t));
        const ex = x0 + t * dx - xc;
        const ey = y0 + t * dy - yc;
        if (ex * ex + ey * ey <= r * r) this.putRaw(px, py, c);
      }
    }
  }

  // 1px crisp Bresenham line on the current grid (raw pixels between scaled design points)
  dline(x0: number, y0: number, x1: number, y1: number, c: number) {
    const S = this.S;
    this.rawLine(Math.round(x0 * S), Math.round(y0 * S), Math.round(x1 * S), Math.round(y1 * S), c);
  }

  // True 1px raw pixel line (great for 192-grid panel lines / scratches)
  rawLine(x0: number, y0: number, x1: number, y1: number, c: number) {
    let x = Math.round(x0);
    let y = Math.round(y0);
    const xe = Math.round(x1);
    const ye = Math.round(y1);
    const dx = Math.abs(xe - x);
    const sx = x < xe ? 1 : -1;
    const dy = -Math.abs(ye - y);
    const sy = y < ye ? 1 : -1;
    let err = dx + dy;
    let guard = 0;
    while (guard++ < 2000) {
      this.putRaw(x, y, c);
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

  // Thin outlined band (straps, cables, rails) drawn directly
  strap(x0: number, y0: number, x1: number, y1: number, w: number, fill: number, border = C.INK) {
    this.line(x0, y0, x1, y1, w + 1.5, border);
    this.line(x0, y0, x1, y1, w, fill);
  }

  // Find interior points of a solid region (for rivets/scratches) — deterministic scan
  interiorSample(count: number, seed: number, targetBuf?: Uint8Array): Pt[] {
    // Returns design coords of deep-interior pixels chosen deterministically
    const pts: Pt[] = [];
    const S = this.S;
    let s = seed >>> 0 || 1234567;
    const rand = () => {
      s ^= s << 13;
      s ^= s >>> 17;
      s ^= s << 5;
      return ((s >>> 0) % 100000) / 100000;
    };
    for (let tries = 0; tries < 800 && pts.length < count; tries++) {
      const px = Math.floor(rand() * this.W);
      const py = Math.floor(rand() * this.H);
      const i = py * this.W + px;
      const b = targetBuf || this.buf;
      if (b[i] === 0) continue;
      if (this.mask && !this.mask[i]) continue;
      if (this.dist && this.dist[i] < (S === 1 ? 2 : 6)) continue;
      let clash = false;
      for (const p of pts) {
        const dx = p[0] - (px + 0.5) / S;
        const dy = p[1] - (py + 0.5) / S;
        if (dx * dx + dy * dy < (S === 1 ? 14 : 22)) {
          clash = true;
          break;
        }
      }
      if (!clash) pts.push([px / S, py / S]);
    }
    return pts;
  }
}

function maxYFromSolid(solid: Uint8Array, W: number, H: number): number {
  for (let y = H - 1; y >= 0; y--) {
    for (let x = 0; x < W; x++) if (solid[y * W + x]) return y;
  }
  return 0;
}

export type MaterialKind = 'steel' | 'steelDark' | 'orange' | 'suit' | 'visor' | 'gold' | 'plain';

export interface MaterialOpts {
  kind: MaterialKind;
  rim?: boolean; // allow cyan rim light (default true for steel, false for suit)
  weave?: boolean; // fabric weave texture
}

export interface PartConfig {
  mat: MaterialOpts;
  draw: (p: Painter) => void; // geometry in design coords (0..64); base fills use C.SD for steel/suit, C.OD for orange
  details?: (p: Painter, lineP: Painter) => void; // p: interior shapes; lineP: masked 1px lines with interior margin
}

// BFS 4-connected distance from each solid pixel to nearest non-solid pixel (in raw px)
export function computeEdgeDist(solid: Uint8Array, W: number, H: number): Int16Array {
  const dist = new Int16Array(W * H).fill(-1);
  const queue = new Int32Array(W * H);
  let head = 0;
  let tail = 0;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x;
      if (!solid[i]) continue;
      if (
        x === 0 ||
        y === 0 ||
        x === W - 1 ||
        y === H - 1 ||
        !solid[i - 1] ||
        !solid[i + 1] ||
        !solid[i - W] ||
        !solid[i + W]
      ) {
        dist[i] = 1;
        queue[tail++] = i;
      }
    }
  }
  while (head < tail) {
    const i = queue[head++];
    const d = dist[i] + 1;
    const x = i % W;
    const y = (i - x) / W;
    if (x > 0 && solid[i - 1] && dist[i - 1] < 0) {
      dist[i - 1] = d;
      queue[tail++] = i - 1;
    }
    if (x < W - 1 && solid[i + 1] && dist[i + 1] < 0) {
      dist[i + 1] = d;
      queue[tail++] = i + 1;
    }
    if (y > 0 && solid[i - W] && dist[i - W] < 0) {
      dist[i - W] = d;
      queue[tail++] = i - W;
    }
    if (y < H - 1 && solid[i + W] && dist[i + W] < 0) {
      dist[i + W] = d;
      queue[tail++] = i + W;
    }
  }
  for (let i = 0; i < dist.length; i++) if (dist[i] < 0) dist[i] = 0;
  return dist;
}

function directionalDepth(
  x: number,
  y: number,
  ux: number,
  uy: number,
  solid: Uint8Array,
  W: number,
  H: number,
  maxR: number
): number {
  for (let k = 1; k <= maxR; k++) {
    const sx = Math.round(x + ux * k);
    const sy = Math.round(y + uy * k);
    if (sx < 0 || sy < 0 || sx >= W || sy >= H || !solid[sy * W + sx]) return k;
  }
  return maxR + 10;
}

function shadeLayer(
  tmp: Uint8Array,
  solid: Uint8Array,
  dist: Int16Array,
  W: number,
  H: number,
  S: number,
  mat: MaterialOpts,
  portrait: boolean
) {
  const { kind, rim } = mat;
  let minX = W;
  let maxX = 0;
  let minY = H;
  let maxY = 0;
  for (let i = 0; i < tmp.length; i++) {
    if (!tmp[i]) continue;
    const x = i % W;
    const y = (i - x) / W;
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  }
  const allowRim = rim !== undefined ? rim : kind === 'steel';

  // Material-specific shading restricted to pixels painted with that material's base index.
  const baseIdx =
    kind === 'orange' ? C.OD : kind === 'gold' ? C.G : kind === 'visor' ? C.CY : C.SD;

  for (let py = minY; py <= maxY; py++) {
    for (let px = minX; px <= maxX; px++) {
      const i = py * W + px;
      if (tmp[i] !== baseIdx) continue;

      if (kind === 'visor') {
        // Visor stays pure cyan (glow) with subtle inner lower bevel on non-premium via SL only on lower row if desired
        tmp[i] = C.CY;
        continue;
      }

      if (kind === 'plain') continue;

      if (!portrait) {
        // Battle: main light from top-left, 1px cool cyan rim on upper edges, 3–4 tones/surface
        if (kind === 'orange') {
          const dl = directionalDepth(px, py, -0.82, -0.57, solid, W, H, 3 * S);
          if (dl <= S) tmp[i] = C.OL;
          continue;
        }
        if (kind === 'gold') {
          const dl = directionalDepth(px, py, -0.82, -0.57, solid, W, H, 3 * S);
          const ds = directionalDepth(px, py, 0.6, 0.8, solid, W, H, 3 * S);
          if (dl <= S) tmp[i] = C.OL;
          else if (ds <= S) tmp[i] = C.OD;
          continue;
        }
        // steel, steelDark, suit
        if (kind === 'suit') {
          const dl = directionalDepth(px, py, -0.8, -0.6, solid, W, H, 3 * S);
          if (dl <= S) tmp[i] = C.SL;
          if (allowRim) {
            const dr = directionalDepth(px, py, 0.15, -0.99, solid, W, H, S);
            if (dr <= 1) tmp[i] = C.CY;
          }
          continue;
        }
        const dl = directionalDepth(px, py, -0.8, -0.6, solid, W, H, 3 * S);
        const lightW = kind === 'steelDark' ? 0.7 * S : 1.4 * S;
        if (dl <= lightW) tmp[i] = C.SL;
        if (allowRim) {
          const dr = directionalDepth(px, py, 0.18, -0.98, solid, W, H, S);
          if (dr <= 1) tmp[i] = C.CY;
        }
      } else {
        // Portrait 192x192: warm campfire from below-left (-0.8, +0.6), cool cyan rim top-right (+0.5, -0.87)
        // 5–6 tones on steel: INK (outline/seams), SD (shadow), SL (mid steel), OD (fire bounce), OL (fire kiss), CY (cyan rim)
        if (kind === 'orange') {
          const df = directionalDepth(px, py, -0.52, 0.85, solid, W, H, 14);
          if (df <= 5) tmp[i] = C.OL;
          if (allowRim) {
            const dr = directionalDepth(px, py, 0.62, -0.78, solid, W, H, 4);
            if (dr <= 2) tmp[i] = C.CY;
          }
          continue;
        }
        if (kind === 'gold') {
          const df = directionalDepth(px, py, -0.8, 0.6, solid, W, H, 16);
          const ds = directionalDepth(px, py, 0.8, -0.3, solid, W, H, 16);
          if (df <= 5 || ds <= 3) tmp[i] = C.OL;
          continue;
        }
        if (kind === 'suit') {
          // Dark blue-grey cloth: warm fire sheen only along lower-left folds, soft SL top-left folds, CY rim
          const dl = directionalDepth(px, py, -0.75, -0.66, solid, W, H, 14);
          if (dl <= 4) tmp[i] = C.SL;
          const df = directionalDepth(px, py, -0.5, 0.86, solid, W, H, 18);
          if (df <= 6) tmp[i] = C.OD;
          if (allowRim) {
            const dr = directionalDepth(px, py, 0.62, -0.78, solid, W, H, 6);
            if (dr <= 2) tmp[i] = C.CY;
          }
          // Subtle weave thread ticks (1px, sparse, interior only — never turns cloth into mesh)
          if (tmp[i] === C.SD && dist[i] > 4 && px % 4 === 0 && py % 7 === 0) {
            tmp[i] = C.INK;
          }
          continue;
        }
        // steel & steelDark — 5–6 tones: SD shadow band, SL mid body, OD fire bounce, OL fire kiss, CY cyan rim, INK seams
        tmp[i] = C.SL;
        // Cool shadow inner band on right/lower-right planes (away from campfire)
        const ds = directionalDepth(px, py, 0.85, 0.52, solid, W, H, 24);
        const shW = kind === 'steelDark' ? 10 : 12;
        if (ds <= shW) tmp[i] = C.SD;
        // Warm campfire from below-left: subtle bounce + crisp hot edge (keeps armor steel-blue!)
        const df = directionalDepth(px, py, -0.52, 0.85, solid, W, H, 20);
        const bounceW = kind === 'steelDark' ? 5 : 7;
        if (df <= bounceW) tmp[i] = C.OD;
        if (df <= 2) tmp[i] = C.OL;
        // Cool cyan rim from top-right with a thin darker steel step just inside it
        const dr = directionalDepth(px, py, 0.62, -0.78, solid, W, H, 16);
        if (allowRim) {
          if (dr <= 8 && dr > 2) tmp[i] = C.SD;
          if (dr <= 2) tmp[i] = C.CY;
        }
      }
    }
  }
}

export class PixelGrid extends Painter {
  mode: 'battle' | 'portrait';
  premium: boolean;
  shiftX = 0;

  constructor(size: 64 | 192, premium = false) {
    const S = size === 64 ? 1 : 3;
    super(size, size, S, new Uint8Array(size * size));
    this.mode = size === 64 ? 'battle' : 'portrait';
    this.premium = premium;
  }

  // Draw an outlined, shaded rigid part (armor plate, helmet, limb, gun housing...)
  part(cfg: PartConfig) {
    const { W, H, S } = this;
    const tmp = new Uint8Array(W * H);
    const gp = new Painter(W, H, S, tmp);
    cfg.draw(gp);

    const solid = new Uint8Array(W * H);
    for (let i = 0; i < tmp.length; i++) solid[i] = tmp[i] ? 1 : 0;
    const dist = computeEdgeDist(solid, W, H);
    const portrait = this.mode === 'portrait';
    shadeLayer(tmp, solid, dist, W, H, S, cfg.mat, portrait);

    if (cfg.details) {
      const solidMask = new Uint8Array(W * H);
      for (let i = 0; i < tmp.length; i++) solidMask[i] = tmp[i] ? 1 : 0;
      const dp = new Painter(W, H, S, tmp);
      dp.mask = solidMask;
      const lineP = new Painter(W, H, S, tmp);
      lineP.mask = solidMask;
      lineP.dist = dist;
      lineP.minDist = S === 1 ? 1 : 2; // keep 1px lines off the 1px outline
      cfg.details(dp, lineP);
    }

    // Micro-texture on large surfaces for 192 portraits (panel seams, rivets, scratches, cloth folds)
    if (portrait) {
      if (cfg.mat.kind === 'steel' || cfg.mat.kind === 'steelDark') {
        this.autoMicroDetail(tmp, solid, dist, cfg.mat.kind);
      } else if (cfg.mat.kind === 'suit') {
        this.autoClothDetail(tmp, solid, dist);
      }
    }

    // Composite 1px dark outline (only onto main buffer) then opaque interior
    const ring = new Uint8Array(W * H);
    for (let py = 0; py < H; py++) {
      for (let px = 0; px < W; px++) {
        const i = py * W + px;
        if (!tmp[i]) continue;
        for (let dy = -1; dy <= 1; dy++) {
          for (let dx = -1; dx <= 1; dx++) {
            const nx = px + dx;
            const ny = py + dy;
            if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
            const ni = ny * W + nx;
            if (!tmp[ni]) ring[ni] = 1;
          }
        }
      }
    }
    for (let i = 0; i < W * H; i++) {
      if (ring[i]) this.buf[i] = C.INK;
      if (tmp[i]) this.buf[i] = tmp[i];
    }
  }

  private autoMicroDetail(tmp: Uint8Array, solid: Uint8Array, dist: Int16Array, kind: string) {
    const { W, H } = this;
    const mp = new Painter(W, H, this.S, tmp);
    mp.mask = solid;
    mp.dist = dist;
    mp.minDist = 3; // never touch outline or merge with it
    let count = 0;
    let minX = W;
    let minY = H;
    let maxX = 0;
    for (let i = 0; i < tmp.length; i++) {
      if (solid[i]) {
        count++;
        const x = i % W;
        const y = (i - x) / W;
        if (x < minX) minX = x;
        if (y < minY) minY = y;
        if (x > maxX) maxX = x;
      }
    }
    if (count < 150 || maxX - minX < 16) return;
    const seed = ((minX * 73856093) ^ (minY * 19349663) ^ (maxX * 83492791)) >>> 0;

    // 1px panel seam across upper third of larger armor plates (broken cleanly at edges via mask)
    if (kind === 'steel' && count > 320 && maxX - minX >= 24) {
      const seamY = Math.round(minY + (maxYFromSolid(solid, W, H) - minY) * 0.28);
      for (let x = minX; x <= maxX - 6; x++) {
        const i = seamY * W + x;
        if (solid[i] && dist[i] >= 4 && x <= minX + (maxX - minX) * 0.72) {
          tmp[i] = C.INK;
        }
      }
      // 2–3 rivets along the seam (dark head + tiny steel glint)
      for (let r = 0; r < 3; r++) {
        const rx = Math.round(minX + 8 + r * 10);
        const ry = seamY + 4;
        if (rx < maxX - 4 && ry < H && solid[ry * W + rx] && dist[ry * W + rx] >= 4) {
          tmp[ry * W + rx] = C.INK;
          if (solid[(ry - 1) * W + rx]) tmp[(ry - 1) * W + rx] = C.SL;
        }
      }
    }

    // Crisp 1px scratches: exposed metal nick + parallel dark groove (192-grid micro texture)
    const pts = mp.interiorSample(2, seed, solid);
    for (let k = 0; k < pts.length; k++) {
      const rx = Math.round(pts[k][0] * 3);
      const ry = Math.round(pts[k][1] * 3);
      mp.rawLine(rx, ry, rx + 4, ry - 3, C.INK);
      mp.rawLine(rx + 1, ry - 1, rx + 5, ry - 4, C.SL);
      if (k % 2 === 0) mp.rawLine(rx + 3, ry + 2, rx + 7, ry, C.INK);
    }
  }

  private autoClothDetail(tmp: Uint8Array, solid: Uint8Array, dist: Int16Array) {
    const { W, H } = this;
    let count = 0;
    let minY = H;
    let maxY = 0;
    let minX = W;
    for (let i = 0; i < tmp.length; i++) {
      if (solid[i]) {
        count++;
        const x = i % W;
        const y = (i - x) / W;
        if (y < minY) minY = y;
        if (y > maxY) maxY = y;
        if (x < minX) minX = x;
      }
    }
    if (count < 260 || maxY - minY < 24) return;
    // Two long soft fold lines (dark crease + warm/blue lip) drawn with raw 1px lines inside margin
    const mp = new Painter(W, H, this.S, tmp);
    mp.mask = solid;
    mp.dist = dist;
    mp.minDist = 3;
    const fx1 = Math.round(minX + (maxY - minY) * 0.16);
    const len = Math.round((maxY - minY) * 0.42);
    mp.rawLine(fx1, minY + 8, fx1 - 4, minY + 8 + len, C.INK);
    mp.rawLine(fx1 - 2, minY + 8, fx1 - 6, minY + 8 + len, C.SL);
    // Visible fabric weave ticks in shaded lower interior (subtle parallel weave dashes, not checkerboard)
    for (let y = minY + 12; y < maxY - 5; y += 4) {
      for (let x = minX + 4; x < minX + 90; x += 7) {
        const i = y * W + x;
        if (x < W && tmp[i] === C.SD && dist[i] >= 4) {
          mp.rawRect(x, y, 3, 1, C.INK);
        }
      }
    }
  }

  // Draw boot sole row explicitly on bottom row (y = H-1) with #1c1f2e so feet touch bottom edge
  sole(xStartDesign: number, xEndDesign: number) {
    const S = this.S;
    const x0 = Math.max(0, Math.round(xStartDesign * S));
    const x1 = Math.min(this.W - 1, Math.round(xEndDesign * S) - 1);
    for (let x = x0; x <= x1; x++) this.buf[(this.H - 1) * this.W + x] = C.INK;
  }

  // Center character horizontally on integer pixel shift, preserving bottom row and bounds
  centerHorizontally() {
    const { W, H, buf } = this;
    let minX = W;
    let maxX = -1;
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        if (buf[y * W + x]) {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
        }
      }
    }
    if (maxX < 0) return;
    let dx = Math.round(W / 2 - (minX + maxX + 1) / 2);
    dx = Math.max(dx, 1 - minX);
    dx = Math.min(dx, W - 2 - maxX);
    if (dx === 0) return;
    const next = new Uint8Array(W * H);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const sx = x - dx;
        if (sx >= 0 && sx < W) next[y * W + x] = buf[y * W + sx];
      }
    }
    buf.set(next);
    this.shiftX += dx;
  }

  // Convert to RGBA Uint8ClampedArray (exact palette, alpha 0 or 255; silhouette mode optional)
  toRGBA(opts?: { silhouette?: boolean; silhouetteHex?: string }): Uint8ClampedArray {
    const out = new Uint8ClampedArray(this.W * this.H * 4);
    const sil = opts?.silhouetteHex ? hexToRgb(opts.silhouetteHex) : hexToRgb(PALETTE_HEX.CY);
    for (let i = 0; i < this.W * this.H; i++) {
      const c = this.buf[i];
      const o = i * 4;
      if (!c) {
        out[o + 3] = 0;
      } else if (opts?.silhouette) {
        out[o] = sil[0];
        out[o + 1] = sil[1];
        out[o + 2] = sil[2];
        out[o + 3] = 255;
      } else {
        const [r, g, b] = hexToRgb(INDEX_HEX[c]);
        out[o] = r;
        out[o + 1] = g;
        out[o + 2] = b;
        out[o + 3] = 255;
      }
    }
    return out;
  }

  // Pixel audit used in UI and verification
  audit(allowGold: boolean) {
    const { W, H, buf } = this;
    const hist = new Map<string, number>();
    let pureBlack = 0;
    let nonPalette = 0;
    let opaque = 0;
    let minX = W;
    let maxX = -1;
    let maxY = -1;
    const allowed = new Set<string>(
      Object.values(PALETTE_HEX).filter((h) => allowGold || h !== PALETTE_HEX.G)
    );
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const c = buf[y * W + x];
        if (!c) continue;
        opaque++;
        const hex = INDEX_HEX[c].toLowerCase();
        hist.set(hex, (hist.get(hex) || 0) + 1);
        if (hex === '#000000') pureBlack++;
        if (!allowed.has(hex)) nonPalette++;
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (y > maxY) maxY = y;
      }
    }
    // Count outline-colored (INK) pixels adjacent to transparent pixels (outer contour check)
    let outlinePixels = 0;
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        if (buf[y * W + x] !== C.INK) continue;
        let touchesOutside = false;
        const nb = [
          [1, 0],
          [-1, 0],
          [0, 1],
          [0, -1],
        ];
        for (const [dx, dy] of nb) {
          const nx = x + dx;
          const ny = y + dy;
          if (nx < 0 || ny < 0 || nx >= W || ny >= H || buf[ny * W + nx] === 0) {
            touchesOutside = true;
            break;
          }
        }
        if (touchesOutside) outlinePixels++;
      }
    }
    return {
      width: W,
      height: H,
      opaquePixels: opaque,
      pureBlack,
      nonPalette,
      feetAtBottom: maxY === H - 1,
      bboxCenterOffset: opaque ? (minX + maxX + 1) / 2 - W / 2 : 0,
      touchesTop: (() => {
        for (let x = 0; x < W; x++) if (buf[x]) return true;
        return false;
      })(),
      outlinePixels,
      histogram: Array.from(hist.entries())
        .map(([hex, count]) => ({ hex, count }))
        .sort((a, b) => b.count - a.count),
    };
  }
}
