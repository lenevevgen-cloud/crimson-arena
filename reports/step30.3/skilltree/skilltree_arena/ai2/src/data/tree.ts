/**
 * ДАННЫЕ ДЕРЕВА — единственный файл, который нужно править под реальную игру.
 *
 * Из задания взято: названия узлов, центр (Ядро героя), направления веток, три цвета.
 * Список связей и описания в задание не попали, поэтому здесь ДОПУЩЕНИЯ:
 *   • связи: цепочки от Ядра в указанном порядке (Добыча — отдельный луч от Ядра);
 *   • число рангов и цены — фиктивные;
 *   • ветке «Ходка → Рывок» цвет не назначен — она нейтральная;
 *   • описания пустые: впишите текст из игры в `description`, панель покажет его сама.
 */

export type BranchId = "core" | "vit" | "combat" | "loot" | "run";

export type IconId =
  | "core"
  | "heal"
  | "repair"
  | "armor"
  | "aim"
  | "strike"
  | "loot"
  | "run"
  | "dash";

export interface Branch {
  id: BranchId;
  name: string;
  color: string;
}

export interface SkillNodeData {
  id: string;
  name: string;
  branch: BranchId;
  parent: string | null;
  /** Цена каждого ранга; длина массива = число рангов. */
  costs: number[];
  icon: IconId;
  /** Центр узла на экране 1600×900. */
  x: number;
  y: number;
  description?: string;
}

export const BRANCHES: Record<BranchId, Branch> = {
  core: { id: "core", name: "Ядро", color: "#d9cfb4" },
  vit: { id: "vit", name: "Живучесть", color: "#72c27c" },
  combat: { id: "combat", name: "Бой", color: "#e0605a" },
  loot: { id: "loot", name: "Добыча", color: "#5fbfe0" },
  run: { id: "run", name: "Ходка", color: "#c3c9d1" },
};

export const NODES: SkillNodeData[] = [
  { id: "core", name: "Ядро героя", branch: "core", parent: null, costs: [0], icon: "core", x: 648, y: 370 },

  { id: "heal", name: "Лечение", branch: "vit", parent: "core", costs: [1, 1, 2], icon: "heal", x: 448, y: 370 },
  { id: "repair", name: "Ремонт", branch: "vit", parent: "heal", costs: [1, 2, 2], icon: "repair", x: 272, y: 370 },
  { id: "armor", name: "Броня", branch: "vit", parent: "repair", costs: [2, 3, 4], icon: "armor", x: 96, y: 370 },

  { id: "aim", name: "Точность", branch: "combat", parent: "core", costs: [1, 1, 2, 2, 3], icon: "aim", x: 872, y: 214 },
  { id: "strike", name: "Удар", branch: "combat", parent: "aim", costs: [3, 3, 4], icon: "strike", x: 1062, y: 214 },

  { id: "loot", name: "Добыча", branch: "loot", parent: "core", costs: [2, 2, 3], icon: "loot", x: 872, y: 526 },

  { id: "run", name: "Ходка", branch: "run", parent: "core", costs: [1, 2, 3], icon: "run", x: 648, y: 570 },
  { id: "dash", name: "Рывок", branch: "run", parent: "run", costs: [4], icon: "dash", x: 648, y: 752 },
];

export const NODE_BY_ID: Record<string, SkillNodeData> = Object.fromEntries(
  NODES.map((n) => [n.id, n]),
);
