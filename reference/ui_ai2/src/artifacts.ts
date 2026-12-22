/**
 * РЕЕСТР АРТЕФАКТОВ. Единственный источник композиций: его рендерит и
 * браузерная страница, и node-харнесс (tools/harness.ts). Модуль чистый —
 * ни DOM, ни canvas, только данные и функции над буфером.
 */

import {
  BASE,
  PALETTE_BY_CODE as P,
  createBuffer,
  fillRect,
  setPixel,
  type Buffer,
} from "./font/engine";
import { GROUPS, getGlyph } from "./font/glyphs";
import { T, drawFloorSample, drawHeroTitle, drawSizeLadder, drawSteelSample, drawStepsBayer, drawStepsPlain, tw } from "./font/draws";
import {
  C,
  draw9slice,
  drawButton,
  drawCoinCounter,
  drawPlate,
  drawProgressBar,
  drawSlotFrame,
  drawTextPanel,
  drawTitlePlate,
  NINE_SLICE,
  type SlotState,
} from "./font/ui";
import { drawLevelsScreen, drawShopScreen, drawTreeScreen } from "./font/screens";

/* ═══════════════════════════════════════════════════════════════════════
   КОНТРОЛЬНЫЕ СТРОКИ (по брифу) НА ОБЕИХ ПОДЛОЖКАХ
   ═══════════════════════════════════════════════════════════════════════ */

export const CONTROL_STRINGS = ["ПЕПЕЛЬНАЯ АРЕНА", "ЁЖ В Ъ", "ЦЕПЬ ЩИТА", "сыр съел"];

/** Светлая стальная плашка — все тона задокументированы. */
export const LIGHT_SKIN = {
  edge: C.steel3, // P04
  face: C.hi, // M10 = mix(P03,P07,0.42)
  hi: C.textHi, // P07
  lo: C.plate, // M09 = mix(P03,P05,0.22)
};

function drawControlOn(buf: Buffer, steel: boolean) {
  if (steel) {
    fillRect(buf, 0, 0, buf.width, buf.height, C.steel1);
    draw9slice(buf, 6, 6, buf.width - 12, buf.height - 12, LIGHT_SKIN);
    for (let rx = 16; rx < buf.width - 16; rx += 22) {
      setPixel(buf, rx, 12, C.textHi);
      setPixel(buf, rx, buf.height - 14, C.plate);
    }
  } else {
    fillRect(buf, 0, 0, buf.width, buf.height, BASE.ASHFLOOR);
    for (let y = 0; y < buf.height; y += 5) {
      for (let x = 0; x < buf.width; x += 5) {
        if ((x * 7 + y * 13) % 31 === 0) setPixel(buf, x, y, C.lo);
      }
    }
  }
  const color = steel ? C.steel0 : C.textHi;
  CONTROL_STRINGS.forEach((s, i) => {
    T(buf, s, 18, 10 + i * 40, 3, color);
  });
}

export function drawControlDark(buf: Buffer) {
  drawControlOn(buf, false);
}
export function drawControlSteel(buf: Buffer) {
  drawControlOn(buf, true);
}

/* Различимость: «б» не «6», «Ц/Щ/Ы/Э» однозначны. */
/**
 * Различимость + скобки, крупный план, ОБЕ подложки:
 * слева тёмный пол P00, справа стальная плашка M10.
 */
