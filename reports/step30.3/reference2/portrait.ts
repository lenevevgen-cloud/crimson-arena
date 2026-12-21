/**
 * 192x192 menu portrait — the same character, same silhouette, same equipment
 * as the 64x64 battle sprite, redrawn at 1px resolution.
 *
 * The 64x64 sprite is the single source of truth for the design. This module
 * re-renders each authored part at 3x the grid resolution:
 *   1. contours are reconstructed smoothly (bilinear field of the part mask,
 *      thresholded) so diagonals become 1px steps and corners get chamfered;
 *   2. outlines are recomputed as 1px inner boundaries; authored panel lines
 *      are thinned to 1px (Zhang–Suen);
 *   3. each surface is relit with a small relief model — warm campfire light
 *      from below-left, cool cyan rim from top-right — on 5–6 tone ramps;
 *   4. hand-placed detail strokes (panel lines, rivets, strap points, cloth
 *      folds) and seeded scratches / weave add the texture the 64px grid
 *      cannot hold.
 */
import { composeSprite, PARTS, type Bitmap, type Skin, type Sprite64 } from './sprite64';
import { TONE, mix, type RGB } from './palette';

export const PORTRAIT_SIZE = 192;
const N = PORTRAIT_SIZE;
const S = N / 64;

type Mat = 'steel' | 'orange' | 'gold' | 'cloth' | 'cyan' | 'glow' | 'black';

/** Warm campfire light on steel, and the hot edge where it grazes. */
const WARM_LIGHT = mix(TONE.steelLight, TONE.orangeLight, 0.24);
const WARM_HOT = mix(TONE.orangeLight, TONE.steelLight, 0.25);
const CLOTH_WARM = mix(TONE.clothLight, TONE.orangeLight, 0.3);
const CLOTH_DEEP = mix(TONE.clothShadow, TONE.darkest, 0.35);

/** Index 2 is the base tone of every ramp. */
const RAMP: Record<Mat, RGB[]> = {
  steel: [TONE.steelDeep, TONE.steelShadow, TONE.steel, TONE.steelLight, TONE.steelHi],
  orange: [TONE.orangeShadow, TONE.orangeShadow, TONE.orange, TONE.orangeLight, TONE.orangeLight],
  gold: [TONE.goldShadow, TONE.goldShadow, TONE.gold, TONE.goldLight, TONE.goldLight],
  cloth: [CLOTH_DEEP, TONE.clothShadow, TONE.clothBase, TONE.clothLight, CLOTH_WARM],
  cyan: [TONE.cyan, TONE.cyan, TONE.cyan, TONE.cyan, TONE.cyan],
  glow: [TONE.glowMid, TONE.glowMid, TONE.glowMid, TONE.cyan, TONE.cyan],
  black: [TONE.darkest, TONE.darkest, TONE.darkest, TONE.darkest, TONE.darkest],
};

interface Cell {
  mat: Mat;
  /** authored tone: 0 deep … 2 base … 4 highlight */
  tone: number;
}

function classify(ch: string, skin: Skin): Cell | null {
  const gold = skin === 'premium';
  switch (ch) {
    case 'd':
      return { mat: 'steel', tone: 0 };
    case 's':
      return { mat: 'steel', tone: 1 };
    case 'b':
      return { mat: 'steel', tone: 2 };
    case 'l':
      return { mat: 'steel', tone: 3 };
    case 'h':
    case 'c':
      return { mat: 'steel', tone: 4 };
    case 'k':
      return gold ? { mat: 'black', tone: 2 } : { mat: 'steel', tone: 1 };
    case 'o':
      return { mat: 'orange', tone: 1 };
    case 'O':
      return { mat: 'orange', tone: 2 };
    case 'L':
      return { mat: 'orange', tone: 3 };
    case 't':
      return { mat: gold ? 'gold' : 'orange', tone: 1 };
    case 'T':
      return { mat: gold ? 'gold' : 'orange', tone: 2 };
    case 'u':
      return { mat: gold ? 'gold' : 'orange', tone: 3 };
    case 'g':
      return { mat: 'gold', tone: 1 };
    case 'G':
      return { mat: 'gold', tone: 2 };
    case 'Y':
      return { mat: 'gold', tone: 3 };
    case 'f':
      return { mat: 'cloth', tone: 1 };
    case 'F':
      return { mat: 'cloth', tone: 2 };
    case 'B':
      return { mat: 'cloth', tone: 3 };
    case 'v':
      return { mat: 'cyan', tone: 2 };
    case 'w':
      return { mat: 'glow', tone: 2 };
    default:
      return null;
  }
}

