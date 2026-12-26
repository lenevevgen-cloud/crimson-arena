import type { Painter, Pal } from "./pixel";
import type { EnemyDef, FrameSpec, Mode } from "./types";

const INK = "#0e1016";

const F = (mode: Mode, n: number): FrameSpec[] =>
  Array.from({ length: n }, (_, i) => ({ mode, frame: i }));
const sheet = (...g: [Mode, number][]): FrameSpec[] => g.flatMap(([m, n]) => F(m, n));

const BOSS_FRAMES: [Mode, number][] = [["idle", 2], ["walk", 4], ["telegraph", 2], ["attack", 3], ["attack2", 3]];

const bonePal: Pal = { ink: INK, base: "#cfc4a5", light: "#efe6cc", dark: "#8f8468" };

/* ============================== Б1. КОСТОЛОМ ============================== */
const kostolomDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 118;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -2 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 4, 0, -4][frame] : 0;
  // телеграф: жернова поднимаются, череп наклоняется
  const tele = mode === "telegraph" ? [4, 10][frame] : 0;
  // атака I: правый жернов обрушивается
  const slam = mode === "attack" ? [0, 26, 8][frame] : 0;
  const skullTilt = mode === "telegraph" ? [2, 5][frame] : mode === "attack" ? [4, 8, 2][frame] : 0;

  p.shadow(64, gy + 3, 40, 7);
  // ноги-кости
  p.line(56, 86 + bob, 48 + step, 112 + bob, 6, bonePal.base);
  p.line(72, 86 + bob, 82 - step, 112 + bob, 6, bonePal.base);
  p.e(48 + step, 113 + bob, 5, 3, bonePal.dark);
  p.e(82 - step, 113 + bob, 5, 3, bonePal.dark);
  // таз
  p.blob(64, 84 + bob, 12, 8, bonePal);
  // позвоночник с шипами
  p.line(64, 44 + bob, 64, 80 + bob, 5, bonePal.base);
  for (let i = 0; i < 4; i++) {
    const y = 50 + i * 8 + bob;
    p.poly([[64, y], [58, y - 3], [58, y + 3]], bonePal.dark);
    p.poly([[64, y], [70, y - 3], [70, y + 3]], bonePal.dark);
  }
  // рёбра
  for (let i = 0; i < 4; i++) {
    const y = 52 + i * 7 + bob;
    const w = 14 - i * 1.5;
    p.line(64 - w, y, 64 + w, y, 3, bonePal.base);
  }
  // плечи-жернова
  const my = 48 - tele + bob;
  p.blob(34, my, 15, 15, { ink: INK, base: "#8f8468", light: "#b5ab8a", dark: "#5c5442" });
  p.blob(94, my + slam, 15, 15, { ink: INK, base: "#8f8468", light: "#b5ab8a", dark: "#5c5442" });
  p.e(34, my, 6, 6, bonePal.dark);
  p.e(94, my + slam, 6, 6, bonePal.dark);
  p.line(34, my - 12, 34, my + 12, 2, bonePal.light);
  p.line(22, my, 46, my, 2, bonePal.light);
  p.line(94, my + slam - 12, 94, my + slam + 12, 2, bonePal.light);
  p.line(82, my + slam, 106, my + slam, 2, bonePal.light);
  // руки-кости с шиповыми кулаками
  p.line(34, my + 12, 30, 78 + bob, 5, bonePal.base);
  p.line(94, my + slam + 12, 100, 78 + bob, 5, bonePal.base);
  p.e(30, 80 + bob, 6, 6, bonePal.base);
  p.e(100, 80 + bob, 6, 6, bonePal.base);
  p.dot(26, 76 + bob, bonePal.light);
  p.dot(104, 76 + bob, bonePal.light);
  p.dot(30, 73 + bob, bonePal.light);
  p.dot(100, 73 + bob, bonePal.light);
  // череп
  p.blob(64 + skullTilt, 30 + bob, 12, 11, bonePal);
  p.e(58 + skullTilt, 30 + bob, 3.5, 3, INK);
  p.e(70 + skullTilt, 30 + bob, 3.5, 3, INK);
  p.r(60 + skullTilt, 39 + bob, 8, 3, bonePal.dark);
  p.line(62 + skullTilt, 39 + bob, 62 + skullTilt, 42 + bob, 1, INK);
  p.line(66 + skullTilt, 39 + bob, 66 + skullTilt, 42 + bob, 1, INK);
  // атака II: волна шипов из земли
  if (mode === "attack2") {
    const h = [6, 14, 8][frame];
    for (let i = 0; i < 4; i++) {
      const x = 84 + i * 10;
      p.poly([[x, gy + 2], [x + 4, gy + 2 - h], [x + 8, gy + 2]], bonePal.base);
    }
    p.dot(88, gy - 2, bonePal.light);
    p.dot(108, gy - 4, bonePal.light);
  }
  if (mode === "attack" && frame === 1) {
    p.dot(96, 112, bonePal.light);
    p.dot(104, 110, bonePal.light);
    p.dot(90, 109, bonePal.light);
  }
};

