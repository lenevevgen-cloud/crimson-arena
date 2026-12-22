/**
 * ЧАСТЬ 3 — ЭКРАННЫЕ МАКЕТЫ 960×640. Только визуал, без логики.
 * Герои и демо-персонажи не рисуются. Все заголовки набраны шрифтом
 * ASHEN-5×9 из части 1 — это его живая проверка в применении.
 *
 * ЕДИНООБРАЗИЕ НАДПИСЕЙ (раунд 2):
 *   заголовок экрана  — именительный падеж, капс, модуль ×3
 *   подзаголовок      — «N ОБЪЕКТОВ · ПАРАМЕТР · СОСТОЯНИЕ: ЗНАЧЕНИЕ», капс, ×1
 *   метка блока       — «СЛОВО: ЗНАЧЕНИЕ», капс
 *   данные            — «ПОКАЗАТЕЛЬ: ЗНАЧЕНИЕ», капс
 *   подсказка         — «ЛКМ ПО ОБЪЕКТУ — ДЕЙСТВИЕ», капс, ×1
 *   кнопка выхода     — «НАЗАД [Esc]» на всех трёх экранах
 */

import { BASE, fillRect, setPixel, type Buffer } from "./engine";
import { T, tw } from "./draws";
import {
  C,
  draw9slice,
  drawButton,
  drawCoinCounter,
  drawIcon,
  drawLink,
  drawPlate,
  drawProgressBar,
  drawSeam,
  drawSkillNode,
  drawSlotFrame,
  drawStars,
  drawTextPanel,
  drawTitlePlate,
  type NodeState,
  type SlotState,
} from "./ui";

export const SCREEN_W = 960;
export const SCREEN_H = 640;

/** Единая нижняя планка всех трёх экранов. */
const BAR_SEAM_Y = 572;
const BAR_STAT_Y = 584;
const BAR_HINT_Y = 612;
const BUTTON = { x: 720, y: 580, w: 216, h: 42 };

/** Подложка сцены: пепельный пол с редкими точками, без случайности. */
export function drawFloor(buf: Buffer) {
  fillRect(buf, 0, 0, buf.width, buf.height, BASE.ASHFLOOR);
  for (let y = 0; y < buf.height; y += 6) {
    for (let x = 0; x < buf.width; x += 6) {
      const n = (x * 7 + y * 13 + ((x * y) % 11)) % 29;
      if (n === 0) setPixel(buf, x, y, C.lo);
    }
  }
}

function bottomBar(buf: Buffer, stat: string, hint: string) {
  drawSeam(buf, 24, BAR_SEAM_Y, 912);
  T(buf, stat, 24, BAR_STAT_Y, 2, C.gold);
  T(buf, hint, 24, BAR_HINT_Y, 1, C.ash);
  drawButton(buf, BUTTON.x, BUTTON.y, BUTTON.w, BUTTON.h, "НАЗАД [Esc]", "normal", 2);
}

/** Название карточки: одна строка, либо перенос по словам, либо отступление. */
function fitTitle(name: string, maxW: number): { text: string; scale: number }[] {
  if (tw(name, 2) <= maxW) return [{ text: name, scale: 2 }];
  const words = name.split(" ");
  if (words.length >= 2) {
    const half = Math.ceil(words.length / 2);
    const a = words.slice(0, half).join(" ");
    const b = words.slice(half).join(" ");
    if (tw(a, 2) <= maxW && tw(b, 2) <= maxW) return [{ text: a, scale: 2 }, { text: b, scale: 2 }];
  }
  return [{ text: name, scale: 1 }];
}

/* ═══════════════════════════════════════════════════════════════════════
   МАКЕТ 1 · ДЕРЕВО УМЕНИЙ
   ═══════════════════════════════════════════════════════════════════════ */

type SkillNode = {
  id: number;
  name: string;
  rank: string;
  state: NodeState;
  col: number;
  row: number;
};

