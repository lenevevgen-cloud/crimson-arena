/**
 * Анимированный костёр. Замена campfire.ts с совместимым API.
 *
 *   drawCampfire(s, cx, cy, rng)        без t: канон, байт-в-байт
 *   drawCampfire(s, cx, cy, rng, t)     кадр анимации в момент t (секунды)
 *   fireIntensity(x, y, kind)           без t: канон
 *   fireIntensity(x, y, kind, t)        радиус света дышит вместе с пламенем
 *
 * Цикл FIRE_PERIOD бесшовный: все частоты кратны 1 / FIRE_PERIOD.
 * Зависимости те же, что у канона: палитра, Surface, Rng.
 */
import { P } from './palette';
import type { Surface } from './surface';
import { Rng } from './rng';

export const CAMPFIRE_ANCHOR = { x: 480, y: 438 } as const;

export const FIRE_SHAPE = {
  hearthRx: 38,
  hearthRy: 16,
  flameHalfWidth: 15,
  flameHeight: 36,
} as const;

export const FIRE_LIGHT = {
  floorStart: 1.04,
  floorEnd: 1.78,
  objectStart: 0.8,
  objectEnd: 1.7,
} as const;

/** Длина цикла, секунды. */
export const FIRE_PERIOD = 1.6;

const HEARTH_SEED = 0xcafe01;

// ---------------------------------------------------------------- время

/** Сетка фазы: гасит погрешность float, поэтому t и t + k·T дают один кадр. */
const PHASE_STEPS = 65536;

/** t в секундах -> фаза цикла [0, 1). */
function phaseOf(t: number): number {
  if (!Number.isFinite(t)) return 0;
  const turns = t / FIRE_PERIOD;
  const step = Math.round((turns - Math.floor(turns)) * PHASE_STEPS) % PHASE_STEPS;
  return step / PHASE_STEPS;
}

/** Синус от оборотов, квантованный: младшие биты Math.sin зависят от движка. */
function wave(turns: number): number {
  return Math.round(Math.sin(turns * Math.PI * 2) * 4096) / 4096;
}

/** [циклов за период (целое), сдвиг в оборотах, вес]. Сумма весов = 1. */
type Harmonic = readonly [cycles: number, offset: number, weight: number];

function oscillate(phase: number, harmonics: readonly Harmonic[], shift = 0): number {
  let sum = 0;
  for (const [cycles, offset, weight] of harmonics) {
    sum += weight * wave(cycles * phase + offset + shift);
  }
  return sum;
}

// ----------------------------------------------------------------- свет

/** Размах радиуса света: ±12 %. */
const LIGHT_AMPLITUDE = 0.12;
const LIGHT_HARMONICS: readonly Harmonic[] = [[1, 0.02, 0.82], [3, 0.55, 0.18]];

let lightMemoT = NaN;
let lightMemoScale = 1;

/** Множитель радиуса света в момент t. Мемо: зовётся на каждый пиксель кадра. */
export function fireLightScale(t: number): number {
  if (t !== lightMemoT) {
    lightMemoScale = 1 + LIGHT_AMPLITUDE * oscillate(phaseOf(t), LIGHT_HARMONICS);
    lightMemoT = t;
  }
  return lightMemoScale;
}

export function fireIntensity(x: number, y: number, kind: 'floor' | 'object', t?: number): number {
  const dx = (x - CAMPFIRE_ANCHOR.x) / 158;
  const dy = (y - CAMPFIRE_ANCHOR.y) / 84;
  const e = Math.sqrt(dx * dx + dy * dy);
  const scale = t === undefined ? 1 : fireLightScale(t);
  const { floorStart } = FIRE_LIGHT;
  if (kind === 'floor') {
    // Граница тихой зоны от t не зависит: дышит только внешний край.
    if (e <= floorStart) return 0;
    const floorEnd = FIRE_LIGHT.floorEnd * scale;
    return Math.max(0, Math.min(1, (e - floorStart) / (floorEnd - floorStart)));
  }
  const objectStart = FIRE_LIGHT.objectStart * scale;
  const objectEnd = FIRE_LIGHT.objectEnd * scale;
  if (e >= objectEnd) return 0;
  return Math.max(0, Math.min(1, (objectEnd - e) / (objectEnd - objectStart)));
}

