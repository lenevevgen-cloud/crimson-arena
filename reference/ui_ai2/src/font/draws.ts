/**
 * Отрисовка артефактов приёмки. Всё идёт через детерминированные буферы
 * движка: ни одного Math.random, ни одного вызова градиента canvas.
 */

import {
  BASE,
  PALETTE_BY_CODE,
  chamferRect,
  ditherRamp,
  fillRect,
  measureText,
  renderText,
  rivet,
  setPixel,
  type Buffer,
} from "./engine";

/* ── штамп буфера в буфер (прозрачность = нулевой альфа) ─────────────── */

export function stamp(dst: Buffer, src: Buffer, x: number, y: number) {
  for (let yy = 0; yy < src.height; yy++) {
    for (let xx = 0; xx < src.width; xx++) {
      const si = (yy * src.width + xx) * 4;
      if (src.data[si + 3] === 0) continue;
      const i = ((y + yy) * dst.width + (x + xx)) * 4;
      if (x + xx < 0 || y + yy < 0 || x + xx >= dst.width || y + yy >= dst.height) continue;
      dst.data[i] = src.data[si];
      dst.data[i + 1] = src.data[si + 1];
      dst.data[i + 2] = src.data[si + 2];
      dst.data[i + 3] = 255;
    }
  }
}

/** Текст шрифтом ASHEN-5×9 прямо в буфер артефакта. */
export function T(
  dst: Buffer,
  text: string,
  x: number,
  y: number,
  scale: number,
  color: string,
  shadow = false,
) {
  stamp(dst, renderText(text, scale, color, { shadow, shadowColor: BASE.STEEL_0 }), x, y);
}

export const tw = (text: string, scale: number) => measureText(text) * scale;

/* ── плашка: тёмная сталь, шов обшивки, заклёпки ────────────────────── */

export function steelPanel(
  buf: Buffer,
  x: number,
  y: number,
  w: number,
  h: number,
  opts: { face?: string; edge?: string; seam?: string; light?: string; rivets?: boolean } = {},
) {
  const face = opts.face ?? PALETTE_BY_CODE["M08"];
  const edge = opts.edge ?? PALETTE_BY_CODE["P04"];
  const seam = opts.seam ?? PALETTE_BY_CODE["M12"];
  const light = opts.light ?? PALETTE_BY_CODE["M10"];
  chamferRect(buf, x, y, w, h, 5, face, edge);
  // шов обшивки — ступень тона, а не градиент
  fillRect(buf, x + 3, y + h - 4, w - 6, 1, seam);
  fillRect(buf, x + 3, y + 3, w - 6, 1, light);
  if (opts.rivets !== false) {
    for (let rx = x + 8; rx < x + w - 10; rx += 22) {
      rivet(buf, rx, y + 6, light, seam);
      rivet(buf, rx, y + h - 11, light, seam);
    }
  }
}

/* ── образцы строк: единый контент для обеих подложек ───────────────── */

export type SampleLine = {
  text: string;
  scale: number;
  onDark: string;
  onSteel: string;
  note: string;
};

export const SAMPLE_LINES: SampleLine[] = [
  {
    text: "Лагерь у костра · обломки «Ветра»",
    scale: 2,
    onDark: BASE.TEXT,
    onSteel: BASE.STEEL_0,
    note: "основной текст",
  },
  {
    text: "ЗАПАС ПРОЧНОСТИ 78 / 100",
    scale: 2,
    onDark: BASE.ASH,
    onSteel: BASE.STEEL_1,
    note: "вторичный",
  },
  {
    text: "МОНЕТЫ 1 240",
    scale: 3,
    onDark: BASE.GOLD,
    onSteel: PALETTE_BY_CODE["M06"],
    note: "золото · только UI",
  },
  {
    text: "ВНИМАНИЕ: ТЛЕНИЕ КОРПУСА",
    scale: 2,
    onDark: BASE.EMBER,
    onSteel: PALETTE_BY_CODE["M01"],
    note: "тёплый акцент",
  },
  {
    text: "УЛУЧШЕНИЕ КУПЛЕНО",
    scale: 2,
    onDark: BASE.CYAN,
    onSteel: BASE.CYAN,
    note: "информационный",
  },
  {
    text: "смена 3 · 00:41",
    scale: 2,
    onDark: PALETTE_BY_CODE["M12"],
    onSteel: PALETTE_BY_CODE["M09"],
    note: "мелкий служебный",
  },
];

const LINE_Y = [10, 34, 60, 96, 120, 142];

export function drawFloorSample(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.ASHFLOOR);
  // пепельная фактура пола: редкие точки ступенями, без случайности
  for (let y = 0; y < buf.height; y += 4) {
    for (let x = 0; x < buf.width; x += 4) {
      const n = (x * 7 + y * 13) % 23;
      if (n === 0) setPixel(buf, x, y, PALETTE_BY_CODE["M12"]);
    }
  }
  SAMPLE_LINES.forEach((l, i) => T(buf, l.text, 14, LINE_Y[i], l.scale, l.onDark));
}

