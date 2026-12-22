/**
 * ЧАСТЬ 2 — ПЛАШКИ И РАМКИ. Чистый модуль: только данные и функции,
 * никакого DOM. Материал — тёмная сталь обломка: кромка, внутренняя
 * ступень, заклёпки, швы обшивки. Углы срезаны, не скруглены.
 *
 * ФОРМАТ: 9-slice с явными размерами граней (см. NINE_SLICE).
 * Углы 8×8 берутся из масок CORNER_*, грани растягиваются по строкам/
 * столбцам тонов, центр заливается. Все размеры задокументированы ниже.
 */

import {
  BASE,
  PALETTE_BY_CODE as P,
  ditherRamp,
  fillRect,
  mix,
  rivet,
  setPixel,
  type Buffer,
} from "./engine";
import { T, tw } from "./draws";

/* ═══════════════════════════════════════════════════════════════════════
   1. ТОНЫ (все — из палитры, все задокументированы)
   ═══════════════════════════════════════════════════════════════════════ */

export const C = {
  floor: BASE.ASHFLOOR, // P00 · пол сцены (исключение в аудите)
  steel0: BASE.STEEL_0, // P01 · самый тёмный UI-тон
  steel1: BASE.STEEL_1, // P02 · корпус
  steel2: BASE.STEEL_2, // P03 · плоскость / подсветка грани
  steel3: BASE.STEEL_3, // P04 · кромка
  ash: BASE.ASH, // P05 · вторичный текст
  text: BASE.TEXT, // P06 · основной текст
  textHi: BASE.TEXT_HI, // P07 · активный текст
  ember: BASE.EMBER, // P08 · тёплый акцент
  cyan: BASE.CYAN, // P09 · информационный контур
  gold: BASE.GOLD, // P10 · ТОЛЬКО UI
  blood: BASE.BLOOD, // P11 · опасность
  face: P["M08"], // mix(P02,P05,0.18) · лицо плашки
  hi: P["M10"], // mix(P03,P07,0.42) · светлая ступень / светлая плашка
  plate: P["M09"], // mix(P03,P05,0.22) · стальная плашка, шов
  lo: P["M12"], // mix(P05,P01,0.45) · тень, риска
  sunk: P["M14"], // mix(P01,P00,0.50) · утопленная панель
  emberDark: P["M01"], // mix(P08,P01,0.60) · угасший уголь
  emberMid: P["M02"], // mix(P08,P01,0.35) · жар
  emberLight: P["M03"], // mix(P08,P07,0.35) · искра
  cyanDark: P["M04"], // mix(P09,P01,0.62) · неактивный контур
  cyanMid: P["M05"], // mix(P09,P01,0.35) · вторая ступень контура
  goldDark: P["M06"], // mix(P10,P01,0.60) · тень монеты
  goldLight: P["M07"], // mix(P10,P07,0.30) · блик монеты
  bloodDark: P["M11"], // mix(P11,P01,0.55) · тень опасности
  emberCore: P["M13"], // mix(P08,P11,0.50) · горячее ядро
};

/* ═══════════════════════════════════════════════════════════════════════
   2. 9-SLICE · ЯВНЫЕ РАЗМЕРЫ ГРАНЕЙ
   ═══════════════════════════════════════════════════════════════════════ */

export const NINE_SLICE = {
  corner: 8, // угол 8×8 px, не растягивается
  edge: 8, // грань 8 px (высота верха/низа, ширина лева/права)
  border: 1, // внешняя кромка 1 px, тон «edge»
  inner: 1, // внутренняя ступень 1 px: сверху/слева «hi», снизу/справа «lo»
  chamfer: 3, // срез угла 3 px по диагонали (обломок, не скругление)
  rivet: 3, // заклёпка 3×3 px
  rivetInset: 4, // центр заклёпки в 4 px от кромки
  rivetStep: 22, // шаг заклёпок 22 px
  slotInset: 6, // внутренняя рамка слота 6 px от края
  min: 16, // минимальный размер плашки 16×16 (2 угла + стык)
};

