/**
 * ГЛАВНОЕ МЕНЮ «ПЕПЕЛЬНАЯ АРЕНА» — полный детерминированный генератор сцены 960×640.
 *
 * Сюжет: лагерь выживших у костра в обломках космического корабля.
 * Тон: обломки + костёр = дом, тление, а не пожар.
 *
 * КАЧЕСТВО / ГАРАНТИИ:
 *   • Никакого Math.random: вся вариативность — от фиксированных сидов через Rng.
 *   • Каждый пиксель — индекс в документированной палитре (palette.ts), поэтому
 *     в сцене не может быть ни одного недокументированного цвета.
 *   • Чистого #000000 в сцене нет (самый тёмный тон — #1a1c2a).
 *   • ТИХИЕ ЗОНЫ (background.ts): полоса вдоль линии четырёх слотов героев и круг
 *     вокруг костра — чистый пол #141018, без деталей и без подсветки.
 *   • Свет: холодный от горизонта (сверху), тёплый от костра (снизу) — локально,
 *     свет костра не выходит за пределы своей зоны.
 *
 * ПОРЯДОК СЛОЁВ (глубина плана):
 *   1. Горизонт: слабое зарево дальнего пожара + сине-серая дымка
 *   2. Земля: воронка от крушения с рваным краем и ободом выброшенного грунта
 *   3. Обломки корабля: рваный отрыв корпуса, торчащая обшивка, сломанные опоры
 *   4. Наклонная мачта обломков
 *   5. Камни-обелиски разного размера
 *   6. Средний план: обгоревший штурвал, ящик снаряжения, панели обшивки
 *   7. Передний план: ящики припасов у костра, мусор, камни
 *   8. Проход света костра (по цепочке тонов палитры)
 *   9. Костёр: камни очага, поленья, ядро огня, искры
 *  10. Дымка у горизонта
 */

import { P, SCENE_HEX, LIT_CHAIN } from './palette';
import { Surface, pointInPoly } from './surface';
import { Rng } from './rng';
import {
  CAMPFIRE_ANCHOR,
  CANVAS,
  CanvasSpec,
  FIRE_CLEARING,
  MENU_SLOTS,
  fireEllipseRadius,
  heroZoneBlend,
  ringArcY,
  isFireClearing,
  isHeroBand,
  isQuiet,
} from './background';
import { drawCampfire } from './campfire';
import { drawCampfire as drawCampfireModule, drawHearthOnly, drawFireOnly } from './animatedCampfire';

export const SCENE_W = 960;
export const SCENE_H = 640;

/** Фиксированные сиды сцены (детерминизм). */
const SEED_SCENE = 0x50f1a5;
const SEED_GROUND = 0x9a17c3;
const SEED_WRECK = 0x2b7d41;
const SEED_DEBRIS = 0x77e2b9;

/** Горизонт (дальняя кромка мира). */
const HORIZON_Y = 42;

/** Матрица дизеринга Байера 4×4 — классический пиксель-арт переход без «сетки». */
const BAYER4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

function dither(x: number, y: number): number {
  return (BAYER4[y & 3][x & 3] + 0.5) / 16;
}

/* ------------------------------------------------------------------ */
/* Утилиты геометрии                                                   */
/* ------------------------------------------------------------------ */

/** Рваный замкнутый контур: кольцо с неровным радиусом (воронка, обломки). */
function raggedRing(
  cx: number,
  cy: number,
  rx: number,
  ry: number,
  count: number,
  jitter: number,
  rng: Rng
): number[][] {
  const pts: number[][] = [];
  for (let i = 0; i < count; i++) {
    const a = (i / count) * Math.PI * 2;
    const k = 1 + rng.range(-jitter, jitter) + Math.sin(a * 2.7 + 1.3) * jitter * 0.35;
    pts.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]);
  }
  return pts;
}

/** Смещение от центра к тени: тени падают ОТ костра (костёр внизу по центру). */
function shadowDir(x: number, y: number): [number, number] {
  const dx = x - CAMPFIRE_ANCHOR.x;
  const dy = (y - CAMPFIRE_ANCHOR.y) * 0.6;
  const len = Math.hypot(dx, dy) || 1;
  return [dx / len, dy / len];
}

/** Мягкая контактная тень под объектом. */
function contactShadow(s: Surface, x: number, y: number, rx: number, ry: number): void {
  const [dx, dy] = shadowDir(x, y);
  s.fillEllipse(x + dx * rx * 0.5, y + dy * ry * 0.7, rx, ry, P.FLOOR_D3, 0);
}

/* ------------------------------------------------------------------ */
/* 1. Горизонт: дальний пожар + дымка                                  */
/* ------------------------------------------------------------------ */

function drawFarHorizon(s: Surface, rng: Rng): void {
  // холодная дымка: CYAN_DIM2 наверху, плавный сход к полу через дизеринг
  // градиент неба растянут на весь верхний край холста (пункт 2): без жёсткого края на y=0
  const skyTop = s.Y0;
  const skySpan = HORIZON_Y + 26 - skyTop;
  for (let y = s.Y0; y < HORIZON_Y + 26; y++) {
    const t = Math.min(1, Math.max(0, 1 - (y - skyTop) / skySpan));
    for (let x = s.X0; x < s.X1; x++) {
      const top = t > 0.5 && dither(x, y) < (t - 0.5) * 2 ? P.CYAN_DIM : P.CYAN_DIM2;
      if (dither(x, y) < t * 0.95) s.set(x, y, top, 0);
      else s.set(x, y, P.FLOOR, 0);
    }
  }
  // слабое зарево тлеющего дальнего пожара (слева, у самой кромки мира)
  const gx = 176;
  for (let y = 0; y < HORIZON_Y + 10; y++) {
    for (let x = 0; x < 620; x++) {
      const dx = (x - gx) / 330;
      const dy = (y - 18) / 26;
      const d = Math.sqrt(dx * dx + dy * dy);
      const heat = Math.max(0, 1 - d);
      if (heat <= 0.1) continue;
      const cur = s.get(x, y);
      if (cur !== P.CYAN_DIM2 && cur !== P.CYAN_DIM && cur !== P.FLOOR) continue;
      const warm = heat > 0.78 ? P.DUST_W0 : heat > 0.45 ? P.FLOOR_D1 : P.CYAN_DIM2;
      if (dither(x, y) < heat * 0.85) s.paint(x, y, warm);
    }
  }
  // редкие искры дальнего пожара
  for (let i = 0; i < 14; i++) {
    s.set(gx + rng.int(-190, 190), rng.int(8, 30), rng.chance(0.3) ? P.EMBER : P.EMBER_HOT, 0);
  }
  // тёмный гребень дальнего завала на горизонте
  for (let x = s.X0; x < s.X1; x++) {
    const h =
      HORIZON_Y +
      Math.round(Math.sin(x * 0.021) * 2.2 + Math.sin(x * 0.0057) * 3.2 + Math.sin(x * 0.061) * 1.1);
    for (let y = h; y < HORIZON_Y + 2; y++) {
      if (dither(x, y) < 0.55) s.set(x, y, P.FLOOR_D3, 0);
    }
  }
}

/* ------------------------------------------------------------------ */
/* 2. Земля                                                            */
/* ------------------------------------------------------------------ */

