import { drawNumber, Pix } from './engine';
import { CORE, CORE_ORDER, mix, type Art } from './palette';
import { DECOR } from './decor';
import { ART, THEMES } from '../data/themes';

const CELL_W = 320;
const CELL_H = 248;
const COLS = 4;
const BAR_H = 40;
const PAD = 16;

export const SHEET = {
  w: CELL_W * COLS + PAD * 2,
  h: BAR_H + 24 + CELL_H * 10 + 28,
  cols: COLS,
  cellW: CELL_W,
  cellH: CELL_H,
  barH: BAR_H,
  pad: PAD,
};

const RULE = '#2a3050';

/**
 * Лист-превью всех объектов: контрольная цветовая планка,
 * затем каждая тема — КРУПНО / МЕЛКО ×1 / СИЛУЭТ ×1 / МЕЛКО ×1.
 * Надписей нет (только растровые цифры) — аудит цветов остаётся чистым.
 */
export function drawSheet(p: Pix) {
  const { w, h, barH, cellW, cellH, cols, pad } = SHEET;

  p.rect(0, 0, w, h, CORE.darkest);

  // контрольная цветовая планка
  const chipW = 56;
  CORE_ORDER.forEach((k, i) => {
    const x = pad + i * (chipW + 4);
    p.rect(x, 8, chipW, 24, CORE[k]);
    p.frame(x, 8, chipW, 24, RULE);
  });
  for (let i = 0; i < 6; i++) {
    const x = pad + 7 * (chipW + 4) + i * 28;
    p.rect(x, 8, 26, 24, mix(CORE.steel, CORE.darkest, i / 5));
    p.frame(x, 8, 26, 24, RULE);
  }
  p.hline(0, barH, w, RULE);
  p.hline(0, barH + 2, w, CORE.darkest);

  const mark = (x: number, y: number) => {
    p.hline(x - 6, y, 13, CORE.steel);
    p.vline(x, y - 6, 13, CORE.steel);
  };
  mark(8, 8);
  mark(w - 8, 8);
  mark(8, h - 8);
  mark(w - 8, h - 8);

  const startY = barH + 24;
  THEMES.forEach((t, idx) => {
    const col = idx % cols;
    const row = Math.floor(idx / cols);
    const cx = pad + col * cellW;
    const cy = startY + row * cellH;

    p.frame(cx, cy, cellW - 8, cellH - 8, RULE);
    drawNumber(p, t.level, cx + cellW - 20, cy + 5, CORE.steel, 1);

    const A: Art = ART[t.level];
    const right = cx + 8 + 192 + 10;
    let ry = cy + 8;

    t.decor.forEach((id, k) => {
      const d = DECOR[id];
      if (!d) return;
      const src = new Pix(d.w, d.h);
      d.draw(src, A);

      if (k === 0) {
        const s = Math.max(1, Math.min(4, Math.floor(192 / d.w), Math.floor(226 / d.h)));
        scale(p, src, cx + 8, cy + 8, s);
      } else {
        if (k === 2) scale(p, src.silhouette(CORE.steelLight), right, ry, 1);
        else scale(p, src, right, ry, 1);
        ry += d.h + 6;
      }
    });
  });
}

function scale(p: Pix, src: Pix, x: number, y: number, s: number) {
  for (let j = 0; j < src.h; j++)
    for (let i = 0; i < src.w; i++) {
      const c = src.get(i, j);
      if (!c) continue;
      if (s === 1) p.set(x + i, y + j, c);
      else p.rect(x + i * s, y + j * s, s, s, c);
    }
}