export function drawSteelSample(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.STEEL_1);
  steelPanel(buf, 5, 5, buf.width - 10, buf.height - 10, {
    face: PALETTE_BY_CODE["M10"],
    edge: PALETTE_BY_CODE["P04"],
    seam: PALETTE_BY_CODE["M09"],
    light: BASE.TEXT_HI,
  });
  // вертикальные швы обшивки
  const seam = PALETTE_BY_CODE["M09"];
  fillRect(buf, 120, 8, 1, buf.height - 16, seam);
  fillRect(buf, 356, 8, 1, buf.height - 16, seam);
  SAMPLE_LINES.forEach((l, i) => T(buf, l.text, 14, LINE_Y[i], l.scale, l.onSteel));
}

/* ── герой: заголовок и подпись набраны шрифтом пакета ─────────────── */

export function drawHeroTitle(buf: Buffer) {
  T(buf, "ПЕПЕЛЬНАЯ АРЕНА", 0, 0, 10, BASE.TEXT_HI, true);
}

export function drawHeroSub(buf: Buffer) {
  T(buf, "БИТМАПНЫЙ ШРИФТ · СЕТКА 5×9 · КИРИЛЛИЦА · БЕЗ СГЛАЖИВАНИЯ", 0, 0, 2, BASE.CYAN);
}

/* ── лестница размеров ─────────────────────────────────────────────── */

export const SIZE_STEPS = [
  { code: "S1", name: "Служебный", module: "×2", cap: "14 px", step: "12 px", text: "смена 3 · волна 7 · монеты 1 240 · 00:41" },
  { code: "S2", name: "Основной", module: "×3", cap: "21 px", step: "18 px", text: "Лагерь у костра · обломки · сталь и тление" },
  { code: "S3", name: "Заголовок", module: "×4", cap: "28 px", step: "24 px", text: "ДЕРЕВО УМЕНИЙ · ВЫБОР УРОВНЯ" },
  { code: "S4", name: "Большой", module: "×6", cap: "42 px", step: "36 px", text: "ПЕПЕЛЬНАЯ АРЕНА" },
];

export function drawSizeLadder(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.STEEL_0);
  fillRect(buf, 0, 0, 3, buf.height, PALETTE_BY_CODE["M12"]);
  T(buf, SIZE_STEPS[0].text, 16, 8, 2, BASE.ASH);
  T(buf, SIZE_STEPS[1].text, 16, 38, 3, BASE.TEXT);
  T(buf, SIZE_STEPS[2].text, 16, 82, 4, BASE.TEXT_HI);
  T(buf, SIZE_STEPS[3].text, 16, 136, 6, BASE.EMBER, true);
}

/* ── ступени тона: без дизеринга и с дизерингом Байера ─────────────── */

export function drawStepsPlain(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.STEEL_0);
  const n = 4;
  const w = Math.floor(buf.width / n);
  for (let i = 0; i < n; i++) {
    fillRect(buf, i * w, 0, w, buf.height, mixHex(BASE.STEEL_0, BASE.EMBER, i / (n - 1)));
  }
  T(buf, "БЕЗ ДИЗЕРИНГА · 4 СТУПЕНИ", 10, buf.height - 26, 2, BASE.TEXT_HI);
}

export function drawStepsBayer(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.STEEL_0);
  ditherRamp(buf, 0, 0, buf.width, buf.height, BASE.STEEL_0, BASE.EMBER, 4);
  T(buf, "БАЙЕР 4×4 · 4 СТУПЕНИ", 10, buf.height - 26, 2, BASE.TEXT_HI);
}

function mixHex(a: string, b: string, t: number) {
  const p = (h: string) => [
    parseInt(h.slice(1, 3), 16),
    parseInt(h.slice(3, 5), 16),
    parseInt(h.slice(5, 7), 16),
  ];
  const A = p(a);
  const B = p(b);
  return (
    "#" +
    A.map((v, i) =>
      Math.round(v * (1 - t) + B[i] * t)
        .toString(16)
        .padStart(2, "0"),
    ).join("")
  );
}

/* ── переход от сцены к странице: дизеринг, а не альфа-градиент ────── */

export function drawAshFade(buf: Buffer) {
  ditherRamp(buf, 0, 0, buf.width, buf.height, BASE.STEEL_0, BASE.ASHFLOOR, 3);
}

/* ── большой глиф для инспектора ───────────────────────────────────── */

export function drawGlyphBig(buf: Buffer, ch: string, color: string) {
  const k = 8;
  const rendered = renderText(ch, k, color);
  stamp(buf, rendered, Math.floor((buf.width - 5 * k) / 2), Math.floor((buf.height - 9 * k) / 2));
}