function drawGround(s: Surface, rng: Rng): void {
  // Мягкие перепады грунта: тонкие ступени тонов, без контрастных «блёбов»
  for (let i = 0; i < 46; i++) {
    const cx = rng.range(s.X0 - 60, s.X1 + 60);
    const cy = rng.range(HORIZON_Y + 10, s.Y1 + 20);
    const rx = rng.range(60, 210);
    const ry = rx * rng.range(0.14, 0.26);
    const seedA = rng.range(0, 10);
    const seedB = rng.range(0, 10);
    if (isFireClearing(cx, cy)) continue;
    for (let y = Math.max(s.Y0, (cy - ry) | 0); y <= Math.min(s.Y1 - 1, (cy + ry) | 0); y++) {
      for (let x = Math.max(s.X0, (cx - rx) | 0); x <= Math.min(s.X1 - 1, (cx + rx) | 0); x++) {
        const dx = (x - cx) / rx;
        const dy = (y - cy) / ry;
        const ang = Math.atan2(dy, dx);
        const wobble =
          1 +
          Math.sin(ang * 3 + seedA) * 0.16 +
          Math.sin(ang * 7 + seedB) * 0.09 +
          Math.sin(ang * 13 + seedA * 2) * 0.05;
        const e = Math.sqrt(dx * dx + dy * dy) / wobble;
        if (e > 1) continue;
        if (e > 0.74) {
          if (dither(x, y) < (1 - e) / 0.26) s.set(x, y, P.FLOOR_D1, 0);
        } else {
          s.set(x, y, P.FLOOR_D1, 0);
        }
      }
    }
  }
  // Следы и вмятины от тяжёлого грунта (редкие, вытянутые)
  for (let i = 0; i < 26; i++) {
    const cx = rng.range(s.X0, s.X1);
    const cy = rng.range(HORIZON_Y + 30, s.Y1);
    const len = rng.range(30, 120);
    const ang = rng.range(-0.5, 0.5);
    const wid = rng.range(5, 16);
    for (let k = 0; k < len; k++) {
      const x = Math.round(cx + Math.cos(ang) * k);
      const y = Math.round(cy + Math.sin(ang) * k * 0.4);
      const off = Math.round(Math.sin(k * 0.3) * wid * 0.4);
      for (let w = -off; w <= off; w++) {
        const yy = y + w;
        if (!s.inside(x, yy) || isQuiet(x, yy)) continue;
        if (dither(x, yy) < 0.75) s.set(x, yy, P.FLOOR_D2, 0);
      }
    }
  }
  // Пепел: мелкие локальные наносы
  for (let i = 0; i < 150; i++) {
    const cx = rng.range(s.X0, s.X1);
    const cy = rng.range(HORIZON_Y + 24, s.Y1);
    const rx = rng.range(10, 34);
    const ry = rx * rng.range(0.14, 0.34);
    const seedA = rng.range(0, 10);
    if (isFireClearing(cx, cy)) continue;
    for (let y = Math.max(s.Y0, (cy - ry) | 0); y <= Math.min(s.Y1 - 1, (cy + ry) | 0); y++) {
      for (let x = Math.max(s.X0, (cx - rx) | 0); x <= Math.min(s.X1 - 1, (cx + rx) | 0); x++) {
        const dx = (x - cx) / rx;
        const dy = (y - cy) / ry;
        const ang = Math.atan2(dy, dx);
        const wobble = 1 + Math.sin(ang * 4 + seedA) * 0.24 + Math.sin(ang * 9 + seedA) * 0.11;
        const e = Math.sqrt(dx * dx + dy * dy) / wobble;
        if (e > 1) continue;
        if (e > 0.5) {
          if (dither(x, y) < (1 - e) / 0.5) s.set(x, y, P.ASH, 0);
        } else {
          s.set(x, y, P.ASH, 0);
        }
      }
    }
  }
  // высохшие трещины земли
  for (let i = 0; i < 52; i++) {
    let x = rng.range(s.X0, s.X1);
    let y = rng.range(HORIZON_Y + 40, s.Y1 - 10);
    let a = rng.range(0, Math.PI * 2);
    const len = rng.int(6, 20);
    for (let k = 0; k < len; k++) {
      a += rng.range(-0.8, 0.8);
      const nx = x + Math.cos(a);
      const ny = y + Math.sin(a) * 0.45;
      if (!isQuiet(nx, ny)) {
        s.set(nx, ny, P.FLOOR_D2, 0);
        if (rng.chance(0.3)) s.set(nx, ny - 1, P.FLOOR_D1, 0);
      }
      x = nx;
      y = ny;
    }
  }
  // мелкая галька
  for (let i = 0; i < 460; i++) {
    const x = rng.int(s.X0, s.X1 - 1);
    const y = rng.int(HORIZON_Y + 8, s.Y1 - 1);
    if (isQuiet(x, y)) continue;
    const depth = y / SCENE_H;
    if (rng.chance(0.5 + depth * 0.35)) {
      s.set(x, y, rng.chance(0.55) ? P.PACKED : P.ASH, 0);
    }
  }
}

/**
 * Финальное принудительное затирание тихих зон.
 * Вызывается ПОСЛЕ отрисовки всех объектов: ничто не может оставить деталь
 * в полосе под героями или в круге у костра. Сам костёр (зона очага) не трогаем.
 */
function enforceQuietZones(s: Surface): void {
  for (let y = s.Y0; y < s.Y1; y++) {
    for (let x = s.X0; x < s.X1; x++) {
      const hx = (x - HEARTH_ZONE.x) / HEARTH_ZONE.rx;
      const hy = (y - HEARTH_ZONE.y) / HEARTH_ZONE.ry;
      if (hx * hx + hy * hy <= 1) continue; // очаг и пламя — исключение
      const q = quietBlend(x, y);
      if (q >= 1) {
        s.set(x, y, P.FLOOR, 0);
      } else if (q > 0 && dither(x, y) > q) {
        s.set(x, y, P.FLOOR, 0);
      }
    }
  }
}

/**
 * Степень «тишины» пикселя: 1 — строго чистый пол, 0 — обычная земля.
 * Значения между 0 и 1 дают мягкий дизерингованный переход на границе зоны.
 */
export function quietBlend(x: number, y: number): number {
  // зоны под героями (footprint + запас)
  let best = heroZoneBlend(x, y);
  // круг вокруг костра
  const e = fireEllipseRadius(x, y);
  if (e <= 1) best = 1;
  else best = Math.max(best, 1 - ((e - 1) * 62) / 9);
  return Math.max(0, Math.min(1, best));
}

/** Зачистка тихих зон: внутри — строго чистый пол #141018, на границе — мягкий дизеринг. */
function clearQuietZones(s: Surface): void {
  for (let y = s.Y0; y < s.Y1; y++) {
    for (let x = s.X0; x < s.X1; x++) {
      const q = quietBlend(x, y);
      if (q >= 1) {
        s.set(x, y, P.FLOOR, 0);
      } else if (q > 0) {
        if (dither(x, y) > q) s.set(x, y, P.FLOOR, 0);
      }
    }
  }
}

/* ------------------------------------------------------------------ */
/* 3. Воронка от крушения                                              */
/* ------------------------------------------------------------------ */