export function drawAmbiguity(buf: Buffer) {
  const half = Math.floor(buf.width / 2);

  // левая половина — тёмный пол сцены
  fillRect(buf, 0, 0, half, buf.height, BASE.ASHFLOOR);
  for (let y = 0; y < buf.height; y += 5) {
    for (let x = 0; x < half; x += 5) {
      if ((x * 7 + y * 13) % 31 === 0) setPixel(buf, x, y, C.lo);
    }
  }
  // правая половина — светлая стальная плашка
  fillRect(buf, half, 0, buf.width - half, buf.height, C.steel1);
  draw9slice(buf, half + 5, 5, buf.width - half - 10, buf.height - 10, LIGHT_SKIN);

  const rows: { text: string; scale: number; y: number }[] = [
    { text: "Я R N", scale: 5, y: 12 },
    { text: "б6 о0 с5 з3", scale: 3, y: 68 },
    { text: "Ц Щ Ъ Ы Э Ю Я", scale: 3, y: 102 },
    { text: "[1] ПИСТОЛЕТ · [2]", scale: 3, y: 136 },
  ];

  for (const [panel, onDark] of [[0, true], [half, false]] as [number, boolean][]) {
    for (const r of rows) {
      T(buf, r.text, panel + 16, r.y, r.scale, onDark ? C.textHi : C.steel0);
    }
  }
}

/* Полный набор глифов — то, что уходит в порт. */
export function drawAlphabet(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, C.steel0);
  fillRect(buf, 0, 0, buf.width, 18, C.sunk);
  T(buf, "ASHEN-5×9 · 150 ГЛИФОВ · МАСКА 5×9 · ШАГ 6", 10, 5, 1, C.ash);

  const chars = GROUPS.flatMap((g) => g.chars.split(""));
  const perRow = 25;
  const cellW = 34;
  const cellH = 30;
  chars.forEach((ch, i) => {
    const cx = 10 + (i % perRow) * cellW;
    const cy = 28 + Math.floor(i / perRow) * cellH;
    for (let r = 0; r < 9; r++) {
      const row = getGlyph(ch).mask[r];
      for (let c = 0; c < 5; c++) {
        if (row[c] !== "#") continue;
        for (let sy = 0; sy < 2; sy++) {
          for (let sx = 0; sx < 2; sx++) setPixel(buf, cx + c * 2 + sx, cy + r * 2 + sy, C.text);
        }
      }
    }
    if (i % perRow !== 0) {
      for (let k = 0; k < cellH - 6; k++) setPixel(buf, cx - 5, cy + k, C.sunk);
    }
  });
}

/* ═══════════════════════════════════════════════════════════════════════
   ЧАСТЬ 2 · СХЕМА 9-SLICE И ВИТРИНА КОМПОНЕНТОВ
   ═══════════════════════════════════════════════════════════════════════ */

export function drawNineSliceSpec(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.ASHFLOOR);
  T(buf, "9-SLICE · ЯВНЫЕ РАЗМЕРЫ ГРАНЕЙ", 20, 16, 3, C.textHi);

  // демонстрационная плашка с размеченными зонами
  const x = 20;
  const y = 62;
  const w = 300;
  const h = 210;
  draw9slice(buf, x, y, w, h, {});
  const c = NINE_SLICE.corner;
  // зоны: углы — циан, грани — уголь, центр — подпись
  const box = (bx: number, by: number, bw: number, bh: number, col: string) => {
    for (let i = 0; i < bw; i++) {
      setPixel(buf, bx + i, by, col);
      setPixel(buf, bx + i, by + bh - 1, col);
    }
    for (let j = 0; j < bh; j++) {
      setPixel(buf, bx, by + j, col);
      setPixel(buf, bx + bw - 1, by + j, col);
    }
  };
  box(x, y, c, c, C.cyan);
  box(x + w - c, y, c, c, C.cyan);
  box(x, y + h - c, c, c, C.cyan);
  box(x + w - c, y + h - c, c, c, C.cyan);
  box(x + c, y, w - 2 * c, c, C.ember);
  box(x + c, y + h - c, w - 2 * c, c, C.ember);
  box(x, y + c, c, h - 2 * c, C.ember);
  box(x + w - c, y + c, c, h - 2 * c, C.ember);
  box(x + c, y + c, w - 2 * c, h - 2 * c, C.gold);
  T(buf, "УГОЛ 8×8", x + 12, y + 24, 1, C.cyan);
  T(buf, "ГРАНЬ 8", x + w / 2 - 26, y + 3, 1, C.emberLight);
  T(buf, "ЦЕНТР — ЗАЛИВКА", x + w / 2 - 52, y + h / 2, 1, C.goldLight);

  const rows: [string, string][] = [
    ["УГОЛ", "8 × 8 px · не растягивается"],
    ["ГРАНЬ ВЕРХ / НИЗ", "8 px высота"],
    ["ГРАНЬ ЛЕВО / ПРАВО", "8 px ширина"],
    ["КРОМКА", "1 px · тон «edge»"],
    ["ВНУТР. СТУПЕНЬ", "1 px · сверху/слева «hi»"],
    ["ТЕНЬ СНИЗУ/СПРАВА", "1 px · тон «lo»"],
    ["СРЕЗ УГЛА", "3 px по диагонали"],
    ["ЗАКЛЁПКА", "3 × 3 px · отступ 4"],
    ["ШАГ ЗАКЛЁПОК", "22 px"],
    ["РАМКА СЛОТА", "6 px от края"],
    ["МИНИМУМ ПЛАШКИ", "16 × 16 px"],
    ["ЦЕНТР", "заливка тоном «face»"],
  ];
  rows.forEach(([k, v], i) => {
    const ry = 62 + i * 24;
    T(buf, k, 350, ry, 1, C.cyan);
    T(buf, v, 520, ry, 1, C.text);
    for (let kx = 350; kx < 340 + 560; kx += 4) setPixel(buf, kx, ry + 12, C.sunk);
  });
  T(buf, "УГЛЫ ЗЕРКАЛЯТСЯ: TL → TR → BL → BR", 350, 62 + rows.length * 24 + 8, 1, C.ash);
  T(buf, "МАСКА УГЛА — 8×8 ИНДЕКСОВ ТОНА, КАК У ГЛИФА", 350, 62 + rows.length * 24 + 24, 1, C.ash);
}

