// УСЛОВНЫЕ ДАННЫЕ для превью. Названия, связи, цены и число рангов
// заменяются данными улучшений игры, геймдизайн отсюда не берётся.

export type BranchId = "combat" | "survival" | "loot";
export type NodeState = "locked" | "available" | "owned" | "max";
export type Ranks = Record<string, number>;

export interface Skill {
  id: string;
  branch: BranchId;
  name: string;
  text: string;
  costs: number[];
  /** Достаточно первого ранга любого из перечисленных узлов. */
  requires: string[];
  x: number; // центр, % ширины дерева
  y: number; // центр, px
}

// Приближение к палитре биомов: сверить с ui2.
export const BRANCHES: Record<BranchId, { name: string; color: string; x: number }> = {
  combat: { name: "Бой", color: "#d0685c", x: 16.7 },
  survival: { name: "Живучесть", color: "#7fae72", x: 50 },
  loot: { name: "Добыча", color: "#68aabd", x: 83.3 },
};

export const NODE_H = 78;
export const TREE_H = 520;

type Raw = [name: string, text: string, costs: number[]];

const RAW: Record<BranchId, Raw[]> = {
  combat: [
    ["Острый клинок", "Обычные атаки наносят больше урона.", [1, 2]],
    ["Быстрый удар", "Сокращает паузу между обычными атаками.", [1, 2]],
    ["Точность", "Повышает шанс критического удара.", [1, 2]],
    ["Натиск", "Серия попаданий подряд усиливает следующий удар.", [2, 3]],
    ["Слабое место", "Критические удары наносят больше урона.", [2, 3]],
    ["Ярость", "При низком здоровье все атаки становятся сильнее.", [4]],
  ],
  survival: [
    ["Закалка", "Увеличивает запас здоровья.", [1, 2]],
    ["Крепкая броня", "Снижает получаемый урон.", [1, 2]],
    ["Второе дыхание", "Здоровье понемногу восстанавливается вне боя.", [1, 2]],
    ["Стойкость", "Замедление и отравление действуют меньше времени.", [2, 3]],
    ["Лекарь", "Лечебные предметы восстанавливают больше здоровья.", [2, 3]],
    ["Несломленный", "Один раз за уровень спасает от смертельного удара.", [4]],
  ],
  loot: [
    ["Зоркий глаз", "Добыча подбирается с большего расстояния.", [1, 2]],
    ["Сборщик", "Из источников ресурсов выпадает больше добычи.", [1, 2]],
    ["Удача", "Повышает шанс найти редкий предмет.", [1, 2]],
    ["Запасливость", "Увеличивает вместимость сумки.", [2, 3]],
    ["Кладоискатель", "Сундуки чаще содержат дополнительную награду.", [2, 3]],
    ["Золотая жила", "Первая находка на уровне приносит двойную награду.", [4]],
  ],
};

const LAYOUT = [
  { dx: 0, y: 44, req: [] },
  { dx: -8, y: 184, req: [0] },
  { dx: 8, y: 184, req: [0] },
  { dx: -8, y: 324, req: [1] },
  { dx: 8, y: 324, req: [2] },
  { dx: 0, y: 464, req: [3, 4] },
];

export const SKILLS: Skill[] = (Object.keys(RAW) as BranchId[]).flatMap((branch) =>
  RAW[branch].map(([name, text, costs], i) => ({
    id: `${branch}-${i}`,
    branch,
    name,
    text,
    costs,
    requires: LAYOUT[i].req.map((r) => `${branch}-${r}`),
    x: BRANCHES[branch].x + LAYOUT[i].dx,
    y: LAYOUT[i].y,
  })),
);

export const byId = (id: string) => SKILLS.find((s) => s.id === id)!;

export function stateOf(skill: Skill, ranks: Ranks): NodeState {
  const rank = ranks[skill.id] ?? 0;
  if (rank >= skill.costs.length) return "max";
  if (rank > 0) return "owned";
  const open = !skill.requires.length || skill.requires.some((id) => (ranks[id] ?? 0) > 0);
  return open ? "available" : "locked";
}

export interface Scenario {
  name: string;
  points: number;
  selected: string;
  ranks: Ranks;
}

const PROGRESS: Ranks = {
  "combat-0": 2,
  "combat-1": 1,
  "combat-2": 1,
  "combat-3": 2,
  "survival-0": 2,
  "survival-1": 1,
  "loot-0": 1,
};

export const SCENARIOS: Scenario[] = [
  { name: "Обычное", points: 3, selected: "combat-0", ranks: {} },
  { name: "Купленный ранг", points: 5, selected: "survival-1", ranks: PROGRESS },
  { name: "Недоступный узел", points: 5, selected: "loot-3", ranks: PROGRESS },
  { name: "Максимальный ранг", points: 5, selected: "combat-3", ranks: PROGRESS },
  { name: "Не хватает очков", points: 1, selected: "combat-5", ranks: PROGRESS },
];