function drawCrashFunnel(s: Surface, rng: Rng): void {
  const cx = 452;
  const cy = 132;
  const rx = 292;
  const ry = 62;

  const inner = raggedRing(cx, cy, rx, ry, 38, 0.12, rng);

  // обод выброшенного грунта: наружный контур с неровной толщиной
  // (нижняя кромка ограничена, чтобы обод не заходил в тихую полосу под героев)
  const outer: number[][] = inner.map((pt, i) => {
    const a = (i / inner.length) * Math.PI * 2;
    const down = Math.max(0, Math.sin(a)); // ближняя сторона — обод толще
    const thickness = rng.range(4, 10) + down * rng.range(8, 22);
    const nx = (pt[0] - cx) / rx;
    const ny = (pt[1] - cy) / ry;
    const len = Math.hypot(nx, ny) || 1;
    const ox = pt[0] + (nx / len) * thickness;
    const oy = Math.min(pt[1] + (ny / len) * thickness, 219);
    return [ox, oy];
  });

  const x0 = Math.max(s.X0, (cx - rx - 50) | 0);
  const x1 = Math.min(s.X1 - 1, (cx + rx + 50) | 0);
  const y0 = Math.max(s.Y0, (cy - ry - 40) | 0);
  const y1 = Math.min(s.Y1 - 1, (cy + ry + 56) | 0);

  // 3.1 дно воронки — темнее к центру
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      if (!pointInPoly(inner, x + 0.5, y + 0.5)) continue;
      if (isQuiet(x, y)) continue;
      const e = Math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2);
      let tone: number;
      if (e < 0.3) tone = P.FLOOR_D2;
      else if (e < 0.58) tone = P.FLOOR_D1;
      else if (e < 0.86) tone = P.FLOOR_D1;
      else tone = P.FLOOR;
      // верхняя стенка ловит холодное зарево горизонта
      if (y < cy - ry * 0.34 && e > 0.42 && e < 0.9) tone = P.PACKED;
      // нижняя стенка — в глубокой тени
      if (y > cy + ry * 0.24 && e > 0.5) tone = P.FLOOR_D2;
      s.set(x, y, tone, 0);
    }
  }
  // 3.1b щебень и трещины на дне воронки — воронка не должна быть пустотой
  for (let i = 0; i < 90; i++) {
    const a = rng.range(0, Math.PI * 2);
    const rr = Math.sqrt(rng.float()) * 0.94;
    const x = Math.round(cx + Math.cos(a) * rx * rr);
    const y = Math.round(cy + Math.sin(a) * ry * rr);
    if (!s.inside(x, y) || isQuiet(x, y)) continue;
    if (!pointInPoly(inner, x + 0.5, y + 0.5)) continue;
    const r = rng.range(1, 3.4);
    s.fillEllipse(x, y, r, r * 0.7, P.FLOOR_D2);
    s.set(x, y - 1, P.PACKED);
  }
  for (let i = 0; i < 26; i++) {
    let x = cx + rng.range(-rx * 0.85, rx * 0.85);
    let y = cy + rng.range(-ry * 0.7, ry * 0.7);
    let a = rng.range(0, Math.PI * 2);
    for (let k = 0; k < rng.int(6, 16); k++) {
      a += rng.range(-0.7, 0.7);
      const nx = x + Math.cos(a);
      const ny = y + Math.sin(a) * 0.5;
      if (pointInPoly(inner, nx + 0.5, ny + 0.5) && !isQuiet(nx, ny)) {
        s.set(nx, ny, P.FLOOR_D3);
      }
      x = nx;
      y = ny;
    }
  }

  // 3.2 обод: тёплый выброшенный грунт, рыхлый и неровный
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      if (!pointInPoly(outer, x + 0.5, y + 0.5)) continue;
      if (pointInPoly(inner, x + 0.5, y + 0.5)) continue;
      if (isQuiet(x, y)) continue;
      const warm = y > cy - ry * 0.3;
      s.set(x, y, warm ? P.DUST_W0 : P.ASH, 0);
      if (dither(x, y) < 0.42) s.set(x, y, warm ? P.DUST_W1 : P.PACKED, 0);
      // подсвеченный внешний край обода — ловит зарево горизонта
      if (!pointInPoly(outer, x + 0.5, y + 3.5) && y < cy) s.set(x, y, P.FLOOR_D1, 0);
    }
  }
  // 3.2b щебень вдоль ближнего обода — воронка «выбросила» грунт наружу
  for (let i = 0; i < 220; i++) {
    const a = rng.range(0.12, Math.PI - 0.12);
    const rr = rng.range(1.0, 1.22);
    const x = Math.round(cx + Math.cos(a) * rx * rr);
    const y = Math.round(cy + Math.sin(a) * ry * rr);
    if (!s.inside(x, y) || isQuiet(x, y)) continue;
    s.set(x, y, rng.chance(0.55) ? P.DUST_W1 : P.STEEL_D1);
    if (rng.chance(0.25)) s.set(x + 1, y, P.DUST_W0);
  }
  // 3.3 кромки: тень внутренней стенки + подсвеченный внешний край
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      const inInner = pointInPoly(inner, x + 0.5, y + 0.5);
      const inOuter = pointInPoly(outer, x + 0.5, y + 0.5);
      if (inInner && !inOuter) {
        if (dither(x, y) < 0.8) s.set(x, y, y < cy ? P.FLOOR_D1 : P.FLOOR_D3, 0);
      } else if (!inInner && inOuter && dither(x, y) < 0.25) {
        s.set(x, y, P.FLOOR_D2, 0);
      }
    }
  }

  // 3.4 пара камней на кромке воронки
  const rimStones: [number, number, number][] = [
    [206, 194, 12],
    [712, 184, 9],
  ];
  for (const [sx, sy, r] of rimStones) {
    contactShadow(s, sx, sy + 2, r * 1.15, r * 0.44);
    s.fillEllipse(sx, sy, r, r * 0.72, P.STEEL_D1);
    s.fillEllipse(sx - r * 0.24, sy - r * 0.26, r * 0.6, r * 0.4, P.STEEL_D2);
    s.fillEllipse(sx - r * 0.34, sy - r * 0.36, r * 0.26, r * 0.16, P.STEEL_L);
    s.speckle(sx - r, sy - r * 0.7, r * 2, r * 1.4, P.RUST, rng.float, 0.1);
  }

  // 3.5 отслоение вокруг воронки
  for (let i = 0; i < 120; i++) {
    const a = rng.range(0, Math.PI * 2);
    const rr = rng.range(1.02, 1.3);
    const x = Math.round(cx + Math.cos(a) * rx * rr);
    const y = Math.round(cy + Math.sin(a) * ry * rr);
    if (!s.inside(x, y) || isQuiet(x, y)) continue;
    s.set(x, y, rng.chance(0.5) ? P.STEEL_D1 : P.DUST_W0);
  }
}

/* ------------------------------------------------------------------ */
/* 4. Обломки корабля                                                  */
/* ------------------------------------------------------------------ */

/** Вертикальный диапазон полигона в колонке x (для вертикального затенения). */
function columnSpan(pts: number[][], x: number): [number, number] | null {
  let minY = Infinity;
  let maxY = -Infinity;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const xi = pts[i][0];
    const yi = pts[i][1];
    const xj = pts[j][0];
    const yj = pts[j][1];
    if (xi === xj) continue;
    if (x + 0.5 < Math.min(xi, xj) || x + 0.5 > Math.max(xi, xj)) continue;
    const t = (x + 0.5 - xi) / (xj - xi);
    const y = yi + (yj - yi) * t;
    if (y < minY) minY = y;
    if (y > maxY) maxY = y;
  }
  if (minY === Infinity) return null;
  return [minY, maxY];
}

/**
 * Обломок корпуса: читается как объёмный кусок обшивки с рваным отрывом —
 * криволинейный верхний край, затенение по вертикали, рваный низ, швы обшивки,
 * торчащие листы, сломанные опоры и тление ТОЛЬКО в разломе.
 */
