/**
 * ЧАСТЬ 3 — ЭКРАННЫЕ МАКЕТЫ 960×640. Только визуал, без логики.
 * Герои и демо-персонажи не рисуются. Все заголовки набраны шрифтом
 * ASHEN-5×9 из части 1 — это его живая проверка в применении.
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
} from "./ui";

export const SCREEN_W = 960;
export const SCREEN_H = 640;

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

function statusBar(buf: Buffer, left: string, right: string) {
  drawSeam(buf, 24, 606, 912);
  T(buf, left, 24, 616, 2, C.ash);
  T(buf, right, 936 - tw(right, 2), 616, 2, C.ash);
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
    sub: "ВЕТКА: ЯДРО · 3 ВЕТКИ · 12 УЗЛОВ · ВЫБРАН: КАЛИБР",
  });
  drawCoinCounter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ");
  drawProgressBar(buf, 700, 96, 236, 18, 0.6, "xp", "ОПЫТ 6 020 / 10 000");

  // связи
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

  // узлы
  for (const n of TREE_NODES) {
    drawSkillNode(
      buf,
      COL_X[n.col],
      ROW_Y[n.row],
      NODE_W,
      NODE_H,
      n.name,
      `РАНГ ${n.rank}`,
      n.state,
      n.id === 2,
    );
  }

  // панель описания выбранного навыка
  drawTextPanel(buf, 660, 122, 276, 418, "ВЕТКА: ЯДРО", [
    { text: "КАЛИБР", color: C.textHi, scale: 3 },
    { text: "Основа ветки огня.", color: C.text, scale: 2 },
    { text: "За ранг +5% скорости", color: C.text, scale: 2 },
    { text: "стрельбы и +2% урона.", color: C.text, scale: 2 },
    { text: "РАНГ: 2 / 3", color: C.textHi, scale: 2 },
    { text: "ЦЕНА РАНГА: 3 ОЧКА", color: C.gold, scale: 2 },
    { text: "УЗЕЛ ОТКРЫТ", color: C.cyan, scale: 2 },
    { text: "СВОДКА БОНУСОВ", color: C.ember, scale: 2 },
    { text: "скорость огня +10%", color: C.cyan, scale: 2 },
    { text: "урон +4%", color: C.cyan, scale: 2 },
    { text: "опыт +5%", color: C.cyan, scale: 2 },
  ]);

  // нижняя планка
  drawSeam(buf, 24, 552, 912);
  T(buf, "ОЧКИ МАСТЕРСТВА: 60", 24, 566, 3, C.gold);
  T(buf, "ЛКМ ПО УЗЛУ — КУПИТЬ СЛЕДУЮЩИЙ РАНГ", 24, 604, 1, C.ash);
  drawButton(buf, 720, 566, 216, 46, "НАЗАД [Esc]", "normal", 2);
}

/* ═══════════════════════════════════════════════════════════════════════
   МАКЕТ 2 · МЕНЮ ВЫБОРА УРОВНЯ
   ═══════════════════════════════════════════════════════════════════════ */

type LevelCard = {
  n: number;
  name: string;
  state: "done" | "open" | "closed";
  stars: number;
  diff: number;
  hint: string;
};

const LEVELS: LevelCard[] = [
  { n: 1, name: "ЗАСТАВА", state: "done", stars: 3, diff: 3, hint: "ПРОЙДЕН: КОШМАР" },
  { n: 2, name: "СКЛАД", state: "done", stars: 2, diff: 2, hint: "ПРОЙДЕН: ВЕТЕРАН" },
  { n: 3, name: "РЕАКТОРНАЯ", state: "open", stars: 0, diff: 1, hint: "ДОСТУПЕН" },
  { n: 4, name: "КРОВАВЫЙ ДВОР", state: "closed", stars: 0, diff: 0, hint: "ПРОЙДИ УРОВЕНЬ 3" },
  { n: 5, name: "ЛОГОВО ВЛАДЫКИ", state: "closed", stars: 0, diff: 0, hint: "ПРОЙДИ УРОВЕНЬ 4" },
  { n: 6, name: "ЛАБОРАТОРИЯ", state: "closed", stars: 0, diff: 0, hint: "ПРОЙДИ УРОВЕНЬ 5" },
  { n: 7, name: "ЗАТОПЛЕННЫЙ ДОК", state: "closed", stars: 0, diff: 0, hint: "ПРОЙДИ УРОВЕНЬ 6" },
  { n: 8, name: "ПУСТОШЬ", state: "closed", stars: 0, diff: 0, hint: "ПРОЙДИ УРОВЕНЬ 7" },
  { n: 9, name: "КРИПТОХРАМ", state: "closed", stars: 0, diff: 0, hint: "ПРОЙДИ УРОВЕНЬ 8" },
  { n: 10, name: "ТРОННЫЙ ЗАЛ", state: "closed", stars: 0, diff: 0, hint: "ПРОЙДИ УРОВЕНЬ 9" },
];

