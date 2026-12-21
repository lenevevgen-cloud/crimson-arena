/**
 * Раскладка v1 главного меню «Пепельная Арена» (960×640) и границы ТИХИХ ЗОН.
 *
 * Раскладка v1 (используется игровым кодом, менять нельзя):
 *   — четыре слота героев лежат на дуге  y = 340 - 48*(1 - u²),  x = 480 + 280*u
 *   — u ∈ {-0.88, -0.36, +0.36, +0.88}
 *   — якорь костра: (480, 438)
 *
 * ТИХИЕ ЗОНЫ (жёсткое требование ТЗ):
 *   1) Полоса вдоль линии слотов — под ногами героев: чистый пол #141018,
 *      без камней, трещин, мусора и без любого тона света (герои читаются на 100%).
 *   2) Круг вокруг костра — чистый пол #141018.
 *
 * Все предикаты детерминированы и используются одновременно генератором сцены
 * (menuScene.ts) и интерфейсом (для наложения схемы), поэтому «тихая зона»
 * на превью и в экспортируемом PNG всегда одна и та же.
 */

export const MENU_BG_W = 960;
export const MENU_BG_H = 640;
export const MENU_CENTER_X = 480;

/** Линия пола (arc) для параметра u ∈ [-1, 1]. */
export function arcGroundY(u: number): number {
  return 340 - 48 * (1 - u * u);
}

/** X слота для параметра u. */
export function slotX(u: number): number {
  return MENU_CENTER_X + 280 * u;
}

export interface MenuSlot {
  u: number;
  x: number;
  y: number;
}

/** Четыре слота героев (раскладка v1). */
export const MENU_SLOTS: MenuSlot[] = [-0.88, -0.36, 0.36, 0.88].map((u) => ({
  u,
  x: Math.round(slotX(u)),
  y: Math.round(arcGroundY(u)),
}));

/**
 * Полоса вдоль линии слотов. Верхняя граница поднята на rise (над макушкой героя),
 * нижняя опущена на fall (земля перед ногами).
 */
export const HERO_BAND = {
  uMin: -1.04,
  uMax: 1.04,
  rise: 64,
  fall: 12,
} as const;

/** Якорь костра. */
export const CAMPFIRE_ANCHOR = { x: 480, y: 438 } as const;

/** Очищенный круг вокруг костра (чистый пол). */
export const FIRE_CLEARING = {
  x: CAMPFIRE_ANCHOR.x,
  y: CAMPFIRE_ANCHOR.y,
  rx: 124,
  ry: 62,
} as const;

/** Y линии пола для произвольного X (u обрезан по [-1, 1]). */
export function groundYAt(x: number): number {
  const u = Math.max(-1, Math.min(1, (x - MENU_CENTER_X) / 280));
  return arcGroundY(u);
}

/** Тихая полоса вдоль линии слотов героев? */
export function isHeroBand(x: number, y: number): boolean {
  const u = (x - MENU_CENTER_X) / 280;
  if (u < HERO_BAND.uMin || u > HERO_BAND.uMax) return false;
  const gy = arcGroundY(Math.max(-1, Math.min(1, u)));
  return y >= gy - HERO_BAND.rise && y <= gy + HERO_BAND.fall;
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
