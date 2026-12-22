/**
 * ПЕПЕЛЬНАЯ АРЕНА — графическое ядро: палитра, рендер, чексумы.
 *
 * ДЕТЕРМИНИЗМ: в модуле нет Math.random, нет Date, нет сетевых запросов.
 * Любые два прогона дают побайтно идентичный RGBA-буфер.
 *
 * БЕЗ СГЛАЖИВАНИЯ: рендер идёт в логический буфер 1 пиксель = 1 пиксель
 * маски, а наружу отдаётся кратным увеличением с imageSmoothingEnabled=false.
 */

import { ADVANCE, CELL_H, CELL_W, getGlyph } from "./glyphs";

/* ═══════════════════════════════════════════════════════════════════════
   1. ПАЛИТРА
   ═══════════════════════════════════════════════════════════════════════ */

export type RGB = [number, number, number];

export function hexToRgb(hex: string): RGB {
  const h = hex.replace("#", "");
  return [
    parseInt(h.slice(0, 2), 16),
    parseInt(h.slice(2, 4), 16),
    parseInt(h.slice(4, 6), 16),
  ];
}

export function rgbToHex(rgb: RGB): string {
  return (
    "#" +
    rgb
      .map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0"))
      .join("")
  );
}

/**
 * ДОКУМЕНТИРОВАННАЯ СМЕСЬ.
 *   mix(A, B, t) = round(A_i * (1 - t) + B_i * t)  по каждому каналу i ∈ {R,G,B},
 *   в линейных значениях sRGB, без гамма-преобразования, t ∈ [0,1].
 * Каждый производный тон палитры обязан иметь такую запись в графе «Происхождение».
 */
export function mix(a: string, b: string, t: number): string {
  const A = hexToRgb(a);
  const B = hexToRgb(b);
  return rgbToHex([
    A[0] * (1 - t) + B[0] * t,
    A[1] * (1 - t) + B[1] * t,
    A[2] * (1 - t) + B[2] * t,
  ]);
}

export type PaletteEntry = {
  code: string;
  hex: string;
  origin: string;
  role: string;
  kind: "base" | "mix";
  uiOnly?: boolean;
};

/** Базовые тона. Чистого чёрного в палитре нет — см. аудит. */
export const BASE: Record<string, string> = {
  ASHFLOOR: "#141018", // пол сцены, из референсного меню (не UI-тон)
  STEEL_0: "#1c1f2e", // самый тёмный UI-тон
  STEEL_1: "#262b3c",
  STEEL_2: "#333c52",
  STEEL_3: "#4b5876",
  ASH: "#8c96ad", // тинтованный нейтральный (синеватый, не серый)
  TEXT: "#dfe7f5",
  TEXT_HI: "#f2f6ff",
  EMBER: "#e2653f",
  CYAN: "#9fd8f0",
  GOLD: "#d4a437", // ТОЛЬКО UI
  BLOOD: "#c8394a",
};

const m = (a: string, b: string, t: number) => mix(a, b, t);