function drawLevelCard(buf: Buffer, x: number, y: number, l: LevelCard) {
  const w = 172;
  const h = 186;
  const skin =
    l.state === "open"
      ? { edge: C.cyan, face: C.face, hi: C.cyanDark, lo: C.steel0 }
      : l.state === "done"
        ? { edge: C.steel3, face: C.face, hi: C.steel2, lo: C.steel0 }
        : { edge: C.lo, face: C.sunk, hi: C.lo, lo: C.steel0 };
  draw9slice(buf, x, y, w, h, skin);

  T(buf, `УРОВЕНЬ ${l.n}`, x + 10, y + 8, 1, l.state === "closed" ? C.lo : C.ash);

  // название: если не влезает в одну строку — переносим на две
  const nameColor = l.state === "closed" ? C.lo : C.textHi;
  const words = l.name.split(" ");
  if (tw(l.name, 2) <= w - 20) {
    T(buf, l.name, x + 10, y + 20, 2, nameColor);
  } else {
    const half = Math.ceil(words.length / 2);
    T(buf, words.slice(0, half).join(" "), x + 10, y + 18, 2, nameColor);
    T(buf, words.slice(half).join(" "), x + 10, y + 36, 2, nameColor);
  }

  // превью уровня: обломки и точки, без персонажей
  const px = x + 10;
  const py = y + 60;
  const pw = w - 20;
  const ph = 44;
  fillRect(buf, px, py, pw, ph, C.steel0);
  for (let k = 0; k < pw; k += 1) setPixel(buf, px + k, py, C.lo);
  for (let k = 0; k < pw; k += 1) setPixel(buf, px + k, py + ph - 1, C.lo);
  for (let i = 0; i < 26; i++) {
    const dx = px + 6 + ((i * 37 + l.n * 13) % (pw - 12));
    const dy = py + 6 + ((i * 17 + l.n * 7) % (ph - 12));
    setPixel(buf, dx, dy, l.state === "closed" ? C.lo : C.plate);
    setPixel(buf, dx + 1, dy, l.state === "closed" ? C.lo : C.plate);
  }
  // обломок корпуса
  fillRect(buf, px + pw - 46, py + ph - 22, 34, 22, l.state === "closed" ? C.sunk : C.plate);
  fillRect(buf, px + pw - 46, py + ph - 22, 34, 1, l.state === "closed" ? C.lo : C.steel3);
  // костёр
  const fx = px + 18;
  const fy = py + ph - 12;
  setPixel(buf, fx, fy, C.ember);
  setPixel(buf, fx + 1, fy - 1, C.emberLight);
  setPixel(buf, fx + 2, fy, C.ember);
  setPixel(buf, fx + 1, fy, C.emberCore);

  const stateColor = l.state === "done" ? C.textHi : l.state === "open" ? C.cyan : C.lo;
  T(buf, l.state === "done" ? "ПРОЙДЕН" : l.state === "open" ? "ДОСТУПЕН" : "ЗАКРЫТ", x + 10, y + 112, 1, stateColor);
  drawStars(buf, x + w - 10 - 33, y + 110, l.stars);

  // выбор сложности I / II / III
  for (let d = 0; d < 3; d++) {
    const bx = x + 10 + d * 52;
    const active = l.state !== "closed" && l.diff === d + 1;
    drawButton(buf, bx, y + 132, 46, 22, ["I", "II", "III"][d], active ? "primary" : l.state === "closed" ? "disabled" : "normal", 1);
  }
  T(buf, l.hint, x + 10, y + 162, 1, l.state === "closed" ? C.lo : C.ash);
}

