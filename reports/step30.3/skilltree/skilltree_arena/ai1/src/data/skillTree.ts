export type BranchId = "core" | "survival" | "combat" | "gathering" | "mobility";

export interface BranchDef {
  id: BranchId;
  label: string;
  color: string;
  dim: string;
  soft: string;
  glow: string;
  blurb: string;
}

export const BRANCHES: Record<BranchId, BranchDef> = {
  core: {
    id: "core",
    label: "ЯДРО",
    color: "#e3d9bd",
    dim: "rgba(227,217,189,0.35)",
    soft: "rgba(227,217,189,0.12)",
    glow: "rgba(227,217,189,0.28)",
    blurb: "Базовые возможности героя",
  },
  survival: {
    id: "survival",
    label: "ЖИВУЧЕСТЬ",
    color: "#5cc98d",
    dim: "rgba(92,201,141,0.38)",
    soft: "rgba(92,201,141,0.12)",
    glow: "rgba(92,201,141,0.30)",
    blurb: "Лечение, ремонт и броня",
  },
  combat: {
    id: "combat",
    label: "БОЙ",
    color: "#e0615f",
    dim: "rgba(224,97,95,0.40)",
    soft: "rgba(224,97,95,0.12)",
    glow: "rgba(224,97,95,0.30)",
    blurb: "Точность и сила удара",
  },
  gathering: {
    id: "gathering",
    label: "ДОБЫЧА",
    color: "#62aadf",
    dim: "rgba(98,170,223,0.40)",
    soft: "rgba(98,170,223,0.12)",
    glow: "rgba(98,170,223,0.30)",
    blurb: "Сбор ресурсов и снаряжение",
  },
  mobility: {
    id: "mobility",
    label: "ПЕРЕДВИЖЕНИЕ",
    color: "#d3a95e",
    dim: "rgba(211,169,94,0.40)",
    soft: "rgba(211,169,94,0.12)",
    glow: "rgba(211,169,94,0.30)",
    blurb: "Ходка и рывок",
  },
};

export interface SkillNode {
  id: string;
  name: string;
  branch: BranchId;
  x: number;
  y: number;
  maxRank: number;
  costs: number[]; // цена каждого ранга по порядку
  icon: string;
  desc: string;
  effects: string[]; // эффект при достижении ранга (по порядку)
  parent?: string;
}