/** Карта тонов маски: 0 — пусто, далее индекс тона кожи. */
const TONE: Record<string, string | null> = {
  "0": null,
  "1": C.steel3, // кромка
  "2": C.face, // лицо
  "3": C.steel2, // подсветка сверху/слева
  "4": C.lo, // тень снизу/справа
};

/** Угол верх-лево 8×8. Остальные — зеркала этой маски. */
export const CORNER_TL = [
  "00011111",
  "00133333",
  "01322222",
  "13222222",
  "13222222",
  "13222222",
  "13222222",
  "13222222",
];

/** Грани: 8 тонов поперёк. */
export const EDGE_TOP = "13222222";
export const EDGE_BOTTOM = "22222241";
export const EDGE_LEFT = "13222222";
export const EDGE_RIGHT = "22222241";

const flipX = (rows: string[]) => rows.map((r) => r.split("").reverse().join(""));
const flipY = (rows: string[]) => [...rows].reverse();

function maskToTones(rows: string[]): (string | null)[][] {
  return rows.map((r) => r.split("").map((ch) => TONE[ch] ?? null));
}

const CORNERS = {
  tl: maskToTones(CORNER_TL),
  tr: maskToTones(flipX(CORNER_TL)),
  bl: maskToTones(flipY(CORNER_TL)),
  br: maskToTones(flipY(flipX(CORNER_TL))),
};

function tones(spec: string): (string | null)[] {
  return spec.split("").map((ch) => TONE[ch] ?? null);
}

/** Растяжение маски тона на 1 пиксель за шаг — без интерполяции. */
function fillTone(buf: Buffer, x: number, y: number, hex: string | null) {
  if (hex) setPixel(buf, x, y, hex);
}

/**
 * 9-slice: углы по маскам, грани по строкам тонов, центр — лицо.
 * Любая ширина/высота ≥ NINE_SLICE.min.
 */
export function draw9slice(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  skin: { edge?: string; face?: string; hi?: string; lo?: string } = {},
) {
  const c = NINE_SLICE.corner;
  const edge = skin.edge ?? C.steel3;
  const face = skin.face ?? C.face;
  const hi = skin.hi ?? C.steel2;
  const lo = skin.lo ?? C.lo;

  const paint = (rows: (string | null)[][], ox: number, oy: number) => {
    for (let r = 0; r < rows.length; r++) {
      for (let col = 0; col < rows[r].length; col++) {
        let tone = rows[r][col];
        if (tone === C.steel3) tone = edge;
        else if (tone === C.face) tone = face;
        else if (tone === C.steel2) tone = hi;
        else if (tone === C.lo) tone = lo;
        fillTone(buf, ox + col, oy + r, tone);
      }
    }
  };

  paint(CORNERS.tl, x, y);
  paint(CORNERS.tr, x + w - c, y);
  paint(CORNERS.bl, x, y + h - c);
  paint(CORNERS.br, x + w - c, y + h - c);

  const tTop = tones(EDGE_TOP).map((t) => (t === C.steel3 ? edge : t === C.face ? face : t === C.steel2 ? hi : lo));
  const tBot = tones(EDGE_BOTTOM).map((t) => (t === C.steel3 ? edge : t === C.face ? face : t === C.steel2 ? hi : lo));
  const tLeft = tones(EDGE_LEFT).map((t) => (t === C.steel3 ? edge : t === C.face ? face : t === C.steel2 ? hi : lo));
  const tRight = tones(EDGE_RIGHT).map((t) => (t === C.steel3 ? edge : t === C.face ? face : t === C.steel2 ? hi : lo));

  for (let i = c; i < w - c; i++) {
    for (let j = 0; j < c; j++) {
      fillTone(buf, x + i, y + j, tTop[j]);
      fillTone(buf, x + i, y + h - c + j, tBot[j]);
    }
  }
  for (let j = c; j < h - c; j++) {
    for (let i = 0; i < c; i++) {
      fillTone(buf, x + i, y + j, tLeft[i]);
      fillTone(buf, x + w - c + i, y + j, tRight[i]);
    }
  }

  fillRect(buf, x + c, y + c, w - 2 * c, h - 2 * c, face);
}