// ---------------------------------------------------------------- utilities

function hash(str: string): number {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Zhang–Suen thinning of a binary image, in place. */
function thin(img: Uint8Array, w: number, h: number): void {
  const toClear = new Int32Array(w * h);
  const at = (x: number, y: number) => (x < 0 || y < 0 || x >= w || y >= h ? 0 : img[y * w + x]);
  let changed = true;
  while (changed) {
    changed = false;
    for (let pass = 0; pass < 2; pass++) {
      let n = 0;
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          if (!img[y * w + x]) continue;
          const p2 = at(x, y - 1),
            p3 = at(x + 1, y - 1),
            p4 = at(x + 1, y),
            p5 = at(x + 1, y + 1),
            p6 = at(x, y + 1),
            p7 = at(x - 1, y + 1),
            p8 = at(x - 1, y),
            p9 = at(x - 1, y - 1);
          const B = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9;
          const A =
            (p2 === 0 && p3 === 1 ? 1 : 0) +
            (p3 === 0 && p4 === 1 ? 1 : 0) +
            (p4 === 0 && p5 === 1 ? 1 : 0) +
            (p5 === 0 && p6 === 1 ? 1 : 0) +
            (p6 === 0 && p7 === 1 ? 1 : 0) +
            (p7 === 0 && p8 === 1 ? 1 : 0) +
            (p8 === 0 && p9 === 1 ? 1 : 0) +
            (p9 === 0 && p2 === 1 ? 1 : 0);
          if (B < 2 || B > 6 || A !== 1) continue;
          if (pass === 0) {
            if (p2 * p4 * p6 !== 0 || p4 * p6 * p8 !== 0) continue;
          } else {
            if (p2 * p4 * p8 !== 0 || p2 * p6 * p8 !== 0) continue;
          }
          toClear[n++] = y * w + x;
        }
      }
      if (n > 0) {
        changed = true;
        for (let i = 0; i < n; i++) img[toClear[i]] = 0;
      }
    }
  }
}

/** Chamfer distance (1 / √2 weights) from every inside pixel to the outside. */
function distanceField(mask: Uint8Array, w: number, h: number): Float32Array {
  const INF = 1e6;
  const d = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) d[i] = mask[i] ? INF : 0;
  const D2 = Math.SQRT2;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      if (!mask[i]) continue;
      let v = d[i];
      if (x > 0) v = Math.min(v, d[i - 1] + 1);
      if (y > 0) {
        v = Math.min(v, d[i - w] + 1);
        if (x > 0) v = Math.min(v, d[i - w - 1] + D2);
        if (x < w - 1) v = Math.min(v, d[i - w + 1] + D2);
      }
      d[i] = v;
    }
  }
  for (let y = h - 1; y >= 0; y--) {
    for (let x = w - 1; x >= 0; x--) {
      const i = y * w + x;
      if (!mask[i]) continue;
      let v = d[i];
      if (x < w - 1) v = Math.min(v, d[i + 1] + 1);
      if (y < h - 1) {
        v = Math.min(v, d[i + w] + 1);
        if (x < w - 1) v = Math.min(v, d[i + w + 1] + D2);
        if (x > 0) v = Math.min(v, d[i + w - 1] + D2);
      }
      d[i] = v;
    }
  }
  return d;
}

// ------------------------------------------------------------------ details

type StrokeKind = 'seam' | 'panel' | 'ridge' | 'rivet' | 'fold' | 'glint' | 'slot';

interface Stroke {
  part: string;
  kind: StrokeKind;
  /** polyline in 192px coordinates */
  pts: [number, number][];
}