function drawWreckChunk(
  s: Surface,
  rng: Rng,
  hull: { top: number[][]; tear: number[][]; bottom: number[][] },
  opts: { embers: boolean }
): void {
  const top = hull.top;
  const bottom = hull.bottom;
  const tear = hull.tear;

  const all = [...top, ...tear, ...bottom];
  const xs = all.map((p) => p[0]);
  const ys = all.map((p) => p[1]);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);

  contactShadow(s, (minX + maxX) / 2, maxY + 4, (maxX - minX) * 0.5, 9);

  const poly = [...top, ...tear, ...bottom];

  // объём: свет сверху-слева, тень снизу-справа
  for (let x = Math.floor(minX); x <= Math.ceil(maxX); x++) {
    const span = columnSpan(poly, x);
    if (!span) continue;
    const [yTop, yBot] = span;
    const h = Math.max(1, yBot - yTop);
    for (let y = Math.floor(yTop); y <= Math.ceil(yBot); y++) {
      const t = (y - yTop) / h;
      const sideBias = x < minX + (maxX - minX) * 0.32 ? -0.12 : x > minX + (maxX - minX) * 0.72 ? 0.1 : 0;
      const v = t + sideBias;
      let tone: number;
      if (v < 0.04) tone = P.STEEL_L;
      else if (v < 0.12) tone = P.STEEL;
      else if (v < 0.4) tone = P.STEEL_D2;
      else if (v < 0.72) tone = P.STEEL_D1;
      else tone = P.INK;
      if (v > 0.72 && rng.chance(0.25)) tone = P.STEEL_D1;
      s.set(x, y, tone, 1);
    }
  }
  // швы обшивки (тёмные) с бликом рядом
  for (let i = 1; i < top.length - 1; i++) {
    const [tx, ty] = top[i];
    const bx = tx + rng.range(-3, 3);
    const by = ty + rng.range(16, 38);
    s.line(tx + 1, ty + 2, bx, by, P.INK);
    s.line(tx + 2, ty + 2, bx + 1, by - 1, P.STEEL_D2);
  }
  // продольные швы
  for (let k = 0; k < 2; k++) {
    const off = 10 + k * 13;
    for (let i = 0; i < top.length - 1; i++) {
      s.set(top[i][0] + off, top[i][1] + off * 0.6, P.INK);
      s.set(top[i][0] + off + 1, top[i][1] + off * 0.6, P.STEEL_D2);
    }
  }

  // рваный отрыв (разлом) — тёмная сердцевина
  s.fillPoly(tear, P.INK);

  // тление ТОЛЬКО в разломе
  if (opts.embers) {
    const fx = tear[0][0] - 3;
    const fy = (tear[0][1] + tear[tear.length - 1][1]) / 2;
    const crack: number[][] = [];
    let cx = fx;
    let cy = fy;
    for (let i = 0; i < 10; i++) {
      crack.push([cx, cy]);
      cx -= rng.range(3, 7);
      cy += rng.range(-7, 8);
    }
    for (const [x, y] of crack) {
      s.set(x, y, P.EMBER);
      s.set(x, y + 1, P.EMBER_HOT);
      if (rng.chance(0.45)) s.set(x - 1, y, P.DUST_W2);
    }
    // тёплое пятно на земле под разломом
    for (let i = 0; i < 150; i++) {
      const x = Math.round(fx + rng.range(-34, 20));
      const y = Math.round(fy + rng.range(-2, 38));
      if (!s.inside(x, y) || isQuiet(x, y)) continue;
      if (dither(x, y) < 0.55) s.set(x, y, rng.chance(0.65) ? P.DUST_W0 : P.DUST_W1, 0);
    }
    // аварийный огонёк
    s.set(Math.round(fx - 30), Math.round(fy - 8), P.CYAN);
    s.fillEllipse(Math.round(fx - 30), Math.round(fy - 8), 5, 4, P.CYAN_DIM);
    s.set(Math.round(fx - 30), Math.round(fy - 9), P.CYAN_WARM);
  }

  // рваный низ обломка — тени и сколы
  for (let i = 0; i < bottom.length - 1; i++) {
    s.line(bottom[i][0], bottom[i][1], bottom[i + 1][0], bottom[i + 1][1], P.INK);
  }

  // выбоины и пробоины
  for (let i = 0; i < 8; i++) {
    const x = rng.range(minX + 12, maxX - 14);
    const y = rng.range(minY + 10, maxY - 12);
    if (!pointInPoly(poly, x, y)) continue;
    const r = rng.range(2.5, 6);
    s.fillEllipse(x, y, r, r * 0.72, P.INK);
    s.fillEllipse(x - r * 0.25, y - r * 0.3, r * 0.55, r * 0.32, P.FLOOR_D3);
  }

  // торчащие куски обшивки
  const plates = rng.int(4, 7);
  for (let i = 0; i < plates; i++) {
    const a = rng.range(Math.PI * 0.2, Math.PI * 0.8);
    const bx = rng.range(minX + 8, maxX - 10);
    const by = rng.range(minY + 8, maxY - 8);
    const len = rng.range(14, 32);
    const wid = rng.range(6, 12);
    const tipX = bx + Math.cos(a) * len;
    const tipY = by + Math.sin(a) * len * 0.7;
    const nx = -Math.sin(a) * wid * 0.5;
    const ny = Math.cos(a) * wid * 0.5;
    const plate = [
      [bx + nx, by + ny],
      [tipX + nx * 0.6, tipY + ny * 0.6],
      [tipX - nx * 0.6, tipY - ny * 0.6],
      [bx - nx, by - ny],
    ];
    s.fillPoly(plate, P.STEEL_D1);
    s.strokePoly(plate, P.INK, true);
    s.line(bx + nx * 0.4, by + ny * 0.4, tipX + nx * 0.25, tipY + ny * 0.25, P.STEEL_L);
  }

  // сломанные опоры под наклоном
  const struts = rng.int(3, 5);
  for (let i = 0; i < struts; i++) {
    const a = rng.range(Math.PI * 0.55, Math.PI * 0.95);
    const bx = rng.range(minX + 10, maxX - 10);
    const by = rng.range(minY + 14, maxY - 6);
    const len = rng.range(28, 64);
    const ex = bx + Math.cos(a) * len;
    const ey = by + Math.sin(a) * len * 0.55;
    s.line(bx, by, ex, ey, P.INK);
    s.line(bx, by - 1, ex, ey - 1, P.STEEL_D1);
    s.line(bx, by - 2, bx + (ex - bx) * 0.6, by - 2 + (ey - by) * 0.6, P.STEEL_D2);
    s.line(ex - 2, ey - 2, ex + 2, ey + 1, P.INK);
  }

  // ржавые потёки
  for (let i = 0; i < 70; i++) {
    const x = Math.round(rng.range(minX, maxX));
    const y = Math.round(rng.range(minY, maxY));
    if (!pointInPoly(poly, x + 0.5, y + 0.5)) continue;
    if (rng.chance(0.45)) s.set(x, y, P.RUST);
  }
}

function drawWreck(s: Surface, rng: Rng): void {
  // Главный обломок: рваная стенка корпуса с пробитыми листами обшивки
  const chunkA = {
    top: [
      [150, 158],
      [170, 138],
      [186, 140],
      [206, 118],
      [224, 122],
      [246, 100],
      [268, 96],
      [292, 82],
      [312, 88],
      [336, 74],
      [356, 82],
      [382, 78],
      [400, 94],
      [418, 104],
    ],
    tear: [
      [432, 116],
      [420, 126],
      [434, 136],
      [418, 148],
      [428, 160],
      [410, 168],
    ],
    bottom: [
      [392, 176],
      [368, 170],
      [352, 182],
      [326, 170],
      [306, 180],
      [282, 166],
      [258, 176],
      [234, 162],
      [208, 172],
      [186, 158],
      [166, 166],
    ],
  };
  drawWreckChunk(s, rng, chunkA, { embers: true });

  // Второй, меньший кусок — справа, холоднее, без тления
  const chunkB = {
    top: [
      [534, 168],
      [548, 146],
      [566, 150],
      [586, 128],
      [606, 132],
      [628, 114],
      [650, 120],
      [672, 132],
      [692, 148],
    ],
    tear: [
      [706, 158],
      [694, 168],
      [704, 176],
      [690, 182],
    ],
    bottom: [
      [664, 186],
      [640, 178],
      [614, 188],
      [586, 178],
      [560, 184],
      [542, 176],
    ],
  };
  drawWreckChunk(s, rng, chunkB, { embers: false });

  // Отброшенная панель обшивки у правого края
  const panel: number[][] = [
    [744, 192],
    [788, 178],
    [824, 188],
    [818, 208],
    [776, 214],
    [742, 208],
  ];
  s.fillPoly(panel, P.STEEL_D1);
  s.strokePoly(panel, P.INK, true);
  s.line(752, 194, 814, 194, P.STEEL_D2);
  s.line(760, 202, 800, 200, P.STEEL_D2);

  // Третий фрагмент в середине воронки: разорванный грузовой модуль
  const chunkC = {
    top: [
      [452, 132],
      [468, 118],
      [492, 114],
      [512, 122],
      [524, 136],
    ],
    tear: [
      [532, 146],
      [524, 154],
      [530, 160],
    ],
    bottom: [
      [510, 164],
      [486, 166],
      [462, 158],
    ],
  };
  drawWreckChunk(s, rng, chunkC, { embers: false });
}