export function drawPlateKit(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.ASHFLOOR);

  // ЛЕВАЯ КОЛОНКА
  drawTitlePlate(buf, 20, 20, 436, 62, "ПЛАШКА ЗАГОЛОВКА", {
    scale: 2,
    sub: "АКЦЕНТНАЯ ПЛАНКА · ЗАКЛЁПКИ · ШОВ",
  });
  drawTextPanel(buf, 20, 96, 436, 190, "ПАНЕЛЬ ТЕКСТА", [
    { text: "Светлый текст на тёмной стали.", color: C.text },
    { text: "Вторичный уровень — зала.", color: C.ash },
    { text: "ИНФОРМАЦИОННЫЙ КОНТУР", color: C.cyan },
    { text: "ТЁПЛЫЙ АКЦЕНТ · ВАЖНОЕ", color: C.ember },
    { text: "ЗОЛОТО · ТОЛЬКО ИНТЕРФЕЙС", color: C.gold },
    { text: "МЕЛКИЙ СЛУЖЕБНЫЙ ТЕКСТ", color: C.lo, scale: 1 },
  ]);

  T(buf, "ПОЛОСЫ ПРОГРЕССА", 20, 300, 1, C.ash);
  drawProgressBar(buf, 20, 316, 436, 24, 0.72, "hp", "ПРОЧНОСТЬ 72 / 100");
  drawProgressBar(buf, 20, 350, 436, 24, 0.45, "xp", "ОПЫТ 45 / 100");
  drawProgressBar(buf, 20, 384, 436, 24, 0.9, "gold", "К ЭЛИТНОМУ ТАРИФУ 90%");

  T(buf, "СЧЁТЧИК МОНЕТ", 20, 424, 1, C.ash);
  drawCoinCounter(buf, 20, 440, 436, 64, "12 480", "МОНЕТЫ · ЗОЛОТО P10");
  drawCoinCounter(buf, 20, 514, 210, 34, "240", "ПРЕМИУМ");
  drawPlate(buf, 240, 514, 216, 34, { rivets: true });
  T(buf, "ПЛАШКА БЕЗ ПОДПИСИ", 254, 526, 1, C.ash);

  // ПРАВАЯ КОЛОНКА
  T(buf, "РАМКА СЛОТА · 4 СОСТОЯНИЯ", 490, 20, 1, C.ash);
  const slots: [SlotState, string][] = [
    ["available", "ДОСТУПЕН"],
    ["owned", "КУПЛЕН"],
    ["locked", "ЗАКРЫТ"],
    ["empty", "ПУСТ"],
  ];
  slots.forEach(([state, label], i) => {
    const x = 490 + i * 112;
    drawSlotFrame(buf, x, 38, 88, state, ["blade", "shield", "lock", "flask"][i], label);
    T(buf, label, x, 132, 1, state === "owned" ? C.goldLight : state === "available" ? C.cyan : C.ash);
  });

  T(buf, "КНОПКА · 4 СОСТОЯНИЯ", 490, 160, 1, C.ash);
  drawButton(buf, 490, 178, 214, 48, "ОБЫЧНАЯ", "normal", 2);
  drawButton(buf, 722, 178, 214, 48, "ОСНОВНАЯ", "primary", 2);
  drawButton(buf, 490, 236, 214, 48, "НАЖАТАЯ", "pressed", 2);
  drawButton(buf, 722, 236, 214, 48, "НЕАКТИВНАЯ", "disabled", 2);

  T(buf, "СВОДКА МАТЕРИАЛА", 490, 302, 1, C.ash);
  drawTextPanel(buf, 490, 318, 446, 230, "МАТЕРИАЛ ПЛАШКИ", [
    { text: "ТЁМНАЯ СТАЛЬ · ОБЛОМОК КОРПУСА", color: C.textHi },
    { text: "лицо   M08 = mix(P02,P05,0.18)", color: C.ash, scale: 1 },
    { text: "кромка P04 = #4b5876", color: C.ash, scale: 1 },
    { text: "тень   M12 = mix(P05,P01,0.45)", color: C.ash, scale: 1 },
    { text: "подсв. M10 = mix(P03,P07,0.42)", color: C.ash, scale: 1 },
    { text: "АКЦЕНТ P08 #e2653f — активное", color: C.ember, scale: 1 },
    { text: "КОНТУР P09 #9fd8f0 — информ.", color: C.cyan, scale: 1 },
    { text: "ЗОЛОТО P10 #d4a437 — ТОЛЬКО UI", color: C.gold, scale: 1 },
    { text: "ПЕРЕХОДЫ — СТУПЕНИ + БАЙЕР 4×4", color: C.text, scale: 1 },
    { text: "СГЛАЖИВАНИЕ ОТКЛЮЧЕНО", color: C.text, scale: 1 },
  ]);
}