/** Заклёпки по периметру: 3×3, отступ 4, шаг 22. */
export function drawRivets(buf: Buffer, x: number, y: number, w: number, h: number) {
  const inset = NINE_SLICE.rivetInset;
  for (let rx = x + 10; rx <= x + w - 13; rx += NINE_SLICE.rivetStep) {
    rivet(buf, rx, y + inset, C.hi, C.lo);
    rivet(buf, rx, y + h - inset - 2, C.hi, C.lo);
  }
  for (let ry = y + 12; ry <= y + h - 15; ry += NINE_SLICE.rivetStep) {
    rivet(buf, x + inset, ry, C.hi, C.lo);
    rivet(buf, x + w - inset - 2, ry, C.hi, C.lo);
  }
}

/** Шов обшивки: ступень тона + риска, не градиент. */
export function drawSeam(buf: Buffer, x: number, y: number, w: number, vertical = false) {
  if (vertical) {
    fillRect(buf, x, y, 1, w, C.lo);
    fillRect(buf, x + 1, y, 1, w, C.hi);
  } else {
    fillRect(buf, x, y, w, 1, C.lo);
    fillRect(buf, x, y + 1, w, 1, C.hi);
  }
}

/* ═══════════════════════════════════════════════════════════════════════
   3. ИКОНКИ · ПИКСЕЛЬНЫЕ МАСКИ 7×7 ('#' — основной тон, '+' — блик)
   ═══════════════════════════════════════════════════════════════════════ */

export const ICONS: Record<string, string[]> = {
  coin: ["..###..", ".+###.+", "+###+##", "+#####+", "+#####+", ".+###.+", "..###.."],
  lock: ["..###..", ".#...#.", ".#...#.", "#######", "#.###.#", "#.....#", "#######"],
  check: ["......#", ".....##", "#...###", "##.###.", ".#####.", "..##...", "......."],
  star: ["...#...", "...#...", ".#####.", "#######", ".#####.", ".##.##.", "#.....#"],
  blade: ["...#...", "..###..", "..###..", "..###..", ".#####.", "#..#..#", "...#..."],
  shield: ["#######", "#+++++#", "#+###+#", "#+###+#", ".#####.", "..###..", "...#..."],
  flask: ["..#.#..", "..#.#..", "..###..", ".+###.", ".#####.", "#######", ".#####."],
  ember: ["...#...", "..+#...", "..##...", ".+###..", ".####..", "######.", ".####.."],
  core: ["..###..", ".+###..", "+###+##", "#######", "+###+##", ".+###..", "..###.."],
  bolt: ["....##.", "...##..", "..##...", ".#####.", "...##..", "..##...", ".##...."],
};

export function drawIcon(
  buf: Buffer,
  name: keyof typeof ICONS | string,
  x: number,
  y: number,
  main: string,
  light?: string,
  scale = 1,
) {
  const rows = ICONS[name];
  if (!rows) return;
  const s = Math.max(1, Math.round(scale));
  for (let r = 0; r < rows.length; r++) {
    for (let c = 0; c < rows[r].length; c++) {
      const ch = rows[r][c];
      if (ch !== "#" && ch !== "+") continue;
      const hex = ch === "+" ? light ?? main : main;
      for (let sy = 0; sy < s; sy++) {
        for (let sx = 0; sx < s; sx++) setPixel(buf, x + c * s + sx, y + r * s + sy, hex);
      }
    }
  }
}

/** Иконка в рамке слота: масштаб выбирается по размеру слота. */
export function iconScaleFor(size: number) {
  return Math.max(2, Math.round(size / 18));
}

/* ═══════════════════════════════════════════════════════════════════════
   4. КОМПОНЕНТЫ
   ═══════════════════════════════════════════════════════════════════════ */