/** Кабели, протянутые от обломков к лагерю — связь заднего плана с костром. */
function drawCampCables(s: Surface, rng: Rng): void {
  // Маршруты идут по флангам, огибая тихую полосу под героев
  const routes: [number, number][][] = [
    [
      [304, 180],
      [214, 196],
      [152, 250],
      [118, 330],
      [176, 414],
      [252, 452],
    ],
    [
      [330, 188],
      [236, 208],
      [172, 268],
      [136, 352],
      [196, 430],
      [276, 466],
    ],
    [
      [548, 184],
      [700, 196],
      [790, 250],
      [836, 330],
      [782, 410],
      [700, 448],
    ],
    [
      [566, 190],
      [726, 212],
      [812, 276],
      [858, 356],
      [806, 434],
      [724, 470],
    ],
  ];
  for (const route of routes) {
    for (let i = 0; i < route.length - 1; i++) {
      const [ax, ay] = route[i];
      const [bx, by] = route[i + 1];
      const steps = Math.max(2, Math.round(Math.hypot(bx - ax, by - ay) / 2));
      for (let k = 0; k <= steps; k++) {
        const t = k / steps;
        const x = ax + (bx - ax) * t + Math.sin(t * 5.5 + i) * 5;
        const y = ay + (by - ay) * t + Math.sin(t * 3.1 + i) * 3;
        if (isQuiet(x, y)) continue;
        s.set(x, y, P.SCREE);
        if (k % 12 === 0) s.set(x, y + 1, P.INK);
      }
    }
  }
  // небольшие «разрывы» и обломки на кабелях
  for (let i = 0; i < 26; i++) {
    const x = rng.int(100, 860);
    const y = rng.int(200, 440);
    if (isQuiet(x, y)) continue;
    s.set(x, y, P.STEEL_D1);
  }
}

/* ------------------------------------------------------------------ */
/* 4b. Упавшая магистраль и завалы обломков (средний план)            */
/* ------------------------------------------------------------------ */

/** Упавшая труба/магистраль: длинная цилиндрическая деталь с бликом. */
function drawFallenPipe(s: Surface, x0: number, y0: number, x1: number, y1: number, w: number): void {
  const steps = Math.max(2, Math.round(Math.hypot(x1 - x0, y1 - y0)));
  const nx = -(y1 - y0) / steps;
  const ny = (x1 - x0) / steps;
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const x = x0 + (x1 - x0) * t;
    const y = y0 + (y1 - y0) * t;
    s.fillEllipse(x, y, w * 0.5, w * 0.42, P.STEEL_D1);
    s.set(Math.round(x + nx * 0.35), Math.round(y + ny * 0.35), P.STEEL_D2);
    s.set(Math.round(x - nx * 0.3), Math.round(y - ny * 0.3), P.INK);
  }
}

/** Завал обломков: несколько тёмных кусков разного размера. */
function drawDebrisPile(
  s: Surface,
  rng: Rng,
  cx: number,
  cy: number,
  count: number,
  spread: number,
  scale: number
): void {
  for (let i = 0; i < count; i++) {
    const x = cx + rng.range(-spread, spread);
    const y = cy + rng.range(-spread * 0.45, spread * 0.45);
    if (isQuiet(x, y)) continue;
    const r = rng.range(6, 16) * scale;
    const poly: number[][] = [];
    const n = rng.int(4, 6);
    for (let k = 0; k < n; k++) {
      const a = (k / n) * Math.PI * 2 + rng.range(-0.3, 0.3);
      const rr = r * rng.range(0.6, 1.15);
      poly.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr * 0.62]);
    }
    contactShadow(s, x, y + r * 0.4, r * 0.9, r * 0.3);
    s.fillPoly(poly, P.STEEL_D1);
    s.fillPoly(
      poly.map((p) => [p[0] - r * 0.16, p[1] - r * 0.2]),
      P.STEEL_D2
    );
    s.strokePoly(poly, P.INK, true);
    if (rng.chance(0.5)) s.set(Math.round(x - r * 0.3), Math.round(y - r * 0.3), P.STEEL_L);
  }
}

/** Котелок на камне — признак лагеря, а не склада. */
function drawCampPot(s: Surface, x: number, y: number): void {
  s.fillEllipse(x, y + 3, 9, 4, P.FLOOR_D3);
  s.fillEllipse(x - 1, y - 1, 7.5, 4.2, P.STEEL_D1);
  s.fillEllipse(x - 2, y - 2.4, 5, 2.6, P.STEEL_D2);
  s.fillEllipse(x - 2, y - 2.8, 3, 1.4, P.DUST_W2);
  s.line(x + 6, y - 2, x + 11, y - 5, P.INK);
  s.line(x + 6, y - 3, x + 11, y - 6, P.STEEL_D1);
}

/* ------------------------------------------------------------------ */
/* 5. Наклонная мачта обломков                                         */
/* ------------------------------------------------------------------ */

function drawMast(s: Surface, rng: Rng): void {
  const bx = 424;
  const by = 100;
  const tx = 640;
  const ty = 6;

  // основание: вырванное из корпуса крепление
  s.fillEllipse(bx + 3, by + 7, 14, 7, P.STEEL_D1);
  s.fillEllipse(bx, by + 5, 11, 4, P.STEEL_D2);
  s.fillEllipse(bx - 2, by + 4, 5, 2, P.STEEL);

  // стержень мачты — тёмный силуэт на фоне зарева
  const steps = 150;
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const x = bx + (tx - bx) * t;
    const y = by + (ty - by) * t;
    const w = 4.2 - t * 1.8;
    s.fillEllipse(x, y, w, w * 0.9, P.STEEL_D1);
    s.set(x - 1, y - 1, P.INK);
  }
  // решётчатая растяжка
  for (let i = 0; i < 60; i++) {
    const t = i / 60;
    const x = bx + (tx - bx) * t + Math.sin(t * 9) * 1.4;
    const y = by + (ty - by) * t + Math.sin(t * 6) * 2.2;
    s.set(x, y + 1, P.INK);
    if (i % 3 === 0) s.set(x + 1, y + 1, P.STEEL_D1);
  }
  // поперечина у вершины
  s.line(tx - 28, ty + 24, tx + 6, ty + 15, P.INK);
  s.line(tx - 28, ty + 23, tx + 6, ty + 14, P.STEEL_D1);
  s.set(tx + 3, ty + 12, P.CYAN_DIM);
  s.set(tx + 3, ty + 13, P.CYAN);
  // оборванный рваный конец
  s.line(tx - 3, ty + 3, tx + 5, ty - 3, P.INK);
  s.line(tx - 5, ty + 7, tx + 1, ty + 1, P.STEEL_D2);
  s.set(tx + 6, ty - 4, P.STEEL_D2);

  // провисающие кабели
  for (const [ax, ay, cx2, cy2] of [
    [bx + 10, by + 6, bx - 46, by + 54],
    [bx + 6, by + 8, bx - 32, by + 62],
  ] as [number, number, number, number][]) {
    for (let i = 0; i <= 30; i++) {
      const t = i / 30;
      const x = ax + (cx2 - ax) * t;
      const y = ay + (cy2 - ay) * t + Math.sin(t * Math.PI) * 6;
      s.set(x, y, P.SCREE);
    }
  }
  // мусор у основания мачты
  for (let i = 0; i < 30; i++) {
    const x = Math.round(bx + rng.range(-40, 28));
    const y = Math.round(by + rng.range(4, 30));
    if (!s.inside(x, y) || isQuiet(x, y)) continue;
    s.set(x, y, rng.chance(0.5) ? P.STEEL_D1 : P.SCREE);
  }
}

