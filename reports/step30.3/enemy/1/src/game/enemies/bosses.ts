import type { Drawing, Part, Shapes } from '../../engine/pixel';
import { arm, bag, IDLE_LABELS, leg, type EnemyDef } from './helpers';

/** Шипы-радиусы вокруг точки (треугольники). */
function spikes(s: Shapes, cx: number, cy: number, r0: number, r1: number, n: number, m: string, rot = 0): Part[] {
  const out: Part[] = [];
  for (let k = 0; k < n; k++) {
    const a = rot + (k * Math.PI * 2) / n, w = 0.26;
    const pts = [
      [cx + Math.cos(a - w) * r0, cy + Math.sin(a - w) * r0],
      [cx + Math.cos(a) * r1, cy + Math.sin(a) * r1],
      [cx + Math.cos(a + w) * r0, cy + Math.sin(a + w) * r0],
    ];
    out.push(s.P(s.Pg(pts), m));
  }
  return out;
}

/** Телеграф: кольцо на земле, предупреждает о зоне удара. */
function telegraph(s: Shapes, r: number): Part[] {
  return r > 0 ? [s.P(s.ring(32, 58, r, r * 0.3, 1.6), 'eye')] : [];
}

/* ---------- Б1. КОСТОЛОМ ---------- */
interface BonP { bob: number; lean: number; shrug: number; armUp: number; fwd: number; shards: boolean; ring: number }
function bonebreaker(s: Shapes, o: BonP): Drawing {
  const g = bag(s);
  const { bob: b, lean, shrug, armUp, fwd, shards, ring } = o;
  const sp = 1 + (lean < 0 ? -lean * 0.15 : 0);
  const hy = 14 + b - lean * 1.5;
  g.all(leg(s, 26, 48 + b, 22 - fwd * 0.2, 58, -1, 'bone', 3.2));
  g.add(s.E(22 - fwd * 0.2, 58.5, 5, 2), 'stone');
  g.all(leg(s, 38, 48 + b, 42 + fwd * 0.1, 58, 1, 'bone', 3.4));
  g.add(s.E(42 + fwd * 0.1, 58.5, 5, 2), 'stone');
  g.add(s.B(32, 46 + b, 9, 4, 2), 'wax');
  g.add(s.E(32, 30 + b - lean, 9, 11), 'dark');
  g.all(s.limb([[32, 44 + b, 2.2], [32, 34 + b - lean, 2.4], [32, 24 + b - lean * 1.5, 2.6]], 'bone'));
  for (let k = 0; k < 4; k++) {
    const y = 26 + k * 5 + b - lean;
    g.all(s.limb([[32, y, 1.2], [32 - 10 * sp, y + 2, 1.2]], 'bone'));
    g.all(s.limb([[32, y, 1.2], [32 + 10 * sp, y + 2, 1.2]], 'bone'));
  }
  g.add(s.E(32, hy, 7, 7.5), 'bone');
  g.add(s.E(29, hy - 1, 1.8, 2.2), 'dark');
  g.add(s.E(35, hy - 1, 1.8, 2.2), 'dark');
  g.add(s.E(29, hy - 1, 0.8, 0.8), 'eye');
  g.add(s.B(32, hy + 8, 5, 2, 1), 'bone');
  // жернова-плечи
  const shY = 28 + shrug + b;
  g.add(s.E(14, shY, 9, 9), 'stone');
  g.add(s.ring(14, shY, 9, 9, 1.6), 'bone');
  g.all(spikes(s, 14, shY, 8, 14, 6, 'bone', shrug * 0.1));
  g.add(s.E(50, shY, 9, 9), 'stone');
  g.add(s.ring(50, shY, 9, 9, 1.6), 'bone');
  g.all(spikes(s, 50, shY, 8, 14, 6, 'bone', shrug * 0.1 + 0.3));
  // руки-кувалды
  const lx = 12 - fwd * 0.4, rx = 52 + fwd * 0.6, fy = 40 + b - armUp;
  g.all(arm(s, 14, shY, lx, fy, -1, 'bone', 3));
  g.add(s.E(lx, fy, 5.5, 5), 'stone');
  g.all(arm(s, 50, shY, rx, fy, 1, 'bone', 3));
  g.add(s.E(rx, fy, 5.5, 5), 'stone');
  if (shards) g.all(spikes(s, 32, 36 + b, 24, 33, 8, 'bone', 0.2));
  g.all(telegraph(s, ring));
  return { parts: g.parts, shadow: s.E(32, 58, 28, 4) };
}

