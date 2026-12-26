import type { Painter, Pal } from "./pixel";
import type { EnemyDef, FrameSpec, Mode } from "./types";

const INK = "#0e1016";

const F = (mode: Mode, n: number): FrameSpec[] =>
  Array.from({ length: n }, (_, i) => ({ mode, frame: i }));
const sheet = (...g: [Mode, number][]): FrameSpec[] => g.flatMap(([m, n]) => F(m, n));

const STD: [Mode, number][] = [["idle", 2], ["walk", 4], ["attack", 3]];

/* ============================== 1. РОЕВОЙ ============================== */
const zombiePal: Pal = { ink: INK, base: "#7d8260", light: "#a3a87e", dark: "#565b3f" };
const ragPal: Pal = { ink: INK, base: "#5d4a38", light: "#7a6248", dark: "#3a2d20" };

const zombieDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 55;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 2, 0, -2][frame] : 0;
  const sway = mode === "walk" ? [0, 1, 0, -1][frame] : frame === 1 ? 1 : 0;
  const atk = mode === "attack" ? [-2, 3, 0][frame] : 0;
  const armUp = mode === "attack" ? [-4, 0, -2][frame] : 0;

  p.shadow(32, gy + 2, 15, 3.5);
  // ноги в рваных штанах
  p.r(26 + step, 44 + bob, 5, 10, ragPal.dark);
  p.r(35 - step, 44 + bob, 5, 10, ragPal.dark);
  p.r(25 + step, 53 + bob, 6, 2, INK);
  p.r(34 - step, 53 + bob, 6, 2, INK);
  // торс-лохмотья
  p.blob(31 + atk, 33 + bob, 10, 12, ragPal);
  p.r(27 + atk, 36 + bob, 4, 3, ragPal.dark);
  p.r(33 + atk, 40 + bob, 3, 2, ragPal.dark);
  // руки вытянуты вперёд
  p.line(37 + atk, 30 + bob, 50 + atk, 32 + sway + armUp + bob, 3, zombiePal.base);
  p.line(36 + atk, 34 + bob, 48 + atk, 37 + sway + armUp + bob, 3, zombiePal.dark);
  p.e(51 + atk, 32 + sway + armUp + bob, 2.5, 2.5, zombiePal.base);
  p.e(49 + atk, 37 + sway + armUp + bob, 2.5, 2.5, zombiePal.dark);
  // голова
  p.blob(39 + atk, 20 + bob, 7, 6, zombiePal);
  p.dot(42 + atk, 19 + bob, INK);
  if (mode === "attack" && frame === 1) p.r(43 + atk, 23 + bob, 3, 2, INK);
  else p.r(43 + atk, 23 + bob, 3, 1, INK);
};

/* ============================== 2. ЩИТОНОСЕЦ ============================== */
const steelPal: Pal = { ink: INK, base: "#6b7280", light: "#9aa3ad", dark: "#454b54" };
const leatherPal: Pal = { ink: INK, base: "#5a4632", light: "#7a5f42", dark: "#3a2c1e" };

const shieldDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 63;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 2, 0, -2][frame] : 0;
  const bash = mode === "attack" ? [0, 6, 2][frame] : 0;

  p.shadow(36, gy + 2, 19, 4);
  // ноги за щитом
  p.r(24 + step, 52 + bob, 6, 10, leatherPal.dark);
  p.r(34 - step, 52 + bob, 6, 10, leatherPal.dark);
  p.r(23 + step, 61 + bob, 7, 2, INK);
  p.r(33 - step, 61 + bob, 7, 2, INK);
  // корпус
  p.blob(38 + bash * 0.4, 36 + bob, 12, 14, leatherPal);
  p.r(28 + bash * 0.4, 42 + bob, 20, 2, leatherPal.dark);
  // шлем с прорезью
  p.blob(40 + bash * 0.4, 20 + bob, 8, 7, steelPal);
  p.r(38 + bash * 0.4, 21 + bob, 10, 2, INK);
  p.r(38 + bash * 0.4, 12 + bob, 4, 3, steelPal.dark);
  // баклер до половины тела
  p.box(46 + bash, 16 + bob, 24, 44, steelPal);
  p.r(46 + bash, 26 + bob, 24, 2, steelPal.dark);
  p.r(46 + bash, 48 + bob, 24, 2, steelPal.dark);
  p.blob(58 + bash, 38 + bob, 6, 6, { ink: INK, base: "#8a939e", light: "#c2cad2", dark: "#565e68" });
  p.dot(48 + bash, 18 + bob, steelPal.light);
  p.dot(68 + bash, 18 + bob, steelPal.light);
  p.dot(48 + bash, 58 + bob, steelPal.light);
  p.dot(68 + bash, 58 + bob, steelPal.light);
};

/* ============================== 3. ПЛЕВУН ============================== */
const spitterPal: Pal = { ink: INK, base: "#7a5c6e", light: "#9c7d92", dark: "#4e3a47" };
const spitPal: Pal = { ink: INK, base: "#a8b06a", light: "#c9d18a", dark: "#6e7a3e" };

const spitterDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 55;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const hx = 44 + (mode === "attack" ? [-4, 6, 0][frame] : 0);
  const mouthR = mode === "attack" ? [5, 8, 5][frame] : 4 + (mode === "idle" && frame === 1 ? 1 : 0);

  p.shadow(30, gy + 2, 17, 4);
  // ножки-стабы
  p.r(18, 46 + bob, 5, 8, spitterPal.dark);
  p.r(28, 47 + bob, 5, 7, spitterPal.dark);
  p.r(38, 46 + bob, 5, 8, spitterPal.dark);
  // комкообразное тело
  p.blob(28, 38 + bob, 14, 11, spitterPal);
  p.blob(20, 30 + bob, 5, 4, spitterPal);
  p.blob(30, 28 + bob, 6, 4, spitterPal);
  // горловой мешок
  p.blob(hx - 6, 34 + bob, 6, 5, { ink: INK, base: "#6e4e60", light: "#8a6a7e", dark: "#453040" });
  // голова-жерло
  p.blob(hx, 26 + bob, 10, 9, spitterPal);
  p.e(hx + 3, 27 + bob, mouthR, mouthR * 0.8, "#2a1a22");
  p.e(hx + 3, 27 + bob, mouthR * 0.45, mouthR * 0.35, "#17101a");
  // зубы по кромке жерла
  p.dot(hx + 3, 27 - mouthR * 0.8 + bob, spitPal.light);
  p.dot(hx + 3 - mouthR * 0.7, 27 + bob, spitPal.light);
  p.dot(hx + 3 + mouthR * 0.7, 27 + bob, spitPal.light);
  p.dot(hx + 3, 27 + mouthR * 0.8 + bob, spitPal.light);
  // глаз
  p.dot(hx - 4, 20 + bob, INK);
  // снаряд плевка
  if (mode === "attack" && frame === 1) {
    p.blob(58, 20, 3, 3, spitPal);
    p.dot(54, 22, spitPal.base);
    p.dot(51, 24, spitPal.base);
  }
};

/* ============================== 4. ТОКСИК ============================== */
const toxicPal: Pal = { ink: INK, base: "#8f8f4e", light: "#b5b56e", dark: "#5f5f30" };
const bubPal: Pal = { ink: INK, base: "#c9d18a", light: "#e4edb0", dark: "#8a9a52" };

const toxicDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 59;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const inf = mode === "attack" ? [2, 5, 1][frame] : mode === "idle" && frame === 1 ? 1 : 0;
  const hx = 42 + (mode === "attack" ? [-2, 1, 0][frame] : 0);

  p.shadow(34, gy + 2, 19, 4.5);
  // утолщённые ноги
  p.r(24, 48 + bob, 8, 10, toxicPal.dark);
  p.r(38, 48 + bob, 8, 10, toxicPal.dark);
  p.r(23, 57 + bob, 9, 2, INK);
  p.r(37, 57 + bob, 9, 2, INK);
  // раздутый живот
  p.blob(34, 36 + bob, 16 + inf, 14 + inf, toxicPal);
  // пузыри слизи
  p.e(28, 32 + bob, 3 + inf * 0.3, 3 + inf * 0.3, bubPal.base);
  p.e(40, 38 + bob, 4 + inf * 0.3, 4 + inf * 0.3, bubPal.base);
  p.e(32, 43 + bob, 2.5 + inf * 0.2, 2.5 + inf * 0.2, bubPal.base);
  p.e(27, 31 + bob, 1, 1, bubPal.light);
  p.e(39, 37 + bob, 1.2, 1.2, bubPal.light);
  // капля слизи
  p.r(45, 46 + bob, 2, 4, bubPal.base);
  // голова
  p.blob(hx, 18 + bob, 7, 6, toxicPal);
  p.dot(hx + 2, 17 + bob, INK);
  p.dot(hx + 5, 17 + bob, INK);
  p.r(hx + 2, 21 + bob, 4, 1, INK);
};

/* ============================== 5. ТАРАН ============================== */
const tankPal: Pal = { ink: INK, base: "#8a4a3a", light: "#b06a52", dark: "#5c2e24" };
const bonePal: Pal = { ink: INK, base: "#cfc4a5", light: "#efe6cc", dark: "#8f8468" };

const tankDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 71;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -2 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const swing = mode === "walk" ? [0, 3, 0, -3][frame] : 0;
  const fistY = mode === "attack" ? [32, 52, 44][frame] : 44 + swing;
  const fistX = 62 + (mode === "attack" ? [0, 2, 0][frame] : 0);

  p.shadow(40, gy + 2, 25, 5.5);
  // короткие ноги
  p.r(28, 58 + bob, 10, 12, tankPal.dark);
  p.r(46, 58 + bob, 10, 12, tankPal.dark);
  p.r(27, 69 + bob, 11, 3, INK);
  p.r(45, 69 + bob, 11, 3, INK);
  // гора мышц
  p.blob(38, 36 + bob, 20, 16, tankPal);
  p.e(32, 32 + bob, 5, 3, tankPal.light);
  p.e(44, 32 + bob, 5, 3, tankPal.light);
  p.r(36, 42 + bob, 8, 1, tankPal.dark);
  // шипы на плечах
  p.poly([[24, 26 + bob], [28, 20 + bob], [30, 27 + bob]], bonePal.base);
  p.poly([[46, 22 + bob], [50, 16 + bob], [52, 23 + bob]], bonePal.base);
  // рука и кулак с шипами
  p.line(52, 34 + bob, fistX - 6, fistY - 4 + bob, 6, tankPal.base);
  p.blob(fistX, fistY + bob, 9, 8, tankPal);
  p.dot(fistX + 6, fistY - 5 + bob, bonePal.light);
  p.dot(fistX + 8, fistY + 1 + bob, bonePal.light);
  p.dot(fistX + 6, fistY + 6 + bob, bonePal.light);
  p.dot(fistX + 2, fistY - 7 + bob, bonePal.light);
  // голова
  p.blob(46, 16 + bob, 7, 6, tankPal);
  p.r(43, 14 + bob, 8, 2, tankPal.dark);
  p.dot(48, 17 + bob, INK);
  p.dot(51, 17 + bob, INK);
  // пыль при ударе
  if (mode === "attack" && frame === 1) {
    p.dot(66, 70, tankPal.light);
    p.dot(70, 68, tankPal.light);
    p.dot(62, 67, tankPal.light);
  }
};

/* ============================== 6. КОВЁР ============================== */
const clothPal: Pal = { ink: INK, base: "#5c5468", light: "#7d7490", dark: "#3a3444" };
const threadPal: Pal = { ink: INK, base: "#b8a888", light: "#d8cba8", dark: "#8a7a5c" };

const bufferDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 59;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const recoil = mode === "attack" ? [-2, 0, -1][frame] : 0;

  p.shadow(34, gy + 2, 19, 4.5);
  // тонкие ноги
  p.line(28 + recoil, 46 + bob, 26 + recoil, 57 + bob, 3, clothPal.dark);
  p.line(40 + recoil, 46 + bob, 42 + recoil, 57 + bob, 3, clothPal.dark);
  // тело-ткань
  p.blob(32 + recoil, 36 + bob, 14, 12, clothPal);
  // лохмотья
  p.poly([[22 + recoil, 42 + bob], [27 + recoil, 42 + bob], [24 + recoil, 52 + bob]], clothPal.dark);
  p.poly([[30 + recoil, 46 + bob], [35 + recoil, 46 + bob], [32 + recoil, 55 + bob]], clothPal.dark);
  p.poly([[38 + recoil, 42 + bob], [43 + recoil, 42 + bob], [41 + recoil, 50 + bob]], clothPal.dark);
  // жвалы-клешни
  p.line(44 + recoil, 22 + bob, 56 + recoil, 20 + bob, 3, clothPal.base);
  p.line(44 + recoil, 27 + bob, 54 + recoil, 29 + bob, 3, clothPal.dark);
  p.e(57 + recoil, 20 + bob, 2, 2, clothPal.light);
  p.e(55 + recoil, 29 + bob, 2, 2, clothPal.light);
  // глаз на стебельке
  p.line(42 + recoil, 20 + bob, 44 + recoil, 14 + bob, 2, clothPal.dark);
  p.e(44 + recoil, 13 + bob, 2.5, 2.5, clothPal.light);
  p.dot(44 + recoil, 13 + bob, INK);
  // нити-лапти при атаке
  if (mode === "attack" && frame === 1) {
    for (let i = 0; i < 3; i++) {
      const ty = 18 + i * 5;
      p.line(50 + recoil, 24 + bob, 62, ty, 1, threadPal.base);
      p.blob(63, ty, 3, 2.5, threadPal);
    }
  }
};

/* ============================== 7. БОМБЕР ============================== */
const bomberPal: Pal = { ink: INK, base: "#a34a2e", light: "#cf7048", dark: "#6e2f1c" };
const sparkPal: Pal = { ink: INK, base: "#e8c860", light: "#f5e6a0", dark: "#b8922e" };

const bomberDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 51;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const inf = mode === "attack" ? [1, 4, 1][frame] : 0;
  const crouch = mode === "attack" ? [1, 3, 1][frame] : 0;
  const sparkR = mode === "attack" ? [2, 3.5, 2][frame] : frame === 1 ? 2 : 1.5;
  const pal = mode === "attack" && frame === 1
    ? { ink: INK, base: "#cf7048", light: "#e8a878", dark: "#8a4a2e" }
    : bomberPal;

  p.shadow(30, gy + 2, 14, 3.5);
  // короткие лапки
  p.r(20, 44 + bob, 4, 6, bomberPal.dark);
  p.r(28, 45 + bob, 4, 5, bomberPal.dark);
  p.r(36, 44 + bob, 4, 6, bomberPal.dark);
  // сферическое тело
  p.blob(30, 32 + bob + crouch, 14 + inf, 13 + inf, pal);
  p.e(34, 36 + bob + crouch, 6, 5, pal.light);
  // фитиль-антенна
  p.line(30, 19 + bob + crouch, 36, 12 + bob + crouch, 2, "#4a3a28");
  p.e(36, 12 + bob + crouch, sparkR, sparkR, sparkPal.base);
  p.dot(36, 12 + bob + crouch, sparkPal.light);
  // глаза
  p.dot(36, 30 + bob + crouch, INK);
  p.dot(41, 30 + bob + crouch, INK);
  p.r(37, 35 + bob + crouch, 4, 1, INK);
};