/* ------------------------------------------------------------------ */
/* 6. Камни-обелиски разного размера                                   */
/* ------------------------------------------------------------------ */

function drawObelisk(s: Surface, x: number, baseY: number, h: number, w: number, rng: Rng): void {
  contactShadow(s, x, baseY + 1, w * 0.9, w * 0.3);
  const lean = rng.range(-0.04, 0.04);
  const left: number[][] = [];
  const right: number[][] = [];
  const steps = Math.max(4, Math.round(h / 8));
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const y = baseY - h * t;
    const taper = 1 - t * 0.34;
    const jitter = i === steps ? rng.range(-2.5, 2.5) : rng.range(-0.8, 0.8);
    const cxp = x + lean * h * t;
    left.push([cxp - w * 0.5 * taper + jitter, y]);
    right.push([cxp + w * 0.5 * taper + jitter, y]);
  }
  const poly = [...left, ...right.slice().reverse()];
  s.fillPoly(poly, P.STEEL_D1);
  // освещённая левая грань
  s.fillPoly(
    [...left, ...right.slice().reverse().map((p) => [p[0] - w * 0.22, p[1]])],
    P.STEEL_D2
  );
  // кромка
  for (let i = 0; i < left.length; i++) {
    s.set(left[i][0], left[i][1], P.STEEL);
    s.set(left[i][0], left[i][1] - 1, P.STEEL_L);
  }
  s.strokePoly(poly, P.INK, true);
  // сколы и ржавчина
  for (let i = 0; i < Math.round(h * 0.9); i++) {
    const px = Math.round(rng.range(x - w * 0.5, x + w * 0.5));
    const py = Math.round(rng.range(baseY - h, baseY));
    if (pointInPoly(poly, px + 0.5, py + 0.5)) {
      s.set(px, py, rng.chance(0.35) ? P.RUST : P.STEEL_D1);
    }
  }
}

function drawObelisks(s: Surface, rng: Rng): void {
  const stones: [number, number, number, number][] = [
    [86, 248, 44, 17],
    [146, 374, 62, 21],
    [840, 272, 38, 15],
    [888, 488, 74, 26],
    [258, 594, 56, 22],
    [714, 606, 44, 18],
  ];
  for (const [x, y, h, w] of stones) drawObelisk(s, x, y, h, w, rng);
}

/* ------------------------------------------------------------------ */
/* 7. Средний план: штурвал, ящик снаряжения, панели обшивки          */
/* ------------------------------------------------------------------ */

function drawHelm(s: Surface, cx: number, cy: number, rng: Rng): void {
  // Обгоревший штурвал, лежащий на земле: плоское колесо с тонкими спицами
  contactShadow(s, cx, cy + 11, 36, 8);
  const RX = 31;
  const RY = 13;
  // обод
  s.fillAnnulus(cx, cy, RX, RY, RX - 4, RY - 2.6, P.STEEL_D1);
  // верхняя дуга обода ловит свет горизонта
  for (let i = 0; i < 60; i++) {
    const a = Math.PI * (0.62 + (i / 60) * 1.06);
    const x = Math.round(cx + Math.cos(a) * RX);
    const y = Math.round(cy + Math.sin(a) * RY);
    s.set(x, y, P.STEEL);
    s.set(x, y - 1, P.STEEL_L);
  }
  // тёплая дуга снизу (отражение огня)
  for (let i = 0; i < 34; i++) {
    const a = Math.PI * (0.04 + (i / 34) * 0.86);
    s.set(Math.round(cx + Math.cos(a) * (RX - 1)), Math.round(cy + Math.sin(a) * (RY - 1)), P.DUST_W2);
  }
  // тонкие спицы (две сломаны)
  for (let i = 0; i < 8; i++) {
    if (i === 3 || i === 6) continue;
    const a = (i / 8) * Math.PI * 2 + 0.2;
    s.line(cx, cy, cx + Math.cos(a) * (RX - 2), cy + Math.sin(a) * (RY - 1), P.INK);
    s.line(cx, cy, cx + Math.cos(a) * (RX - 3), cy + Math.sin(a) * (RY - 1.6), P.SCREE);
  }
  // ступица
  s.fillEllipse(cx, cy, 6, 4, P.STEEL_D1);
  s.fillEllipse(cx - 1, cy - 1, 3.4, 2.2, P.STEEL);
  s.set(cx, cy, P.INK);
  // пролом в ободе (обгоревший участок выгорел)
  s.fillEllipse(cx + 28, cy + 3, 6, 4, P.FLOOR);
  s.fillEllipse(cx + 29, cy + 4, 4, 2.6, P.FLOOR_D3);
  // обломок вала с рулём
  s.line(cx + 14, cy + 6, cx + 32, cy + 13, P.INK);
  s.line(cx + 14, cy + 5, cx + 32, cy + 12, P.SCREE);
  s.set(cx + 33, cy + 12, P.STEEL_D2);
  // обугленность
  for (let i = 0; i < 54; i++) {
    const a = rng.range(0, Math.PI * 2);
    const x = Math.round(cx + Math.cos(a) * rng.range(RX - 5, RX));
    const y = Math.round(cy + Math.sin(a) * rng.range(RY - 3, RY));
    if (rng.chance(0.45)) s.set(x, y, P.RUST);
  }
}

function drawCrate(
  s: Surface,
  x: number,
  baseY: number,
  w: number,
  h: number,
  rng: Rng,
  opts: { stencil?: boolean; cyanStrip?: boolean; strap?: boolean } = {}
): void {
  const dx = Math.round(w * 0.22);
  const dy = Math.round(w * 0.13);
  const topY = baseY - h;

  contactShadow(s, x + w * 0.5, baseY + 1, w * 0.62, 5);

  // верхняя грань (ловит свет горизонта)
  s.fillPoly(
    [
      [x, topY],
      [x + w, topY],
      [x + w + dx, topY - dy],
      [x + dx, topY - dy],
    ],
    P.STEEL
  );
  // передняя грань
  s.rect(x, topY, w, h, P.STEEL_D2);
  // правая грань
  s.fillPoly(
    [
      [x + w, topY],
      [x + w + dx, topY - dy],
      [x + w + dx, baseY - dy],
      [x + w, baseY],
    ],
    P.STEEL_D1
  );
  // силуэт
  s.strokePoly(
    [
      [x, baseY],
      [x + w, baseY],
      [x + w + dx, baseY - dy],
      [x + w + dx, topY - dy],
      [x + dx, topY - dy],
      [x, topY],
    ],
    P.INK,
    true
  );
  // рёбра верхней грани
  for (let i = 1; i < 4; i++) {
    const t = i / 4;
    s.set(x + w * t, topY, P.STEEL_L);
    s.set(x + dx + w * t, topY - dy, P.STEEL_L);
  }
  // уголки
  s.rect(x + 1, topY + 1, 4, 4, P.STEEL_L);
  s.rect(x + w - 5, topY + 1, 4, 4, P.STEEL_L);
  s.rect(x + 1, baseY - 5, 4, 4, P.STEEL_L);
  s.rect(x + w - 5, baseY - 5, 4, 4, P.STEEL_L);
  // заклёпки
  for (let i = 0; i < 7; i++) {
    s.set(x + 4 + i * 7, topY + 2, P.STEEL_L);
    s.set(x + 4 + i * 7, baseY - 3, P.STEEL_D1);
  }
  // трафарет оранжевый
  if (opts.stencil !== false) {
    s.rect(x + 5, topY + Math.round(h * 0.4), Math.round(w * 0.44), 3, P.ORANGE);
    s.rect(x + 6, topY + Math.round(h * 0.4) + 1, Math.round(w * 0.3), 1, P.ORANGE_L);
  }
  if (opts.cyanStrip) {
    s.rect(x + 5, topY + Math.round(h * 0.72), Math.round(w * 0.3), 2, P.CYAN_DIM);
    s.set(x + 5, topY + Math.round(h * 0.72), P.CYAN);
  }
  if (opts.strap !== false) {
    s.rect(x + Math.round(w * 0.6), topY, 3, h, P.RUST);
    s.rect(x + Math.round(w * 0.6), topY, 1, h, P.DUST_W0);
  }
  // царапины
  for (let i = 0; i < 16; i++) {
    s.set(
      Math.round(x + rng.range(2, w - 2)),
      Math.round(topY + rng.range(2, h - 2)),
      rng.chance(0.5) ? P.STEEL_D1 : P.RUST
    );
  }
}