/* ---------- Б2. ПЛЕВУНЬЯ-МАТКА ---------- */
interface QuP { bob: number; sac: number; mouth: number; spawn: number; globs: number; ring: number }
function queen(s: Shapes, o: QuP): Drawing {
  const g = bag(s);
  const { bob: b, sac, mouth, spawn, globs, ring } = o;
  g.all(s.limb([[18, 50 + b, 3.2], [12, 55, 2.6], [10, 58, 2]], 'flesh'));
  g.all(s.limb([[24, 52 + b, 3], [20, 57, 2.4], [18, 59, 2]], 'flesh'));
  g.all(s.limb([[46, 50 + b, 3.2], [52, 55, 2.6], [54, 58, 2]], 'flesh'));
  g.all(s.limb([[40, 52 + b, 3], [44, 57, 2.4], [46, 59, 2]], 'flesh'));
  g.add(s.E(32, 38 + b, 20 + sac * 0.5, 16 + sac * 0.4), 'flesh');
  g.all(s.limb([[14, 36 + b, 0.8], [22, 44 + b, 0.8], [32, 36 + b, 0.8], [42, 46 + b, 0.8], [50, 38 + b, 0.8]], 'dark'));
  g.add(s.E(20, 46 + b, 2, 2), 'coral');
  g.add(s.E(44, 48 + b, 2.4, 2.4), 'coral');
  g.add(s.E(38, 30 + b, 1.6, 1.6), 'wax');
  g.all(s.limb([[32, 30 + b, 6], [32, 24 + b, 7]], 'flesh'));
  g.add(s.E(32, 20 + b, 9 + mouth, 7 + mouth * 0.6), 'coral');
  g.add(s.E(32, 19 + b, 6 + mouth * 0.6, 4 + mouth * 0.5), 'dark');
  g.add(s.Pg([[25, 20 + b], [27, 25 + b], [30, 21 + b]]), 'bone');
  g.add(s.Pg([[34, 21 + b], [37, 25 + b], [39, 20 + b]]), 'bone');
  const sp = [[8, 36 + b], [56, 34 + b], [52, 54 + b]];
  for (let k = 0; k < spawn; k++) {
    const [x, y] = sp[k];
    g.add(s.E(x, y, 3.4, 3.4), 'slime');
    g.add(s.E(x + 1, y - 1, 0.8, 0.8), 'eye');
  }
  const gl = [[12, 10], [52, 10], [32, 3], [20, 16], [44, 16]];
  for (let k = 0; k < globs; k++) {
    const [x, y] = gl[k];
    g.add(s.E(x, y, 1.8, 1.8), 'slime');
  }
  g.all(telegraph(s, ring));
  return { parts: g.parts, shadow: s.E(32, 59, 26, 4) };
}