export const NODES: SkillNode[] = [
  // ── ЯДРО ─────────────────────────────────────────────
  {
    id: "core",
    name: "Ядро героя",
    branch: "core",
    x: 800,
    y: 520,
    maxRank: 3,
    costs: [1, 1, 1],
    icon: "Star",
    desc: "Сердце дерева умений. Каждый вложенный ранг открывает доступ ко всем веткам и укрепляет базовые характеристики героя.",
    effects: ["+8 к здоровью и выносливости", "+4% ко всем характеристикам", "Открыты все ветки дерева"],
  },

  // ── ЖИВУЧЕСТЬ · лечение ───────────────────────────────
  {
    id: "healing",
    name: "Исцеляющий дар",
    branch: "survival",
    x: 545,
    y: 320,
    maxRank: 3,
    costs: [1, 1, 2],
    icon: "HeartPulse",
    desc: "Герой быстрее восстанавливает здоровье вне боя и медленнее теряет его при получении урона.",
    effects: ["+15% к скорости восстановления здоровья", "+25% к скорости восстановления здоровья", "+40% к скорости восстановления здоровья"],
    parent: "core",
  },
  {
    id: "field-medicine",
    name: "Полевая медицина",
    branch: "survival",
    x: 370,
    y: 220,
    maxRank: 3,
    costs: [2, 2, 3],
    icon: "Stethoscope",
    desc: "Лечение в бою становится надёжнее: аптечки и бинты работают быстрее и дают больший эффект.",
    effects: ["Лечение в бою +10%", "Лечение в бою +20%", "Лечение в бою +35%"],
    parent: "healing",
  },
  {
    id: "field-healer",
    name: "Лекарь отряда",
    branch: "survival",
    x: 195,
    y: 220,
    maxRank: 3,
    costs: [2, 3, 3],
    icon: "Heart",
    desc: "Герой может лечить союзников и восстанавливать их здоровье между боями, не прерывая движение.",
    effects: ["Лечение союзников +10%", "Лечение союзников +20%", "Лечение союзников +35%"],
    parent: "field-medicine",
  },

  // ── ЖИВУЧЕСТЬ · ремонт ────────────────────────────────
  {
    id: "repair",
    name: "Ремонт в полях",
    branch: "survival",
    x: 545,
    y: 520,
    maxRank: 3,
    costs: [1, 1, 2],
    icon: "Wrench",
    desc: "Снаряжение реже выходит из строя, а ремонтные работы занимают меньше времени.",
    effects: ["Износ снаряжения −15%", "Скорость ремонта +15%", "Скорость ремонта +30%"],
    parent: "core",
  },
  {
    id: "toolkit",
    name: "Инструментарий",
    branch: "survival",
    x: 370,
    y: 520,
    maxRank: 3,
    costs: [1, 2, 2],
    icon: "Hammer",
    desc: "Ремонтник всегда под рукой: инструменты позволяют чинить снаряжение прямо на месте боя.",
    effects: ["Ремонт в бою: +10% прочности", "Ремонт в бою: +20% прочности", "Ремонт в бою: +35% прочности"],
    parent: "repair",
  },
  {
    id: "field-master",
    name: "Полевой мастер",
    branch: "survival",
    x: 195,
    y: 520,
    maxRank: 3,
    costs: [2, 2, 3],
    icon: "Cog",
    desc: "Мастерской уровень ремонта: снаряжение восстанавливается полностью и дольше сохраняет состояние.",
    effects: ["Ремонт восстанавливает +15% прочности", "Ремонт восстанавливает +25% прочности", "Ремонт восстанавливает +40% прочности"],
    parent: "toolkit",
  },

  // ── ЖИВУЧЕСТЬ · броня ─────────────────────────────────
  {
    id: "armor",
    name: "Броня героя",
    branch: "survival",
    x: 545,
    y: 720,
    maxRank: 3,
    costs: [2, 2, 3],
    icon: "Shield",
    desc: "Базовая защита героя: доспехи лучше поглощают урон и сохраняют целостность в продолжительных боях.",
    effects: ["+10 к броне", "+20 к броне", "+35 к броне"],
    parent: "core",
  },
  {
    id: "reinforced",
    name: "Укреплённый доспех",
    branch: "survival",
    x: 370,
    y: 720,
    maxRank: 3,
    costs: [2, 2, 3],
    icon: "ShieldCheck",
    desc: "Укреплённые пластины снижают урон от сильных и критических попаданий.",
    effects: ["Урон от критических попаданий −8%", "Урон от критических попаданий −15%", "Урон от критических попаданий −25%"],
    parent: "armor",
  },
  {
    id: "plate-armor",
    name: "Пластинчатая броня",
    branch: "survival",
    x: 195,
    y: 720,
    maxRank: 3,
    costs: [3, 3, 3],
    icon: "ShieldHalf",
    desc: "Полный комплект пластин: максимум защиты ценой небольшого снижения скорости передвижения.",
    effects: ["+25 к броне", "+45 к броне", "+70 к броне"],
    parent: "reinforced",
  },

  // ── БОЙ · точность ────────────────────────────────────
  {
    id: "accuracy",
    name: "Точность",
    branch: "combat",
    x: 1055,
    y: 320,
    maxRank: 3,
    costs: [1, 1, 2],
    icon: "Crosshair",
    desc: "Герой точнее целится и реже промахивается, особенно на дальних дистанциях.",
    effects: ["Шанс промаха −8%", "Шанс промаха −15%", "Шанс промаха −25%"],
    parent: "core",
  },
  {
    id: "precise-shot",
    name: "Точный выстрел",
    branch: "combat",
    x: 1230,
    y: 220,
    maxRank: 3,
    costs: [1, 3, 3],
    icon: "Target",
    desc: "Выстрелы наносят больше урона, когда цель неподвижна или отвлечена. Следующий ранг — дорогой, но заметный.",
    effects: ["Урон выстрелов +10%", "Урон выстрелов +20%", "Урон выстрелов +35%"],
    parent: "accuracy",
  },
  {
    id: "crit-hit",
    name: "Критическое попадание",
    branch: "combat",
    x: 1405,
    y: 220,
    maxRank: 3,
    costs: [2, 2, 3],
    icon: "Sparkles",
    desc: "Повышает шанс и силу критических попаданий по уязвимым местам цели.",
    effects: ["Шанс крита +5%", "Шанс крита +10%", "Шанс крита +18%"],
    parent: "precise-shot",
  },

  // ── БОЙ · удар ────────────────────────────────────────
  {
    id: "strike",
    name: "Удар",
    branch: "combat",
    x: 1055,
    y: 520,
    maxRank: 3,
    costs: [1, 1, 2],
    icon: "Swords",
    desc: "Базовая сила атаки: удары в ближнем бою становятся заметно тяжелее.",
    effects: ["Урон в ближнем бою +10%", "Урон в ближнем бою +20%", "Урон в ближнем бою +35%"],
    parent: "core",
  },
  {
    id: "power-strike",
    name: "Сила удара",
    branch: "combat",
    x: 1230,
    y: 520,
    maxRank: 3,
    costs: [1, 2, 2],
    icon: "Hammer",
    desc: "Каждое попадание отбрасывает и сбивает цель с ноги, открывая путь для добивания.",
    effects: ["Отбрасывание при ударе +10%", "Отбрасывание при ударе +20%", "Отбрасывание при ударе +35%"],
    parent: "strike",
  },
  {
    id: "devastating",
    name: "Разрушительный удар",
    branch: "combat",
    x: 1405,
    y: 520,
    maxRank: 3,
    costs: [2, 3, 3],
    icon: "Flame",
    desc: "Мощнейший удар по площади: разрушает слабые укрытия и ошеломляет врагов вокруг.",
    effects: ["Урон по площади +10%", "Урон по площади +20%", "Урон по площади +35%"],
    parent: "power-strike",
  },

  // ── ДОБЫЧА ────────────────────────────────────────────
  {
    id: "gathering",
    name: "Добыча",
    branch: "gathering",
    x: 1055,
    y: 720,
    maxRank: 3,
    costs: [2, 2, 3],
    icon: "Pickaxe",
    desc: "Герой быстрее находит и собирает ресурсы: полезные узлы и тайники раскрываются чаще.",
    effects: ["Скорость сбора +15%", "Скорость сбора +30%", "Скорость сбора +50%"],
    parent: "core",
  },
  {
    id: "sharp-tool",
    name: "Острый инструмент",
    branch: "gathering",
    x: 1230,
    y: 720,
    maxRank: 3,
    costs: [1, 2, 2],
    icon: "Axe",
    desc: "Заточенные инструменты добывают больше материала с каждого узла и берегут прочность.",
    effects: ["Материалов с узла +10%", "Материалов с узла +20%", "Материалов с узла +35%"],
    parent: "gathering",
  },
  {
    id: "full-backpack",
    name: "Полный рюкзак",
    branch: "gathering",
    x: 1405,
    y: 720,
    maxRank: 3,
    costs: [2, 3, 3],
    icon: "Backpack",
    desc: "Больше места для добычи: герой уносит с поля боя заметно больший запас ресурсов.",
    effects: ["Ёмкость рюкзака +15%", "Ёмкость рюкзака +30%", "Ёмкость рюкзака +50%"],
    parent: "sharp-tool",
  },

  // ── ПЕРЕДВИЖЕНИЕ ──────────────────────────────────────
  {
    id: "walking",
    name: "Ходка",
    branch: "mobility",
    x: 700,
    y: 770,
    maxRank: 3,
    costs: [1, 1, 1],
    icon: "Footprints",
    desc: "Герой быстрее преодолевает большие расстояния и реже устаёт в пути.",
    effects: ["Скорость передвижения +5%", "Скорость передвижения +10%", "Скорость передвижения +16%"],
    parent: "core",
  },
  {
    id: "swift-step",
    name: "Быстрый шаг",
    branch: "mobility",
    x: 700,
    y: 950,
    maxRank: 3,
    costs: [1, 2, 2],
    icon: "Wind",
    desc: "Короткие рывки между укрытиями: герой быстрее перемещается на тактическом уровне.",
    effects: ["Скорость перемещения +8%", "Скорость перемещения +16%", "Скорость перемещения +25%"],
    parent: "walking",
  },
  {
    id: "light-gear",
    name: "Лёгкое снаряжение",
    branch: "mobility",
    x: 540,
    y: 950,
    maxRank: 3,
    costs: [1, 2, 3],
    icon: "Feather",
    desc: "Сбросив лишнее, герой сохраняет скорость даже в полной броне и с полным рюкзаком.",
    effects: ["Штраф скорости от груза −10%", "Штраф скорости от груза −20%", "Штраф скорости от груза −35%"],
    parent: "walking",
  },
  {
    id: "dash",
    name: "Рывок",
    branch: "mobility",
    x: 900,
    y: 770,
    maxRank: 3,
    costs: [1, 2, 2],
    icon: "Zap",
    desc: "Короткий боевой рывок: герой стремительно сокращает дистанцию или уходит из-под удара.",
    effects: ["Рывок: перезарядка −15%", "Рывок: перезарядка −30%", "Рывок: перезарядка −45%"],
    parent: "core",
  },
  {
    id: "instant-dash",
    name: "Мгновенный рывок",
    branch: "mobility",
    x: 900,
    y: 950,
    maxRank: 3,
    costs: [2, 2, 3],
    icon: "Gauge",
    desc: "Рывок становится почти мгновенным и дополнительно даёт краткий бонус к скорости после использования.",
    effects: ["Рывок: дистанция +15%", "Рывок: дистанция +30%", "Рывок: дистанция +50%"],
    parent: "dash",
  },
];

