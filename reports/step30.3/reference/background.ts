// 960x640 pixel-art menu backdrop generator (3/4 top-down burnt cracked ground).
// Deterministic, opaque, NO pure black (#000000), calm arc for characters, warm tint below-center for campfire.

export const MENU_BG_W = 960;
export const MENU_BG_H = 640;

// Ground placement parabola along which character feet stand: y = 340 - 48*(1 - u^2), u in [-1..1]
export function arcGroundY(u: number): number {
  return 340 - 48 * (1 - u * u);
}

export function isCalmArc(x: number, y: number): boolean {
  const u = (x - 480) / 280;
  if (u < -1.12 || u > 1.12) return false;
  const gy = arcGroundY(Math.max(-1, Math.min(1, u)));
  // Covers bodies above ground line (-76px) and boots on ground (+13px)
  return y >= gy - 76 && y <= gy + 13;
}

export const CAMPFIRE_ANCHOR = { x: 480, y: 438 };

function inFireCircle(x: number, y: number): boolean {
  const dx = x - CAMPFIRE_ANCHOR.x;
  const dy = (y - CAMPFIRE_ANCHOR.y) * 1.6;
  return dx * dx + dy * dy < 92 * 92;
}

export function isDetailFree(x: number, y: number): boolean {
  return isCalmArc(x, y) || inFireCircle(x, y);
}

export const MENU_SLOTS = [-0.88, -0.36, 0.36, 0.88].map((u) => ({
  x: Math.round(480 + 280 * u),
  y: Math.round(arcGroundY(u)),
}));

const GROUND_STOPS: [number, number, number][] = [
  [20, 16, 24], // #141018
  [26, 22, 33], // #1a1621
  [32, 27, 40], // #201b28
  [38, 32, 45], // #26202d
  [42, 36, 50], // #2a2432
];

const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function smoothstep(e0: number, e1: number, x: number) {
  const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}