/* ---------- Б3. ПОДРЫВНИК ---------- */
interface BBP { bob: number; flame: number; swell: number; mat: string; barrels: number; blast: number; ring: number }
function bombBoss(s: Shapes, o: BBP): Drawing {
  const g = bag(s);
  const { bob: b, flame, swell, mat, barrels, blast, ring } = o;
  g.all(s.limb([[24, 50 + b, 4.5], [22, 55, 4], [22, 58, 3.8]], 'dark'));
  g.all(s.limb([[40, 50 + b, 4.5], [42, 55, 4], [42, 58, 3.8]], 'dark'));
  g.all(s.limb([[12, 36 + b, 3.4], [8, 44 + b, 3], [10, 52 + b, 2.6]], mat));
  g.add(s.E(10, 52 + b, 4, 3.5), 'stone');
  g.add(s.E(32, 36 + b, 22 + swell, 20 + swell), mat);
  const bl = [[20, 30], [38, 24], [46, 40], [22, 46], [34, 50], [16, 40], [44, 20]];
  bl.forEach(([x, y], k) => g.add(s.E(x, y + b, 4 + (k % 2) * 1.2, 4), 'sinew'));
  g.add(s.E(32, 30 + b, 5, 4.5), 'eye');
  g.add(s.E(33, 31 + b, 1.6, 1.8), 'dark');
  g.add(s.B(32, 44 + b, 6, 1.2, 0.6), 'dark');
  g.all(s.limb([[32, 17 + b, 1.6], [38, 11 + b, 1.4], [44, 8 + b, 1.2], [50, 12 + b, 1.1]], 'rag'));
  const fr = 2 + flame * 0.8;
  g.add(s.Pg([[46, 8 + b], [48, -2 + b], [52, 4 + b]]), 'coral');
  g.add(s.E(51, 6 + b, fr, fr), 'ember');
  g.add(s.E(52, 4 + b, fr * 0.5, fr * 0.5), 'coral');
  g.all(spikes(s, 32, 40 + b, 24, 24 + blast * 6, 12, 'ember'));
  const bp = [[12, 6], [32, 0], [52, 6]];
  for (let k = 0; k < barrels; k++) {
    const [x, y] = bp[k];
    g.add(s.E(x, y + b, 3, 2.4), 'rag');
    g.add(s.ring(x, y + b, 3, 2.4, 0.8), 'bone');
  }
  g.all(telegraph(s, ring));
  return { parts: g.parts, shadow: s.E(32, 58, 26, 4) };
}

/* ---------- Б4. КОЛОСС ---------- */
interface ColP { b: number; cr: number; pestUp: number; pestX: number; ring: number; dx: number }
function colossus(s: Shapes, o: ColP): Drawing {
  const g = bag(s);
  const { b, cr, pestUp, pestX, ring, dx } = o;
  const X = (x: number) => x + dx;
  g.add(s.B(X(22), 52 + b - cr, 6, 7, 2), 'stone');
  g.add(s.B(X(42), 52 + b - cr, 6, 7, 2), 'stone');
  g.add(s.B(X(22), 58.5, 7, 2, 1), 'dark');
  g.add(s.B(X(42), 58.5, 7, 2, 1), 'dark');
  g.add(s.B(X(32), 34 + b - cr, 22, 18, 6), 'stone');
  g.all(s.limb([[X(20), 28 + b, 0.9], [X(26), 36 + b, 0.9], [X(30), 30 + b, 0.8], [X(38), 44 + b, 0.9]], 'dark'));
  g.add(s.E(X(20), 40 + b, 4, 3), 'moss');
  g.add(s.E(X(44), 30 + b, 3, 2.5), 'moss');
  g.add(s.E(X(32), 14 + b - cr, 8, 7), 'stone');
  g.add(s.B(X(32), 14 + b - cr, 5, 1, 0.5), 'eye');
  g.add(s.E(X(14), 28 + b - cr, 8, 8), 'stone');
  g.add(s.E(X(50), 28 + b - cr, 8, 8), 'stone');
  g.all(s.limb([[X(14), 28 + b - cr, 4.5], [X(8), 40 + b, 4.2], [X(12), 50 + b, 4.4]], 'stone'));
  g.add(s.E(X(12), 53 + b, 6, 5), 'stone');
  const px = X(50) + pestX, py = 44 + b - pestUp;
  g.all(s.limb([[X(50), 28 + b - cr, 4.5], [X(50) + pestX * 0.5 + 4, (28 + b + py) / 2, 4], [px, py, 4]], 'stone'));
  g.add(s.E(px, py, 7, 5), 'stone');
  g.add(s.ring(px, py, 7, 5, 1.4), 'dark');
  g.all(telegraph(s, ring));
  return { parts: g.parts, shadow: s.E(X(32), 59, 28, 4) };
}