function drawHullPanel(s: Surface, x: number, y: number, w: number, h: number, angle: number): void {
  const ca = Math.cos(angle);
  const sa = Math.sin(angle);
  const pts: number[][] = [];
  const corners: [number, number][] = [
    [-w / 2, -h / 2],
    [w / 2, -h / 2],
    [w / 2, h / 2],
    [-w / 2, h / 2],
  ];
  for (const [cxp, cyp] of corners) {
    pts.push([x + cxp * ca - cyp * sa, y + cxp * sa + cyp * ca]);
  }
  contactShadow(s, x, y + 2, w * 0.5, h * 0.55);
  s.fillPoly(pts, P.STEEL_D1);
  s.strokePoly(pts, P.INK, true);
  for (let i = 1; i < 6; i++) {
    const t = i / 6;
    s.set(
      Math.round(pts[0][0] + (pts[1][0] - pts[0][0]) * t),
      Math.round(pts[0][1] + (pts[1][1] - pts[0][1]) * t),
      P.STEEL
    );
  }
  s.line(pts[0][0], pts[0][1], pts[3][0], pts[3][1], P.STEEL_D2);
}

/* ------------------------------------------------------------------ */
/* 8. Передний план: мусор                                            */
/* ------------------------------------------------------------------ */

function drawDebris(s: Surface, rng: Rng): void {
  for (let i = 0; i < 280; i++) {
    const depth = rng.float();
    const x = rng.int(s.X0, s.X1 - 1);
    const y = Math.round(HORIZON_Y + 24 + depth * depth * (SCENE_H - HORIZON_Y - 34));
    if (isQuiet(x, y)) continue;
    const size = 1 + Math.round(depth * 3);
    const tone = rng.pick([P.STEEL_D1, P.SCREE, P.RUST, P.DUST_W0, P.ASH]);
    if (size <= 2) {
      s.set(x, y, tone);
      if (rng.chance(0.4)) s.set(x + 1, y, tone);
    } else {
      const poly: number[][] = [];
      for (let k = 0; k < 5; k++) {
        const a = (k / 5) * Math.PI * 2;
        const r = size * rng.range(0.6, 1.2);
        poly.push([x + Math.cos(a) * r, y + Math.sin(a) * r * 0.7]);
      }
      s.fillPoly(poly, tone);
      s.strokePoly(poly, P.INK, true);
    }
  }
  // изогнутые тросы
  for (let i = 0; i < 16; i++) {
    let x = rng.int(s.X0 + 40, s.X1 - 40);
    let y = rng.int(HORIZON_Y + 46, s.Y1 - 20);
    let a = rng.range(0, Math.PI * 2);
    for (let k = 0; k < rng.int(10, 26); k++) {
      a += rng.range(-0.5, 0.5);
      const nx = x + Math.cos(a);
      const ny = y + Math.sin(a) * 0.6;
      if (!isQuiet(nx, ny)) s.set(nx, ny, P.SCREE);
      x = nx;
      y = ny;
    }
  }
  // тёмные силуэты переднего плана по нижнему краю (кадрирование)
  for (let i = 0; i < 30; i++) {
    const x = rng.int(s.X0 - 30, s.X1 + 10);
    const y = s.Y1 - rng.int(2, 28);
    const rx = rng.range(18, 58);
    const ry = rng.range(5, 14);
    if (isQuiet(x, y)) continue;
    s.fillEllipse(x, y, rx, ry, P.FLOOR_D3, 0);
    s.fillEllipse(x - rx * 0.2, y - ry * 0.35, rx * 0.7, ry * 0.5, P.FLOOR_D2, 0);
  }
}

/* ------------------------------------------------------------------ */
/* 9. Свет костра                                                      */
/* ------------------------------------------------------------------ */

/** Колокол света: 0 → 1 → 0 в диапазоне [start, end] по эллиптическому радиусу. */
function lightBump(e: number, start: number, end: number): number {
  if (e <= start || e >= end) return 0;
  const t = (e - start) / (end - start);
  return Math.pow(Math.sin(Math.PI * t), 1.35);
}

function applyFireLight(s: Surface): void {
  for (let y = s.Y0; y < s.Y1; y++) {
    for (let x = s.X0; x < s.X1; x++) {
      if (isQuiet(x, y)) continue; // тихие зоны остаются чистым #141018
      const i = s.idx(x, y);
      const isFloor = s.depth[i] === 0;
      const e = fireEllipseRadius(x, y);
      const intensity = isFloor
        ? lightBump(e, 1.0, 1.2) * 0.62
        : lightBump(e, 0.78, 1.62);
      if (intensity <= 0.02) continue;
      let level = intensity > 0.6 ? 3 : intensity > 0.3 ? 2 : 1;
      if (isFloor && level > 2) level = 2; // пол не уходит в бурый
      let idx = s.data[i];
      const chain = LIT_CHAIN[idx];
      if (!chain) continue;
      for (let k = 0; k < level; k++) idx = chain[k] ?? idx;
      s.data[i] = idx;
    }
  }
}

/* ------------------------------------------------------------------ */
/* 10. Дымка у горизонта                                               */
/* ------------------------------------------------------------------ */

function applyHorizonHaze(s: Surface, rng: Rng): void {
  const hazeTop = s.Y0;
  const hazeSpan = HORIZON_Y + 22 - hazeTop;
  for (let y = s.Y0; y < HORIZON_Y + 22; y++) {
    const fade = Math.min(1, Math.max(0, 1 - (y - hazeTop) / hazeSpan));
    for (let x = s.X0; x < s.X1; x++) {
      const i = s.idx(x, y);
      if (s.depth[i] === 1) continue; // обломки остаются контрастными
      if (rng.float() > fade * 0.8) continue;
      const idx = s.data[i];
      if (idx === P.FLOOR || idx === P.FLOOR_D1 || idx === P.FLOOR_D2 || idx === P.PACKED) {
        s.data[i] = P.CYAN_DIM2;
      }
    }
  }
}

/* ------------------------------------------------------------------ */
/* Главная функция                                                     */
/* ------------------------------------------------------------------ */

/**
 * Рендерит полную сцену главного меню в RGBA-буфер 960×640.
 * Детерминированно: один и тот же вызов всегда даёт одинаковый результат.
 */
/**
 * Режим костра на шаге 12 (свет остаётся статичным во всех режимах):
 *  static        — канон campfire.ts (эталон, FNV 51c14994);
 *  static-module — animatedCampfire.drawCampfire без t (обязан совпасть с static);
 *  none          — без костра (база для проверки разностью);
 *  hearth        — только камни и поленья (база рантайма: кадр огня рисуется поверх);
 *  anim          — камни + пламя и искры в момент t (кадр анимации).
 */
export type FireMode =
  | { kind: 'static' }
  | { kind: 'static-module' }
  | { kind: 'none' }
  | { kind: 'hearth' }
  | { kind: 'anim'; t: number };

