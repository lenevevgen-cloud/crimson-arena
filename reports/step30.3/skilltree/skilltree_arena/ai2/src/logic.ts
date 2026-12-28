import { NODES, NODE_BY_ID, type BranchId, type SkillNodeData } from "./data/tree";

export type Ranks = Record<string, number>;

export interface Build {
  ranks: Ranks;
  points: number;
}

export type NodeState = "locked" | "available" | "partial" | "max";

export interface NodeInfo {
  state: NodeState;
  rank: number;
  maxRank: number;
  /** Цена следующего ранга, null если максимум. */
  nextCost: number | null;
  /** Сколько очков не хватает на следующий ранг (0 — хватает). */
  missing: number;
  canBuy: boolean;
  parent: SkillNodeData | null;
}

export const rankOf = (ranks: Ranks, id: string) => (id === "core" ? 1 : (ranks[id] ?? 0));

/**
 * Правило открытия (допущение): у родителя есть хотя бы 1 ранг.
 * Если в игре условие другое — меняется только здесь.
 */
export function getInfo(node: SkillNodeData, build: Build): NodeInfo {
  const rank = rankOf(build.ranks, node.id);
  const maxRank = node.costs.length;
  const parent = node.parent ? NODE_BY_ID[node.parent] : null;
  const unlocked = !parent || rankOf(build.ranks, parent.id) > 0;

  const state: NodeState =
    rank >= maxRank ? "max" : !unlocked ? "locked" : rank > 0 ? "partial" : "available";

  const nextCost = state === "max" ? null : node.costs[rank];
  const missing = nextCost === null ? 0 : Math.max(0, nextCost - build.points);
  const canBuy = (state === "available" || state === "partial") && missing === 0;

  return { state, rank, maxRank, nextCost, missing, canBuy, parent };
}

export function buy(node: SkillNodeData, build: Build): Build {
  const info = getInfo(node, build);
  if (!info.canBuy || info.nextCost === null) return build;
  return {
    points: build.points - info.nextCost,
    ranks: { ...build.ranks, [node.id]: info.rank + 1 },
  };
}

export function branchProgress(branch: BranchId, ranks: Ranks) {
  const list = NODES.filter((n) => n.branch === branch);
  return {
    have: list.reduce((s, n) => s + rankOf(ranks, n.id), 0),
    total: list.reduce((s, n) => s + n.costs.length, 0),
  };
}

/** «1 очко / 3 очка / 5 очков» */
export function points(n: number) {
  const d = n % 10;
  const h = n % 100;
  if (d === 1 && h !== 11) return `${n} очко`;
  if (d >= 2 && d <= 4 && (h < 12 || h > 14)) return `${n} очка`;
  return `${n} очков`;
}

/** Родительный падеж после «не хватает»: «1 очка / 2 очков» */
export function pointsGenitive(n: number) {
  return n % 10 === 1 && n % 100 !== 11 ? `${n} очка` : `${n} очков`;
}

/** Общая сборка героя для всех кадров — отличаются только выбор и число очков. */
const BASE_RANKS: Ranks = { heal: 3, aim: 2, strike: 1 };

export interface Frame {
  title: string;
  selected: string;
  build: Build;
}

export const FRAMES: Frame[] = [
  { title: "Доступен, не куплен", selected: "loot", build: { ranks: BASE_RANKS, points: 3 } },
  { title: "Куплен частично", selected: "aim", build: { ranks: BASE_RANKS, points: 3 } },
  { title: "Недоступен (замок)", selected: "armor", build: { ranks: BASE_RANKS, points: 3 } },
  { title: "Максимальный ранг", selected: "heal", build: { ranks: BASE_RANKS, points: 3 } },
  { title: "Не хватает очков", selected: "strike", build: { ranks: BASE_RANKS, points: 1 } },
];