/** Hand-placed detail strokes. Coordinates are in the 192x192 grid. */
const STROKES: Stroke[] = [
  // helmet
  { part: 'helmet', kind: 'seam', pts: [[75, 43], [93, 43]] },
  { part: 'helmet', kind: 'panel', pts: [[86, 25], [86, 42]] },
  { part: 'helmet', kind: 'slot', pts: [[78, 49], [83, 49]] },
  { part: 'helmet', kind: 'slot', pts: [[78, 52], [83, 52]] },
  { part: 'helmet', kind: 'slot', pts: [[78, 55], [83, 55]] },
  { part: 'helmet', kind: 'rivet', pts: [[89, 49]] },
  { part: 'helmet', kind: 'rivet', pts: [[89, 54]] },
  { part: 'helmet', kind: 'glint', pts: [[99, 40], [103, 37]] },
  { part: 'helmet', kind: 'slot', pts: [[109, 46], [109, 50]] },
  { part: 'helmetP', kind: 'seam', pts: [[75, 43], [93, 43]] },
  { part: 'helmetP', kind: 'panel', pts: [[86, 25], [86, 42]] },
  { part: 'helmetP', kind: 'slot', pts: [[78, 49], [83, 49]] },
  { part: 'helmetP', kind: 'slot', pts: [[78, 52], [83, 52]] },
  { part: 'helmetP', kind: 'slot', pts: [[78, 55], [83, 55]] },
  { part: 'helmetP', kind: 'rivet', pts: [[89, 49]] },
  { part: 'helmetP', kind: 'rivet', pts: [[89, 54]] },
  { part: 'helmetP', kind: 'glint', pts: [[99, 40], [103, 37]] },
  { part: 'helmetP', kind: 'slot', pts: [[109, 46], [109, 50]] },
  // pauldron + arm
  { part: 'arm', kind: 'seam', pts: [[70, 80], [104, 80]] },
  { part: 'arm', kind: 'panel', pts: [[72, 66], [79, 70], [96, 70], [103, 66]] },
  { part: 'arm', kind: 'rivet', pts: [[72, 76]] },
  { part: 'arm', kind: 'rivet', pts: [[101, 76]] },
  { part: 'arm', kind: 'ridge', pts: [[71, 50], [78, 44], [90, 42]] },
  { part: 'arm', kind: 'panel', pts: [[88, 104], [110, 104]] },
  { part: 'arm', kind: 'panel', pts: [[89, 116], [109, 116]] },
  { part: 'arm', kind: 'rivet', pts: [[91, 110]] },
  { part: 'armP', kind: 'seam', pts: [[70, 80], [104, 80]] },
  { part: 'armP', kind: 'panel', pts: [[72, 66], [79, 70], [96, 70], [103, 66]] },
  { part: 'armP', kind: 'rivet', pts: [[72, 76]] },
  { part: 'armP', kind: 'rivet', pts: [[101, 76]] },
  { part: 'armP', kind: 'ridge', pts: [[71, 50], [78, 44], [90, 42]] },
  { part: 'armP', kind: 'panel', pts: [[88, 104], [110, 104]] },
  { part: 'armP', kind: 'panel', pts: [[89, 116], [109, 116]] },
  { part: 'armP', kind: 'rivet', pts: [[91, 110]] },
  // torso
  { part: 'torso', kind: 'seam', pts: [[105, 70], [119, 70]] },
  { part: 'torso', kind: 'panel', pts: [[64, 129], [116, 129]] },
  { part: 'torso', kind: 'rivet', pts: [[67, 126]] },
  { part: 'torso', kind: 'rivet', pts: [[110, 126]] },
  { part: 'torso', kind: 'rivet', pts: [[67, 133]] },
  { part: 'torso', kind: 'rivet', pts: [[110, 133]] },
  // backpack
  { part: 'backpack', kind: 'seam', pts: [[41, 84], [64, 84]] },
  { part: 'backpack', kind: 'slot', pts: [[43, 74], [47, 74]] },
  { part: 'backpack', kind: 'slot', pts: [[43, 78], [47, 78]] },
  { part: 'backpack', kind: 'rivet', pts: [[44, 88]] },
  { part: 'backpack', kind: 'rivet', pts: [[44, 96]] },
  { part: 'backpack', kind: 'panel', pts: [[42, 100], [64, 100]] },
  // rifle
  { part: 'rifle', kind: 'slot', pts: [[98, 89], [140, 89]] },
  { part: 'rifle', kind: 'panel', pts: [[96, 98], [112, 98]] },
  { part: 'rifle', kind: 'rivet', pts: [[97, 105]] },
  { part: 'rifle', kind: 'rivet', pts: [[139, 105]] },
  { part: 'rifle', kind: 'panel', pts: [[130, 77], [130, 82]] },
  { part: 'rifle', kind: 'slot', pts: [[155, 91], [155, 97]] },
  { part: 'rifle', kind: 'slot', pts: [[158, 91], [158, 97]] },
  { part: 'rifle', kind: 'slot', pts: [[161, 91], [161, 97]] },
  { part: 'rifle', kind: 'slot', pts: [[164, 91], [164, 97]] },
  { part: 'rifle', kind: 'slot', pts: [[148, 102], [152, 102]] },
  { part: 'rifle', kind: 'slot', pts: [[156, 102], [160, 102]] },
  { part: 'rifle', kind: 'slot', pts: [[164, 102], [168, 102]] },
  { part: 'rifle', kind: 'panel', pts: [[127, 115], [142, 115]] },
  { part: 'rifleP', kind: 'slot', pts: [[98, 89], [140, 89]] },
  { part: 'rifleP', kind: 'panel', pts: [[96, 98], [112, 98]] },
  { part: 'rifleP', kind: 'rivet', pts: [[97, 105]] },
  { part: 'rifleP', kind: 'rivet', pts: [[139, 105]] },
  { part: 'rifleP', kind: 'panel', pts: [[130, 77], [130, 82]] },
  { part: 'rifleP', kind: 'slot', pts: [[155, 91], [155, 97]] },
  { part: 'rifleP', kind: 'slot', pts: [[158, 91], [158, 97]] },
  { part: 'rifleP', kind: 'slot', pts: [[161, 91], [161, 97]] },
  { part: 'rifleP', kind: 'slot', pts: [[164, 91], [164, 97]] },
  { part: 'rifleP', kind: 'slot', pts: [[148, 102], [152, 102]] },
  { part: 'rifleP', kind: 'slot', pts: [[156, 102], [160, 102]] },
  { part: 'rifleP', kind: 'slot', pts: [[164, 102], [168, 102]] },
  { part: 'rifleP', kind: 'panel', pts: [[127, 115], [142, 115]] },
  // near leg
  { part: 'nearLeg', kind: 'seam', pts: [[92, 141], [127, 141]] },
  { part: 'nearLeg', kind: 'panel', pts: [[93, 146], [126, 146]] },
  { part: 'nearLeg', kind: 'panel', pts: [[93, 150], [126, 150]] },
  { part: 'nearLeg', kind: 'slot', pts: [[104, 147], [108, 147]] },
  { part: 'nearLeg', kind: 'slot', pts: [[104, 149], [108, 149]] },
  { part: 'nearLeg', kind: 'panel', pts: [[100, 156], [130, 156]] },
  { part: 'nearLeg', kind: 'rivet', pts: [[102, 160]] },
  { part: 'nearLeg', kind: 'panel', pts: [[112, 166], [112, 173]] },
  { part: 'nearLeg', kind: 'seam', pts: [[97, 184], [136, 184]] },
  { part: 'nearLeg', kind: 'panel', pts: [[126, 176], [126, 183]] },
  // far leg
  { part: 'farLeg', kind: 'panel', pts: [[56, 158], [72, 158]] },
  { part: 'farLeg', kind: 'panel', pts: [[45, 184], [74, 184]] },
  { part: 'farLeg', kind: 'panel', pts: [[47, 168], [60, 168]] },
  // cape + sash folds
  { part: 'cape', kind: 'fold', pts: [[20, 96], [22, 112], [19, 126], [21, 136]] },
  { part: 'cape', kind: 'fold', pts: [[31, 104], [33, 118], [30, 132]] },
  { part: 'cape', kind: 'fold', pts: [[13, 118], [15, 130], [13, 137]] },
  { part: 'sash', kind: 'fold', pts: [[52, 126], [54, 136], [51, 146]] },
  { part: 'sash', kind: 'fold', pts: [[43, 138], [45, 148]] },
];