/* ============================== Б2. ПЛЕВУНЬЯ-МАТКА ============================== */
const matriarchPal: Pal = { ink: INK, base: "#8a5a6e", light: "#b07d92", dark: "#5c3a47" };
const miniPal: Pal = { ink: INK, base: "#7a5c6e", light: "#9c7d92", dark: "#4e3a47" };

const matriarchDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 118;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -2 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 3, 0, -3][frame] : 0;
  const tele = mode === "telegraph" ? [2, 5][frame] : 0;
  const mawR = mode === "attack" ? [16, 24, 18][frame] : 14 + tele;
  const pop = mode === "attack" ? [0, 8, 3][frame] : 0;

  p.shadow(60, gy + 3, 42, 7);
  // ножки-стабы
  p.r(30 + step, 100 + bob, 8, 14, matriarchPal.dark);
  p.r(46 - step, 102 + bob, 8, 12, matriarchPal.dark);
  p.r(78 + step, 100 + bob, 8, 14, matriarchPal.dark);
  // распухшее тело
  p.blob(60, 78 + bob, 36, 30, matriarchPal);
  // наросты-улей сверху
  p.blob(38, 54 + bob, 8, 7, matriarchPal);
  p.blob(56, 48 + bob, 9, 8, matriarchPal);
  p.blob(74, 54 + bob, 7, 6, matriarchPal);
  p.e(56, 46 + bob, 3, 3, "#2a1a22");
  p.e(38, 52 + bob, 2, 2, "#2a1a22");
  // глотка-жерло
  p.blob(88, 66 + bob, mawR, mawR * 0.85, { ink: INK, base: "#6e4e60", light: "#8a6a7e", dark: "#453040" });
  p.e(88, 66 + bob, mawR * 0.6, mawR * 0.5, "#2a1620");
  p.e(88, 66 + bob, mawR * 0.3, mawR * 0.25, "#120a12");
  // зубы по кромке
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    const tx = 88 + Math.cos(a) * mawR * 0.62;
    const ty = 66 + bob + Math.sin(a) * mawR * 0.52;
    p.dot(tx, ty, "#e0d6b8");
  }
  // малые плевуны выползают
  const crawl = mode === "walk" ? [0, 2, 0, -2][frame] : 0;
  p.blob(24 + crawl, 104 + bob - pop, 5, 4, miniPal);
  p.e(28 + crawl, 103 + bob - pop, 2, 1.6, "#2a1a22");
  p.blob(40 - crawl, 108 + bob - pop * 0.6, 4, 3.5, miniPal);
  p.e(43 - crawl, 107 + bob - pop * 0.6, 1.6, 1.3, "#2a1a22");
  // глаза
  p.dot(52, 62 + bob, INK);
  p.dot(66, 60 + bob, INK);
  // атака II: залп сгустками
  if (mode === "attack2" && frame === 1) {
    p.blob(112, 52, 4, 4, { ink: INK, base: "#a8b06a", light: "#c9d18a", dark: "#6e7a3e" });
    p.blob(118, 62, 3, 3, { ink: INK, base: "#a8b06a", light: "#c9d18a", dark: "#6e7a3e" });
    p.dot(106, 58, "#a8b06a");
  }
};

/* ============================== Б3. ПОДРЫВНИК ============================== */
const podryvnikPal: Pal = { ink: INK, base: "#a34a2e", light: "#cf7048", dark: "#6e2f1c" };
const boilPal: Pal = { ink: INK, base: "#7a2e1c", light: "#a34a2e", dark: "#4e1c10" };

const podryvnikDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 118;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -2 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 3, 0, -3][frame] : 0;
  const tele = mode === "telegraph" ? [2, 5][frame] : 0;
  const inf = mode === "attack" ? [3, 8, 4][frame] : tele;
  const flameR = mode === "attack" ? [5, 9, 6][frame] : 4 + (frame === 1 ? 1 : 0);
  const pal = mode === "attack" && frame === 1
    ? { ink: INK, base: "#cf7048", light: "#e8a878", dark: "#8a4a2e" }
    : podryvnikPal;

  p.shadow(64, gy + 3, 38, 7);
  // лапки
  p.r(38 + step, 102 + bob, 8, 12, podryvnikPal.dark);
  p.r(56 - step, 104 + bob, 8, 10, podryvnikPal.dark);
  p.r(76 + step, 102 + bob, 8, 12, podryvnikPal.dark);
  // исполинское сферическое тело
  p.blob(64, 74 + bob, 38 + inf, 34 + inf, pal);
  p.e(78, 82 + bob, 14, 12, pal.light);
  // бочки-нарывы по телу
  p.blob(44, 60 + bob, 8, 8, boilPal);
  p.blob(84, 58 + bob, 7, 7, boilPal);
  p.blob(64, 94 + bob, 9, 9, boilPal);
  p.blob(92, 86 + bob, 6, 6, boilPal);
  p.dot(42, 57 + bob, boilPal.light);
  p.dot(82, 55 + bob, boilPal.light);
  p.dot(62, 91 + bob, boilPal.light);
  // трещины при детонации
  if (mode === "attack" && frame === 1) {
    p.line(50, 70 + bob, 58, 78 + bob, 2, INK);
    p.line(58, 78 + bob, 54, 88 + bob, 2, INK);
    p.line(78, 66 + bob, 72, 76 + bob, 2, INK);
  }
  // фитиль в огне
  p.line(64, 40 + bob, 78, 24 + bob, 3, "#4a3a28");
  p.e(80, 22 + bob, flameR, flameR, "#e8c860");
  p.e(80, 22 + bob, flameR * 0.5, flameR * 0.5, "#f5e6a0");
  // злые глаза
  p.r(74, 62 + bob, 10, 3, INK);
  p.e(79, 68 + bob, 3, 3, INK);
  p.e(92, 68 + bob, 3, 3, INK);
  p.r(76, 80 + bob, 12, 3, INK);
  // атака II: ударная волна
  if (mode === "attack2") {
    const r = 20 + frame * 14;
    p.ring(64, 100, r, r * 0.4, "#e8c860", 0.8 - frame * 0.2);
    p.ring(64, 100, r + 10, (r + 10) * 0.4, "#cf7048", 0.5 - frame * 0.12);
  }
};

/* ============================== Б4. КОЛОСС ============================== */
const stonePal: Pal = { ink: INK, base: "#6a6a62", light: "#8f8f84", dark: "#45453e" };
const pestlePal: Pal = { ink: INK, base: "#55524a", light: "#7a766a", dark: "#35322c" };

const kolossDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 118;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -2 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 3, 0, -3][frame] : 0;
  const tele = mode === "telegraph" ? [6, 14][frame] : 0;
  const slam = mode === "attack" ? [0, 22, 6][frame] : 0;

  p.shadow(64, gy + 3, 40, 7);
  // каменные ноги-колонны
  p.box(44 + step, 88 + bob, 14, 26, stonePal);
  p.box(72 - step, 88 + bob, 14, 26, stonePal);
  p.line(50 + step, 96 + bob, 54 + step, 104 + bob, 1, stonePal.dark);
  p.line(78 - step, 98 + bob, 74 - step, 106 + bob, 1, stonePal.dark);
  // торс из каменных плит
  p.box(40, 44 + bob, 48, 46, stonePal);
  p.line(40, 60 + bob, 88, 60 + bob, 2, stonePal.dark);
  p.line(40, 76 + bob, 88, 76 + bob, 2, stonePal.dark);
  p.line(64, 44 + bob, 64, 90 + bob, 2, stonePal.dark);
  p.dot(48, 52 + bob, stonePal.light);
  p.dot(80, 52 + bob, stonePal.light);
  // наплечники
  p.blob(38, 48 + bob, 12, 10, stonePal);
  p.blob(90, 48 + bob, 12, 10, stonePal);
  // руки-песты
  const armY = 56 + bob - tele + slam;
  p.r(22, armY, 12, 34, pestlePal.base);
  p.r(22, armY, 12, 4, pestlePal.light);
  p.r(22, armY + 28, 12, 6, pestlePal.dark);
  p.e(28, armY + 38, 9, 8, pestlePal.base);
  p.r(94, armY, 12, 34, pestlePal.base);
  p.r(94, armY, 12, 4, pestlePal.light);
  p.r(94, armY + 28, 12, 6, pestlePal.dark);
  p.e(100, armY + 38, 9, 8, pestlePal.base);
  // голова с прорезью
  p.blob(64, 34 + bob, 10, 9, stonePal);
  p.r(58, 35 + bob, 12, 2, INK);
  p.r(60, 26 + bob, 8, 4, stonePal.dark);
  // атака II: трещины в земле
  if (mode === "attack2") {
    const h = [8, 16, 10][frame];
    p.poly([[96, gy + 2], [100, gy + 2 - h], [104, gy + 2]], stonePal.dark);
    p.poly([[108, gy + 2], [112, gy + 2 - h * 0.7], [116, gy + 2]], stonePal.dark);
    p.line(96, gy + 2, 120, gy + 2, 2, stonePal.dark);
  }
  if (mode === "attack" && frame === 1) {
    p.dot(28, 112, stonePal.light);
    p.dot(36, 110, stonePal.light);
    p.dot(22, 109, stonePal.light);
  }
};

/* ============================== Б5. ПОЖИРАТЕЛЬ ============================== */
const devourerPal: Pal = { ink: INK, base: "#7a4a52", light: "#a06a72", dark: "#4e2e34" };
const teethPal: Pal = { ink: INK, base: "#e0d6b8", light: "#f5eed6", dark: "#b8ac8a" };

const devourerDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 118;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -2 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 3, 0, -3][frame] : 0;
  const tele = mode === "telegraph" ? [3, 7][frame] : 0;
  const mawR = mode === "attack" ? [20, 28, 22][frame] : 17 + tele;
  const lash = mode === "attack2" ? [0, 8, 3][frame] : 0;

  p.shadow(56, gy + 3, 40, 7);
  // щупальца
  const tent = (x0: number, x1: number, sway: number) => {
    const mx = (x0 + x1) / 2 + sway;
    p.line(x0, 92 + bob, mx, 106 + bob, 5, devourerPal.base);
    p.line(mx, 106 + bob, x1, 114 + bob, 4, devourerPal.dark);
    p.e(x1, 115 + bob, 3, 2.5, devourerPal.light);
  };
  tent(30 + step, 24 + step, lash);
  tent(48 - step, 44 - step, lash * 0.6);
  tent(66 + step, 70 + step, -lash * 0.6);
  tent(84 - step, 92 - step, -lash);
  // тело
  p.blob(56, 72 + bob, 30, 26, devourerPal);
  p.e(44, 62 + bob, 8, 6, devourerPal.light);
  // глаза на стебельках
  for (let i = 0; i < 3; i++) {
    const ex = 36 + i * 14;
    const ey = 44 - (i % 2) * 4 + bob;
    p.line(ex, 52 + bob, ex, ey + 4, 2, devourerPal.dark);
    p.e(ex, ey, 3.5, 3.5, teethPal.base);
    p.dot(ex, ey, INK);
  }
  // пасть-жерло
  p.blob(88, 64 + bob, mawR, mawR * 0.9, { ink: INK, base: "#5c2e34", light: "#7a4a52", dark: "#3a1c20" });
  p.e(88, 64 + bob, mawR * 0.62, mawR * 0.55, "#1c0e12");
  // зубы по кромке пасти
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    const tx = 88 + Math.cos(a) * mawR * 0.66;
    const ty = 64 + bob + Math.sin(a) * mawR * 0.6;
    p.poly([[tx - 2, ty], [tx + 2, ty], [tx, ty + (ty > 64 + bob ? 3 : -3)]], teethPal.base);
  }
  // атака II: щупальца бьют — пыль
  if (mode === "attack2" && frame === 1) {
    p.dot(24, 112, devourerPal.light);
    p.dot(92, 112, devourerPal.light);
    p.dot(58, 114, devourerPal.light);
  }
};