// ------------------------------------------------- очаг (без изменений)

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

// --------------------------------------------------------------- пламя

type Point = readonly [x: number, y: number];

/** Каноничные контуры: x от левого края пламени (cx - 15), y от cy. */
const OUTER: readonly Point[] = [
  [0, 2], [3, -5], [7, -12], [6, -19], [10, -25], [13, -20],
  [15, -23], [17, -14], [21, -8], [23, -1], [24, 3], [0, 3],
];
const MID: readonly Point[] = [
  [5, 1], [6, -5], [9, -11], [8, -17], [11, -13], [14, -18],
  [16, -9], [19, -4], [20, 1], [20, 2], [5, 2],
];
const HOT: readonly Point[] = [
  [9, 1], [9, -4], [11, -9], [12, -5], [14, -10], [15, -3], [15, 1],
];
const GLINTS: readonly Point[] = [[2, -2], [21, -1], [6, -12], [16, -11]];

/** Ось и вершина каноничного пламени в тех же локальных координатах. */
const FLAME_AXIS = 12;
const FLAME_TOP = 25;

interface Motion {
  /** Относительный размах высоты языков. */
  height: number;
  heightWaves: readonly Harmonic[];
  /** Наклон вершины, px. */
  lean: number;
  leanWaves: readonly Harmonic[];
  /** Относительный размах ширины основания. */
  width: number;
  widthWaves: readonly Harmonic[];
}

/** Общее движение тела: задаёт внешний слой, внутренние едут вместе с ним. */
const BODY: Motion = {
  height: 0.22,
  heightWaves: [[1, 0, 0.6], [2, 0.31, 0.4]],
  lean: 4.2,
  leanWaves: [[1, 0.2, 0.65], [2, 0.64, 0.35]],
  width: 0.09,
  widthWaves: [[1, 0.45, 0.5], [2, 0.1, 0.5]],
};
/** Собственные колебания внутренних слоёв поверх тела, на своих частотах. */
const MID_MOTION: Motion = {
  height: 0.1,
  heightWaves: [[2, 0.55, 0.5], [3, 0.12, 0.5]],
  lean: 0.9,
  leanWaves: [[2, 0.9, 0.4], [3, 0.4, 0.6]],
  width: 0.06,
  widthWaves: [[3, 0.7, 1]],
};
const HOT_MOTION: Motion = {
  height: 0.2,
  heightWaves: [[3, 0.25, 0.6], [5, 0.8, 0.4]],
  lean: 1.2,
  leanWaves: [[3, 0.05, 0.5], [5, 0.35, 0.5]],
  width: 0.12,
  widthWaves: [[5, 0.15, 1]],
};

/** Смещает вершину контура по фазе и возвращает её на целочисленную сетку. */
function warp([x, y]: Point, cx: number, cy: number, phase: number, own?: Motion): number[] {
  const up = Math.max(0, -y) / FLAME_TOP;
  const side = x - FLAME_AXIS;
  // Соседние языки качаются со сдвигом, изгиб бежит снизу вверх.
  const tongue = side * 0.03;
  const curl = up * -0.22;

  let height = 1.04 + BODY.height * oscillate(phase, BODY.heightWaves, tongue);
  let lean = BODY.lean * oscillate(phase, BODY.leanWaves, curl);
  let width = 1 + BODY.width * oscillate(phase, BODY.widthWaves) * (1 - up);
  if (own) {
    height *= 1 + own.height * oscillate(phase, own.heightWaves, tongue);
    lean += own.lean * oscillate(phase, own.leanWaves, curl);
    width *= 1 + own.width * oscillate(phase, own.widthWaves) * (1 - up);
  }

  const localX = FLAME_AXIS + side * width + lean * up * Math.sqrt(up);
  const localY = y < 0 ? y * height : y;
  return [cx - FIRE_SHAPE.flameHalfWidth + Math.round(localX), cy + Math.round(localY)];
}