export function drawLevelsScreen(buf: Buffer) {
  drawFloor(buf);
  drawTitlePlate(buf, 24, 18, 520, 68, "ВЫБОР УРОВНЯ", {
    scale: 3,
    sub: "10 УРОВНЕЙ · 3 СЛОЖНОСТИ · I РЯДОВОЙ · II ВЕТЕРАН · III КОШМАР",
  });
  drawCoinCounter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ");

  // полоса классов
  const classes = [
    { name: "РЯДОВОЙ", note: "ПИСТОЛЕТ · БАЗОВЫЕ СТАТЫ", state: "owned" as NodeState },
    { name: "ДИВЕРСАНТ", note: "ОТКРОЕТСЯ: УРОВЕНЬ 3", state: "locked" as NodeState },
    { name: "БАРАБАНЩИК", note: "ОТКРОЕТСЯ: УРОВЕНЬ 5", state: "locked" as NodeState },
    { name: "БЕРСЕРК", note: "ОТКРОЕТСЯ: УРОВЕНЬ 7", state: "locked" as NodeState },
  ];
  T(buf, "КЛАСС [Tab]", 24, 100, 1, C.ash);
  classes.forEach((c, i) => {
    const x = 24 + i * 232;
    draw9slice(buf, x, 114, 220, 56, {
      edge: i === 0 ? C.ember : C.lo,
      face: i === 0 ? C.face : C.sunk,
      hi: i === 0 ? C.emberDark : C.lo,
      lo: C.steel0,
    });
    T(buf, c.name, x + 12, 122, 2, i === 0 ? C.textHi : C.lo);
    T(buf, c.note, x + 12, 148, 1, i === 0 ? C.emberLight : C.lo);
  });

  LEVELS.forEach((l, i) => {
    drawLevelCard(buf, 24 + (i % 5) * 184, 188 + Math.floor(i / 5) * 198, l);
  });

  statusBar(buf, "ВСЕГО ЗВЁЗД: 5 / 30", "ВЫБОР: УРОВЕНЬ 3 · РЕАКТОРНАЯ");
  drawButton(buf, 720, 570, 216, 44, "НАЗАД [Esc]", "normal", 2);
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

  drawSlotFrame(buf, x + 10, y + 20, 64, u.state === "owned" ? "owned" : u.state === "poor" ? "locked" : "available", u.icon);

  const nameColor = u.state === "poor" ? C.ash : C.textHi;
  T(buf, u.name, x + 86, y + 14, 2, nameColor);
  T(buf, u.note, x + 86, y + 38, 1, u.state === "poor" ? C.lo : C.ash);
  T(buf, `УРОВЕНЬ ${u.level}`, x + 86, y + 54, 1, C.cyan);

  // цена — золото, только в интерфейсе
  drawIcon(buf, "coin", x + 86, y + 70, u.state === "poor" ? C.goldDark : C.gold, C.goldLight, 2);
  T(buf, u.price, x + 98, y + 71, 2, u.state === "poor" ? C.goldDark : C.gold);

  if (u.state === "owned") drawButton(buf, x + 300, y + 30, 138, 44, "КУПЛЕНО", "disabled", 2);
  else if (u.state === "poor") drawButton(buf, x + 300, y + 30, 138, 44, "НЕ ХВАТАЕТ", "disabled", 1);
  else drawButton(buf, x + 300, y + 30, 138, 44, "КУПИТЬ", "primary", 2);
}

export function drawShopScreen(buf: Buffer) {
  drawFloor(buf);
  drawTitlePlate(buf, 24, 18, 520, 68, "УЛУЧШЕНИЯ", {
    scale: 3,
    sub: "ОБМЕН МОНЕТ НА ПОСТОЯННЫЕ БОНУСЫ · ЦЕНЫ В ЗОЛОТЕ",
  });
  drawCoinCounter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ");

  UPGRADES.forEach((u, i) => {
    drawUpgradeRow(buf, 24 + (i % 2) * 464, 110 + Math.floor(i / 2) * 118, u);
  });

  // сводка внизу
  drawPlate(buf, 24, 584, 660, 40, { rivets: false });
  T(buf, "КУПЛЕНО ВСЕГО: 4 · ДОСТУПНО К ПОКУПКЕ: 3 · НЕ ХВАТАЕТ ЗОЛОТА: 2", 38, 596, 1, C.ash);
  drawButton(buf, 720, 584, 216, 40, "НАЗАД [Esc]", "normal", 2);
}
