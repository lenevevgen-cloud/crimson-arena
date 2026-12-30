// floor.mjs — background assembly for BIOM LAB.
//  * floor.png      : regenerated wide painterly background, 1536×864 (16:9), PNG
//  * arena-base.png : floor used as backing, slight >1:1 overscan centered crop → 1280×720
//  * mask.png       : collision mask regenerated for 1280×720 (walls = perimeter band)
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadImage } from '@napi-rs/canvas';
import { makeCanvas, mulberry32 } from './kit.mjs';
import { ARENA_W, ARENA_H, FLOOR_W, FLOOR_H, WALL_BAND, CENTER } from './layout.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
export const FLOOR_SRC = path.join(ROOT, 'assets-src', 'floor-src.png');

// Fine deterministic grain so AI background and procedural sprites share a surface.
function addGrain(ctx, w, h, amp = 5, seed = 90210) {
  const img = ctx.getImageData(0, 0, w, h);
  const d = img.data;
  const rng = mulberry32(seed);
  for (let i = 0; i < d.length; i += 4) {
    const n = (rng() - 0.5) * 2 * amp;
    d[i] = Math.max(0, Math.min(255, d[i] + n));
    d[i + 1] = Math.max(0, Math.min(255, d[i + 1] + n));
    d[i + 2] = Math.max(0, Math.min(255, d[i + 2] + n));
  }
  ctx.putImageData(img, 0, 0);
}

// Build the wide floor.png canvas (1536×864) from the regenerated source.
export async function buildFloorCanvas() {
  const img = await loadImage(FLOOR_SRC);
  const { c, ctx } = makeCanvas(FLOOR_W, FLOOR_H);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  // cover-fit (source is ~16:9, so this is effectively a clean downscale)
  const s = Math.max(FLOOR_W / img.width, FLOOR_H / img.height);
  const dw = img.width * s, dh = img.height * s;
  ctx.drawImage(img, (FLOOR_W - dw) / 2, (FLOOR_H - dh) / 2, dw, dh);
  addGrain(ctx, FLOOR_W, FLOOR_H, 4, 777);
  return c;
}

// Glow test shared with metrics: muted emissive green (olive moss is not caught).
export function isGlowGreen(R, G, B) {
  return G > R + 12 && G > B + 6 && G > 40;
}

// Guarantee puddles / glow never enter the central 28% rectangle.
// The regenerated art already keeps it clear; this is a deterministic safety pass.
export function enforceCenterClear(ctx) {
  const { x, y, w, h } = CENTER;
  const img = ctx.getImageData(x, y, w, h);
  const d = img.data;
  let suppressed = 0;
  for (let i = 0; i < d.length; i += 4) {
    const R = d[i], G = d[i + 1], B = d[i + 2];
    if (isGlowGreen(R, G, B)) {
      // fold emissive green back into neutral gray-brown stone
      d[i + 1] = Math.round(G * 0.32 + (R + 5) * 0.68);
      d[i + 2] = Math.round(B * 0.8 + (R + 2) * 0.2);
      suppressed++;
    }
  }
  ctx.putImageData(img, x, y);
  return suppressed;
}

// floor.png as the arena backing: cover 1280×720 with ~1.8% overscan and center-crop,
// trimming only the outer wall/field edges (the background carries no props).
export function buildArenaBase(floorCanvas) {
  const { c, ctx } = makeCanvas(ARENA_W, ARENA_H);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  const cover = Math.max(ARENA_W / FLOOR_W, ARENA_H / FLOOR_H);
  const s = cover * 1.018;
  const dw = FLOOR_W * s, dh = FLOOR_H * s;
  ctx.drawImage(floorCanvas, (ARENA_W - dw) / 2, (ARENA_H - dh) / 2, dw, dh);
  const suppressed = enforceCenterClear(ctx);
  return { canvas: c, suppressed };
}

// Collision mask: black = walkable floor, white = collision (perimeter wall band).
export function buildMaskCanvas() {
  const { c, ctx } = makeCanvas(ARENA_W, ARENA_H);
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, ARENA_W, ARENA_H);
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(0, 0, ARENA_W, WALL_BAND); // top
  ctx.fillRect(0, ARENA_H - WALL_BAND, ARENA_W, WALL_BAND); // bottom
  ctx.fillRect(0, 0, WALL_BAND, ARENA_H); // left
  ctx.fillRect(ARENA_W - WALL_BAND, 0, WALL_BAND, ARENA_H); // right
  return c;
}
