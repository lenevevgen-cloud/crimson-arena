import { Pix, rng, seedOf } from './engine';
import { CORE, mix, tint, type Art, type Hex } from './palette';

export type FloorKind = 'slab' | 'bond' | 'plank' | 'plate' | 'ground' | 'masonry';

export type FloorCfg = {
  kind: FloorKind;
  seed: string;
  /** плотность пепельного слоя (единый связующий слой всей серии) */
  ash: number;
  cell?: number;
  rowH?: number;
  rivets?: boolean;
  cracks?: boolean;
  grain?: boolean;
};

const bevel = (
  p: Pix,
  x: number,
  y: number,
  w: number,
  h: number,
  tone: Hex,
  P: Art,
) => {
  p.rect(x, y, w, h, tone);
  p.hline(x, y, w, P.floorLight);
  p.vline(x, y, h, P.floorLight);
  p.hline(x, y + h - 1, w, P.floorDark);
  p.vline(x + w - 1, y, h, P.floorDark);
};

/** Единый «пепельный» слой: пыль в швах и по плоскости, ±10 яркости от тона пола. */
function ashLayer(p: Pix, P: Art, c: FloorCfg, x0: number, y0: number, w: number, h: number) {
  const r = rng(seedOf('ash:' + c.seed));
  const light = tint(P.base, 7);
  const lighter = tint(P.base, 10);
  const dark = tint(P.base, -6);
  p.dither(x0, y0, w, h, light, c.ash, r);
  p.dither(x0, y0, w, h, dark, c.ash * 0.7, r);
  p.speckle(x0, y0, w, h, lighter, Math.round((w * h) / 420), r);
  p.speckle(x0, y0, w, h, dark, Math.round((w * h) / 700), r);
}

export function drawFloor(p: Pix, P: Art, c: FloorCfg, w: number, h: number, x0 = 0, y0 = 0) {
  const r = rng(seedOf(c.seed));
  p.rect(x0, y0, w, h, P.base);
  const jitter = (k: number) => (r() < 0.5 ? mix(P.base, CORE.darkest, k) : mix(P.base, CORE.steelLight, k));

  if (c.kind === 'slab' || c.kind === 'plate') {
    const n = c.cell ?? 16;
    for (let y = y0; y < y0 + h; y += n) p.hline(x0, y, w, P.seam);
    for (let x = x0; x < x0 + w; x += n) p.vline(x, y0, h, P.seam);
    for (let y = y0; y < y0 + h; y += n)
      for (let x = x0; x < x0 + w; x += n) {
        const cw = Math.min(n - 1, x0 + w - x - 1);
        const chh = Math.min(n - 1, y0 + h - y - 1);
        if (cw <= 0 || chh <= 0) continue;
        bevel(p, x + 1, y + 1, cw, chh, jitter(0.05 + r() * 0.05), P);
        if (c.kind === 'plate' || c.rivets) {
          if (cw > 12 && chh > 12) {
            for (const [rx, ry] of [
              [x + 4, y + 4],
              [x + cw - 4, y + 4],
              [x + 4, y + chh - 4],
              [x + cw - 4, y + chh - 4],
            ]) {
              p.rect(rx, ry, 2, 2, P.floorLight);
              p.set(rx + 1, ry + 1, P.floorDark);
            }
          }
        }
      }
  } else if (c.kind === 'bond') {
    const n = c.cell ?? 24;
    const rh = c.rowH ?? 8;
    let row = 0;
    for (let y = y0; y < y0 + h; y += rh, row++) {
      p.hline(x0, y, w, P.seam);
      const off = row % 2 ? n / 2 : 0;
      for (let x = x0 - n; x < x0 + w; x += n) {
        const sx = x + off;
        p.vline(sx, y, Math.min(rh, y0 + h - y), P.seam);
        const cw = n - 1;
        const chh = Math.min(rh - 1, y0 + h - y - 1);
        if (chh > 0 && sx + 1 >= x0) bevel(p, Math.max(sx + 1, x0), y + 1, Math.min(cw, x0 + w - Math.max(sx + 1, x0)), chh, jitter(0.05), P);
      }
    }
  } else if (c.kind === 'plank') {
    const rh = c.rowH ?? 11;
    let row = 0;
    for (let y = y0; y < y0 + h; y += rh, row++) {
      const chh = Math.min(rh, y0 + h - y);
      p.rect(x0, y, w, chh, jitter(0.05));
      p.hline(x0, y, w, P.floorLight);
      p.hline(x0, y + chh - 1, w, P.seam);
      let x = x0 + ((row * 17 + 5) % 37);
      while (x < x0 + w) {
        p.vline(x, y, chh - 1, P.seam);
        p.vline(x + 1, y, chh - 1, mix(P.base, CORE.steelLight, 0.22));
        x += 26 + ((x + row * 7) % 34);
      }
      if (c.grain)
        for (let k = 0; k < 6; k++) {
          const gx = x0 + Math.floor(r() * w);
          p.hline(gx, y + 2 + Math.floor(r() * Math.max(1, chh - 4)), 3 + Math.floor(r() * 6), mix(P.base, CORE.darkest, 0.3));
        }
    }
  } else if (c.kind === 'ground') {
    const gd = mix(P.base, CORE.darkest, 0.3);
    const gl = mix(P.base, CORE.steelLight, 0.24);
    for (let y = y0; y < y0 + h; y++)
      for (let x = x0; x < x0 + w; x++) {
        const v = r();
        if (v < 0.2) p.set(x, y, gd);
        else if (v < 0.36) p.set(x, y, gl);
      }
    for (let k = 0; k < 12; k++)
      p.disc(x0 + Math.floor(r() * w), y0 + Math.floor(r() * h), 2 + Math.floor(r() * 4), r() < 0.5 ? gd : gl);
    if (c.cracks)
      for (let k = 0; k < 4; k++) {
        let x = x0 + Math.floor(r() * w);
        let y = y0 + Math.floor(r() * h);
        for (let s = 0; s < 40; s++) {
          p.set(x, y, P.seam);
          x += Math.floor(r() * 3) - 1;
          y += Math.floor(r() * 3) - 1;
          if (x < x0 || y < y0 || x >= x0 + w || y >= y0 + h) break;
        }
      }
  } else if (c.kind === 'masonry') {
    let y = y0;
    let row = 0;
    while (y < y0 + h) {
      const rh = 12 + Math.floor(r() * 9);
      const ch = Math.min(rh, y0 + h - y);
      p.hline(x0, y, w, P.seam);
      let x = x0 + (row % 2 ? -14 : 0);
      while (x < x0 + w) {
        const cw = 20 + Math.floor(r() * 22);
        p.vline(x, y, ch, P.seam);
        const bx = Math.max(x + 1, x0);
        const bw = Math.min(cw - 1, x0 + w - bx);
        if (bw > 0 && ch > 1) bevel(p, bx, y + 1, bw, ch - 1, jitter(0.04 + r() * 0.05), P);
        x += cw;
      }
      y += rh;
      row++;
    }
  }

  ashLayer(p, P, c, x0, y0, w, h);
}

/** Плитка-образец 48×48: концепция + раскладка одним кадром. */
export function drawTileSample(p: Pix, P: Art, c: FloorCfg) {
  drawFloor(p, P, c, 48, 48);
}