/* ============================== 8. СПРИНТЕР ============================== */
const sprinterPal: Pal = { ink: INK, base: "#6e5a44", light: "#94805f", dark: "#463a2a" };

const sprinterDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 55;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const dash = mode === "attack" ? [0, 6, 2][frame] : 0;
  // 4 РАЗНЫХ кадра ходьбы: ноги в разных фазах
  const legs: [number, number, number, number][] = [
    [50, 52, 20, 52], // контакт правой
    [40, 54, 30, 54], // проход
    [24, 52, 46, 52], // контакт левой
    [32, 54, 38, 54], // проход
  ];
  const [fx, fy, bx, by] = mode === "walk" ? legs[frame] : [44, 52, 24, 52];

  p.shadow(32, gy + 2, 17, 4);
  // хвост
  p.line(18 + dash, 30 + bob, 8 + dash, 24 + bob, 3, sprinterPal.dark);
  // длинные задние ноги
  p.line(26 + dash, 38 + bob, bx + dash, by + bob, 4, sprinterPal.dark);
  p.line(38 + dash, 38 + bob, fx + dash, fy + bob, 4, sprinterPal.base);
  p.dot(bx + dash + 1, by + bob, bonePal.light);
  p.dot(fx + dash + 1, fy + bob, bonePal.light);
  // наклонённый корпус
  p.blob(32 + dash, 30 + bob, 13, 9, sprinterPal);
  // шипы вдоль спины
  p.poly([[22 + dash, 24 + bob], [26 + dash, 19 + bob], [28 + dash, 25 + bob]], sprinterPal.dark);
  p.poly([[30 + dash, 23 + bob], [34 + dash, 18 + bob], [36 + dash, 24 + bob]], sprinterPal.dark);
  // голова хищника
  p.blob(46 + dash, 26 + bob, 8, 6, sprinterPal);
  p.r(50 + dash, 29 + bob, 5, 2, sprinterPal.dark);
  p.dot(52 + dash, 28 + bob, bonePal.light);
  p.dot(48 + dash, 24 + bob, INK);
  // передняя лапа с когтями
  p.line(42 + dash, 34 + bob, 54 + dash, 40 + bob, 3, sprinterPal.base);
  p.dot(55 + dash, 40 + bob, bonePal.light);
  p.dot(56 + dash, 42 + bob, bonePal.light);
  // линии скорости при рывке
  if (mode === "attack" && frame === 1) {
    p.line(2, 26, 14, 26, 1, sprinterPal.light);
    p.line(0, 32, 12, 32, 1, sprinterPal.light);
    p.line(4, 38, 14, 38, 1, sprinterPal.light);
  }
};

/* ============================== 9. РЫХЛИТЕЛЬ ============================== */
const burrowerPal: Pal = { ink: INK, base: "#5f5648", light: "#837a68", dark: "#3d372c" };
const dirtPal: Pal = { ink: INK, base: "#4a3a28", light: "#6e5638", dark: "#2e2318" };

const burrowerDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 63;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 2, 0, -2][frame] : 0;
  const swipe = mode === "attack" ? [0, 8, 2][frame] : 0;
  const lift = mode === "spawn" ? (frame === 0 ? 99 : 8) : mode === "jump" ? (frame === 0 ? 20 : 10) : 0;

  p.shadow(36, gy + 2, 18, 4, mode === "jump" ? 0.25 : 0.45);

  if (mode === "spawn" && frame === 0) {
    // только холмик и кончики когтей
    p.blob(36, 60, 20, 7, dirtPal);
    p.poly([[48, 58], [54, 55], [55, 60]], bonePal.base);
    p.poly([[42, 59], [47, 56], [48, 61]], bonePal.base);
    p.dot(28, 58, dirtPal.light);
    p.dot(44, 56, dirtPal.light);
    return;
  }

  const cy = 40 + bob - lift;
  // задние ноги
  p.r(24 + step, 48 + bob - lift, 5, 10, burrowerPal.dark);
  p.r(32 - step, 48 + bob - lift, 5, 10, burrowerPal.dark);
  // корпус с панцирем
  p.blob(34, cy, 14, 11, burrowerPal);
  p.line(28, cy - 8, 28, cy + 1, 1, burrowerPal.dark);
  p.line(34, cy - 10, 34, cy + 1, 1, burrowerPal.dark);
  p.line(40, cy - 8, 40, cy + 1, 1, burrowerPal.dark);
  // голова с пятаком
  p.blob(50, cy - 2, 8, 6, burrowerPal);
  p.r(56, cy, 4, 3, burrowerPal.dark);
  p.dot(52, cy - 4, INK);
  // лопаты-когти передних конечностей
  p.line(46, cy + 6, 58 + swipe, 54 - lift, 5, bonePal.base);
  p.poly([[58 + swipe, 54 - lift], [65 + swipe, 51 - lift], [65 + swipe, 58 - lift], [58 + swipe, 58 - lift]], bonePal.base);
  p.line(44, cy + 8, 54 + swipe, 57 - lift, 4, bonePal.dark);
  // холмик земли при появлении/прыжке
  if (mode === "spawn" || mode === "jump") {
    p.blob(36, 60, 20, 7, dirtPal);
    p.dot(28, 58, dirtPal.light);
    p.dot(44, 56, dirtPal.light);
  }
  if (mode === "jump" && frame === 1) {
    p.dot(20, 62, dirtPal.light);
    p.dot(52, 62, dirtPal.light);
    p.dot(26, 60, dirtPal.light);
  }
};

