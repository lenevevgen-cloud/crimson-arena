/**
 * Campfire drawn by code for the menu mockup (the backdrop itself contains
 * no fire). Everything is snapped to a chunky pixel grid of size `px`.
 */
import { CORE, TONE, rgbToHex, mix } from './palette';

const HOT = rgbToHex(mix(TONE.orangeLight, TONE.gold, 0.5));
const FRINGE = rgbToHex(TONE.orangeShadow);
const LOG = '#2a1a16';
const LOG_LIT = '#4a2a20';

function hash(x: number, y: number): number {
  let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

function noise(x: number, y: number): number {
  const x0 = Math.floor(x),
    y0 = Math.floor(y);
  const fx = x - x0,
    fy = y - y0;
  const sx = fx * fx * (3 - 2 * fx),
    sy = fy * fy * (3 - 2 * fy);
  const a = hash(x0, y0),
    b = hash(x0 + 1, y0),
    c = hash(x0, y0 + 1),
    d = hash(x0 + 1, y0 + 1);
  return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
}

const STONES: [number, number][] = [
  [-21, 3],
  [-15, -4],
  [-5, -8],
  [7, -8],
  [17, -4],
  [22, 3],
  [13, 8],
  [0, 9],
  [-12, 8],
];

export function drawCampfire(
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  t: number,
  px = 2,
): void {
  const cell = (x: number, y: number, w: number, h: number, color: string) => {
    ctx.fillStyle = color;
    ctx.fillRect(Math.round(cx + x * px), Math.round(cy + y * px), w * px, h * px);
  };

  // flickering ground glow (additive)
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  const flick = 0.1 + 0.025 * Math.sin(t * 9.1) + 0.02 * Math.sin(t * 14.7 + 1.3);
  const grad = ctx.createRadialGradient(cx, cy - 8 * px, 4, cx, cy - 8 * px, 150);
  grad.addColorStop(0, `rgba(226,101,63,${flick.toFixed(3)})`);
  grad.addColorStop(1, 'rgba(226,101,63,0)');
  ctx.fillStyle = grad;
  ctx.fillRect(cx - 150, cy - 160, 300, 300);
  ctx.restore();

  // stone ring (back half first)
  for (const [sx, sy] of STONES) {
    if (sy > 0) continue;
    cell(sx - 3, sy - 1, 6, 4, '#2a2432');
    cell(sx - 3, sy - 2, 5, 2, '#3b3550');
    cell(sx - 1, sy - 2, 2, 1, CORE.orange);
  }

  // logs
  cell(-13, -1, 26, 4, LOG);
  cell(-13, -1, 26, 1, LOG_LIT);
  cell(-8, -4, 16, 3, LOG);
  cell(-8, -4, 16, 1, LOG_LIT);
  cell(-6, -3, 12, 2, CORE.orange);

  // flames
  const GW = 32,
    GH = 40;
  for (let gy = 0; gy < GH; gy++) {
    for (let gx = 0; gx < GW; gx++) {
      const x = gx - 15.5;
      const h = (GH - 1 - gy) / (GH - 1); // 0 at the base, 1 at the tip
      const n = noise(gx * 0.21, gy * 0.17 + t * 3.4) + 0.5 * noise(gx * 0.45 + 9, gy * 0.4 + t * 5.2);
      const sway = Math.sin(t * 2.1 + h * 4) * 2.4 * h;
      const halfW = 11 * (1 - h) * (0.55 + 0.45 * Math.sin(Math.min(1, h * 1.6) * Math.PI)) + 0.6;
      const d = Math.abs(x - sway) / halfW;
      const v = (1 - d * d) * (1 - h * 0.9) + (n / 1.5 - 0.5) * (0.55 + h);
      if (v <= 0.24) continue;
      const color = v > 0.8 ? HOT : v > 0.56 ? CORE.orangeLight : v > 0.38 ? CORE.orange : FRINGE;
      cell(x - 0.5, gy - GH + 1 - 2, 1, 1, color);
    }
  }

  // sparks
  for (let i = 0; i < 6; i++) {
    const life = (t * 0.45 + i * 0.37) % 1;
    const sx = Math.sin(i * 12.9 + t * 1.7) * 7 * (0.3 + life);
    const sy = -10 - life * 38;
    if (life > 0.85) continue;
    cell(Math.round(sx), Math.round(sy), 1, 1, life < 0.4 ? CORE.orangeLight : CORE.orange);
  }

  // stone ring (front half)
  for (const [sx, sy] of STONES) {
    if (sy <= 0) continue;
    cell(sx - 3, sy - 1, 6, 4, '#2a2432');
    cell(sx - 3, sy - 2, 5, 2, '#3b3550');
    cell(sx - 1, sy - 2, 2, 1, CORE.orange);
    cell(sx - 2, sy + 3, 5, 1, CORE.darkest);
  }
}