export function drawPlate(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  opts: { skin?: Parameters<typeof draw9slice>[5]; rivets?: boolean; seam?: boolean } = {},
) {
  draw9slice(buf, x, y, w, h, opts.skin);
  if (opts.seam) drawSeam(buf, x + 8, y + h - 10, w - 16);
  if (opts.rivets !== false) drawRivets(buf, x, y, w, h);
}

/** 1 · Плашка заголовка. Акцентная планка + заголовок шрифтом пакета. */
export function drawTitlePlate(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  title: string,
  opts: { scale?: number; accent?: string; sub?: string } = {},
) {
  drawPlate(buf, x, y, w, h, { seam: true });
  const accent = opts.accent ?? C.ember;
  fillRect(buf, x + 10, y + 10, 3, h - 20, accent);
  fillRect(buf, x + 13, y + 10, 1, h - 20, C.lo);
  const s = opts.scale ?? 3;
  const tx = x + 24;
  const ty = opts.sub ? y + Math.floor((h - 9 * s) / 2) - 6 : y + Math.floor((h - 9 * s) / 2);
  T(buf, title, tx, ty, s, C.textHi);
  if (opts.sub) T(buf, opts.sub, tx, ty + 9 * s + 6, 1, C.ash);
}

/** 2 · Панель текста. Заголовок-маркер + строки с цветом. */
export type TextLine = { text: string; color?: string; scale?: number };

export function drawTextPanel(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  header: string,
  lines: TextLine[],
) {
  drawPlate(buf, x, y, w, h, { rivets: true, seam: false });
  let cy = y + 16;
  T(buf, header, x + 16, cy, 2, C.cyan);
  cy += 24;
  drawSeam(buf, x + 12, cy - 4, w - 24);
  for (const line of lines) {
    T(buf, line.text, x + 16, cy, line.scale ?? 2, line.color ?? C.text);
    cy += 9 * (line.scale ?? 2) + 6;
  }
}

/** 3 · Рамка слота (иконка предмета/навыка). */
export type SlotState = "locked" | "available" | "owned" | "empty";

export function drawSlotFrame(
  buf: Buffer,
  x: number,
  y: number,
  size: number,
  state: SlotState,
  icon: string,
  label?: string,
) {
  const skin =
    state === "owned"
      ? { edge: C.gold, face: C.sunk, hi: C.goldDark, lo: C.steel0 }
      : state === "available"
        ? { edge: C.cyan, face: C.sunk, hi: C.cyanDark, lo: C.steel0 }
        : state === "locked"
          ? { edge: C.lo, face: C.sunk, hi: C.lo, lo: C.steel0 }
          : { edge: C.steel3, face: C.sunk, hi: C.steel2, lo: C.steel0 };
  draw9slice(buf, x, y, size, size, skin);

  // внутренняя рамка слота
  const i = NINE_SLICE.slotInset;
  const inner = size - i * 2;
  for (let k = 0; k < inner; k++) {
    setPixel(buf, x + i + k, y + i, state === "locked" ? C.lo : C.steel3);
    setPixel(buf, x + i + k, y + size - i - 1, state === "locked" ? C.lo : C.steel3);
    setPixel(buf, x + i, y + i + k, state === "locked" ? C.lo : C.steel3);
    setPixel(buf, x + size - i - 1, y + i + k, state === "locked" ? C.lo : C.steel3);
  }

  const iconColor =
    state === "owned" ? C.goldLight : state === "available" ? C.cyan : state === "locked" ? C.lo : C.ash;
  const is = iconScaleFor(size);
  const iw = 7 * is;
  drawIcon(
    buf,
    icon,
    x + Math.floor((size - iw) / 2),
    y + Math.floor((size - iw) / 2) - (label ? 5 : 0),
    iconColor,
    C.hi,
    is,
  );

  if (state === "owned") drawIcon(buf, "check", x + size - 12, y + 5, C.gold, C.goldLight);
  if (state === "locked") drawIcon(buf, "lock", x + 5, y + 5, C.lo);
  if (label) T(buf, label, x + (size - tw(label, 1)) / 2, y + size - 14, 1, state === "locked" ? C.lo : C.ash);
}