/* ============================== 10. СБОРЩИК ============================== */
const collectorPal: Pal = { ink: INK, base: "#4e5a66", light: "#71808f", dark: "#323c44" };
const sackPal: Pal = { ink: INK, base: "#7a6248", light: "#9c8260", dark: "#4e3e2a" };
const goldPal: Pal = { ink: INK, base: "#d8b45a", light: "#f0d488", dark: "#a8842e" };

const collectorDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 59;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const step = mode === "walk" ? [0, 2, 0, -2][frame] : 0;
  const grab = mode === "attack" ? [0, 5, 2][frame] : 0;

  p.shadow(34, gy + 2, 17, 4);
  // ноги
  p.r(26 + step, 48 + bob, 5, 10, collectorPal.dark);
  p.r(36 - step, 48 + bob, 5, 10, collectorPal.dark);
  // мешок с награбленным на спине
  p.blob(18, 30 + bob, 9, 10, sackPal);
  p.line(14, 22 + bob, 22, 22 + bob, 2, sackPal.dark);
  p.dot(16, 28 + bob, goldPal.base);
  p.dot(20, 32 + bob, goldPal.base);
  p.dot(15, 34 + bob, goldPal.light);
  // сутулый корпус
  p.blob(30, 36 + bob, 11, 12, collectorPal);
  // 5 тонких рук веером
  const angles = mode === "attack" ? [-18, -9, 0, 9, 18] : [-55, -28, 0, 28, 55];
  for (let i = 0; i < 5; i++) {
    const a = (angles[i] * Math.PI) / 180;
    const len = 12 + (i % 2) * 4 + grab;
    const wave = mode === "walk" ? Math.sin(frame * 1.6 + i) * 2 : Math.sin(frame * 1.2 + i * 1.3) * 1.5;
    const ex = 36 + Math.cos(a) * len;
    const ey = 32 + bob + Math.sin(a) * len + wave;
    p.line(36, 32 + bob, ex, ey, 2, collectorPal.base);
    p.dot(ex, ey, collectorPal.light);
    p.dot(ex + 1, ey - 1, collectorPal.light);
    p.dot(ex + 1, ey + 1, collectorPal.light);
  }
  // голова, жадно оглядывается
  p.blob(40, 22 + bob, 7, 6, collectorPal);
  p.dot(44, 21 + bob, INK);
  p.r(43, 25 + bob, 4, 1, INK);
};

/* ============================== 11. ОСА ============================== */
const waspPal: Pal = { ink: INK, base: "#c9a83c", light: "#e8cd6a", dark: "#8a6f22" };
const wingPal: Pal = { ink: INK, base: "#d8d4c8", light: "#f2efe4", dark: "#a8a494" };

const waspDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 55;
  const flap = frame % 2 === 1;
  const wingY = mode === "attack" ? 30 : flap ? 26 : 19;
  const bob = mode === "attack" ? [0, 2, 1][frame] : flap ? -1 : 0;
  const lunge = mode === "attack" ? [0, 4, 2][frame] : 0;

  // тень под осой меньше самой осы
  p.shadow(32, gy + 2, 9, 2.5, 0.35);
  // крылья в двух фазах взмаха
  p.e(30 + lunge, wingY, 12, 4, INK);
  p.e(30 + lunge, wingY, 11, 3, wingPal.base);
  p.e(24 + lunge, wingY - 2, 8, 3, INK);
  p.e(24 + lunge, wingY - 2, 7, 2, wingPal.light);
  // жало
  p.poly([[18 + lunge, 34 + bob], [9 + lunge, 32 + bob], [9 + lunge, 36 + bob]], waspPal.dark);
  // вытянутое тело с полосами
  p.blob(32 + lunge, 34 + bob, 14, 6, waspPal);
  p.r(26 + lunge, 30 + bob, 3, 8, waspPal.dark);
  p.r(32 + lunge, 29 + bob, 3, 10, waspPal.dark);
  p.r(38 + lunge, 30 + bob, 3, 8, waspPal.dark);
  // голова
  p.blob(48 + lunge, 32 + bob, 6, 5, waspPal);
  p.e(50 + lunge, 31 + bob, 2, 2, INK);
  p.dot(50 + lunge, 30 + bob, wingPal.light);
  p.line(50 + lunge, 28 + bob, 54 + lunge, 24 + bob, 1, waspPal.dark);
  p.line(52 + lunge, 28 + bob, 58 + lunge, 26 + bob, 1, waspPal.dark);
  // ножки болтаются
  p.line(28 + lunge, 40 + bob, 26 + lunge, 46 + bob, 1, waspPal.dark);
  p.line(34 + lunge, 40 + bob, 34 + lunge, 46 + bob, 1, waspPal.dark);
  p.line(40 + lunge, 40 + bob, 42 + lunge, 46 + bob, 1, waspPal.dark);
};

