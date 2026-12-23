/**
 * Раскладка главного меню «Пепельная Арена» на холсте 1280×720 и границы ТИХИХ ЗОН.
 * Копия эталона reference/scene_ai2/background.ts для проходки 1280×720 (шаг 30.3, п. 3b).
 *
 * Раскладка 1280×720 (решение автора):
 *   — четыре слота героев на кольце rx 300, ry 140 вокруг костра, углы 225°, 315°, 45°, 135°;
 *   — якорь костра в дизайне (480, 438); на холсте (640, 493) при смещении (160, 55);
 *   — круг у костра rx 128, ry 54.
 *
 * ТИХИЕ ЗОНЫ (жёсткое требование ТЗ):
 *   1) Зона под каждым героем (footprint спрайта + запас) — чистый пол #141018.
 *      Непрерывная полоса вдоль кольца отменена (решение автора, пункт 1 к оракулу 1280×720).
 *   2) Круг вокруг костра — чистый пол #141018.
 */

export const MENU_BG_W = 960;
export const MENU_BG_H = 640;

/**
 * Холст сцены: размер RGBA-буфера и смещение дизайнерских координат.
 * Дизайн (объекты, слоты, якорь) не меняется; холст = дизайн + (ox, oy).
 */
export interface CanvasSpec {
  W: number;
  H: number;
  ox: number;
  oy: number;
}

/** Контроль (фаза A): исходный холст 960×640, смещения нет. */
export const CANVAS_960: CanvasSpec = { W: 960, H: 640, ox: 0, oy: 0 };

/** Активный холст: 1280×720, дизайн смещён на (160, 55): якорь (480,438) → (640,493). */
export const CANVAS: CanvasSpec = { W: 1280, H: 720, ox: 160, oy: 55 };

/**
 * Кольцо героев (раскладка 1280×720): герои стоят по эллипсу вокруг костра.
 * Углы 225°, 315°, 45°, 135° (верх-лево, верх-право, низ-право, низ-лево).
 */
export const RING = { cx: 480, cy: 438, rx: 300, ry: 140 } as const;

export const RING_ANGLES_DEG = [225, 315, 45, 135] as const;

/** Ветвь кольца по x (u ∈ [-1, 1]): верхняя (lower=false) или нижняя (lower=true). */
export function ringArcY(u: number, lower: boolean): number {
  const h = RING.ry * Math.sqrt(Math.max(0, 1 - u * u));
  return lower ? RING.cy + h : RING.cy - h;
}

export interface MenuSlot {
  angleDeg: number;
  x: number;
  y: number;
}

/** Четыре слота героев на кольце (ноги героев). */
export const MENU_SLOTS: MenuSlot[] = RING_ANGLES_DEG.map((a) => {
  const r = (a * Math.PI) / 180;
  return {
    angleDeg: a,
    x: Math.round(RING.cx + RING.rx * Math.cos(r)),
    y: Math.round(RING.cy + RING.ry * Math.sin(r)),
  };
});

/**
 * Тихая зона под каждым героем: footprint спрайта + запас (решение автора, пункт 1).
 * Прямоугольник 2·halfW по x; по y от ног героя: вверх на top (тело + запас), вниз на bottom.
 */
export const HERO_ZONE = {
  halfW: 56, // спрайт 88 px: 44 + запас 12
  top: 100, // 88 px тела + запас 12
  bottom: 20, // ноги + запас 8
} as const;

/** Якорь костра (дизайн; на холсте 1280×720 — (640, 493)). */
export const CAMPFIRE_ANCHOR = { x: 480, y: 438 } as const;

/** Очищенный круг вокруг костра (чистый пол). */
export const FIRE_CLEARING = {
  x: CAMPFIRE_ANCHOR.x,
  y: CAMPFIRE_ANCHOR.y,
  rx: 128,
  ry: 54,
} as const;

/** Степень тишины у зоны героев: 1 — внутри, мягкий дизерингованный спад 24 px за границей. */
export function heroZoneBlend(x: number, y: number): number {
  let best = 0;
  for (const slot of MENU_SLOTS) {
    const ox = Math.max(0, Math.abs(x - slot.x) - HERO_ZONE.halfW);
    const oy = Math.max(0, slot.y - HERO_ZONE.top - y, y - (slot.y + HERO_ZONE.bottom));
    const d = Math.hypot(ox, oy);
    if (d === 0) return 1;
    best = Math.max(best, 1 - d / 24);
  }
  return best;
}

/** Тихая зона героев? */
export function isHeroBand(x: number, y: number): boolean {
  return heroZoneBlend(x, y) >= 1;
}

/** Тихий круг вокруг костра? */
export function isFireClearing(x: number, y: number): boolean {
  const dx = (x - FIRE_CLEARING.x) / FIRE_CLEARING.rx;
  const dy = (y - FIRE_CLEARING.y) / FIRE_CLEARING.ry;
  return dx * dx + dy * dy <= 1;
}

/** Любая тихая зона (чистый пол #141018). */
export function isQuiet(x: number, y: number): boolean {
  return isHeroBand(x, y) || isFireClearing(x, y);
}

/**
 * Эллиптическое «расстояние» от костра в единицах радиуса тихого круга (1 = граница).
 * Используется и светом костра, и расстановкой ящиков.
 */
export function fireEllipseRadius(x: number, y: number): number {
  const dx = (x - FIRE_CLEARING.x) / FIRE_CLEARING.rx;
  const dy = (y - FIRE_CLEARING.y) / FIRE_CLEARING.ry;
  return Math.sqrt(dx * dx + dy * dy);
}
