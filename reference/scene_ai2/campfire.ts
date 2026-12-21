/**
 * Костёр лагеря выживших — общий модуль для сцены меню и превью.
 *
 * Содержит: камни очага (hearth), тлеющие поленья, ядро огня и искры.
 * Огонь рисуется ПОСЛЕ прохода освещения, поэтому сам является источником света
 * и не «вымывается» подсветкой. Все цвета — индексы документированной палитры.
 */

import { P } from './palette';
import type { Surface } from './surface';
import { Rng } from './rng';

/** Якорь костра в координатах фона 960×640. */
export const CAMPFIRE_ANCHOR = { x: 480, y: 438 } as const;

/** Габариты очага и пламени (в пикселях). */
export const FIRE_SHAPE = {
  hearthRx: 38,
  hearthRy: 16,
  flameHalfWidth: 15,
  flameHeight: 36,
} as const;

/** Параметры света костра (в эллиптических единицах тихого круга). */
export const FIRE_LIGHT = {
  /** Пол начинает теплеть дальше этой границы, чтобы не спорить с «чистым полом». */
  floorStart: 1.04,
  /** Полностью гаснет к этому радиусу. */
  floorEnd: 1.78,
  /** Объекты (металл, ящики) гаснут раньше — ближе к костру свет сильнее. */
  objectStart: 0.8,
  objectEnd: 1.7,
} as const;

/**
 * Интенсивность света костра в точке (0..1).
 * kind: 'floor' — для грунта, 'object' — для металла/камней.
 */
export function fireIntensity(x: number, y: number, kind: 'floor' | 'object'): number {
  const dx = (x - CAMPFIRE_ANCHOR.x) / 158;
  const dy = (y - CAMPFIRE_ANCHOR.y) / 84;
  const e = Math.sqrt(dx * dx + dy * dy);
  const { floorStart, floorEnd, objectStart, objectEnd } = FIRE_LIGHT;
  if (kind === 'floor') {
    if (e <= floorStart) return 0;
    return Math.max(0, Math.min(1, (e - floorStart) / (floorEnd - floorStart)));
  }
  if (e >= objectEnd) return 0;
  return Math.max(0, Math.min(1, (objectEnd - e) / (objectEnd - objectStart)));
}

/** Камни очага: кольцо плоских камней вокруг огня (в 3/4 — сплюснутый овал). */
function drawHearthStones(s: Surface, cx: number, cy: number, rng: Rng): void {
  const count = 14;
  for (let i = 0; i < count; i++) {
    const a = (i / count) * Math.PI * 2 + rng.range(-0.07, 0.07);
    const rx = FIRE_SHAPE.hearthRx + rng.range(-2, 2);
    const ry = FIRE_SHAPE.hearthRy + rng.range(-1.2, 1.2);
    const sx = cx + Math.cos(a) * rx;
    const sy = cy + Math.sin(a) * ry + 2;
    const w = rng.int(6, 10);
    const h = 4;
    s.fillEllipse(sx + 1.2, sy + h * 0.5, w * 0.6, h * 0.5, P.FLOOR_D3);
    s.fillEllipse(sx, sy, w * 0.5, h * 0.55, P.STEEL_D1);
    s.fillEllipse(sx - 0.8, sy - 1, w * 0.36, h * 0.3, P.DUST_W2);
    s.set(Math.round(sx - 1), Math.round(sy - 1), P.ORANGE_L);
  }
}

/** Тлеющие поленья в очаге. */
function drawLogs(s: Surface, cx: number, cy: number): void {
  const logs: [number, number, number, number][] = [
    [cx - 15, cy + 4, cx + 13, cy - 5],
    [cx - 11, cy - 3, cx + 15, cy + 5],
    [cx - 8, cy + 6, cx + 10, cy + 7],
  ];
  for (const [x0, y0, x1, y1] of logs) {
    s.line(x0, y0, x1, y1, P.INK, 1);
    s.line(x0, y0, x1, y1, P.STEEL_D1, 1);
  }
  for (let i = 0; i < 30; i++) {
    const x = cx - 17 + ((i * 37) % 35);
    const y = cy - 4 + ((i * 13) % 11);
    s.set(x, y, i % 3 === 0 ? P.EMBER_HOT : P.EMBER);
  }
}

/** Ядро огня: пиксельное пламя с фиксированной (детерминированной) формой. */
function drawFlames(s: Surface, cx: number, cy: number): void {
  const w = FIRE_SHAPE.flameHalfWidth;
  const outer: number[][] = [
    [cx - w, cy + 2],
    [cx - w + 3, cy - 5],
    [cx - w + 7, cy - 12],
    [cx - w + 6, cy - 19],
    [cx - w + 10, cy - 25],
    [cx - w + 13, cy - 20],
    [cx - w + 15, cy - 23],
    [cx - w + 17, cy - 14],
    [cx - w + 21, cy - 8],
    [cx - w + 23, cy - 1],
    [cx - w + 24, cy + 3],
    [cx - w, cy + 3],
  ];
  s.fillPoly(outer, P.ORANGE);
  const mid: number[][] = [
    [cx - w + 5, cy + 1],
    [cx - w + 6, cy - 5],
    [cx - w + 9, cy - 11],
    [cx - w + 8, cy - 17],
    [cx - w + 11, cy - 13],
    [cx - w + 14, cy - 18],
    [cx - w + 16, cy - 9],
    [cx - w + 19, cy - 4],
    [cx - w + 20, cy + 1],
    [cx - w + 20, cy + 2],
    [cx - w + 5, cy + 2],
  ];
  s.fillPoly(mid, P.ORANGE_L);
  s.fillPoly(
    [
      [cx - w + 9, cy + 1],
      [cx - w + 9, cy - 4],
      [cx - w + 11, cy - 9],
      [cx - w + 12, cy - 5],
      [cx - w + 14, cy - 10],
      [cx - w + 15, cy - 3],
      [cx - w + 15, cy + 1],
    ],
    P.FIRE_HOT
  );
  // языки пламени по краям
  s.set(cx - w + 2, cy - 2, P.ORANGE_L);
  s.set(cx - w + 21, cy - 1, P.ORANGE_L);
  s.set(cx - w + 6, cy - 12, P.ORANGE_L);
  s.set(cx - w + 16, cy - 11, P.ORANGE_L);
}

/** Искры, поднимающиеся от огня (детерминированные позиции). */
function drawSparks(s: Surface, cx: number, cy: number, rng: Rng): void {
  for (let i = 0; i < 12; i++) {
    const x = cx + rng.int(-14, 14);
    const y = cy - rng.int(28, 48);
    s.set(x, y, rng.chance(0.35) ? P.ORANGE_L : P.EMBER_HOT);
  }
}

/**
 * Полный костёр: камни очага + поленья + пламя + искры.
 * Вызывается ПОСЛЕ прохода освещения сцены.
 */
export function drawCampfire(s: Surface, cx = CAMPFIRE_ANCHOR.x, cy = CAMPFIRE_ANCHOR.y, rng?: Rng): void {
  const localRng = rng ?? new Rng(0xcafe01);
  drawHearthStones(s, cx, cy, localRng);
  drawLogs(s, cx, cy);
  drawFlames(s, cx, cy);
  drawSparks(s, cx, cy, localRng);
}

/** Только камни очага и поленья (без пламени). */
export function drawHearthOnly(s: Surface, cx = CAMPFIRE_ANCHOR.x, cy = CAMPFIRE_ANCHOR.y, rng?: Rng): void {
  drawHearthStones(s, cx, cy, rng ?? new Rng(0xcafe01));
  drawLogs(s, cx, cy);
}