export function generateMenuBackground(): Uint8ClampedArray {
  const W = MENU_BG_W;
  const H = MENU_BG_H;
  const rand = mulberry32(0x50a7e11);
  const out = new Uint8ClampedArray(W * H * 4);
  const rgb = new Float32Array(W * H * 3);

  // Smooth value noise lattice (precomputed random 64x64 grid) for ground mottling
  const NG = 64;
  const noiseGrid = new Float32Array(NG * NG);
  for (let i = 0; i < NG * NG; i++) noiseGrid[i] = rand();
  const sampleNoise = (x: number, y: number) => {
    const gx = ((x % NG) + NG) % NG;
    const gy = ((y % NG) + NG) % NG;
    const x0 = Math.floor(gx);
    const y0 = Math.floor(gy);
    const x1 = (x0 + 1) % NG;
    const y1 = (y0 + 1) % NG;
    const fx = gx - x0;
    const fy = gy - y0;
    const sx = fx * fx * (3 - 2 * fx);
    const sy = fy * fy * (3 - 2 * fy);
    const a = noiseGrid[y0 * NG + x0] * (1 - sx) + noiseGrid[y0 * NG + x1] * sx;
    const b = noiseGrid[y1 * NG + x0] * (1 - sx) + noiseGrid[y1 * NG + x1] * sx;
    return a * (1 - sy) + b * sy;
  };

  // 1. Base ground (2x2 texel blocks with Bayer-dithered palette steps) -> pure dark tones #141018..#2a2432
  for (let by = 0; by < H / 2; by++) {
    for (let bx = 0; bx < W / 2; bx++) {
      const x = bx * 2;
      const y = by * 2;
      const n1 = sampleNoise(bx * 0.09, by * 0.09);
      const n2 = sampleNoise(bx * 0.23 + 17, by * 0.23 + 31);
      let lvl = 1.85 + (n1 - 0.5) * 2.8 + (n2 - 0.5) * 1.9;
      if (isCalmArc(x, y)) lvl = 1.7 + (n1 - 0.5) * 0.85; // extra calm: nearly flat gradient, still in range
      const bayer = (BAYER4[by % 4][bx % 4] / 16 - 0.5) * 1.1;
      const idx = Math.max(0, Math.min(4, Math.floor(lvl + bayer + 0.5)));
      const c = GROUND_STOPS[idx];
      for (let sy = 0; sy < 2; sy++) {
        for (let sx = 0; sx < 2; sx++) {
          const o = ((y + sy) * W + (x + sx)) * 3;
          rgb[o] = c[0];
          rgb[o + 1] = c[1];
          rgb[o + 2] = c[2];
        }
      }
    }
  }

  const setPx = (x: number, y: number, c: [number, number, number], blend = 1, respectCalm = true) => {
    x = Math.round(x);
    y = Math.round(y);
    if (x < 0 || y < 0 || x >= W || y >= H) return;
    if (respectCalm && isDetailFree(x, y)) return;
    const o = (y * W + x) * 3;
    rgb[o] += (c[0] - rgb[o]) * blend;
    rgb[o + 1] += (c[1] - rgb[o + 1]) * blend;
    rgb[o + 2] += (c[2] - rgb[o + 2]) * blend;
  };

  // 2. Burnt basalt slabs in 3/4 top-down perspective (flat polygons with lit top-left lip and dark bottom bevel)
  const DARK: [number, number, number] = [20, 16, 24];
  const MID: [number, number, number] = [32, 27, 40];
  const TOP: [number, number, number] = [42, 36, 50];
  interface Slab {
    pts: [number, number][];
    lift: number;
  }
  const slabs: Slab[] = [];
  for (let s = 0; s < 95; s++) {
    const cx = 30 + rand() * (W - 60);
    const cy = 25 + rand() * (H - 50);
    if (isDetailFree(cx, cy)) continue;
    const rx = 26 + rand() * 54;
    const ry = rx * (0.34 + rand() * 0.12); // flattened ~2.6:1 -> 3/4 top-down read
    const nPts = 6 + Math.floor(rand() * 3);
    const pts: [number, number][] = [];
    for (let k = 0; k < nPts; k++) {
      const ang = (k / nPts) * Math.PI * 2 + rand() * 0.25;
      const rr = 0.72 + rand() * 0.34;
      pts.push([cx + Math.cos(ang) * rx * rr, cy + Math.sin(ang) * ry * rr]);
    }
    slabs.push({ pts, lift: 0.5 + rand() * 0.5 });
  }
  for (const slab of slabs) {
    let minX = W, maxX = 0, minY = H, maxY = 0;
    for (const p of slab.pts) {
      minX = Math.min(minX, p[0]);
      maxX = Math.max(maxX, p[0]);
      minY = Math.min(minY, p[1]);
      maxY = Math.max(maxY, p[1]);
    }
    for (let y = Math.floor(minY) - 3; y <= Math.ceil(maxY) + 4; y++) {
      for (let x = Math.floor(minX) - 2; x <= Math.ceil(maxX) + 2; x++) {
        if (isDetailFree(x, y)) continue;
        // Even-odd scan test
        let inside = false;
        for (let i = 0, j = slab.pts.length - 1; i < slab.pts.length; j = i++) {
          const xi = slab.pts[i][0], yi = slab.pts[i][1];
          const xj = slab.pts[j][0], yj = slab.pts[j][1];
          if ((yi > y + 0.5) !== (yj > y + 0.5)) {
            const xiCross = xi + ((y + 0.5 - yi) * (xj - xi)) / (yj - yi);
            if (x + 0.5 < xiCross) inside = !inside;
          }
        }
        if (!inside) continue;
        // Bottom bevel (last ~3px of slab) darker; upper surface lighter flat tone
        const relY = (y - minY) / Math.max(1, maxY - minY);
        if (relY > 0.8) setPx(x, y, DARK, 1);
        else if (relY < 0.2) setPx(x, y, TOP, 0.85 * slab.lift);
        else setPx(x, y, TOP, 0.55 * slab.lift);
      }
    }
  }

  // 3. Jagged pixel cracks with branches (crisp dark #141018 with thin #2a2432 lip on one side)
  const drawCrack = (sx: number, sy: number, steps: number, dir: number) => {
    let x = sx;
    let y = sy;
    let angle = dir;
    for (let s = 0; s < steps; s++) {
      angle += (rand() - 0.5) * 1.1;
      const len = 3 + Math.floor(rand() * 6);
      for (let t = 0; t < len; t++) {
        x += Math.cos(angle);
        y += Math.sin(angle) * 0.55; // perspective-flattened cracks
        setPx(x, y, DARK, 1);
        setPx(x, y + 1, DARK, 1);
        setPx(x, y - 1, TOP, 0.45);
      }
    }
  };
  for (let c = 0; c < 90; c++) {
    const sx = 15 + rand() * (W - 30);
    const sy = 12 + rand() * (H - 24);
    if (isDetailFree(sx, sy)) continue;
    const steps = 2 + Math.floor(rand() * 4);
    drawCrack(sx, sy, steps, rand() * Math.PI * 2);
  }

  // 4. Subtle small stones and debris chips (outside calm arc & campfire circle)
  for (let s = 0; s < 240; s++) {
    const x = 12 + rand() * (W - 24);
    const y = 10 + rand() * (H - 20);
    if (isDetailFree(x, y)) continue;
    // Favor outer ring (less near center so center stays moody and clean)
    const edgeDist = Math.min(x, W - x, y * 1.4, (H - y) * 1.4);
    if (edgeDist > 180 && rand() < 0.55) continue;
    const rx = 1.5 + rand() * 4.5;
    const ry = Math.max(1, rx * 0.55);
    // Small contact shadow to bottom-right
    for (let py = -3; py <= 6; py++) {
      for (let px = -3; px <= 8; px++) {
        const dx = (px - 1.5) / (rx + 1);
        const dy = (py - 1.2) / (ry + 0.8);
        if (dx * dx + dy * dy <= 1) setPx(x + px, y + py, DARK, 0.75);
      }
    }
    // Pebble body + top-left highlight chip
    for (let py = -6; py <= 4; py++) {
      for (let px = -6; px <= 6; px++) {
        const dx = px / rx;
        const dy = py / ry;
        if (dx * dx + dy * dy <= 1) {
          if (px < 0 && py <= 0) setPx(x + px, y + py, TOP, 1);
          else setPx(x + px, y + py, MID, 1);
        }
      }
    }
  }
  // Tiny scorched debris chips (small angular slivers)
  for (let d = 0; d < 120; d++) {
    const x = Math.round(8 + rand() * (W - 16));
    const y = Math.round(8 + rand() * (H - 16));
    if (isDetailFree(x, y)) continue;
    const horiz = rand() > 0.4;
    const len = 3 + Math.floor(rand() * 4);
    for (let k = 0; k < len; k++) {
      setPx(x + (horiz ? k : k >> 1), y + (horiz ? (k >> 2) : k), [28, 31, 46], 0.85); // #1c1f2e-ish burnt scrap tone
    }
  }

  // 5. Warm ambient tint near center-bottom (campfire will be drawn by code later — NO fire drawn here!)
  //    Faint blue-grey atmosphere + soft vignette toward edges.
  const WARM_D: [number, number, number] = [226, 101, 63]; // #e2653f
  const WARM_L: [number, number, number] = [242, 162, 92]; // #f2a25c
  const MIST: [number, number, number] = [74, 91, 140]; // #4a5b8c

  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const o = (y * W + x) * 3;
      const bayer = BAYER4[y % 4][x % 4] / 16;

      // Warm ambient pool around (480, 452) — soft wide ambient glow, not a hard spot
      const wx = (x - 480) / 255;
      const wy = (y - 450) / 140;
      const wDist2 = wx * wx + wy * wy;
      const warmA = Math.max(0, 1 - wDist2) * Math.max(0, 1 - wDist2) * 0.17;
      const warmQ = Math.round((warmA + (bayer - 0.5) * 0.025) * 40) / 40;
      for (let c = 0; c < 3; c++) {
        rgb[o + c] += (WARM_D[c] - rgb[o + c]) * warmQ;
      }
      if (wDist2 < 0.3) {
        const hotQ = (0.3 - wDist2) * 0.035;
        for (let c = 0; c < 3; c++) rgb[o + c] += (WARM_L[c] - rgb[o + c]) * hotQ;
      }

      // Faint blue-grey mist near top & far flanks
      const mistBand = Math.exp(-Math.pow((y - 85) / 115, 2)) * (0.65 + 0.35 * sampleNoise(x * 0.012, y * 0.02));
      const sideMist = Math.max(0, 1 - Math.min(x, W - x) / 180) * 0.5;
      const mAlpha = (mistBand * 0.14 + sideMist * 0.11) * (bayer > 0.3 ? 1 : 0.55);
      for (let c = 0; c < 3; c++) rgb[o + c] += (MIST[c] - rgb[o + c]) * mAlpha;

      // Soft vignette toward edges (toward #141018, never black)
      const vx = (x - 480) / 480;
      const vy = (y - 320) / 320;
      const v = smoothstep(0.78, 1.45, Math.sqrt(vx * vx + vy * vy));
      const vQ = Math.round((v * 0.86 + (bayer - 0.5) * 0.08) * 24) / 24;
      for (let c = 0; c < 3; c++) rgb[o + c] += (DARK[c] - rgb[o + c]) * vQ;

      // Clamp to never approach pure black, write opaque RGBA
      const r = Math.max(20, Math.min(255, Math.round(rgb[o])));
      const g = Math.max(16, Math.min(255, Math.round(rgb[o + 1])));
      const b = Math.max(24, Math.min(255, Math.round(rgb[o + 2])));
      const o4 = (y * W + x) * 4;
      out[o4] = r;
      out[o4 + 1] = g;
      out[o4 + 2] = b;
      out[o4 + 3] = 255;
    }
  }

  return out;
}
