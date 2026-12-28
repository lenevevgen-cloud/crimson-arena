export type BranchId = "combat" | "survival" | "loot";
export type NodeState = "available" | "purchased" | "locked" | "max";

export interface Branch {
  id: BranchId;
  name: string;
  en: string;
  biome: string;
  color: string;
  colorDim: string;
  colorSoft: string;
  desc: string;
}

export interface SkillNode {
  id: string;
  branch: BranchId;
  tier: number;
  name: string;
  en: string;
  icon: string;
  rank: number; // current
  maxRank: number;
  costNext: number | null;
  state: NodeState;
  desc: string;
  effect: string;
  requires: string | null;
  x: number; // % on canvas
  y: number; // % on canvas
}

export const BRANCHES: Branch[] = [
  {
    id: "combat",
    name: "БОЙ",
    en: "COMBAT",
    biome: "Вулкан",
    color: "#E85D4D",
    colorDim: "rgba(232,93,77,0.14)",
    colorSoft: "rgba(232,93,77,0.08)",
    desc: "Урон и контроль. Цвет — биом Вулкан.",
  },
  {
    id: "survival",
    name: "ЖИВУЧЕСТЬ",
    en: "SURVIVAL",
    biome: "Лес",
    color: "#4CC38A",
    colorDim: "rgba(76,195,138,0.14)",
    colorSoft: "rgba(76,195,138,0.08)",
    desc: "Выносливость и регенерация. Цвет — биом Лес.",
  },
  {
    id: "loot",
    name: "ДОБЫЧА",
    en: "LOOT",
    biome: "Пустыня",
    color: "#E8B84B",
    colorDim: "rgba(232,184,75,0.14)",
    colorSoft: "rgba(232,184,75,0.08)",
    desc: "Шанс и качество добычи. Цвет — биом Пустыня.",
  },
];

export const NODES: SkillNode[] = [
  // root
  { id: "root", branch: "survival", tier: 0, name: "Ядро", en: "CORE", icon: "◆", rank: 1, maxRank: 1, costNext: null, state: "max", desc: "Точка входа в дерево. Не прокачивается.", effect: "—", requires: null, x: 50, y: 7 },
  // combat
  { id: "c1", branch: "combat", tier: 1, name: "Клинок", en: "BLADE", icon: "⚔", rank: 1, maxRank: 2, costNext: 2, state: "purchased", desc: "Базовый урон в ближнем бою. Второй ранг усиливает крит.", effect: "+12% урона / +8% крита", requires: "Ядро", x: 17, y: 27 },
  { id: "c2", branch: "combat", tier: 2, name: "Ярость", en: "ANCHOR", icon: "⚓", rank: 0, maxRank: 2, costNext: 3, state: "available", desc: "Замедление цели при ударе. Открыт после Клинка.", effect: "+15% замедления", requires: "Клинок I", x: 17, y: 49 },
  { id: "c3", branch: "combat", tier: 3, name: "Кровь", en: "BLOOD", icon: "◈", rank: 0, maxRank: 2, costNext: 4, state: "locked", desc: "Вампиризм от урона. Требует Ярость.", effect: "+6% вампиризма", requires: "Ярость I", x: 17, y: 71 },
  { id: "c4", branch: "combat", tier: 4, name: "Казнь", en: "EXECUTE", icon: "✕", rank: 0, maxRank: 2, costNext: 5, state: "locked", desc: "Добивание слабых целей. Требует Кровь.", effect: "+20% урона по <30% HP", requires: "Кровь I", x: 17, y: 92 },
  // survival
  { id: "s1", branch: "survival", tier: 1, name: "Кожа", en: "HIDE", icon: "⬡", rank: 2, maxRank: 2, costNext: null, state: "max", desc: "Плотная броня. Полностью прокачан.", effect: "+18 брони", requires: "Ядро", x: 50, y: 27 },
  { id: "s2", branch: "survival", tier: 2, name: "Дыхание", en: "BREATH", icon: "◎", rank: 0, maxRank: 2, costNext: 3, state: "available", desc: "Регенерация вне боя. Открыт после Кожи.", effect: "+2 HP/сек вне боя", requires: "Кожа II", x: 50, y: 49 },
  { id: "s3", branch: "survival", tier: 3, name: "Сердце", en: "HEART", icon: "♥", rank: 0, maxRank: 2, costNext: 4, state: "locked", desc: "Макс. здоровье. Требует Дыхание.", effect: "+25 макс. HP", requires: "Дыхание I", x: 50, y: 71 },
  { id: "s4", branch: "survival", tier: 4, name: "Бессмертие", en: "UNDYING", icon: "✦", rank: 0, maxRank: 1, costNext: 6, state: "locked", desc: "Один раз переживает смертельный урон. Требует Сердце.", effect: "Пережить 1 смерт. урон", requires: "Сердце I", x: 50, y: 92 },
  // loot
  { id: "l1", branch: "loot", tier: 1, name: "Глаз", en: "EYE", icon: "◉", rank: 1, maxRank: 2, costNext: 2, state: "purchased", desc: "Шанс редкого лута. Второй ранг — качество.", effect: "+10% редкого лута", requires: "Ядро", x: 83, y: 27 },
  { id: "l2", branch: "loot", tier: 2, name: "Рука", en: "HAND", icon: "✋", rank: 0, maxRank: 2, costNext: 3, state: "available", desc: "Скорость добычи. Открыт после Глаза.", effect: "+15% скорости добычи", requires: "Глаз I", x: 83, y: 49 },
  { id: "l3", branch: "loot", tier: 3, name: "Клад", en: "HOARD", icon: "⬢", rank: 0, maxRank: 2, costNext: 4, state: "locked", desc: "Дополнительный слот добычи. Требует Рука.", effect: "+1 слот добычи", requires: "Рука I", x: 83, y: 71 },
  { id: "l4", branch: "loot", tier: 4, name: "Крона", en: "CROWN", icon: "♛", rank: 0, maxRank: 2, costNext: 5, state: "locked", desc: "Легендарный лут. Требует Клад.", effect: "+5% легендарного лута", requires: "Клад I", x: 83, y: 92 },
];