const TREE_NODES: SkillNode[] = [
  { id: 0, name: "ЯДРО ГЕРОЯ", rank: "1/3", state: "owned", col: 0, row: 2 },
  { id: 1, name: "КРЕПОСТЬ", rank: "0/3", state: "available", col: 1, row: 1 },
  { id: 2, name: "КАЛИБР", rank: "2/3", state: "owned", col: 1, row: 2 },
  { id: 3, name: "ЛЁГКАЯ ПОХОДКА", rank: "0/2", state: "available", col: 1, row: 3 },
  { id: 4, name: "БРОНЯ", rank: "0/3", state: "locked", col: 2, row: 0 },
  { id: 5, name: "РЕГЕНЕРАЦИЯ", rank: "0/2", state: "available", col: 2, row: 1 },
  { id: 6, name: "ТОЧНЫЙ ПРИЦЕЛ", rank: "1/3", state: "owned", col: 2, row: 2 },
  { id: 7, name: "РЕАКТИВНЫЙ РЫВОК", rank: "0/2", state: "locked", col: 2, row: 3 },
  { id: 8, name: "СТАЛЬНОЙ ДУХ", rank: "0/3", state: "locked", col: 3, row: 0 },
  { id: 9, name: "ПОЛЕВОЙ РЕМОНТ", rank: "0/2", state: "locked", col: 3, row: 1 },
  { id: 10, name: "СКОРОСТНЫЕ ПУЛИ", rank: "0/3", state: "available", col: 3, row: 2 },
  { id: 11, name: "ПРИЗРАЧНЫЙ ШАГ", rank: "0/2", state: "locked", col: 3, row: 3 },
];

const TREE_LINKS: [number, number][] = [
  [0, 1], [0, 2], [0, 3],
  [1, 4], [1, 5], [2, 5], [2, 6], [3, 7],
  [4, 8], [5, 9], [6, 10], [7, 11],
];

const NODE_W = 132;
const NODE_H = 52;
const COL_X = [24, 178, 332, 486];
const ROW_Y = [130, 218, 306, 394];

export function drawTreeScreen(buf: Buffer) {
  drawFloor(buf);

  drawTitlePlate(buf, 24, 18, 560, 68, "ДЕРЕВО УМЕНИЙ", {
    scale: 3,
    sub: "12 УЗЛОВ · 3 ВЕТКИ · ВЫБРАН УЗЕЛ: КАЛИБР",
  });
  drawCoinCounter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ");
  drawProgressBar(buf, 700, 96, 236, 18, 0.6, "xp", "ОПЫТ: 6 020 / 10 000");

  for (const [a, b] of TREE_LINKS) {
    const na = TREE_NODES[a];
    const nb = TREE_NODES[b];
    drawLink(
      buf,
      COL_X[na.col] + NODE_W,
      ROW_Y[na.row] + NODE_H / 2,
      COL_X[nb.col],
      ROW_Y[nb.row] + NODE_H / 2,
      nb.state === "owned" ? "owned" : nb.state,
    );
  }

  for (const n of TREE_NODES) {
    drawSkillNode(
      buf,
      COL_X[n.col],
      ROW_Y[n.row],
      NODE_W,
      NODE_H,
      n.name,
      `РАНГ: ${n.rank}`,
      n.state,
      n.id === 2,
    );
  }

  drawTextPanel(buf, 660, 122, 276, 418, "ВЕТКА: ЯДРО", [
    { text: "КАЛИБР", color: C.textHi, scale: 3 },
    { text: "Основа ветки огня.", color: C.text, scale: 2 },
    { text: "За ранг +5% скорости", color: C.text, scale: 2 },
    { text: "стрельбы и +2% урона", color: C.text, scale: 2 },
    { text: "РАНГ: 2 / 3", color: C.textHi, scale: 2 },
    { text: "ЦЕНА: 3 ОЧКА", color: C.gold, scale: 2 },
    { text: "СОСТОЯНИЕ: КУПЛЕН", color: C.cyan, scale: 2 },
    { text: "БОНУСЫ:", color: C.ember, scale: 2 },
    { text: "скорость огня +10%", color: C.cyan, scale: 2 },
    { text: "урон +4%", color: C.cyan, scale: 2 },
    { text: "опыт +5%", color: C.cyan, scale: 2 },
  ]);

  bottomBar(buf, "ОЧКИ МАСТЕРСТВА: 60", "ЛКМ ПО УЗЛУ — КУПИТЬ РАНГ");
}