/* ---------- Б5. ТКАЧ-МАТРИАРХ (уникальный, роль «Ковёр») ---------- */
interface MaP { b: number; lift: number; spin: number; webs: number; cocoons: number; ring: number }
function matriarch(s: Shapes, o: MaP): Drawing {
  const g = bag(s);
  const { b, lift, spin, webs, cocoons, ring } = o;
  g.all(s.limb([[28, 46 + b, 2], [14, 42 - lift * 0.5, 1.6], [8, 58, 1.1]], 'dark'));
  g.all(s.limb([[38, 46 + b, 2], [54, 42 - lift * 0.5, 1.6], [58, 58, 1.1]], 'dark'));
  g.all(s.limb([[28, 40 + b, 2], [14, 24 - lift, 1.6], [4, 46 + b, 1.1]], 'chitin'));
  g.all(s.limb([[38, 40 + b, 2], [52, 24 - lift, 1.6], [60, 46 + b, 1.1]], 'chitin'));
  for (let k = 0; k < webs; k++) {
    const pts = [[2, 60], [16, 60], [32, 62], [48, 60], [62, 60]];
    const [x, y] = pts[k];
    g.all(s.limb([[40 + spin, 52 + b, 0.8], [x, y, 0.6]], 'wax'));
  }
  g.add(s.E(40 + spin, 46 + b, 18, 15), 'rag');
  g.all(s.limb([[30 + spin, 36 + b, 1], [38 + spin, 44 + b, 1], [46 + spin, 36 + b, 1]], 'wax'));
  g.all(s.limb([[30 + spin, 52 + b, 1], [42 + spin, 56 + b, 1]], 'wax'));
  g.add(s.Pg([[26 + spin, 54 + b], [30 + spin, 64], [36 + spin, 56 + b], [40 + spin, 62], [44 + spin, 52 + b]]), 'rag');
  g.add(s.E(20, 40 + b, 9, 8), 'chitin');
  g.add(s.E(12, 34 + b, 6, 6), 'chitin');
  g.add(s.Pg([[8, 28 + b], [10, 22 + b], [12, 27 + b], [14, 21 + b], [16, 28 + b]]), 'bone');
  g.add(s.E(9, 33 + b, 1, 1), 'eye');
  g.add(s.E(13, 31 + b, 1, 1), 'eye');
  g.add(s.E(15, 35 + b, 1, 1), 'eye');
  g.all(s.limb([[10, 40 + b, 2.2], [4, 44 + b, 1.8], [1, 47 + b, 1.2]], 'bone'));
  g.all(s.limb([[12, 40 + b, 2], [9, 46 + b, 1.6], [9, 50 + b, 1]], 'bone'));
  const cp = [[52, 56], [60, 34], [26, 60]];
  for (let k = 0; k < cocoons; k++) {
    const [x, y] = cp[k];
    g.add(s.E(x, y + b, 4, 5), 'wax');
    g.add(s.ring(x, y + b, 4, 5, 1.2), 'rag');
  }
  g.all(telegraph(s, ring));
  return { parts: g.parts, shadow: s.E(32, 59, 28, 4) };
}

const BOSS_IDLE = IDLE_LABELS;