export const EDGES: [string, string][] = [
  ["root", "c1"], ["root", "s1"], ["root", "l1"],
  ["c1", "c2"], ["c2", "c3"], ["c3", "c4"],
  ["s1", "s2"], ["s2", "s3"], ["s3", "s4"],
  ["l1", "l2"], ["l2", "l3"], ["l3", "l4"],
];

export const PALETTE = [
  { name: "plate", hex: "#10141B", role: "Тёмная плашка узла / панели" },
  { name: "plate-2", hex: "#151B24", role: "Вложенная плашка, хедер панели" },
  { name: "frame", hex: "#232B38", role: "Рамка ui2, разделители" },
  { name: "frame-soft", hex: "#1A212D", role: "Внутренняя рамка, линии" },
  { name: "text-1", hex: "#E9EEF5", role: "hud_text / заголовки" },
  { name: "text-2", hex: "#9AA6B8", role: "hud_text / описание" },
  { name: "text-3", hex: "#5E6B7E", role: "hud_text / подписи, счётчики" },
  { name: "combat / Вулкан", hex: "#E85D4D", role: "Акцент ветки БОЙ" },
  { name: "survival / Лес", hex: "#4CC38A", role: "Акцент ветки ЖИВУЧЕСТЬ" },
  { name: "loot / Пустыня", hex: "#E8B84B", role: "Акцент ветки ДОБЫЧА" },
];

export const DISCREPANCIES = [
  { id: "D1", title: "maxRank у «Бессмертия» = 1, у остальных = 2", detail: "В данных fields.py узел s4 имеет maxRank 1, все остальные — 2. Прогресс «n/2» для него некорректен: ромбов должно быть 1, а не 2. Не правлено — только вид подстраивается под maxRank.", severity: "вид" },
  { id: "D2", title: "Требование s2: «Кожа II» vs «Кожа I»", detail: "В данных s2 требует Кожа II (полный ранг), а c2/l2 требуют только I ранг предшественника. Несогласованность порога. Не правлено — в панели показываем как есть.", severity: "данные" },
  { id: "D3", title: "Цена c1 ранг 2 = 2, но в панели области v3 цена за ранг линейна", detail: "Цены 2/3/4/5/6 по тирам, без скачка за второй ранг. Сверено с балансом — оставлено как есть, вид только отображает costNext.", severity: "баланс" },
  { id: "D4", title: "Оранжевая рамка выбора отсутствует в ui2", detail: "Старый hud.py красил выбранный узел оранжевым (#FF8A3D). В ui2/hud_text такого цвета нет — заменено на акцент ветки. Это визуальное расхождение, не логика.", severity: "вид" },
  { id: "D5", title: "Нет состояния «частично недоступен»", detail: "В данных только 4 состояния: available / purchased / locked / max. Отдельного «требуется ещё 1 ранг» нет — locked покрывает оба случая. Не вводим новое состояние.", severity: "данные" },
];

export const UNTOUCHED = [
  "Логика узлов и эффекты — без изменений",
  "Цены рангов (costNext) — без изменений",
  "Требования разблокировки (requires) — без изменений",
  "Баланс и очки мастерства — без изменений",
  "Файлы hud.py, main.py, level_map.py, fields.py — не тронуты",
  "Ветка: restyle/skill-tree от текущего main, merge после параллельного исполнителя",
];