/* ═══════════════════════════════════════════════════════════════════════
   МАКЕТ 2 · МЕНЮ ВЫБОРА УРОВНЯ
   ═══════════════════════════════════════════════════════════════════════ */

type LevelState = "done" | "open" | "closed";

type LevelCard = {
  n: number;
  name: string;
  state: LevelState;
  stars: number;
  diff: number;
};

const LEVELS: LevelCard[] = [
  { n: 1, name: "ЗАСТАВА", state: "done", stars: 3, diff: 3 },
  { n: 2, name: "СКЛАД", state: "done", stars: 2, diff: 2 },
  { n: 3, name: "РЕАКТОРНАЯ", state: "open", stars: 0, diff: 1 },
  { n: 4, name: "КРОВАВЫЙ ДВОР", state: "closed", stars: 0, diff: 0 },
  { n: 5, name: "ЛОГОВО ВЛАДЫКИ", state: "closed", stars: 0, diff: 0 },
  { n: 6, name: "ЛАБОРАТОРИЯ", state: "closed", stars: 0, diff: 0 },
  { n: 7, name: "ЗАТОПЛЕННЫЙ ДОК", state: "closed", stars: 0, diff: 0 },
  { n: 8, name: "ПУСТОШЬ", state: "closed", stars: 0, diff: 0 },
  { n: 9, name: "КРИПТОХРАМ", state: "closed", stars: 0, diff: 0 },
  { n: 10, name: "ТРОННЫЙ ЗАЛ", state: "closed", stars: 0, diff: 0 },
];

const DIFF_NAME = ["", "I РЯДОВОЙ", "II ВЕТЕРАН", "III КОШМАР"];

function drawLevelCard(buf: Buffer, x: number, y: number, l: LevelCard) {
  const w = 172;
  const h = 186;
  const inner = w - 20; // поля карточки: по 10 px, текст дальше не идёт

  const skin =
    l.state === "open"
      ? { edge: C.cyan, face: C.face, hi: C.cyanDark, lo: C.steel0 }
      : l.state === "done"
        ? { edge: C.steel3, face: C.face, hi: C.steel2, lo: C.steel0 }
        : { edge: C.lo, face: C.sunk, hi: C.lo, lo: C.steel0 };
  draw9slice(buf, x, y, w, h, skin);

  const dim = l.state === "closed";
  T(buf, `УРОВЕНЬ ${l.n}`, x + 10, y + 8, 1, dim ? C.lo : C.ash);

  // заголовок карточки: 1 или 2 строки, всегда внутри плашки
  const title = fitTitle(l.name, inner);
  title.forEach((line, i) => {
    T(buf, line.text, x + 10, y + 20 + i * 18, line.scale, dim ? C.lo : C.textHi);
  });

  // превью уровня: обломки и костёр, без персонажей
  const px = x + 10;
  const py = y + 62;
  const pw = inner;
  const ph = 40;
  fillRect(buf, px, py, pw, ph, C.steel0);
  for (let k = 0; k < pw; k += 1) {
    setPixel(buf, px + k, py, C.lo);
    setPixel(buf, px + k, py + ph - 1, C.lo);
  }
  for (let i = 0; i < 22; i++) {
    const dx = px + 5 + ((i * 37 + l.n * 13) % (pw - 10));
    const dy = py + 5 + ((i * 17 + l.n * 7) % (ph - 10));
    setPixel(buf, dx, dy, dim ? C.lo : C.plate);
    setPixel(buf, dx + 1, dy, dim ? C.lo : C.plate);
  }
  fillRect(buf, px + pw - 42, py + ph - 18, 30, 18, dim ? C.sunk : C.plate);
  fillRect(buf, px + pw - 42, py + ph - 18, 30, 1, dim ? C.lo : C.steel3);
  const fx = px + 16;
  const fy = py + ph - 10;
  setPixel(buf, fx, fy, C.ember);
  setPixel(buf, fx + 1, fy - 1, C.emberLight);
  setPixel(buf, fx + 2, fy, C.ember);
  setPixel(buf, fx + 1, fy, C.emberCore);

  // состояние + звёзды
  const stateLabel = l.state === "done" ? "ПРОЙДЕН" : l.state === "open" ? "ДОСТУПЕН" : "ЗАКРЫТ";
  const stateColor = l.state === "done" ? C.textHi : l.state === "open" ? C.cyan : C.lo;
  T(buf, stateLabel, x + 10, y + 110, 1, stateColor);
  drawStars(buf, x + w - 43, y + 108, l.stars);

  // подпись сложности — всегда на одном месте
  const diffText = dim ? "СЛОЖНОСТЬ: НЕ ОТКРЫТА" : `СЛОЖНОСТЬ: ${DIFF_NAME[l.diff]}`;
  T(buf, diffText, x + 10, y + 126, 1, dim ? C.lo : C.ash);

  // выбор сложности: кнопки не пересекаются с хинтом
  for (let d = 0; d < 3; d++) {
    const bx = x + 10 + d * 51;
    const active = !dim && l.diff === d + 1;
    drawButton(buf, bx, y + 142, 46, 22, ["I", "II", "III"][d], active ? "primary" : dim ? "disabled" : "normal", 1);
  }

  // хинт — под кнопками, с зазором
  const hint = l.state === "done" ? `ЛУЧШИЙ РЕЗУЛЬТАТ: ${l.stars} / 3` : l.state === "open" ? "ГОТОВ К ЗАПУСКУ" : `ПРОЙДИ УРОВЕНЬ ${l.n - 1}`;
  T(buf, hint, x + 10, y + 172, 1, dim ? C.lo : C.ash);
}

