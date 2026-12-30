// contact-sheet.mjs — author review sheets: cut sprites composited over a floor.png fragment.
//  * contact-sheet.png    : all 24 resolved arena sprites (AI-cut + any fallback) with provenance
//  * contact-sheet-ai.png : only the magenta-cut AI sprites (the eye-level style/keying QA)
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { loadImage } from '@napi-rs/canvas';
import { makeCanvas } from './kit.mjs';
import { SPRITE_DEFS, TYPE_NAMES } from './sprites.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');

async function floorBackground(W, H) {
  const floor = await loadImage(path.join(ROOT, 'public', 'lab', 'floor.png'));
  // use an interior stone fragment (avoid the perimeter wall band)
  const sx = Math.round(floor.width * 0.12), sy = Math.round(floor.height * 0.16);
  const sw = Math.round(floor.width * 0.76), sh = Math.round(floor.height * 0.72);
  const { c, ctx } = makeCanvas(W, H);
  const s = Math.max(W / sw, H / sh);
  const dw = sw * s, dh = sh * s;
  ctx.drawImage(floor, sx, sy, sw, sh, (W - dw) / 2, (H - dh) / 2, dw, dh);
  ctx.fillStyle = 'rgba(7,9,7,0.58)';
  ctx.fillRect(0, 0, W, H);
  return c;
}

function drawSheet(items, canvases, origin, { title, cols = 6 }) {
  const rows = Math.ceil(items.length / cols);
  const W = 1920;
  const titleH = 74;
  const cellH = 286;
  const H = titleH + rows * cellH + 18;
  const { c, ctx } = makeCanvas(W, H);

  // background is filled by caller via drawBackground then we draw synchronously here;
  // instead paint a dark base first (background image drawn in buildContactSheets).
  ctx.fillStyle = '#0c0f0d';
  ctx.fillRect(0, 0, W, H);
  return { c, ctx, W, H, titleH, cellH, rows };
}

function renderGrid(ctx, W, items, canvases, origin, titleH, cellH, cols) {
  const cellW = W / cols;
  items.forEach((def, i) => {
    const col = i % cols, row = Math.floor(i / cols);
    const x = col * cellW, y = titleH + row * cellH;
    // tile
    const px = 10, py = 8, tw = cellW - px * 2, th = cellH - py * 2;
    ctx.fillStyle = 'rgba(16,20,17,0.5)';
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(x + px, y + py, tw, th, 14) : ctx.rect(x + px, y + py, tw, th);
    ctx.fill();
    ctx.strokeStyle = 'rgba(255,255,255,0.08)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // sprite contain
    const cv = canvases.get(def.id);
    const boxW = tw - 26, boxH = th - 58;
    if (cv) {
      const s = Math.min(boxW / cv.width, boxH / cv.height);
      const dw = cv.width * s, dh = cv.height * s;
      ctx.drawImage(cv, x + px + (tw - dw) / 2, y + py + 8 + (boxH - dh) / 2, dw, dh);
    }
    // labels
    const o = origin.get(def.id) || '';
    const tag = o === 'ai-cut' ? 'AI CUT' : 'CODE';
    const tagColor = o === 'ai-cut' ? '#8fe0b4' : '#d8a55e';
    ctx.textBaseline = 'alphabetic';
    ctx.font = '700 17px "JetBrains Mono", Consolas, monospace';
    ctx.fillStyle = '#9fe6bd';
    ctx.fillText(def.id, x + px + 14, y + cellH - 34);
    ctx.font = '600 12.5px Inter, "Segoe UI", sans-serif';
    ctx.fillStyle = 'rgba(228,226,212,0.82)';
    let label = `${def.type}. ${TYPE_NAMES[def.type] || ''} · ${def.variant === 'a' ? 'вар.1' : 'вар.2'}`;
    const maxLabelW = tw - 52 - 78; // reserve room for the provenance tag
    if (ctx.measureText(label).width > maxLabelW) {
      while (label.length > 1 && ctx.measureText(label + '…').width > maxLabelW) label = label.slice(0, -1);
      label += '…';
    }
    ctx.fillText(label, x + px + 52, y + cellH - 34);
    ctx.font = '800 10.5px "JetBrains Mono", Consolas, monospace';
    const tw2 = ctx.measureText(tag).width + 12;
    ctx.fillStyle = o === 'ai-cut' ? 'rgba(47,138,94,0.22)' : 'rgba(216,165,94,0.16)';
    ctx.beginPath();
    ctx.roundRect ? ctx.roundRect(x + px + tw - tw2 - 8, y + cellH - 48, tw2, 18, 9) : ctx.rect(x + px + tw - tw2 - 8, y + cellH - 48, tw2, 18);
    ctx.fill();
    ctx.fillStyle = tagColor;
    ctx.fillText(tag, x + px + tw - tw2 - 2, y + cellH - 35);
  });
}