/** 4 · Кнопка: обычная / нажатая / неактивная / основная. */
export type ButtonState = "normal" | "pressed" | "disabled" | "primary";

export function drawButton(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  label: string,
  state: ButtonState = "normal",
  scale = 2,
) {
  const skin =
    state === "primary"
      ? { edge: C.ember, face: C.emberDark, hi: C.emberMid, lo: C.steel0 }
      : state === "pressed"
        ? { edge: C.ember, face: C.steel0, hi: C.lo, lo: C.steel0 }
        : state === "disabled"
          ? { edge: C.lo, face: C.sunk, hi: C.lo, lo: C.steel0 }
          : { edge: C.steel3, face: C.face, hi: C.steel2, lo: C.steel0 };
  draw9slice(buf, x, y, w, h, skin);

  const color =
    state === "primary" ? C.textHi : state === "disabled" ? C.ash : state === "pressed" ? C.emberLight : C.text;
  const dy = state === "pressed" ? 1 : 0;
  const tx = x + Math.floor((w - tw(label, scale)) / 2);
  const ty = y + Math.floor((h - 9 * scale) / 2) + dy;
  T(buf, label, tx, ty, scale, color);

  if (state === "primary") {
    fillRect(buf, x + 4, y + h - 5, w - 8, 1, C.emberLight);
  }
  if (state === "normal") {
    fillRect(buf, x + 4, y + h - 5, w - 8, 1, C.lo);
  }
}

/** 5 · Полоса прогресса. Заливка ступенями, ведущий край — дизеринг Байера. */
export function drawProgressBar(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  value: number,
  kind: "hp" | "xp" | "ember" | "gold" = "hp",
  label?: string,
) {
  const fill =
    kind === "hp" ? C.blood : kind === "xp" ? C.cyan : kind === "gold" ? C.gold : C.ember;
  const fillDark =
    kind === "hp" ? C.bloodDark : kind === "xp" ? C.cyanDark : kind === "gold" ? C.goldDark : C.emberDark;

  draw9slice(buf, x, y, w, h, { edge: C.steel3, face: C.steel0, hi: C.lo, lo: C.steel0 });
  const ix = x + 2;
  const iy = y + 2;
  const iw = w - 4;
  const ih = h - 4;
  fillRect(buf, ix, iy, iw, ih, C.steel0);

  const v = Math.max(0, Math.min(1, value));
  const fw = Math.round(iw * v);
  if (fw > 0) {
    fillRect(buf, ix, iy, fw, ih, fill);
    // верхняя ступень — светлее, без градиента
    fillRect(buf, ix, iy, fw, 1, kind === "gold" ? C.goldLight : C.emberLight);
    fillRect(buf, ix, iy + ih - 1, fw, 1, fillDark);
    // ведущий край: дизеринг Байера между заливкой и фоном
    const edgeW = Math.min(8, Math.max(2, fw));
    if (fw < iw - edgeW) {
      const tmp = { width: edgeW, height: ih, data: new Uint8ClampedArray(new ArrayBuffer(edgeW * ih * 4)) };
      ditherRamp(tmp as Buffer, 0, 0, edgeW, ih, fill, C.steel0, 3);
      for (let yy = 0; yy < ih; yy++) {
        for (let xx = 0; xx < edgeW; xx++) {
          const si = (yy * edgeW + xx) * 4;
          const hex =
            "#" +
            [tmp.data[si], tmp.data[si + 1], tmp.data[si + 2]]
              .map((n) => n.toString(16).padStart(2, "0"))
              .join("");
          setPixel(buf, ix + fw - edgeW + xx, iy + yy, hex);
        }
      }
    }
  }

  // риски шкалы
  for (let t = 1; t < 5; t++) {
    const tx = ix + Math.round((iw * t) / 5);
    for (let yy = iy + 1; yy < iy + ih - 1; yy++) setPixel(buf, tx, yy, C.steel0);
  }
  // подпись — с пиксельной тенью, чтобы не сливаться ни с заливкой, ни с фоном
  if (label) T(buf, label, x + 6, y + Math.floor((h - 9) / 2), 1, C.textHi, true);
}