export function drawLevelsScreen(buf: Buffer) {
  drawFloor(buf);
  drawTitlePlate(buf, 24, 18, 560, 68, "ВЫБОР УРОВНЯ", {
    scale: 3,
    sub: "10 УРОВНЕЙ · 3 СЛОЖНОСТИ · ВЫБРАН УРОВЕНЬ: РЕАКТОРНАЯ",
  });
  drawCoinCounter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ");

  const classes = [
    { name: "РЯДОВОЙ", note: "ОСНОВНОЙ КЛАСС" },
    { name: "ДИВЕРСАНТ", note: "ОТКРЫЕТСЯ: УРОВЕНЬ 3" },
    { name: "БАРАБАНЩИК", note: "ОТКРЫЕТСЯ: УРОВЕНЬ 5" },
    { name: "БЕРСЕРК", note: "ОТКРЫЕТСЯ: УРОВЕНЬ 7" },
  ];
  T(buf, "ВЫБОР КЛАССА [Tab]", 24, 100, 1, C.ash);
  classes.forEach((c, i) => {
    const x = 24 + i * 232;
    draw9slice(buf, x, 114, 220, 56, {
      edge: i === 0 ? C.ember : C.lo,
      face: i === 0 ? C.face : C.sunk,
      hi: i === 0 ? C.emberDark : C.lo,
      lo: C.steel0,
    });
    T(buf, c.name, x + 12, 124, 2, i === 0 ? C.textHi : C.lo);
    T(buf, c.note, x + 12, 150, 1, i === 0 ? C.emberLight : C.lo);
  });

  LEVELS.forEach((l, i) => {
    drawLevelCard(buf, 24 + (i % 5) * 184, 186 + Math.floor(i / 5) * 190, l);
  });

  bottomBar(buf, "ВСЕГО ЗВЁЗД: 5 / 30", "ЛКМ ПО КАРТОЧКЕ — ВЫБРАТЬ УРОВЕНЬ");
}

/* ═══════════════════════════════════════════════════════════════════════
   МАКЕТ 3 · УЛУЧШЕНИЯ ЗА МОНЕТЫ
   ═══════════════════════════════════════════════════════════════════════ */

