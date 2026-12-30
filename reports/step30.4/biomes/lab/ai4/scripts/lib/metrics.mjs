// metrics.mjs — numeric QA metrics for the assembled arena.
import { ARENA_W, ARENA_H, CENTER } from './layout.mjs';
import { isGlowGreen } from './floor.mjs';

export function rgbToHsl(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  let h = 0, s = 0;
  const l = (max + min) / 2;
  const d = max - min;
  if (d !== 0) {
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    switch (max) {
      case r: h = (g - b) / d + (g < b ? 6 : 0); break;
      case g: h = (b - r) / d + 2; break;
      default: h = (r - g) / d + 4;
    }
    h *= 60;
  }
  return [h, s, l];
}

// Orange = saturated warm fire/lamp pixels (brown rust stays below the lightness gate).
export function isOrange(R, G, B) {
  const [h, s, l] = rgbToHsl(R, G, B);
  return h >= 16 && h <= 42 && s > 0.55 && l >= 0.42 && l <= 0.78;
}

function luma(R, G, B) {
  return 0.2126 * R + 0.7152 * G + 0.0722 * B;
}

// Full-frame color metrics for an arena-sized canvas.
export function measureArena(canvas) {
  const ctx = canvas.getContext('2d');
  const { data } = ctx.getImageData(0, 0, ARENA_W, ARENA_H);
  const total = ARENA_W * ARENA_H;
  let orange = 0, glowCenter = 0;
  const lumas = new Float32Array(total);
  let sum = 0;
  for (let p = 0, i = 0; p < total; p++, i += 4) {
    const R = data[i], G = data[i + 1], B = data[i + 2];
    const L = luma(R, G, B);
    lumas[p] = L; sum += L;
    if (isOrange(R, G, B)) orange++;
    const px = p % ARENA_W, py = (p / ARENA_W) | 0;
    if (px >= CENTER.x && px < CENTER.x + CENTER.w && py >= CENTER.y && py < CENTER.y + CENTER.h) {
      if (isGlowGreen(R, G, B)) glowCenter++;
    }
  }
  const mean = sum / total;
  let varSum = 0;
  for (let p = 0; p < total; p++) varSum += (lumas[p] - mean) * (lumas[p] - mean);
  const std = Math.sqrt(varSum / total);
  const sorted = Float32Array.from(lumas).sort();
  const p05 = sorted[Math.floor(total * 0.05)];
  const p95 = sorted[Math.floor(total * 0.95)];
  const centerArea = CENTER.w * CENTER.h;
  return {
    orangePixels: orange,
    orangePct: +(orange / total * 100).toFixed(4),
    centerGlowPixels: glowCenter,
    centerGlowPct: +(glowCenter / centerArea * 100).toFixed(4),
    tone: {
      lumaMean: +mean.toFixed(2),
      lumaStd: +std.toFixed(2),
      p05: +p05.toFixed(1),
      p95: +p95.toFixed(1),
      spread: +(p95 - p05).toFixed(1),
    },
  };
}

// Fraction of the central rect covered by sprite alpha on a dedicated layer.
export function measureCenterSpriteFill(spriteLayerCanvas) {
  const ctx = spriteLayerCanvas.getContext('2d');
  const { data } = ctx.getImageData(CENTER.x, CENTER.y, CENTER.w, CENTER.h);
  let covered = 0;
  const pixels = CENTER.w * CENTER.h;
  for (let i = 3; i < data.length; i += 4) if (data[i] > 24) covered++;
  return { centerSpritePixels: covered, centerFillPct: +(covered / pixels * 100).toFixed(4) };
}
