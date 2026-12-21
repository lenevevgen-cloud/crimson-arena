/**
 * 960x640 menu backdrop, 3/4 top-down view — generated, deterministic.
 *
 * Burnt cracked ground in dark tones (#141018 … #2a2432), small stones and
 * debris, soft vignette, faint blue-grey haze, warm ambient tint near the
 * centre-bottom where the campfire is drawn by code. An arc-shaped band around
 * the fire stays visually calm: no cracks, stones or specks there.
 * No pure black: every channel is clamped at or above the floor tone.
 */
import { CORE, hexToRgb, mix, type RGB } from './palette';
import type { Bitmap } from './sprite64';

export const BG_W = 960;
export const BG_H = 640;
/** Where the campfire goes (drawn separately, by code). */
export const FIRE_POS = { x: 480, y: 548 };

const FLOOR = hexToRgb(CORE.floor);
const GROUND_HI = hexToRgb('#2a2432');
const HAZE = hexToRgb('#343c50');
const WARM = hexToRgb('#4d2b20');

const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
const smoothstep = (a: number, b: number, v: number) => {
  const t = clamp01((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};

function hash2(x: number, y: number, seed: number): number {
  let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(seed, 1274126177)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

function vnoise(x: number, y: number, seed: number): number {
  const x0 = Math.floor(x),
    y0 = Math.floor(y);
  const fx = x - x0,
    fy = y - y0;
  const sx = fx * fx * (3 - 2 * fx),
    sy = fy * fy * (3 - 2 * fy);
  const a = hash2(x0, y0, seed),
    b = hash2(x0 + 1, y0, seed),
    c = hash2(x0, y0 + 1, seed),
    d = hash2(x0 + 1, y0 + 1, seed);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

function fbm(x: number, y: number, seed: number, octaves = 4): number {
  let s = 0,
    a = 0.5,
    f = 1,
    n = 0;
  for (let i = 0; i < octaves; i++) {
    s += a * vnoise(x * f, y * f, seed + i * 17);
    n += a;
    a *= 0.5;
    f *= 2;
  }
  return s / n;
}

function mulberry(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * 1 inside the calm arc where character sprites are placed, 0 outside.
 * An elliptical band around the fire, open towards the top of the screen,
 * plus the fire pit itself.
 */
export function calmMask(x: number, y: number): number {
  const dx = (x - FIRE_POS.x) / 1.35;
  const dy = y - FIRE_POS.y;
  const d = Math.hypot(dx, dy);
  const band = smoothstep(84, 112, d) * (1 - smoothstep(222, 252, d)) * (1 - smoothstep(-14, 30, dy));
  const pit = 1 - smoothstep(42, 74, Math.hypot(x - FIRE_POS.x, dy * 1.5));
  return Math.max(band, pit);
}

const BAYER4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];

export function renderBackground(seed = 11): Bitmap {
  const W = BG_W,
    H = BG_H;
  const L = new Float32Array(W * H); // ground lightness 0..1
  const calm = new Float32Array(W * H);
  const persp = new Float32Array(H);
  for (let y = 0; y < H; y++) persp[y] = 0.72 + 0.56 * (y / H);

  // --- ground tone: foreshortened value noise, larger scorched patches
  for (let y = 0; y < H; y++) {
    const s = persp[y];
    for (let x = 0; x < W; x++) {
      const gx = 480 + (x - 480) / s;
      const gy = (y * 1.5) / s;
      const n = fbm(gx * 0.011, gy * 0.011, seed, 4);
      const patch = fbm(gx * 0.0032, gy * 0.0032, seed + 91, 2);
      const grain = vnoise(gx * 0.35, gy * 0.35, seed + 5);
      L[y * W + x] = clamp01(0.62 + (n - 0.5) * 0.46 + (patch - 0.5) * 0.3 + (grain - 0.5) * 0.08);
      calm[y * W + x] = calmMask(x, y);
    }
  }

  // --- crack network: jittered Voronoi plates in ground space
  const C = 104;
  for (let y = 0; y < H; y++) {
    const s = persp[y];
    for (let x = 0; x < W; x++) {
      const i = y * W + x;
      const gx = 480 + (x - 480) / s;
      const gy = (y * 1.5) / s;
      const ci = Math.floor(gx / C),
        cj = Math.floor(gy / C);
      let d1 = 1e9,
        d2 = 1e9,
        b2x = 0,
        b2y = 0;
      for (let dj = -1; dj <= 1; dj++) {
        for (let di = -1; di <= 1; di++) {
          const ii = ci + di,
            jj = cj + dj;
          const px = (ii + 0.5 + (hash2(ii, jj, seed + 3) - 0.5) * 0.84) * C;
          const py = (jj + 0.5 + (hash2(ii, jj, seed + 4) - 0.5) * 0.84) * C;
          const d = Math.hypot(px - gx, py - gy);
          if (d < d1) {
            d2 = d1;
            d1 = d;
          } else if (d < d2) {
            d2 = d;
            b2x = px - gx;
            b2y = py - gy;
          }
        }
      }
      const e = (d2 - d1) / s; // approx. screen px to the plate edge
      // some edges are healed, width varies
      const alive = smoothstep(0.26, 0.48, fbm(gx * 0.0045, gy * 0.0045, seed + 40, 2));
      const width = (0.7 + 1.0 * vnoise(gx * 0.02, gy * 0.02, seed + 41)) * s;
      const detail = 1 - calm[i];
      const crack = (1 - smoothstep(width * 0.45, width, e)) * alive * detail;
      // lit lip on the lower-right side of the crack (light from top-left)
      const facing = (b2x * -0.7 + b2y * -0.7) / (Math.hypot(b2x, b2y) + 1e-6);
      const lip = (1 - smoothstep(width, width + 1.5, e)) * (facing > 0.15 ? 1 : 0) * alive * detail;
      L[i] = clamp01(L[i] * (1 - 0.95 * crack) + 0.14 * lip);
    }
  }

  // --- stones and debris
  const rand = mulberry(seed * 7919 + 13);
  const stamp = (cx: number, cy: number, r: number, kind: number) => {
    const reach = Math.ceil(r * 2.2) + 2;
    const ang = rand() * Math.PI;
    const ca = Math.cos(ang),
      sa = Math.sin(ang);
    const stretch = 1.15 + rand() * 0.5;
    for (let y = Math.floor(cy - reach); y <= cy + reach; y++) {
      for (let x = Math.floor(cx - reach); x <= cx + reach; x++) {
        if (x < 0 || y < 0 || x >= W || y >= H) continue;
        const i = y * W + x;
        const dx = x + 0.5 - cx,
          dy = y + 0.5 - cy;
        const u = (dx * ca + dy * sa) / (r * stretch);
        const v = (-dx * sa + dy * ca) / (r * 0.82);
        const wob = 0.82 + 0.3 * vnoise(x * 0.6 + cx, y * 0.6 + cy, seed + 77);
        const inside = Math.hypot(u, v) < wob;
        // cast shadow, offset to the lower-right
        const sdx = dx - r * 0.55,
          sdy = dy - r * 0.5;
        const su = (sdx * ca + sdy * sa) / (r * stretch);
        const sv = (-sdx * sa + sdy * ca) / (r * 0.82);
        const shadow = Math.hypot(su, sv) < wob && !inside;
        if (inside) {
          const lit = clamp01((-u * 0.62 - v * 0.78) * 0.9 + 0.25);
          L[i] = clamp01(L[i] + (kind === 0 ? 0.26 : 0.18) * (0.3 + lit) - 0.04);
        } else if (shadow) {
          L[i] = clamp01(L[i] - 0.3);
        }
      }
    }
  };
  for (let n = 0; n < 260; n++) {
    const x = rand() * W,
      y = rand() * H;
    if (rand() < calm[Math.floor(y) * W + Math.floor(x)]) continue;
    const r = (1.1 + Math.pow(rand(), 2.4) * 4.2) * persp[Math.floor(y)];
    stamp(x, y, r, rand() < 0.3 ? 0 : 1);
  }
  // tiny specks and pits
  for (let n = 0; n < 1500; n++) {
    const x = Math.floor(rand() * W),
      y = Math.floor(rand() * H);
    const i = y * W + x;
    if (rand() < calm[i]) continue;
    L[i] = clamp01(L[i] + (rand() < 0.55 ? 0.13 : -0.2));
  }

  // --- colour: tone ramp, haze, warm tint, vignette, ordered dither
  const data = new Uint8ClampedArray(W * H * 4);
  const c: RGB = [0, 0, 0];
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x;
      const l = L[i];
      const base = mix(FLOOR, GROUND_HI, l);
      // faint blue-grey atmosphere, denser towards the far (top) edge
      const haze = clamp01(0.05 + 0.13 * (1 - y / H) + 0.08 * (fbm(x * 0.0035, y * 0.0035, seed + 60, 2) - 0.5));
      // warm ambient tint around the fire
      const ddx = x - FIRE_POS.x,
        ddy = (y - FIRE_POS.y) * 1.25;
      const warm = 0.5 * Math.exp(-(ddx * ddx + ddy * ddy) / (2 * 165 * 165));
      // soft vignette
      const r = Math.hypot((x - 480) / 480, (y - 320) / 320);
      const vig = smoothstep(0.52, 1.14, r) * 0.9;
      for (let k = 0; k < 3; k++) {
        let v = base[k] + (HAZE[k] - base[k]) * haze;
        v += (WARM[k] - v) * warm;
        v += (FLOOR[k] - v) * vig;
        // ordered dither, then quantise to steps of 4 so the backdrop keeps a pixel-art palette
        const dither = (BAYER4[(y & 3) * 4 + (x & 3)] / 16 - 0.5) * 4;
        v = Math.round((v + dither) / 4) * 4;
        c[k] = Math.max(FLOOR[k], Math.min(255, v));
      }
      data[i * 4] = c[0];
      data[i * 4 + 1] = c[1];
      data[i * 4 + 2] = c[2];
      data[i * 4 + 3] = 255;
    }
  }
  return { w: W, h: H, data };
}