/* ============================== 12. РЕЗОНАТОР ============================== */
const crystalPal: Pal = { ink: INK, base: "#5a7a8a", light: "#86a8b8", dark: "#3a5566" };

const resonatorDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 55;
  const bob = mode === "walk" ? (frame % 2 === 1 ? -1 : 0) : mode === "idle" ? (frame === 1 ? -1 : 0) : 0;
  const pulse = mode === "attack" ? [0, 1, 0][frame] : 0;

  p.shadow(30, gy + 2, 15, 3.5);
  // кристаллические ножки-шипы
  p.line(24, 46 + bob, 22, 54 + bob, 2, crystalPal.dark);
  p.line(32, 46 + bob, 32, 54 + bob, 2, crystalPal.dark);
  p.line(40, 46 + bob, 42, 54 + bob, 2, crystalPal.dark);
  // гранёный корпус
  p.poly([[17, 26 + bob], [30, 16 + bob - pulse], [43, 26 + bob], [43, 42 + bob], [30, 50 + bob], [17, 42 + bob]], INK);
  p.poly([[18, 26 + bob], [30, 18 + bob - pulse], [42, 26 + bob], [42, 42 + bob], [30, 48 + bob], [18, 42 + bob]], crystalPal.base);
  p.poly([[18, 26 + bob], [30, 18 + bob - pulse], [42, 26 + bob], [30, 34 + bob]], crystalPal.light);
  p.poly([[18, 42 + bob], [30, 48 + bob], [42, 42 + bob], [30, 34 + bob]], crystalPal.dark);
  p.dot(26, 24 + bob, crystalPal.light);
  // рупор-устье
  p.poly([[42, 28 + bob], [54, 24 + bob], [54, 36 + bob], [42, 34 + bob]], crystalPal.dark);
  p.e(54, 30 + bob, 3, 5, INK);
  p.e(54, 30 + bob, 1.5, 3, "#14202a");
  // кольца звука при атаке
  if (mode === "attack") {
    const r1 = 6 + frame * 5;
    const r2 = 12 + frame * 5;
    p.ring(58, 30 + bob, r1, r1 * 0.8, crystalPal.light, 0.9 - frame * 0.2);
    p.ring(58, 30 + bob, r2, r2 * 0.8, crystalPal.light, 0.6 - frame * 0.15);
  }
};

/* ============================== 13. ЗМЕЯ ============================== */
const serpentPal: Pal = { ink: INK, base: "#5f6e4a", light: "#85966a", dark: "#3d4830" };
const hoodPal: Pal = { ink: INK, base: "#7a4a3a", light: "#a06a52", dark: "#4e2e24" };

const serpentDraw = (p: Painter, mode: Mode, frame: number) => {
  const gy = 59;
  const phase = mode === "walk" ? frame * (Math.PI / 2) : mode === "idle" ? frame * 0.5 : 0;
  const rear = mode === "attack" ? [0, 7, 3][frame] : 0;

  p.shadow(34, gy + 2, 18, 4, 0.4);
  // S-волна тела: 8 сегментов, хвост → голова
  for (let i = 0; i < 8; i++) {
    const t = i / 7;
    const x = 12 + t * 42;
    const y = 44 + Math.sin(t * 4.2 - phase) * 7;
    const r = 2.5 + t * 4;
    p.blob(x, y, r, r * 0.9, serpentPal);
  }
  const hy = 44 + Math.sin(4.2 - phase) * 7 - rear;
  // капюшон-грива
  p.poly([[48, hy - 9], [41, hy - 3], [41, hy + 6], [48, hy + 9]], hoodPal.base);
  p.poly([[48, hy - 9], [44, hy - 2], [44, hy + 5], [48, hy + 9]], hoodPal.light);
  p.poly([[45, hy - 11], [48, hy - 9], [46, hy - 6]], hoodPal.dark);
  p.poly([[43, hy - 8], [45, hy - 6], [43, hy - 3]], hoodPal.dark);
  // змеиная голова
  p.blob(56, hy, 7, 5.5, serpentPal);
  p.dot(58, hy - 2, INK);
  if (mode === "attack" && frame === 1) p.r(60, hy + 1, 4, 2, INK);
  else p.r(60, hy + 2, 3, 1, INK);
  // раздвоенное жало языка
  if (mode === "attack" && frame === 1) {
    p.line(64, hy + 2, 67, hy + 1, 1, "#a34a3a");
    p.line(64, hy + 2, 67, hy + 3, 1, "#a34a3a");
  }
};