export function renderMenuScene(canvas: CanvasSpec = CANVAS, fire: FireMode = { kind: 'static' }): Uint8ClampedArray {
  const s = new Surface(canvas.W, canvas.H, canvas.ox, canvas.oy);
  const rngGround = new Rng(SEED_GROUND);
  const rngWreck = new Rng(SEED_WRECK);
  const rngDebris = new Rng(SEED_DEBRIS);
  const rngScene = new Rng(SEED_SCENE);

  // 1. Горизонт
  drawFarHorizon(s, rngScene);
  // 2. Земля
  drawGround(s, rngGround);
  // 3. Тихие зоны — строго чистый пол
  clearQuietZones(s);
  // 4. Воронка от крушения
  drawCrashFunnel(s, rngScene);
  // 5. Обломки корабля
  drawWreck(s, rngWreck);
  // 6. Мачта и кабели к лагерю
  drawMast(s, rngScene);
  drawCampCables(s, rngScene);
  // 7. Камни-обелиски
  drawObelisks(s, rngScene);
  // 8. Средний план: завалы, упавшая магистраль, штурвал, ящик снаряжения
  drawDebrisPile(s, rngScene, 96, 214, 5, 62, 1);
  drawDebrisPile(s, rngScene, 868, 214, 5, 58, 0.95);
  drawDebrisPile(s, rngScene, 74, 330, 4, 46, 0.9);
  drawDebrisPile(s, rngScene, 900, 330, 4, 44, 0.9);
  drawFallenPipe(s, 214, 196, 96, 268, 11);
  drawFallenPipe(s, 786, 198, 890, 262, 9);
  drawHelm(s, 132, 300, rngScene);
  drawHullPanel(s, 150, 252, 44, 23, -0.22);
  drawCrate(s, 812, 316, 56, 38, rngScene, { cyanStrip: true });
  drawHullPanel(s, 206, 432, 62, 28, -0.14);
  drawHullPanel(s, 700, 396, 54, 26, 0.16);
  drawHullPanel(s, 556, 596, 78, 32, 0.2);
  drawCampPot(s, 528, 442);
  // 9. Передний план
  drawDebris(s, rngDebris);
  // 10. Ящики припасов по краям кольца, вне тихих зон (пункт 3: без обрезанных фрагментов)
  drawCrate(s, 120, 470, 46, 30, rngScene, {});
  drawCrate(s, 820, 470, 40, 26, rngScene, { stencil: false });
  drawCrate(s, 150, 528, 34, 22, rngScene, { stencil: false, strap: false });
  drawCrate(s, 840, 540, 30, 20, rngScene, {});
  // 11. Принудительная зачистка тихих зон (после всех объектов)
  enforceQuietZones(s);
  // 12. Свет костра
  applyFireLight(s);
  // 12. Костёр (свой Rng костра, rngScene не расходуется)
  if (fire.kind === 'static') {
    drawCampfire(s, CAMPFIRE_ANCHOR.x, CAMPFIRE_ANCHOR.y, new Rng(0xcafe01));
  } else if (fire.kind === 'static-module') {
    drawCampfireModule(s, CAMPFIRE_ANCHOR.x, CAMPFIRE_ANCHOR.y, new Rng(0xcafe01));
  } else if (fire.kind === 'hearth') {
    drawHearthOnly(s, CAMPFIRE_ANCHOR.x, CAMPFIRE_ANCHOR.y);
  } else if (fire.kind === 'anim') {
    drawHearthOnly(s, CAMPFIRE_ANCHOR.x, CAMPFIRE_ANCHOR.y);
    drawFireOnly(s, CAMPFIRE_ANCHOR.x, CAMPFIRE_ANCHOR.y, fire.t);
  }
  // 13. Дымка
  applyHorizonHaze(s, rngScene);

  return s.toRGBA(SCENE_HEX);
}

/* ------------------------------------------------------------------ */
/* Аудит сцены                                                          */
/* ------------------------------------------------------------------ */

export interface SceneAudit {
  width: number;
  height: number;
  uniqueColors: number;
  pureBlackPixels: number;
  undocumentedPixels: number;
  goldPixels: number;
  quietPixels: number;
  quietViolations: number;
  hearthPixels: number;
  fireAnchor: { x: number; y: number };
  heroSlots: { x: number; y: number }[];
  fireHasFlame: boolean;
}

/**
 * Радиус «собственно» костра (камни очага, поленья, пламя и искры) —
 * исключается из проверки тишины: сам костр — единственная деталь в своей зоне.
 */
export const HEARTH_ZONE = { x: CAMPFIRE_ANCHOR.x, y: CAMPFIRE_ANCHOR.y, rx: 64, ry: 58 };

export function auditMenuScene(rgba: Uint8ClampedArray, canvas: CanvasSpec = CANVAS): SceneAudit {
  const allowed = new Set(SCENE_HEX.map((h) => h.toLowerCase()));
  const floorHex = SCENE_HEX[P.FLOOR].toLowerCase();
  const goldHex = SCENE_HEX[P.GOLD].toLowerCase();

  const seen = new Set<string>();
  let pureBlack = 0;
  let undocumented = 0;
  let gold = 0;
  let quietPixels = 0;
  let quietViolations = 0;
  let hearthPixels = 0;

  const hexOf = (i: number) => {
    const r = rgba[i];
    const g = rgba[i + 1];
    const b = rgba[i + 2];
    return '#' + [r, g, b].map((v) => v.toString(16).padStart(2, '0')).join('');
  };

  for (let cy = 0; cy < canvas.H; cy++) {
    for (let cx = 0; cx < canvas.W; cx++) {
      const i = (cy * canvas.W + cx) * 4;
      const x = cx - canvas.ox;
      const y = cy - canvas.oy;
      const hex = hexOf(i);
      seen.add(hex);
      if (rgba[i] === 0 && rgba[i + 1] === 0 && rgba[i + 2] === 0) pureBlack++;
      if (!allowed.has(hex)) undocumented++;
      if (hex === goldHex) gold++;
      const hx = (x - HEARTH_ZONE.x) / HEARTH_ZONE.rx;
      const hy = (y - HEARTH_ZONE.y) / HEARTH_ZONE.ry;
      if (hx * hx + hy * hy <= 1) {
        hearthPixels++;
        continue;
      }
      if (isQuiet(x, y)) {
        quietPixels++;
        if (hex !== floorHex) quietViolations++;
      }
    }
  }

  let flame = 0;
  for (let y = CAMPFIRE_ANCHOR.y - 34; y < CAMPFIRE_ANCHOR.y + 6; y++) {
    for (let x = CAMPFIRE_ANCHOR.x - 18; x < CAMPFIRE_ANCHOR.x + 18; x++) {
      const hex = hexOf(((y + canvas.oy) * canvas.W + (x + canvas.ox)) * 4);
      if (hex === SCENE_HEX[P.ORANGE].toLowerCase() || hex === SCENE_HEX[P.ORANGE_L].toLowerCase()) {
        flame++;
      }
    }
  }

  return {
    width: canvas.W,
    height: canvas.H,
    uniqueColors: seen.size,
    pureBlackPixels: pureBlack,
    undocumentedPixels: undocumented,
    goldPixels: gold,
    quietPixels,
    quietViolations,
    hearthPixels,
    fireAnchor: { x: CAMPFIRE_ANCHOR.x, y: CAMPFIRE_ANCHOR.y },
    heroSlots: MENU_SLOTS.map((s) => ({ x: s.x, y: s.y })),
    fireHasFlame: flame > 40,
  };
}

/** Справка для UI: слоты, костёр, границы тихих зон. */
export const SCENE_LAYOUT = {
  slots: MENU_SLOTS,
  campfire: CAMPFIRE_ANCHOR,
  clearing: FIRE_CLEARING,
  ringArc: (u: number, lower: boolean) => ringArcY(u, lower),
  fireRadius: (x: number, y: number) => fireEllipseRadius(x, y),
  heroBand: (x: number, y: number) => isHeroBand(x, y),
  quiet: (x: number, y: number) => isQuiet(x, y),
};