export const PALETTE: PaletteEntry[] = [
  { code: "P00", hex: BASE.ASHFLOOR, origin: "базовый · пол сцены", role: "фон сцены, тёмный пол превью", kind: "base" },
  { code: "P01", hex: BASE.STEEL_0, origin: "базовый", role: "самый тёмный UI-тон (чёрного нет)", kind: "base" },
  { code: "P02", hex: BASE.STEEL_1, origin: "базовый", role: "корпус плашки, панель", kind: "base" },
  { code: "P03", hex: BASE.STEEL_2, origin: "базовый", role: "внутренняя плоскость, поле ввода", kind: "base" },
  { code: "P04", hex: BASE.STEEL_3, origin: "базовый", role: "кромка, шов обшивки", kind: "base" },
  { code: "P05", hex: BASE.ASH, origin: "базовый", role: "вторичный текст, маркировка", kind: "base" },
  { code: "P06", hex: BASE.TEXT, origin: "базовый", role: "основной текст на тёмном", kind: "base" },
  { code: "P07", hex: BASE.TEXT_HI, origin: "базовый", role: "активный текст, верхняя ступень", kind: "base" },
  { code: "P08", hex: BASE.EMBER, origin: "базовый · уголь костра", role: "тёплый акцент: активное, важное", kind: "base" },
  { code: "P09", hex: BASE.CYAN, origin: "базовый", role: "информационный контур", kind: "base" },
  { code: "P10", hex: BASE.GOLD, origin: "базовый", role: "монеты, премиум, купленное — ТОЛЬКО UI", kind: "base", uiOnly: true },
  { code: "P11", hex: BASE.BLOOD, origin: "базовый", role: "опасность, урон, неактивное зло", kind: "base" },

  { code: "M01", hex: m(BASE.EMBER, BASE.STEEL_0, 0.6), origin: "mix(P08,P01,0.60)", role: "угасший уголь: тень акцента", kind: "mix" },
  { code: "M02", hex: m(BASE.EMBER, BASE.STEEL_0, 0.35), origin: "mix(P08,P01,0.35)", role: "жар: полутон акцента", kind: "mix" },
  { code: "M03", hex: m(BASE.EMBER, BASE.TEXT_HI, 0.35), origin: "mix(P08,P07,0.35)", role: "искра: светлый край акцента", kind: "mix" },
  { code: "M04", hex: m(BASE.CYAN, BASE.STEEL_0, 0.62), origin: "mix(P09,P01,0.62)", role: "контур панели, неактивная информация", kind: "mix" },
  { code: "M05", hex: m(BASE.CYAN, BASE.STEEL_0, 0.35), origin: "mix(P09,P01,0.35)", role: "вторая ступень информационного контура", kind: "mix" },
  { code: "M06", hex: m(BASE.GOLD, BASE.STEEL_0, 0.6), origin: "mix(P10,P01,0.60)", role: "тень монеты, неактивная цена", kind: "mix", uiOnly: true },
  { code: "M07", hex: m(BASE.GOLD, BASE.TEXT_HI, 0.3), origin: "mix(P10,P07,0.30)", role: "блиск монеты", kind: "mix", uiOnly: true },
  { code: "M08", hex: m(BASE.STEEL_1, BASE.ASH, 0.18), origin: "mix(P02,P05,0.18)", role: "ступень плашки выше корпуса", kind: "mix" },
  { code: "M09", hex: m(BASE.STEEL_2, BASE.ASH, 0.22), origin: "mix(P03,P05,0.22)", role: "светлая стальная плашка (текст тёмный)", kind: "mix" },
  { code: "M10", hex: m(BASE.STEEL_2, BASE.TEXT_HI, 0.42), origin: "mix(P03,P07,0.42)", role: "верх ступеней плашки, подложка 9-slice", kind: "mix" },
  { code: "M11", hex: m(BASE.BLOOD, BASE.STEEL_0, 0.55), origin: "mix(P11,P01,0.55)", role: "тень опасности, фон полосы HP", kind: "mix" },
  { code: "M12", hex: m(BASE.ASH, BASE.STEEL_0, 0.45), origin: "mix(P05,P01,0.45)", role: "дизеринг-точка, риска на панели", kind: "mix" },
  { code: "M13", hex: m(BASE.EMBER, BASE.BLOOD, 0.5), origin: "mix(P08,P11,0.50)", role: "горячее ядро акцента, HP-полоса", kind: "mix" },
  { code: "M14", hex: m(BASE.STEEL_0, BASE.ASHFLOOR, 0.5), origin: "mix(P01,P00,0.50)", role: "утопленная панель: клетки алфавита, закрытые карточки", kind: "mix" },
];

export const PALETTE_BY_CODE = Object.fromEntries(PALETTE.map((p) => [p.code, p.hex]));

/* ═══════════════════════════════════════════════════════════════════════
   2. СТУПЕНИ ТОНА (контраст)
   ═══════════════════════════════════════════════════════════════════════ */

/**
 * Лестница тона: L = 0.2126·R + 0.7152·G + 0.0722·B (sRGB, без гаммы),
 * ступень = round(L / 17), диапазон 0…15. Контраст нормируется как
 * |step(a) − step(b)| ≥ 3.
 */
export function toneStep(hex: string): number {
  const [r, g, b] = hexToRgb(hex);
  return Math.round((0.2126 * r + 0.7152 * g + 0.0722 * b) / 17);
}

export function toneDelta(a: string, b: string): number {
  return Math.abs(toneStep(a) - toneStep(b));
}

/* ═══════════════════════════════════════════════════════════════════════
   3. РЕНДЕР БУФЕРА
   ═══════════════════════════════════════════════════════════════════════ */

export type PixelArray = Uint8ClampedArray<ArrayBuffer>;