/* ============================== СБОРКА ============================== */

export const ENEMIES: EnemyDef[] = [
  {
    id: "zombie",
    name: "Роевой",
    epithet: "сутулый труп, тянет руки",
    role: "crowd",
    roleLabel: "Толпа",
    tier: "common",
    size: 64,
    desc: "Медленная толпа. Сутулая фигура в рваной одежде ползёт на игрока, руки вытянуты вперёд. Дешёвый и многочисленный — давит числом, а не силой.",
    stats: { hp: 3, dmg: 3, spd: 2, threat: 2 },
    palette: [
      { name: "кожа", hex: "#7d8260" },
      { name: "лохмотья", hex: "#5d4a38" },
      { name: "блик", hex: "#a3a87e" },
      { name: "тень", hex: "#565b3f" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: zombieDraw,
  },
  {
    id: "shield",
    name: "Щитоносец",
    epithet: "ходячий бастион",
    role: "bastion",
    roleLabel: "Бастион",
    tier: "common",
    size: 72,
    desc: "Широкий корпус скрыт за баклером до половины тела, из-под шлема видна лишь прорезь. Медленно идёт в лобовую и таранит щитом — обходить с фланга.",
    stats: { hp: 6, dmg: 4, spd: 2, threat: 4 },
    palette: [
      { name: "сталь", hex: "#6b7280" },
      { name: "кожа", hex: "#5a4632" },
      { name: "блик", hex: "#9aa3ad" },
      { name: "тень", hex: "#454b54" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: shieldDraw,
  },
  {
    id: "spitter",
    name: "Плевун",
    epithet: "глотка-жерло",
    role: "ranged",
    roleLabel: "Стрелок",
    tier: "common",
    size: 64,
    desc: "Комкообразное тело с раскрытой глоткой-жерлом. Держит дистанцию и плюётся сгустками слизи. Перед выстрелом откидывает голову назад — это телеграф.",
    stats: { hp: 3, dmg: 5, spd: 2, threat: 4 },
    palette: [
      { name: "плоть", hex: "#7a5c6e" },
      { name: "слизь", hex: "#a8b06a" },
      { name: "жерло", hex: "#2a1a22" },
      { name: "блик", hex: "#9c7d92" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: spitterDraw,
  },
  {
    id: "toxic",
    name: "Токсик",
    epithet: "раздутый пузырь слизи",
    role: "explosive",
    roleLabel: "Подрыв",
    tier: "common",
    size: 68,
    desc: "Живот надут пузырями едкой слизи, ноги утолщены от веса. При атаке пузырь надувается до предела — после смерти лопается и оставляет лужу кислоты.",
    stats: { hp: 5, dmg: 4, spd: 2, threat: 4 },
    palette: [
      { name: "слизь", hex: "#8f8f4e" },
      { name: "пузыри", hex: "#c9d18a" },
      { name: "блик", hex: "#b5b56e" },
      { name: "тень", hex: "#5f5f30" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: toxicDraw,
  },
  {
    id: "tank",
    name: "Таран",
    epithet: "гора мышц",
    role: "bastion",
    roleLabel: "Бастион",
    tier: "common",
    size: 80,
    desc: "Гора мышц на коротких ногах, кулаки с костяными шипами. Поступь медленная и тяжёлая — земля дрожит. Удар кулаком с размаха ломает строй.",
    stats: { hp: 8, dmg: 6, spd: 1, threat: 6 },
    palette: [
      { name: "мышцы", hex: "#8a4a3a" },
      { name: "кость", hex: "#cfc4a5" },
      { name: "блик", hex: "#b06a52" },
      { name: "тень", hex: "#5c2e24" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: tankDraw,
  },
  {
    id: "buffer",
    name: "Ковёр",
    epithet: "ткацкий монстр",
    role: "support",
    roleLabel: "Поддержка",
    tier: "common",
    size: 68,
    desc: "Жвалы-клешни и тело из лохмотьев ткани. Выбрасывает нити-лапти, которые баффают союзников рядом: быстрее, злее, живучее. Убивать первым.",
    stats: { hp: 4, dmg: 3, spd: 3, threat: 5 },
    palette: [
      { name: "ткань", hex: "#5c5468" },
      { name: "нити", hex: "#b8a888" },
      { name: "блик", hex: "#7d7490" },
      { name: "тень", hex: "#3a3444" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: bufferDraw,
  },
  {
    id: "bomber",
    name: "Бомбер",
    epithet: "живая бомба",
    role: "explosive",
    roleLabel: "Подрыв",
    tier: "common",
    size: 60,
    desc: "Сферическое тело на коротких лапках, фитиль-антенна на макушке искрит. Приближается и приседает для самоподрыва — держите дистанцию, пока горит фитиль.",
    stats: { hp: 3, dmg: 7, spd: 3, threat: 5 },
    palette: [
      { name: "тело", hex: "#a34a2e" },
      { name: "искра", hex: "#e8c860" },
      { name: "блик", hex: "#cf7048" },
      { name: "тень", hex: "#6e2f1c" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: bomberDraw,
  },
  {
    id: "sprinter",
    name: "Спринтер",
    epithet: "хищник-таран",
    role: "hunter",
    roleLabel: "Охотник",
    tier: "common",
    size: 64,
    desc: "Наклонённый вперёд корпус, длинные задние ноги, когти. Рывок с прогибом спины — четыре разных кадра бега, ни одного дубля. Следите за приседом перед броском.",
    stats: { hp: 3, dmg: 5, spd: 8, threat: 5 },
    palette: [
      { name: "шкура", hex: "#6e5a44" },
      { name: "когти", hex: "#cfc4a5" },
      { name: "блик", hex: "#94805f" },
      { name: "тень", hex: "#463a2a" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: sprinterDraw,
  },
  {
    id: "burrower",
    name: "Рыхлитель",
    epithet: "подземный землекоп",
    role: "hunter",
    roleLabel: "Охотник",
    tier: "common",
    size: 72,
    desc: "Когтистые лопаты вместо передних конечностей, панцирь-сегменты сверху, пригнутая стойка. Выпрыгивает из земли из-под ног — холмик выдаёт его заранее.",
    stats: { hp: 5, dmg: 5, spd: 4, threat: 5 },
    palette: [
      { name: "панцирь", hex: "#5f5648" },
      { name: "земля", hex: "#4a3a28" },
      { name: "когти", hex: "#cfc4a5" },
      { name: "блик", hex: "#837a68" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(["spawn", 2], ["idle", 2], ["walk", 4], ["jump", 2], ["attack", 3]),
    draw: burrowerDraw,
  },
  {
    id: "collector",
    name: "Сборщик",
    epithet: "многорукий вор",
    role: "support",
    roleLabel: "Поддержка",
    tier: "common",
    size: 68,
    desc: "Пять тонких рук веером, мешок с награбленным на спине. Жадно оглядывается и тащит добычу к себе в нору. Если сбежит — унесёт часть лута уровня.",
    stats: { hp: 4, dmg: 3, spd: 4, threat: 4 },
    palette: [
      { name: "тело", hex: "#4e5a66" },
      { name: "мешок", hex: "#7a6248" },
      { name: "золото", hex: "#d8b45a" },
      { name: "блик", hex: "#71808f" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: collectorDraw,
  },
  {
    id: "wasp",
    name: "Оса",
    epithet: "жало в полёте",
    role: "hunter",
    roleLabel: "Охотник",
    tier: "common",
    size: 64,
    desc: "Летает над землёй — тень под ней заметно меньше самой осы. Крылья в двух фазах взмаха, тело вытянуто, жало сзади. Пикирует сверху, игнорируя препятствия.",
    stats: { hp: 2, dmg: 4, spd: 7, threat: 4 },
    palette: [
      { name: "хитин", hex: "#c9a83c" },
      { name: "крылья", hex: "#d8d4c8" },
      { name: "блик", hex: "#e8cd6a" },
      { name: "тень", hex: "#8a6f22" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: waspDraw,
  },
  {
    id: "resonator",
    name: "Резонатор",
    epithet: "живой кристалл",
    role: "ranged",
    roleLabel: "Стрелок",
    tier: "common",
    size: 64,
    desc: "Гранёный корпус с рупором-устьем. При атаке пульсирует кольцами звука, которые проходят сквозь укрытия. Держитесь вне радиуса колец.",
    stats: { hp: 4, dmg: 6, spd: 2, threat: 6 },
    palette: [
      { name: "кристалл", hex: "#5a7a8a" },
      { name: "грань", hex: "#86a8b8" },
      { name: "рупор", hex: "#3a5566" },
      { name: "тень", hex: "#14202a" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: resonatorDraw,
  },
  {
    id: "serpentine",
    name: "Змея",
    epithet: "S-волна",
    role: "hunter",
    roleLabel: "Охотник",
    tier: "common",
    size: 68,
    desc: "Безногие: извивающееся тело идёт S-волной, четыре разных фазы ползучего цикла. Голова с открытым капюшоном-гривой, при атаке вздымается и показывает жало языка.",
    stats: { hp: 4, dmg: 4, spd: 6, threat: 5 },
    palette: [
      { name: "чешуя", hex: "#5f6e4a" },
      { name: "капюшон", hex: "#7a4a3a" },
      { name: "блик", hex: "#85966a" },
      { name: "тень", hex: "#3d4830" },
      { name: "ink", hex: "#0e1016" },
    ],
    frames: sheet(...STD),
    draw: serpentDraw,
  },
];