export const TOTAL_POINTS = 17;

export const INITIAL_RANKS: Record<string, number> = {
  core: 3,
  healing: 2,
  "field-medicine": 1,
  "field-healer": 0,
  repair: 1,
  toolkit: 0,
  "field-master": 0,
  armor: 0,
  reinforced: 0,
  "plate-armor": 0,
  accuracy: 2,
  "precise-shot": 1,
  "crit-hit": 0,
  strike: 1,
  "power-strike": 0,
  devastating: 0,
  gathering: 0,
  "sharp-tool": 0,
  "full-backpack": 0,
  walking: 3,
  "swift-step": 1,
  "light-gear": 0,
  dash: 1,
  "instant-dash": 0,
};

export const NODE_MAP: Record<string, SkillNode> = Object.fromEntries(NODES.map((n) => [n.id, n]));

export type NodeStatus = "max" | "partial" | "available" | "locked" | "unaffordable";

export function nodeStatus(node: SkillNode, ranks: Record<string, number>, remaining: number): NodeStatus {
  const rank = ranks[node.id] ?? 0;
  if (rank >= node.maxRank) return "max";
  if (node.parent && (ranks[node.parent] ?? 0) < 1) return "locked";
  if (remaining < node.costs[rank]) return "unaffordable";
  return rank > 0 ? "partial" : "available";
}

export function spentPoints(ranks: Record<string, number>): number {
  return NODES.reduce((sum, n) => sum + n.costs.slice(0, ranks[n.id] ?? 0).reduce((a, b) => a + b, 0), 0);
}