export type Buffer = {
  width: number;
  height: number;
  data: PixelArray; // RGBA, 4 байта на пиксель
};

export function createBuffer(width: number, height: number): Buffer {
  return {
    width,
    height,
    data: new Uint8ClampedArray(new ArrayBuffer(width * height * 4)),
  };
}

export function fillBuffer(buf: Buffer, hex: string) {
  const [r, g, b] = hexToRgb(hex);
  for (let i = 0; i < buf.data.length; i += 4) {
    buf.data[i] = r;
    buf.data[i + 1] = g;
    buf.data[i + 2] = b;
    buf.data[i + 3] = 255;
  }
}

export function setPixel(buf: Buffer, x: number, y: number, hex: string, alpha = 1) {
  if (x < 0 || y < 0 || x >= buf.width || y >= buf.height) return;
  const [r, g, b] = hexToRgb(hex);
  const i = (y * buf.width + x) * 4;
  if (alpha >= 1) {
    buf.data[i] = r;
    buf.data[i + 1] = g;
    buf.data[i + 2] = b;
    buf.data[i + 3] = 255;
    return;
  }
  // Смешивание только ступенями: альфа передаётся как 0.25/0.5/0.75,
  // результат округляется — полупрозрачных «в лоб» градиентов нет.
  const a = Math.round(alpha * 4) / 4;
  buf.data[i] = buf.data[i] * (1 - a) + r * a;
  buf.data[i + 1] = buf.data[i + 1] * (1 - a) + g * a;
  buf.data[i + 2] = buf.data[i + 2] * (1 - a) + b * a;
  buf.data[i + 3] = 255;
}

export function fillRect(buf: Buffer, x: number, y: number, w: number, h: number, hex: string) {
  for (let yy = y; yy < y + h; yy++) {
    for (let xx = x; xx < x + w; xx++) setPixel(buf, xx, yy, hex);
  }
}

/** Ширина строки в логических пикселях (моноширинный шаг). */
export function measureText(text: string): number {
  return text.length === 0 ? 0 : text.length * ADVANCE - 1;
}

export type TextOptions = {
  /** Пиксельная тень: смещение в логических пикселях (по умолчанию 1,1) */
  shadow?: boolean;
  /** Цвет пиксельной тени. По умолчанию P01 — чистого чёрного в пакете нет. */
  shadowColor?: string;
  /** Верхняя строка бокса, с которой начинается отрисовка (0) */
  rowOffset?: number;
};

/**
 * Детерминированный рендер строки в логический буфер.
 * Каждый занятый пиксель маски становится прямоугольником scale×scale
 * в выходном буфере, т.е. увеличение — это целое кратное, без интерполяции.
 */
export function renderText(
  text: string,
  scale: number,
  color: string,
  opts: TextOptions = {},
): Buffer {
  const s = Math.max(1, Math.round(scale));
  const shadow = opts.shadow ?? false;
  const shColor = opts.shadowColor ?? BASE.STEEL_0;
  const off = shadow ? s : 0;
  const w = measureText(text) * s + off;
  const h = CELL_H * s + off;
  const buf = createBuffer(Math.max(1, w), Math.max(1, h));

  const drawPass = (px: number, py: number, hex: string) => {
    for (let ci = 0; ci < text.length; ci++) {
      const glyph = getGlyph(text[ci]);
      for (let r = 0; r < CELL_H; r++) {
        const row = glyph.mask[r] ?? ".....";
        for (let c = 0; c < CELL_W; c++) {
          if (row[c] !== "#") continue;
          const x = px + (ci * ADVANCE + c) * s;
          const y = py + r * s;
          for (let sy = 0; sy < s; sy++) {
            for (let sx = 0; sx < s; sx++) setPixel(buf, x + sx, y + sy, hex);
          }
        }
      }
    }
  };

  if (shadow) drawPass(off, off, shColor);
  drawPass(0, 0, color);
  return buf;
}

/* Вывод буфера наружу живёт отдельно: см. src/font/dom.ts (браузер)
   и src/font/png.ts (node). Ядро не знает ни про canvas, ни про DOM. */

/* ═══════════════════════════════════════════════════════════════════════
   4. ЧЕКСУМ FNV-1a ПО RGBA
   ═══════════════════════════════════════════════════════════════════════ */

export const FNV_OFFSET = 0x811c9dc5;
export const FNV_PRIME = 0x01000193;