/* ============================== СБОРКА ============================== */

export const BOSSES: EnemyDef[] = [
  {
    id: "kostolom",
    name: "Костолом",
    epithet: "остов с плечами-жерновами",
    role: "boss",
    roleLabel: "Босс",
    tier: "boss",
    size: 128,
    desc: "Ходячий остов из костей и шипов: плечи — жернова, кулаки — шиповые шары. Телеграф: жернова поднимаются, череп наклоняется. Атака I — обрушение жернова, атака II — волна шипов из земли.",
    stats: { hp: 10, dmg: 9, spd: 2, threat: 9 },
    palette: [
      { name: "кость", hex: "#cfc4a5" },
      { name: "жернов", hex: "#8f8468" },
      { name: "блик", hex: "#efe6cc" },
      { name: "тень", hex: "#5c5442" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...BOSS_FRAMES),
    draw: kostolomDraw,
  },
  {
    id: "matriarch",
    name: "Плевунья-матка",
    epithet: "глотка-улей",
    role: "boss",
    roleLabel: "Босс",
    tier: "boss",
    size: 128,
    desc: "Распухшая глотка-улей, из которой выползают малые плевуны. Атака I — пасть раскрывается и выпускает выводок, атака II — залп сгустками слизи на дальнюю дистанцию.",
    stats: { hp: 9, dmg: 8, spd: 2, threat: 9 },
    palette: [
      { name: "плоть", hex: "#8a5a6e" },
      { name: "слизь", hex: "#a8b06a" },
      { name: "жерло", hex: "#2a1620" },
      { name: "блик", hex: "#b07d92" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...BOSS_FRAMES),
    draw: matriarchDraw,
  },
  {
    id: "podryvnik",
    name: "Подрывник",
    epithet: "бомбер-исполин",
    role: "boss",
    roleLabel: "Босс",
    tier: "boss",
    size: 128,
    desc: "Бомбер-исполин: бочки-нарывы по всему телу, фитиль в огне. Атака I — детонация с трещинами по корпусу, атака II — ударная волна по земле. Не давайте ему дойти до вас.",
    stats: { hp: 10, dmg: 10, spd: 2, threat: 10 },
    palette: [
      { name: "тело", hex: "#a34a2e" },
      { name: "нарывы", hex: "#7a2e1c" },
      { name: "огонь", hex: "#e8c860" },
      { name: "блик", hex: "#cf7048" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...BOSS_FRAMES),
    draw: podryvnikDraw,
  },
  {
    id: "koloss",
    name: "Колосс",
    epithet: "танк-исполин",
    role: "boss",
    roleLabel: "Босс",
    tier: "boss",
    size: 128,
    desc: "Танк-исполин: стволы рук-пестов, каменная броня из плит. Телеграф — песты вздымаются. Атака I — двойной удар с трещинами в земле, атака II — каменные шипы по фронту.",
    stats: { hp: 10, dmg: 9, spd: 1, threat: 10 },
    palette: [
      { name: "камень", hex: "#6a6a62" },
      { name: "песты", hex: "#55524a" },
      { name: "блик", hex: "#8f8f84" },
      { name: "тень", hex: "#45453e" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...BOSS_FRAMES),
    draw: kolossDraw,
  },
  {
    id: "devourer",
    name: "Пожиратель",
    epithet: "пасть с щупальцами",
    role: "boss",
    roleLabel: "Босс",
    tier: "boss",
    size: 128,
    desc: "Уникальный босс свободной роли «призыватель»: исполинская пасть с зубами, глаза на стебельках, четыре щупальца. Атака I — схлопывание пасти, атака II — хлёст щупалец по площади.",
    stats: { hp: 9, dmg: 8, spd: 3, threat: 9 },
    palette: [
      { name: "плоть", hex: "#7a4a52" },
      { name: "зубы", hex: "#e0d6b8" },
      { name: "пасть", hex: "#1c0e12" },
      { name: "блик", hex: "#a06a72" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...BOSS_FRAMES),
    draw: devourerDraw,
  },
];