function drawFlames(s: Surface, cx: number, cy: number, phase?: number): void {
  const place = (points: readonly Point[], own?: Motion): number[][] =>
    points.map((p) =>
      phase === undefined
        ? [cx - FIRE_SHAPE.flameHalfWidth + p[0], cy + p[1]]
        : warp(p, cx, cy, phase, own)
    );
  s.fillPoly(place(OUTER), P.ORANGE);
  s.fillPoly(place(MID, MID_MOTION), P.ORANGE_L);
  s.fillPoly(place(HOT, HOT_MOTION), P.FIRE_HOT);
  for (const [x, y] of place(GLINTS)) s.set(x, y, P.ORANGE_L);
}

// --------------------------------------------------------------- искры

const SPARK_COUNT = 12;
/** Доля цикла, когда искра видна; остаток скрывает перезапуск. */
const SPARK_LIFE = 0.86;

/** Каноничная статичная россыпь. */
function drawStaticSparks(s: Surface, cx: number, cy: number, rng: Rng): void {
  for (let i = 0; i < SPARK_COUNT; i++) {
    const x = cx + rng.int(-14, 14);
    const y = cy - rng.int(28, 48);
    s.set(x, y, rng.chance(0.35) ? P.ORANGE_L : P.EMBER_HOT);
  }
}

/** Искра i в фазе цикла: смещение от якоря и цвет, либо null, если погасла. */
function sparkAt(i: number, phase: number): { x: number; y: number; color: number } | null {
  const cycles = i % 3 === 0 ? 2 : 1;
  const turns = cycles * phase + ((i * 5) % SPARK_COUNT) / SPARK_COUNT;
  const age = (turns - Math.floor(turns)) / SPARK_LIFE;
  if (age >= 1) return null;

  const fromX = -8 + ((i * 37) % 13);
  const drift = -6 + ((i * 23) % 13);
  const fromY = 6 + ((i * 7) % 9);
  const topY = 32 + ((i * 11) % 17);
  const rise = 1 - (1 - age) * (1 - age); // быстрый старт, замедление наверху
  const sway = 1.5 * age * wave(age * 1.5 + i * 0.17);

  return {
    x: Math.round(fromX + drift * age + sway),
    y: -Math.round(fromY + (topY - fromY) * rise),
    // Затухание ступенями палитры, без прозрачности.
    color: age < 0.4 ? P.ORANGE_L : age < 0.78 ? P.EMBER_HOT : P.EMBER,
  };
}

function drawAnimatedSparks(s: Surface, cx: number, cy: number, phase: number): void {
  for (let i = 0; i < SPARK_COUNT; i++) {
    const spark = sparkAt(i, phase);
    if (spark) s.set(cx + spark.x, cy + spark.y, spark.color);
  }
}

// ----------------------------------------------------------------- API

/**
 * Без t рисует канон и расходует rng как канон.
 * С t переданный rng не читается: камни берут фиксированный сид, иначе общий
 * rng сцены сдвигал бы их от кадра к кадру. Если камни очага должны идти от
 * rng сцены, рисуйте drawHearthOnly(s, cx, cy, rng) и поверх drawFireOnly.
 */
export function drawCampfire(
  s: Surface,
  cx: number = CAMPFIRE_ANCHOR.x,
  cy: number = CAMPFIRE_ANCHOR.y,
  rng?: Rng,
  t?: number
): void {
  if (t === undefined) {
    const localRng = rng ?? new Rng(HEARTH_SEED);
    drawHearthStones(s, cx, cy, localRng);
    drawLogs(s, cx, cy);
    drawFlames(s, cx, cy);
    drawStaticSparks(s, cx, cy, localRng);
    return;
  }
  drawHearthOnly(s, cx, cy);
  drawFireOnly(s, cx, cy, t);
}

/** Камни и поленья: неподвижны, от t не зависят. */
export function drawHearthOnly(
  s: Surface,
  cx: number = CAMPFIRE_ANCHOR.x,
  cy: number = CAMPFIRE_ANCHOR.y,
  rng?: Rng
): void {
  drawHearthStones(s, cx, cy, rng ?? new Rng(HEARTH_SEED));
  drawLogs(s, cx, cy);
}

/** Только подвижная часть (пламя и искры) для отдельного слоя поверх очага. */
export function drawFireOnly(s: Surface, cx: number, cy: number, t: number): void {
  const phase = phaseOf(t);
  drawFlames(s, cx, cy, phase);
  drawAnimatedSparks(s, cx, cy, phase);
}