/** FNV-1a 32-bit по всем байтам RGBA-буфера. Возврат: "0x" + 8 hex. */
export function fnv1aRGBA(data: ArrayLike<number>): string {
  let h = FNV_OFFSET >>> 0;
  for (let i = 0; i < data.length; i++) {
    h ^= data[i];
    h = Math.imul(h, FNV_PRIME) >>> 0;
  }
  return "0x" + h.toString(16).padStart(8, "0");
}

export function checksumBuffer(buf: Buffer): string {
  return fnv1aRGBA(buf.data);
}



/* ═══════════════════════════════════════════════════════════════════════
   5. ДИЗЕРИНГ БАЙЕРА
   ═══════════════════════════════════════════════════════════════════════ */

export const BAYER_4x4 = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];

/**
 * Ступенчатый переход между тонами: вместо альфа-градиента — N ступеней,
 * разложенных дизерингом Байера 4×4 (порог (m+0.5)/16).
 */
export function ditherRamp(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  from: string,
  to: string,
  steps: number,
) {
  const n = Math.max(2, steps);
  for (let yy = 0; yy < h; yy++) {
    for (let xx = 0; xx < w; xx++) {
      const t = (xx + 0.5) / w;
      const scaled = t * (n - 1);
      const base = Math.floor(scaled);
      const frac = scaled - base;
      const threshold = (BAYER_4x4[(y + yy) % 4][(x + xx) % 4] + 0.5) / 16;
      const idx = Math.min(n - 1, base + (frac > threshold ? 1 : 0));
      setPixel(buf, x + xx, y + yy, mix(from, to, idx / (n - 1)));
    }
  }
}

/* ═══════════════════════════════════════════════════════════════════════
   6. РИСОВАЛЬНЫЕ ПРИМИТИВЫ ПЛАШЕК (используются в превью)
   ═══════════════════════════════════════════════════════════════════════ */

/** Прямоугольник со срезанными углами 2px — «обломок», не скругление. */
export function chamferRect(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  cut: number,
  fill?: string,
  stroke?: string,
) {
  for (let yy = 0; yy < h; yy++) {
    for (let xx = 0; xx < w; xx++) {
      const corner =
        (xx + yy < cut) ||
        (w - 1 - xx + yy < cut) ||
        (xx + h - 1 - yy < cut) ||
        (w - 1 - xx + h - 1 - yy < cut);
      if (corner) continue;
      const edge = xx === 0 || yy === 0 || xx === w - 1 || yy === h - 1;
      if (edge && stroke) setPixel(buf, x + xx, y + yy, stroke);
      else if (!edge && fill) setPixel(buf, x + xx, y + yy, fill);
      else if (edge && fill) setPixel(buf, x + xx, y + yy, fill);
    }
  }
}

/** Заклёпка: 3×3 с бликом сверху-слева и тенью снизу-справа. */
export function rivet(buf: Buffer, x: number, y: number, light: string, dark: string) {
  setPixel(buf, x, y, light);
  setPixel(buf, x + 1, y, light);
  setPixel(buf, x, y + 1, light);
  setPixel(buf, x + 1, y + 1, dark);
  setPixel(buf, x + 2, y + 1, dark);
  setPixel(buf, x + 1, y + 2, dark);
  setPixel(buf, x + 2, y + 2, dark);
  setPixel(buf, x + 2, y, dark);
  setPixel(buf, x, y + 2, dark);
}

/* ═══════════════════════════════════════════════════════════════════════
   7. ПРОВЕРКИ ПРИЁМКИ
   ═══════════════════════════════════════════════════════════════════════ */

export function determinismCheck(): { pass: boolean; a: string; b: string } {
  const a = renderText("ПЕПЕЛЬНАЯ АРЕНА 0123456789", 3, BASE.TEXT, { shadow: true });
  const b = renderText("ПЕПЕЛЬНАЯ АРЕНА 0123456789", 3, BASE.TEXT, { shadow: true });
  const ha = checksumBuffer(a);
  const hb = checksumBuffer(b);
  return { pass: ha === hb, a: ha, b: hb };
}

/** Чистый чёрный ищем численно: все каналы равны нулю. Литерала нет нигде. */
export function noPureBlackCheck(): { pass: boolean; found: string[] } {
  const found = PALETTE.filter((p) => hexToRgb(p.hex).every((v) => v === 0)).map((p) => p.code);
  return { pass: found.length === 0, found };
}
