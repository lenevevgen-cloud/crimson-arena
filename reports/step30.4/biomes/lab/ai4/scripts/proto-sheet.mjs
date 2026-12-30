// proto-sheet.mjs — QA contact sheet of all 24 sprites + hero.
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createCanvas } from '@napi-rs/canvas';
import { SPRITE_DEFS, renderSprite, renderHero } from './lib/sprites.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const outDir = path.join(root, 'tmp-proto');
mkdirSync(outDir, { recursive: true });

const COLS = 6, CW = 220, CH = 190;
const rows = Math.ceil((SPRITE_DEFS.length + 1) / COLS);
const sheet = createCanvas(COLS * CW, rows * CH);
const ctx = sheet.getContext('2d');
ctx.fillStyle = '#211f1b';
ctx.fillRect(0, 0, sheet.width, sheet.height);

SPRITE_DEFS.forEach((def, i) => {
  const col = i % COLS, row = Math.floor(i / COLS);
  const x = col * CW, y = row * CH;
  ctx.strokeStyle = 'rgba(255,255,255,0.06)';
  ctx.strokeRect(x + 0.5, y + 0.5, CW - 1, CH - 1);
  const cv = renderSprite(def);
  const dx = x + (CW - def.w) / 2;
  const dy = y + 18 + (CH - 40 - def.h) / 2;
  ctx.drawImage(cv, dx, dy);
  ctx.fillStyle = 'rgba(220,214,196,0.85)';
  ctx.font = '11px sans-serif';
  ctx.fillText(`${def.id} t${def.type}${def.variant} ${def.w}×${def.h}`, x + 8, y + CH - 22);
  ctx.fillStyle = 'rgba(160,154,138,0.7)';
  ctx.font = '10px sans-serif';
  ctx.fillText(def.name.slice(0, 26), x + 8, y + CH - 8);
});

// hero cell
const hi = SPRITE_DEFS.length;
const hcol = hi % COLS, hrow = Math.floor(hi / COLS);
const hx = hcol * CW, hy = hrow * CH;
const hero = renderHero(2);
ctx.drawImage(hero, hx + CW / 2 - 34, hy + 24, 68, 68);
ctx.fillStyle = 'rgba(220,214,196,0.85)';
ctx.font = '11px sans-serif';
ctx.fillText('HERO 68px', hx + 8, hy + CH - 8);

const buf = await sheet.encode('png');
writeFileSync(path.join(outDir, 'sheet.png'), buf);
console.log('wrote', path.join(outDir, 'sheet.png'), sheet.width + 'x' + sheet.height);