// ----------------------------------------------------------------- renderer

interface Layer {
  mask: Uint8Array;
  rgba: Uint8ClampedArray;
}

const LIGHT = (() => {
  const v: RGB = [-0.6, 0.65, 0.47];
  const l = Math.hypot(v[0], v[1], v[2]);
  return [v[0] / l, v[1] / l, v[2] / l] as const;
})();
const RIM_DIR: [number, number] = [0.679, -0.735]; // top-right
const FLAT = LIGHT[2];
const RELIEF_R = 14;

function renderPart(sprite: Sprite64, pi: number, skin: Skin, name: string): Layer {
  const G = sprite.size;
  // --- 64px source fields for this part
  const mask64 = new Uint8Array(G * G);
  const line64 = new Uint8Array(G * G);
  const cells: (Cell | null)[] = new Array(G * G).fill(null);
  for (let y = 0; y < G; y++) {
    for (let x = 0; x < G; x++) {
      const i = y * G + x;
      if (sprite.part[i] !== pi) continue;
      mask64[i] = 1;
      const ch = sprite.chars[y][x];
      if (ch === '#') {
        // boundary cells (touching outside the part) are handled by the 1px inner outline
        const outside = (xx: number, yy: number) =>
          xx < 0 || yy < 0 || xx >= G || yy >= G || sprite.part[yy * G + xx] !== pi;
        if (!(outside(x - 1, y) || outside(x + 1, y) || outside(x, y - 1) || outside(x, y + 1))) {
          line64[i] = 1;
        }
      } else {
        cells[i] = classify(ch, skin);
      }
    }
  }

  // --- 192px reconstruction
  const P = new Uint8Array(N * N);
  const Lz = new Uint8Array(N * N);
  const mat = new Int8Array(N * N).fill(-1);
  const tone = new Float32Array(N * N);
  const MATS: Mat[] = ['steel', 'orange', 'gold', 'cloth', 'cyan', 'glow', 'black'];
  const matIndex = (m: Mat) => MATS.indexOf(m);
  const wAcc = new Float32Array(MATS.length);
  const tAcc = new Float32Array(MATS.length);

  for (let Y = 0; Y < N; Y++) {
    for (let X = 0; X < N; X++) {
      const sx = (X + 0.5) / S - 0.5;
      const sy = (Y + 0.5) / S - 0.5;
      const x0 = Math.floor(sx),
        y0 = Math.floor(sy);
      const fx = sx - x0,
        fy = sy - y0;
      let m = 0,
        ln = 0;
      wAcc.fill(0);
      tAcc.fill(0);
      for (let k = 0; k < 4; k++) {
        const x = x0 + (k & 1),
          y = y0 + (k >> 1);
        if (x < 0 || y < 0 || x >= G || y >= G) continue;
        const w = (k & 1 ? fx : 1 - fx) * (k >> 1 ? fy : 1 - fy);
        if (w <= 0) continue;
        const i = y * G + x;
        if (!mask64[i]) continue;
        m += w;
        if (line64[i]) ln += w;
        const c = cells[i];
        if (c) {
          const mi = matIndex(c.mat);
          wAcc[mi] += w;
          tAcc[mi] += w * c.tone;
        }
      }
      const o = Y * N + X;
      if (m < 0.5) continue;
      P[o] = 1;
      if (ln > 0.5) Lz[o] = 1;
      let best = -1,
        bestW = 0.04;
      for (let k = 0; k < MATS.length; k++) {
        if (wAcc[k] > bestW) {
          bestW = wAcc[k];
          best = k;
        }
      }
      if (best >= 0) {
        mat[o] = best;
        tone[o] = tAcc[best] / wAcc[best];
      }
    }
  }

  // --- 1px inner outline
  const outline = new Uint8Array(N * N);
  const inP = (x: number, y: number) => x >= 0 && y >= 0 && x < N && y < N && P[y * N + x] === 1;
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const o = y * N + x;
      if (!P[o]) continue;
      if (!inP(x - 1, y) || !inP(x + 1, y) || !inP(x, y - 1) || !inP(x, y + 1)) outline[o] = 1;
      else if (Lz[o]) Lz[o] = 1;
    }
  }
  for (let o = 0; o < N * N; o++) if (outline[o]) Lz[o] = 0;
  thin(Lz, N, N);
  for (let o = 0; o < N * N; o++) if (Lz[o]) outline[o] = 1;

  // --- fill pixels the line zones left without a material (nearest fill wins)
  let pending: number[] = [];
  for (let o = 0; o < N * N; o++) if (P[o] && !outline[o] && mat[o] < 0) pending.push(o);
  let guard = 0;
  while (pending.length && guard++ < 8) {
    const next: number[] = [];
    for (const o of pending) {
      const x = o % N,
        y = (o / N) | 0;
      for (const [dx, dy] of [
        [1, 0],
        [-1, 0],
        [0, 1],
        [0, -1],
      ]) {
        const xx = x + dx,
          yy = y + dy;
        if (!inP(xx, yy)) continue;
        const q = yy * N + xx;
        if (mat[q] >= 0 && !outline[q]) {
          mat[o] = mat[q];
          tone[o] = tone[q];
          break;
        }
      }
      if (mat[o] < 0) next.push(o);
    }
    pending = next;
  }

  // --- relief lighting
  const dist = distanceField(P, N, N);
  const hgt = new Float32Array(N * N);
  for (let o = 0; o < N * N; o++) {
    if (!P[o]) continue;
    const t = Math.min(dist[o] / RELIEF_R, 1);
    // height in pixels: a rounded edge of radius RELIEF_R, flat in the middle
    hgt[o] = RELIEF_R * Math.sqrt(1 - (1 - t) * (1 - t));
  }
  const blur = new Float32Array(N * N);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      let s = 0,
        n = 0;
      for (let dy = -1; dy <= 1; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          const xx = x + dx,
            yy = y + dy;
          if (xx < 0 || yy < 0 || xx >= N || yy >= N) continue;
          s += hgt[yy * N + xx];
          n++;
        }
      }
      blur[y * N + x] = s / n;
    }
  }
  const hAt = (x: number, y: number) => (x < 0 || y < 0 || x >= N || y >= N ? 0 : blur[y * N + x]);

  const idx = new Int8Array(N * N).fill(-1);
  const warm = new Float32Array(N * N);
  const rim = new Uint8Array(N * N);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const o = y * N + x;
      if (!P[o] || outline[o] || mat[o] < 0) continue;
      const gx = (hAt(x + 1, y) - hAt(x - 1, y)) / 2;
      const gy = (hAt(x, y + 1) - hAt(x, y - 1)) / 2;
      const m = Math.hypot(gx, gy);
      let I = FLAT;
      let ox = 0,
        oy = 0;
      if (m > 1e-4) {
        ox = -gx / m;
        oy = -gy / m;
        I = (ox * m * LIGHT[0] + oy * m * LIGHT[1] + LIGHT[2]) / Math.sqrt(1 + m * m);
      }
      const base = 2 + (tone[o] - 2) * 0.55;
      const lit = base + (I - FLAT) * 3.0;
      idx[o] = Math.max(0, Math.min(4, Math.round(lit)));
      warm[o] = I;
      if (dist[o] <= 2.2 && ox * RIM_DIR[0] + oy * RIM_DIR[1] > 0.35) rim[o] = 1;
    }
  }

  // --- hand-placed strokes
  const forced = new Int8Array(N * N).fill(-1); // fixed tone index
  const hot = new Uint8Array(N * N);
  const paint = (x: number, y: number, kind: StrokeKind) => {
    if (x < 0 || y < 0 || x >= N || y >= N) return;
    const o = y * N + x;
    if (!P[o] || outline[o] || mat[o] < 0) return;
    const cur = idx[o];
    switch (kind) {
      case 'seam':
        forced[o] = -2; // darkest
        break;
      case 'panel':
      case 'slot':
        forced[o] = Math.max(0, cur - 2);
        break;
      case 'fold':
        forced[o] = Math.max(0, cur - 1);
        break;
      case 'ridge':
      case 'glint':
        forced[o] = Math.min(4, cur + 1);
        break;
      case 'rivet':
        forced[o] = 4;
        hot[o] = 1;
        break;
    }
  };
  for (const st of STROKES) {
    if (st.part !== name) continue;
    if (st.kind === 'rivet') {
      for (const [x, y] of st.pts) {
        paint(x, y, 'rivet');
        // shadow under the rivet head
        const o = (y + 1) * N + x + 1;
        if (y + 1 < N && x + 1 < N && P[o] && !outline[o] && mat[o] >= 0 && forced[o] < 0) {
          forced[o] = Math.max(0, idx[o] - 2);
        }
      }
      continue;
    }
    for (let i = 0; i + 1 < st.pts.length; i++) {
      let [x, y] = st.pts[i];
      const [x1, y1] = st.pts[i + 1];
      const dx = Math.abs(x1 - x),
        dy = Math.abs(y1 - y);
      const sx = x < x1 ? 1 : -1,
        sy = y < y1 ? 1 : -1;
      let err = dx - dy;
      for (;;) {
        paint(x, y, st.kind);
        if (x === x1 && y === y1) break;
        const e2 = 2 * err;
        if (e2 > -dy) {
          err -= dy;
          x += sx;
        }
        if (e2 < dx) {
          err += dx;
          y += sy;
        }
      }
    }
  }

  // --- seeded scratches on steel: a light groove with a dark lip underneath
  const rand = rng(hash(name) ^ (skin === 'premium' ? 0x9e3779b9 : 0));
  for (let n = 0; n < 16; n++) {
    const x = 4 + Math.floor(rand() * (N - 8));
    const y = 4 + Math.floor(rand() * (N - 8));
    const o = y * N + x;
    if (!P[o] || outline[o] || mat[o] !== 0 || forced[o] !== -1) continue;
    if (idx[o] < 2 || idx[o] > 3 || dist[o] < 5) continue;
    const len = 3 + Math.floor(rand() * 4);
    const slope = rand() < 0.7 ? -1 : 1;
    for (let k = 0; k < len; k++) {
      const xx = x + k,
        yy = y + slope * (k >> 1);
      if (xx >= N || yy < 0 || yy >= N) break;
      const q = yy * N + xx;
      if (!P[q] || outline[q] || mat[q] !== 0 || forced[q] !== -1 || dist[q] < 4) break;
      forced[q] = Math.min(4, idx[q] + 1);
      if (yy + 1 < N) {
        const r = q + N;
        if (P[r] && !outline[r] && mat[r] === 0 && forced[r] === -1) forced[r] = Math.max(0, idx[r] - 1);
      }
    }
  }

  // --- compose colours
  const rgba = new Uint8ClampedArray(N * N * 4);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const o = y * N + x;
      if (!P[o]) continue;
      let c: RGB;
      if (outline[o] || mat[o] < 0) {
        c = TONE.darkest;
      } else {
        const m = MATS[mat[o]];
        let i = forced[o] === -2 ? 0 : forced[o] >= 0 ? forced[o] : idx[o];
        if (m === 'steel') {
          i = forced[o] === -2 ? 0 : i;
          c = RAMP.steel[i];
          if (forced[o] === -1 && i >= 3 && warm[o] > 0.72 && dist[o] <= 8) c = WARM_LIGHT;
          if (forced[o] === -1 && warm[o] > 0.9 && dist[o] <= 3.2) c = WARM_HOT;
          if (hot[o]) c = TONE.steelHi;
        } else if (m === 'black') {
          c = TONE.darkest;
          if (forced[o] === -1 && warm[o] > 0.8 && dist[o] <= 3) c = TONE.steelShadow;
        } else {
          c = RAMP[m][i];
          if (m === 'cloth') {
            // twill weave: every 4th diagonal thread sits half a tone darker
            const w = (x + y) & 3;
            if (forced[o] === -1 && w === 0 && i > 0) c = mix(c, RAMP.cloth[i - 1], 0.5);
          }
        }
        if (rim[o] && forced[o] === -1) c = TONE.cyan;
      }
      rgba[o * 4] = c[0];
      rgba[o * 4 + 1] = c[1];
      rgba[o * 4 + 2] = c[2];
      rgba[o * 4 + 3] = 255;
    }
  }
  return { mask: P, rgba };
}

const cache = new Map<Skin, Bitmap>();

/** Render the 192x192 portrait for a skin. Deterministic; the result is cached. */
export function renderPortrait(skin: Skin): Bitmap {
  const hit = cache.get(skin);
  if (hit) return hit;
  const out = renderPortraitUncached(skin);
  cache.set(skin, out);
  return out;
}

function renderPortraitUncached(skin: Skin): Bitmap {
  const sprite = composeSprite(skin);
  const out = new Uint8ClampedArray(N * N * 4);
  PARTS.forEach((part, pi) => {
    if (part.skin !== 'both' && part.skin !== skin) return;
    const layer = renderPart(sprite, pi, skin, part.name);
    for (let o = 0; o < N * N; o++) {
      if (!layer.mask[o]) continue;
      out[o * 4] = layer.rgba[o * 4];
      out[o * 4 + 1] = layer.rgba[o * 4 + 1];
      out[o * 4 + 2] = layer.rgba[o * 4 + 2];
      out[o * 4 + 3] = 255;
    }
  });
  return { w: N, h: N, data: out };
}