/* ═══════════════════════════════════════════════════════════════════════
   РЕЕСТР
   ═══════════════════════════════════════════════════════════════════════ */

export type ArtifactGroup = "font" | "plates" | "screens";

export type ArtifactDef = {
  id: string;
  group: ArtifactGroup;
  code: string;
  title: string;
  note: string;
  width: number;
  height: number;
  draw: (buf: Buffer) => void;
  bg?: string;
};

export const ARTIFACTS: ArtifactDef[] = [
  {
    id: "font.hero",
    group: "font",
    code: "01.1",
    title: "ПЕПЕЛЬНАЯ АРЕНА · крупный план",
    note: "модуль ×10 · пиксельная тень 1 ступень",
    width: 900,
    height: 100,
    draw: drawHeroTitle,
  },
  {
    id: "font.control-dark",
    group: "font",
    code: "01.2",
    title: "Контрольные строки · тёмный пол",
    note: "ПЕПЕЛЬНАЯ АРЕНА / ЁЖ В Ъ / ЦЕПЬ ЩИТА / сыр съел",
    width: 560,
    height: 180,
    draw: drawControlDark,
    bg: "#141018",
  },
  {
    id: "font.control-steel",
    group: "font",
    code: "01.3",
    title: "Контрольные строки · стальная плашка",
    note: "те же строки тёмным текстом на светлой стали",
    width: 560,
    height: 180,
    draw: drawControlSteel,
    bg: "#262b3c",
  },
  {
    id: "font.ambiguity",
    group: "font",
    code: "01.4",
    title: "Я против R/N · различимость · скобки",
    note: "крупный план на обеих подложках: тёмный пол и стальная плашка",
    width: 900,
    height: 180,
    draw: drawAmbiguity,
    bg: "#262b3c",
  },
  {
    id: "font.sizes",
    group: "font",
    code: "01.5",
    title: "Лестница размеров ×2 ×3 ×4 ×6",
    note: "большой = ровно 3× базового",
    width: 790,
    height: 204,
    draw: drawSizeLadder,
  },
  {
    id: "font.alphabet",
    group: "font",
    code: "01.6",
    title: "Полный набор глифов",
    note: "153 маски · кириллица, латиница, цифры, знаки и скобки",
    width: 860,
    height: 212,
    draw: drawAlphabet,
    bg: "#1c1f2e",
  },
  {
    id: "font.dither-plain",
    group: "font",
    code: "01.7",
    title: "Ступени тона без дизеринга",
    note: "4 ступени · видна лестница",
    width: 480,
    height: 72,
    draw: drawStepsPlain,
  },
  {
    id: "font.dither-bayer",
    group: "font",
    code: "01.8",
    title: "Ступени + дизеринг Байера 4×4",
    note: "переход разложен матрицей порогов",
    width: 480,
    height: 72,
    draw: drawStepsBayer,
  },
  {
    id: "font.sample-dark",
    group: "font",
    code: "01.9",
    title: "Роли цвета · тёмный пол",
    note: "каждая строка — документированный тон",
    width: 480,
    height: 164,
    draw: drawFloorSample,
    bg: "#141018",
  },
  {
    id: "font.sample-steel",
    group: "font",
    code: "01.10",
    title: "Роли цвета · стальная плашка",
    note: "тёмный текст на светлом, золото заменено на M06",
    width: 480,
    height: 164,
    draw: drawSteelSample,
    bg: "#262b3c",
  },
  {
    id: "plates.9slice",
    group: "plates",
    code: "02.1",
    title: "9-slice · явные размеры граней",
    note: "углы 8×8, грань 8, кромка 1, срез 3",
    width: 900,
    height: 400,
    draw: drawNineSliceSpec,
    bg: "#141018",
  },
  {
    id: "plates.kit",
    group: "plates",
    code: "02.2",
    title: "Витрина компонентов",
    note: "плашка заголовка, панель, слот, кнопка, полоса, монеты",
    width: 960,
    height: 560,
    draw: drawPlateKit,
    bg: "#141018",
  },
  {
    id: "screen.tree",
    group: "screens",
    code: "03.1",
    title: "Дерево улучшений",
    note: "960×640 · 3 состояния узлов, связи, панель описания",
    width: 960,
    height: 640,
    draw: drawTreeScreen,
    bg: "#141018",
  },
  {
    id: "screen.levels",
    group: "screens",
    code: "03.2",
    title: "Меню выбора уровня",
    note: "960×640 · пройден / доступен / закрыт",
    width: 960,
    height: 640,
    draw: drawLevelsScreen,
    bg: "#141018",
  },
  {
    id: "screen.shop",
    group: "screens",
    code: "03.3",
    title: "Улучшения за монеты",
    note: "960×640 · куплено / купить / не хватает",
    width: 960,
    height: 640,
    draw: drawShopScreen,
    bg: "#141018",
  },
];

export function renderArtifact(a: ArtifactDef): Buffer {
  const buf = createBuffer(a.width, a.height);
  a.draw(buf);
  return buf;
}

/** Служебная строка для отчётов: id, размер, чексум. */
export function artifactInfo(a: ArtifactDef) {
  return {
    id: a.id,
    code: a.code,
    title: a.title,
    note: a.note,
    width: a.width,
    height: a.height,
  };
}

export { P as PALETTE_INDEX, BASE as BASE_TONES, tw };