export async function buildContactSheets(canvases, origin) {
  const all = SPRITE_DEFS;
  const ai = SPRITE_DEFS.filter((d) => origin.get(d.id) === 'ai-cut');

  // ---- all 24 ----
  {
    const cols = 6, rows = Math.ceil(all.length / cols);
    const W = 1920, titleH = 84, cellH = 286, H = titleH + rows * cellH + 16;
    const bg = await floorBackground(W, H);
    const { c, ctx } = makeCanvas(W, H);
    ctx.drawImage(bg, 0, 0);
    // title
    ctx.font = '700 34px "Cormorant Garamond", Georgia, serif';
    ctx.fillStyle = '#ece8d6';
    ctx.fillText('БИОМ LAB · контактный лист спрайтов арены — 24 шт (12 видов × 2)', 28, 46);
    ctx.font = '500 15px Inter, "Segoe UI", sans-serif';
    ctx.fillStyle = 'rgba(216,210,190,0.82)';
    ctx.fillText('Вырезка с хрома #FF00FF (порог по цвету → эрозия маски 1 px → мягкий blur альфы) · композиция на фоне фрагмента floor.png 1536×864 · масштаб согласован с героем 68 px', 28, 70);
    renderGrid(ctx, W, all, canvases, origin, titleH, cellH, cols);
    fs.writeFileSync(path.join(ROOT, 'public', 'lab', 'contact-sheet.png'), await c.encode('png'));
  }

  // ---- AI only ----
  if (ai.length) {
    const cols = 6, rows = Math.ceil(ai.length / cols);
    const W = 1920, titleH = 84, cellH = 286, H = titleH + rows * cellH + 16;
    const bg = await floorBackground(W, H);
    const { c, ctx } = makeCanvas(W, H);
    ctx.drawImage(bg, 0, 0);
    ctx.font = '700 34px "Cormorant Garamond", Georgia, serif';
    ctx.fillStyle = '#dff5e8';
    ctx.fillText(`Контактный лист AI-спрайтов с магента-фона — ${ai.length} вырезок (${ai.length / 2} видов × 2 варианта)`, 28, 46);
    ctx.font = '500 15px Inter, "Segoe UI", sans-serif';
    ctx.fillStyle = 'rgba(216,210,190,0.85)';
    ctx.fillText('Единая живописная манера с фоном: объёмная лепка, ржавчина, мокрое дерево, мох, мягкий свет сверху-слева · проверка вырезки (чистая альфа, 0 мадженты) и единства стиля глазами автора', 28, 70);
    renderGrid(ctx, W, ai, canvases, origin, titleH, cellH, cols);
    fs.writeFileSync(path.join(ROOT, 'public', 'lab', 'contact-sheet-ai.png'), await c.encode('png'));
  }
  return { all: 'contact-sheet.png', ai: ai.length ? 'contact-sheet-ai.png' : null, aiCount: ai.length };
}