export const BOSSES: EnemyDef[] = [
  {
    id: 'bonebreaker',
    name: 'Костолом',
    role: 'Б1 · ходячий остов',
    kind: 'boss',
    size: 128,
    blurb: 'Остов из костей и шипов с плечами-жерновами. Удар жерновом и костяной шквал.',
    anims: [
      { key: 'idle', label: 'Покой', labels: BOSS_IDLE, draw: (s, i) => bonebreaker(s, { bob: i, lean: 0, shrug: 0, armUp: 0, fwd: 0, shards: false, ring: 0 }) },
      {
        key: 'atk1t',
        label: 'Атака 1 · жернова — телеграф',
        labels: ['поднимает кувалды', 'плечи вздыблены'],
        draw: (s, i) =>
          i === 0
            ? bonebreaker(s, { bob: 0, lean: 0, shrug: 4, armUp: 16, fwd: 0, shards: false, ring: 14 })
            : bonebreaker(s, { bob: 1, lean: 1, shrug: 8, armUp: 24, fwd: 0, shards: false, ring: 20 }),
      },
      {
        key: 'atk1',
        label: 'Атака 1 · жернова — удар',
        labels: ['удар по земле', 'отдача'],
        draw: (s, i) =>
          i === 0
            ? bonebreaker(s, { bob: 2, lean: 3, shrug: 0, armUp: -10, fwd: 10, shards: false, ring: 14 })
            : bonebreaker(s, { bob: 1, lean: 2, shrug: 2, armUp: -4, fwd: 4, shards: false, ring: 24 }),
      },
      {
        key: 'atk2t',
        label: 'Атака 2 · шквал — телеграф',
        labels: ['грудь раскрыта', 'кости дрожат'],
        draw: (s, i) =>
          i === 0
            ? bonebreaker(s, { bob: 0, lean: -3, shrug: 0, armUp: 0, fwd: -2, shards: false, ring: 0 })
            : bonebreaker(s, { bob: 1, lean: -4, shrug: 1, armUp: 2, fwd: -3, shards: false, ring: 0 }),
      },
      {
        key: 'atk2',
        label: 'Атака 2 · шквал — выброс',
        labels: ['осколки летят', 'осколки в полёте'],
        draw: (s, i) =>
          i === 0
            ? bonebreaker(s, { bob: 0, lean: 4, shrug: 0, armUp: 0, fwd: 0, shards: true, ring: 0 })
            : bonebreaker(s, { bob: 0, lean: 2, shrug: 0, armUp: 4, fwd: 4, shards: true, ring: 0 }),
      },
    ],
  },
  {
    id: 'queen',
    name: 'Плевунья-матка',
    role: 'Б2 · распухшая глотка-улей',
    kind: 'boss',
    size: 128,
    blurb: 'Распухшая глотка-улей. Выводит малых плевунов и выстреливает залпом слизи.',
    anims: [
      { key: 'idle', label: 'Покой', labels: BOSS_IDLE, draw: (s, i) => queen(s, { bob: i, sac: i, mouth: 0.5, spawn: 0, globs: 0, ring: 0 }) },
      {
        key: 'atk1t',
        label: 'Атака 1 · выводок — телеграф',
        labels: ['набухание', 'раздутие'],
        draw: (s, i) =>
          i === 0
            ? queen(s, { bob: 0, sac: 2, mouth: 0.5, spawn: 0, globs: 0, ring: 16 })
            : queen(s, { bob: 1, sac: 4, mouth: 1, spawn: 0, globs: 0, ring: 22 }),
      },
      {
        key: 'atk1',
        label: 'Атака 1 · выводок — роды',
        labels: ['малые плевуны выходят', 'выводок вышел'],
        draw: (s, i) =>
          i === 0
            ? queen(s, { bob: 0, sac: 1, mouth: 0, spawn: 2, globs: 0, ring: 0 })
            : queen(s, { bob: 0, sac: 1, mouth: 0, spawn: 3, globs: 0, ring: 0 }),
      },
      {
        key: 'atk2t',
        label: 'Атака 2 · залп — телеграф',
        labels: ['глотка открыта', 'глотка раскрыта'],
        draw: (s, i) =>
          i === 0
            ? queen(s, { bob: 0, sac: 0, mouth: 2, spawn: 0, globs: 0, ring: 0 })
            : queen(s, { bob: 1, sac: 0, mouth: 4, spawn: 0, globs: 0, ring: 0 }),
      },
      {
        key: 'atk2',
        label: 'Атака 2 · залп — выстрел',
        labels: ['залп слизи', 'разлёт сгустков'],
        draw: (s, i) =>
          i === 0
            ? queen(s, { bob: 0, sac: 0, mouth: 1, spawn: 0, globs: 3, ring: 0 })
            : queen(s, { bob: 0, sac: 0, mouth: 0, spawn: 0, globs: 5, ring: 0 }),
      },
    ],
  },
  {
    id: 'bomber-boss',
    name: 'Подрывник',
    role: 'Б3 · бомбер-исполин',
    kind: 'boss',
    size: 128,
    blurb: 'Бомбер-исполин с нарывами-бочками по телу и фитилём в огне.',
    anims: [
      { key: 'idle', label: 'Покой', labels: BOSS_IDLE, draw: (s, i) => bombBoss(s, { bob: i, flame: i, swell: 0, mat: 'stone', barrels: 0, blast: 0, ring: 0 }) },
      {
        key: 'atk1t',
        label: 'Атака 1 · бочки — телеграф',
        labels: ['фитиль разгорается', 'тело раздувается'],
        draw: (s, i) =>
          i === 0
            ? bombBoss(s, { bob: 0, flame: 2, swell: 1, mat: 'stone', barrels: 0, blast: 0, ring: 16 })
            : bombBoss(s, { bob: 1, flame: 3, swell: 2, mat: 'stone', barrels: 0, blast: 0, ring: 22 }),
      },
      {
        key: 'atk1',
        label: 'Атака 1 · бочки — бросок',
        labels: ['две бочки в полёте', 'три бочки в полёте'],
        draw: (s, i) =>
          i === 0
            ? bombBoss(s, { bob: 0, flame: 1, swell: 0, mat: 'stone', barrels: 2, blast: 0, ring: 0 })
            : bombBoss(s, { bob: 1, flame: 1, swell: 0, mat: 'stone', barrels: 3, blast: 0, ring: 0 }),
      },
      {
        key: 'atk2t',
        label: 'Атака 2 · самоподрыв — телеграф',
        labels: ['краснеет · свод', 'краснеет · пик'],
        draw: (s, i) =>
          i === 0
            ? bombBoss(s, { bob: 0, flame: 2, swell: 3, mat: 'coral', barrels: 0, blast: 0, ring: 22 })
            : bombBoss(s, { bob: 1, flame: 3, swell: 5, mat: 'coral', barrels: 0, blast: 0, ring: 30 }),
      },
      {
        key: 'atk2',
        label: 'Атака 2 · самоподрыв — взрыв',
        labels: ['взрывная волна', 'затухание'],
        draw: (s, i) =>
          i === 0
            ? bombBoss(s, { bob: 0, flame: 0, swell: 4, mat: 'stone', barrels: 0, blast: 1, ring: 0 })
            : bombBoss(s, { bob: 0, flame: 0, swell: 2, mat: 'stone', barrels: 0, blast: 2, ring: 0 }),
      },
    ],
  },
  {
    id: 'colossus',
    name: 'Колосс',
    role: 'Б4 · танк-исполин',
    kind: 'boss',
    size: 128,
    blurb: 'Каменная броня и стволы рук-пестов. Бьёт по земле и таранит.',
    anims: [
      { key: 'idle', label: 'Покой', labels: BOSS_IDLE, draw: (s, i) => colossus(s, { b: i, cr: 0, pestUp: -2, pestX: 0, ring: 0, dx: 0 }) },
      {
        key: 'atk1t',
        label: 'Атака 1 · пест — телеграф',
        labels: ['пест поднят', 'пест над головой'],
        draw: (s, i) =>
          i === 0
            ? colossus(s, { b: 0, cr: 0, pestUp: 24, pestX: 2, ring: 16, dx: 0 })
            : colossus(s, { b: 0, cr: 0, pestUp: 30, pestX: 0, ring: 18, dx: 0 }),
      },
      {
        key: 'atk1',
        label: 'Атака 1 · пест — удар',
        labels: ['удар по земле', 'отдача'],
        draw: (s, i) =>
          i === 0
            ? colossus(s, { b: 3, cr: 2, pestUp: -10, pestX: 16, ring: 24, dx: 0 })
            : colossus(s, { b: 1, cr: 0, pestUp: -2, pestX: 22, ring: 30, dx: 0 }),
      },
      {
        key: 'atk2t',
        label: 'Атака 2 · таран — телеграф',
        labels: ['приседает', 'откидывается назад'],
        draw: (s, i) =>
          i === 0
            ? colossus(s, { b: 0, cr: 4, pestUp: -2, pestX: 0, ring: 0, dx: -2 })
            : colossus(s, { b: 1, cr: 7, pestUp: -2, pestX: 0, ring: 0, dx: -4 }),
      },
      {
        key: 'atk2',
        label: 'Атака 2 · таран — рывок',
        labels: ['рывок', 'удар о стену'],
        draw: (s, i) =>
          i === 0
            ? colossus(s, { b: 2, cr: 0, pestUp: -2, pestX: 0, ring: 0, dx: 8 })
            : colossus(s, { b: 0, cr: 0, pestUp: -2, pestX: 0, ring: 20, dx: 12 }),
      },
    ],
  },
  {
    id: 'weaver-matriarch',
    name: 'Ткач-Матриарх',
    role: 'Б5 · уникальный · роль «Ковёр»',
    kind: 'boss',
    size: 128,
    blurb: 'Исполинская ткачиха с мешком-брюхом и кокон-короной. Плетёт сети и сбрасывает коконы.',
    anims: [
      { key: 'idle', label: 'Покой', labels: BOSS_IDLE, draw: (s, i) => matriarch(s, { b: i, lift: 0, spin: i, webs: 0, cocoons: 0, ring: 0 }) },
      {
        key: 'atk1t',
        label: 'Атака 1 · сеть — телеграф',
        labels: ['ноги поднимаются', 'брюхо кружится'],
        draw: (s, i) =>
          i === 0
            ? matriarch(s, { b: 0, lift: 6, spin: 2, webs: 0, cocoons: 0, ring: 14 })
            : matriarch(s, { b: 1, lift: 8, spin: 4, webs: 0, cocoons: 0, ring: 20 }),
      },
      {
        key: 'atk1',
        label: 'Атака 1 · сеть — выброс',
        labels: ['три нити', 'пять нитей'],
        draw: (s, i) =>
          i === 0
            ? matriarch(s, { b: 0, lift: 0, spin: 0, webs: 3, cocoons: 0, ring: 0 })
            : matriarch(s, { b: 0, lift: 0, spin: 1, webs: 5, cocoons: 0, ring: 0 }),
      },
      {
        key: 'atk2t',
        label: 'Атака 2 · кокон — телеграф',
        labels: ['собирает кокон', 'кокон тяжелеет'],
        draw: (s, i) =>
          i === 0
            ? matriarch(s, { b: 0, lift: 3, spin: 0, webs: 0, cocoons: 0, ring: 0 })
            : matriarch(s, { b: 1, lift: 4, spin: 0, webs: 0, cocoons: 1, ring: 0 }),
      },
      {
        key: 'atk2',
        label: 'Атака 2 · кокон — сброс',
        labels: ['два кокона падают', 'три кокона падают'],
        draw: (s, i) =>
          i === 0
            ? matriarch(s, { b: 0, lift: 0, spin: 0, webs: 0, cocoons: 2, ring: 0 })
            : matriarch(s, { b: 0, lift: 0, spin: 0, webs: 0, cocoons: 3, ring: 0 }),
      },
    ],
  },
];