type Upgrade = {
  name: string;
  note: string;
  icon: string;
  level: string;
  price: string;
  state: "buy" | "owned" | "poor";
};

const UPGRADES: Upgrade[] = [
  { name: "УСИЛЕННЫЙ ЗАТВОР", note: "+8% скорострельности", icon: "bolt", level: "2 / 5", price: "450", state: "buy" },
  { name: "БРОНЕПЛАСТИНА", note: "+15 к максимуму HP", icon: "shield", level: "3 / 5", price: "720", state: "buy" },
  { name: "МАГНИТ ДОБЫЧИ", note: "+25% радиуса сбора", icon: "core", level: "1 / 3", price: "1 240", state: "owned" },
  { name: "ПОЛЕВОЙ РЕМОНТ", note: "+1.5 HP в секунду", icon: "flask", level: "0 / 3", price: "980", state: "poor" },
  { name: "ОСТРОЕ ЛЕЗВИЕ", note: "+12% урона вблизи", icon: "blade", level: "1 / 4", price: "640", state: "buy" },
  { name: "ПЫЛАЮЩЕЕ ЯДРО", note: "+10% урона огнём", icon: "ember", level: "0 / 4", price: "1 500", state: "poor" },
  { name: "СТАЛЬНОЙ ДУХ", note: "-8% получаемого урона", icon: "star", level: "2 / 4", price: "860", state: "buy" },
  { name: "СЧАСТЛИВАЯ МОНЕТА", note: "+20% золота с волн", icon: "coin", level: "1 / 2", price: "2 000", state: "owned" },
];

function drawUpgradeRow(buf: Buffer, x: number, y: number, u: Upgrade) {
  const w = 448;
  const h = 104;
  draw9slice(buf, x, y, w, h, {
    edge: u.state === "owned" ? C.goldDark : u.state === "poor" ? C.lo : C.steel3,
    face: C.face,
    hi: u.state === "poor" ? C.lo : C.steel2,
    lo: C.steel0,
  });

  const slotState: SlotState = u.state === "owned" ? "owned" : u.state === "poor" ? "locked" : "available";
  drawSlotFrame(buf, x + 10, y + 20, 64, slotState, u.icon);

  const nameColor = u.state === "poor" ? C.ash : C.textHi;
  T(buf, u.name, x + 86, y + 14, 2, nameColor);
  T(buf, u.note, x + 86, y + 38, 1, u.state === "poor" ? C.lo : C.ash);
  T(buf, `УРОВЕНЬ: ${u.level}`, x + 86, y + 54, 1, C.cyan);

  drawIcon(buf, "coin", x + 86, y + 70, u.state === "poor" ? C.goldDark : C.gold, C.goldLight, 2);
  T(buf, `ЦЕНА: ${u.price}`, x + 112, y + 71, 2, u.state === "poor" ? C.goldDark : C.gold);

  if (u.state === "owned") drawButton(buf, x + 300, y + 30, 138, 44, "КУПЛЕНО", "disabled", 2);
  else if (u.state === "poor") drawButton(buf, x + 300, y + 30, 138, 44, "НЕ ХВАТАЕТ", "disabled", 1);
  else drawButton(buf, x + 300, y + 30, 138, 44, "КУПИТЬ", "primary", 2);
}

export function drawShopScreen(buf: Buffer) {
  drawFloor(buf);
  drawTitlePlate(buf, 24, 18, 560, 68, "УЛУЧШЕНИЯ ЗА МОНЕТЫ", {
    scale: 3,
    sub: "8 УЛУЧШЕНИЙ · 4 КУПЛЕНО · ЦЕНЫ В ЗОЛОТЕ",
  });
  drawCoinCounter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ");

  UPGRADES.forEach((u, i) => {
    drawUpgradeRow(buf, 24 + (i % 2) * 464, 110 + Math.floor(i / 2) * 112, u);
  });

  bottomBar(buf, "КУПЛЕНО УЛУЧШЕНИЙ: 4 / 8", "ЛКМ ПО КНОПКЕ — КУПИТЬ УЛУЧШЕНИЕ");
}

export { drawPlate };