/** 6 · Счётчик монет. Золото — только здесь и в ценах. */
export function drawCoinCounter(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  value: string,
  label = "МОНЕТЫ",
) {
  drawPlate(buf, x, y, w, h, { skin: { edge: C.goldDark, face: C.sunk, hi: C.goldDark, lo: C.steel0 }, rivets: true });
  drawIcon(buf, "coin", x + 12, y + Math.floor((h - 14) / 2), C.gold, C.goldLight, 2);
  T(buf, value, x + 34, y + Math.floor((h - 18) / 2), 2, C.gold);
  T(buf, label, x + 34, y + Math.floor((h - 18) / 2) + 21, 1, C.goldDark);
}

/** Узел дерева навыков. */
export type NodeState = "locked" | "available" | "owned";

export function drawSkillNode(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  name: string,
  rank: string,
  state: NodeState,
  selected = false,
) {
  const skin =
    state === "owned"
      ? { edge: C.ember, face: C.emberDark, hi: C.emberMid, lo: C.steel0 }
      : state === "available"
        ? { edge: C.cyan, face: C.face, hi: C.cyanDark, lo: C.steel0 }
        : { edge: C.lo, face: C.sunk, hi: C.lo, lo: C.steel0 };
  draw9slice(buf, x, y, w, h, skin);
  if (selected) {
    // выделение: двойная кромка ступенями
    for (let i = 2; i < w - 2; i++) {
      setPixel(buf, x + i, y + 1, C.textHi);
      setPixel(buf, x + i, y + h - 2, C.textHi);
    }
    for (let j = 2; j < h - 2; j++) {
      setPixel(buf, x + 1, y + j, C.textHi);
      setPixel(buf, x + w - 2, y + j, C.textHi);
    }
  }
  const nameColor = state === "locked" ? C.lo : state === "owned" ? C.textHi : C.text;
  const words = name.split(" ");
  const l1 = words.length > 1 ? words.slice(0, Math.ceil(words.length / 2)).join(" ") : name;
  const l2 = words.length > 1 ? words.slice(Math.ceil(words.length / 2)).join(" ") : "";
  T(buf, l1, x + 10, y + 9, 1, nameColor);
  if (l2) T(buf, l2, x + 10, y + 20, 1, nameColor);
  T(buf, rank, x + w - 10 - tw(rank, 1), y + h - 16, 1, state === "locked" ? C.lo : state === "owned" ? C.goldLight : C.cyan);
}

/** Связь между узлами: ступенчатая линия, 2 px. */
export function drawLink(
  buf: Buffer,
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  state: NodeState,
) {
  const color = state === "owned" ? C.ember : state === "available" ? C.cyanDark : C.lo;
  const midX = x1 + Math.floor((x2 - x1) / 2);
  for (let x = Math.min(x1, midX); x <= Math.max(x1, midX); x++) {
    setPixel(buf, x, y1, color);
    setPixel(buf, x, y1 + 1, color);
  }
  for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y++) {
    setPixel(buf, midX, y, color);
    setPixel(buf, midX + 1, y, color);
  }
  for (let x = Math.min(midX, x2); x <= Math.max(midX, x2); x++) {
    setPixel(buf, x, y2, color);
    setPixel(buf, x, y2 + 1, color);
  }
}

/** Звёзды сложности. */
export function drawStars(buf: Buffer, x: number, y: number, filled: number, total = 3) {
  for (let i = 0; i < total; i++) {
    drawIcon(buf, "star", x + i * 11, y, i < filled ? C.gold : C.lo, i < filled ? C.goldLight : C.lo);
  }
}

/** Квантизатор тона: любой цвет UI обязан пройти через mix() или базу. */
export function tone(name: keyof typeof C): string {
  return C[name];
}

export { mix };
