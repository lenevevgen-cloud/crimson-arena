import type { Drawing, Part, SDF, Shapes } from '../../engine/pixel';
import { arm, bag, cyc, IDLE_LABELS, leg, WALK_LABELS, type AnimDef, type EnemyDef } from './helpers';

/* ---------- 1. РОЕВОЙ (zombie) 64 ---------- */
interface ZP { bob: number; sw: number; arm: number; jaw: number; lunge: number }
function zombie(s: Shapes, o: ZP): Drawing {
  const g = bag(s);
  const { bob: b, sw, arm: ar, jaw, lunge: L } = o;
  g.all(s.limb([[34 + L, 30 + b, 2.4], [44 + L, 31 + b + ar * 0.5, 2], [52 + L, 35 + b + ar, 1.7]], 'flesh'));
  g.all(leg(s, 33 + L, 46 + b, 35 - sw, 57, -1, 'flesh', 2.6));
  g.add(s.E(35 - sw + 1.5, 57.5, 3.2, 1.5), 'flesh');
  g.add(s.E(28 + L, 36 + b, 11, 13, 0.2), 'rag');
  g.add(s.E(25 + L, 25 + b, 8, 6, 0.1), 'flesh');
  g.add(s.Pg([[19 + L, 44 + b], [24 + L, 53 + b], [22 + L, 47 + b], [27 + L, 55 + b], [31 + L, 46 + b]]), 'rag');
  g.all(leg(s, 25 + L, 46 + b, 23 + sw, 57, 1, 'flesh', 3));
  g.add(s.E(23 + sw + 1.5, 57.5, 3.4, 1.5), 'flesh');
  g.all(s.limb([[34 + L, 30 + b, 3], [45 + L, 33 + b + ar * 0.5, 2.5], [55 + L, 37 + b + ar, 2]], 'rag'));
  g.add(s.E(56 + L, 37 + b + ar, 2.8, 2.2), 'flesh');
  g.add(s.E(38 + L, 26 + b, 6, 6.4, 0.2), 'flesh');
  g.add(s.E(42 + L, 25 + b, 1.1, 1.3), 'eye');
  g.add(s.E(40 + L, 31 + b + jaw * 0.6, 3, 1.8 + jaw * 0.3), 'flesh');
  if (jaw > 0) g.add(s.E(41 + L, 30 + b, 2, 0.8 + jaw * 0.3), 'dark');
  return { parts: g.parts, shadow: s.E(32, 58, 15, 3.5) };
}

const zombieAnims: AnimDef[] = [
  { key: 'idle', label: 'Покой', labels: IDLE_LABELS, draw: (s, i) => zombie(s, { bob: i, sw: 0, arm: i ? 0.6 : 0, jaw: 0, lunge: 0 }) },
  {
    key: 'walk',
    label: 'Ходьба',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return zombie(s, { bob: c.bob, sw: c.sw * 3, arm: c.arm * 1.2, jaw: 0, lunge: 0 });
    },
  },
  {
    key: 'attack',
    label: 'Атака · хватка',
    labels: ['замах', 'укус — выпад'],
    draw: (s, i) =>
      i === 0
        ? zombie(s, { bob: 0, sw: 0, arm: -3, jaw: 0, lunge: -2 })
        : zombie(s, { bob: 1, sw: 0, arm: 1, jaw: 3, lunge: 3 }),
  },
];

/* ---------- 2. ЩИТОНОСЕЦ (shield) 72 ---------- */
interface SHP { bob: number; sw: number; shX: number; shY: number; lunge: number }
function shield(s: Shapes, o: SHP): Drawing {
  const g = bag(s);
  const { bob: b, sw, shX, shY, lunge: L } = o;
  g.all(s.limb([[22 + L, 32 + b, 3], [18 + L, 40 + b, 2.6], [20 + L, 46 + b, 2.2]], 'chitin'));
  g.all(leg(s, 26 + L, 50 + b, 24 - sw, 58, -1, 'chitin', 3));
  g.add(s.E(24 - sw, 58.5, 4, 2), 'stone');
  g.add(s.B(29 + L, 39 + b, 12, 14, 5), 'chitin');
  g.all(leg(s, 35 + L, 50 + b, 38 + sw, 58, 1, 'chitin', 3.2));
  g.add(s.E(38 + sw, 58.5, 4.5, 2), 'stone');
  g.add(s.Pg([[25 + L, 13 + b], [30 + L, 5 + b], [35 + L, 10 + b], [30 + L, 15 + b]]), 'sinew');
  g.add(s.E(30 + L, 19 + b, 9, 9.5), 'stone');
  g.add(s.B(33 + L, 20 + b, 4.5, 1, 0.5), 'dark');
  g.all(s.limb([[36 + L, 31 + b, 3.2], [40 + L, 34 + b, 2.8], [shX - 2, shY, 2.4]], 'chitin'));
  g.add(s.E(shX, shY, 12, 13), 'stone');
  g.add(s.ring(shX, shY, 12, 13, 2), 'bone');
  g.add(s.E(shX + 1, shY, 4.5, 4.5), 'bone');
  return { parts: g.parts, shadow: s.E(30, 58, 17, 4) };
}

const shieldAnims: AnimDef[] = [
  {
    key: 'idle',
    label: 'Покой',
    labels: IDLE_LABELS,
    draw: (s, i) => shield(s, { bob: i, sw: 0, shX: 46, shY: 42 - i, lunge: 0 }),
  },
  {
    key: 'walk',
    label: 'Ходьба',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return shield(s, { bob: c.bob, sw: c.sw * 2.5, shX: 46, shY: 42 + c.arm * 0.6, lunge: 0 });
    },
  },
  {
    key: 'attack',
    label: 'Атака · таран',
    labels: ['замах щитом', 'таран'],
    draw: (s, i) =>
      i === 0
        ? shield(s, { bob: 1, sw: 0, shX: 36, shY: 40, lunge: -1 })
        : shield(s, { bob: 0, sw: 1, shX: 52, shY: 42, lunge: 2 }),
  },
];

/* ---------- 3. ПЛЕВУН (spitter) 64 ---------- */
interface SPP { bob: number; leg: number; throat: number; glob: boolean }
function spitter(s: Shapes, o: SPP): Drawing {
  const g = bag(s);
  const { bob: b, leg: lg, throat: t, glob } = o;
  g.all(s.limb([[22, 48 + b, 2.6], [20, 54, 2.2], [19 + lg, 58, 2]], 'flesh'));
  g.all(s.limb([[38, 48 + b, 2.6], [40, 54, 2.2], [41 - lg, 58, 2]], 'flesh'));
  g.add(s.E(28, 40 + b, 15, 11), 'flesh');
  g.add(s.E(20, 44 + b, 6, 5), 'flesh');
  g.add(s.E(34, 47 + b, 6, 4), 'flesh');
  g.add(s.E(40, 33 + b, 7 + t, 6 + t * 0.8), 'coral');
  g.add(s.E(44, 33 + b, 4 + t * 0.6, 3.6 + t * 0.6), 'dark');
  g.add(s.E(30, 27 + b, 1.4, 1.4), 'eye');
  g.add(s.E(37, 27 + b, 1.2, 1.2), 'eye');
  if (glob) {
    g.all(s.limb([[47, 33 + b, 1], [52, 31 + b, 1.2]], 'slime'));
    g.add(s.E(56, 30 + b, 2.4, 2.4), 'slime');
  }
  return { parts: g.parts, shadow: s.E(30, 58, 17, 3.5) };
}

const spitterAnims: AnimDef[] = [
  {
    key: 'idle',
    label: 'Покой',
    labels: IDLE_LABELS,
    draw: (s, i) => spitter(s, { bob: 0, leg: 0, throat: i ? 1 : 0, glob: false }),
  },
  {
    key: 'walk',
    label: 'Ходьба · прыжки',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return spitter(s, { bob: c.bob - (i % 2 === 0 ? 1 : 0), leg: c.sw * 1.5, throat: 0, glob: false });
    },
  },
  {
    key: 'attack',
    label: 'Атака · плевок',
    labels: ['набор воздуха', 'плевок', 'откат'],
    draw: (s, i) => {
      if (i === 0) return spitter(s, { bob: 0, leg: 0, throat: 3, glob: false });
      if (i === 1) return spitter(s, { bob: 1, leg: 0, throat: 0, glob: true });
      return spitter(s, { bob: 0, leg: 0, throat: 1, glob: false });
    },
  },
];

/* ---------- 4. ТОКСИК (toxic) 68 ---------- */
interface TXP { bob: number; sw: number; sac: number; lunge: number; pop: boolean }
function toxic(s: Shapes, o: TXP): Drawing {
  const g = bag(s);
  const { bob: b, sw, sac, lunge: L, pop } = o;
  g.add(s.E(15 + L, 30 + b, 5 + sac, 5 + sac * 0.9), 'moss');
  g.all(s.limb([[26 + L, 50 + b, 4.2], [25 + L, 55, 3.4], [24 + L + sw, 58, 3]], 'moss'));
  g.all(s.limb([[40 + L, 50 + b, 4.2], [42 + L, 55, 3.4], [43 + L - sw, 58, 3]], 'moss'));
  g.add(s.E(34 + L, 38 + b, 17, 14), 'slime');
  g.add(s.E(26 + L, 34 + b, 3, 3), 'moss');
  g.add(s.E(40 + L, 42 + b, 2.4, 2.4), 'moss');
  g.add(s.E(33 + L, 27 + b, 2, 2), 'moss');
  g.all(s.limb([[44 + L, 40 + b, 2.2], [50 + L, 44 + b, 1.8], [53 + L, 44 + b, 1.6]], 'moss'));
  g.add(s.E(50 + L, 30 + b, 7, 6), 'slime');
  g.add(s.E(53 + L, 28 + b, 1.2, 1.2), 'eye');
  g.add(s.E(53 + L, 34 + b, 2, 1), 'dark');
  if (pop) g.add(s.E(6, 18, 2.2, 2.2), 'moss');
  return { parts: g.parts, shadow: s.E(34, 58, 19, 3.8) };
}

const toxicAnims: AnimDef[] = [
  { key: 'idle', label: 'Покой', labels: IDLE_LABELS, draw: (s, i) => toxic(s, { bob: i, sw: 0, sac: 0, lunge: 0, pop: false }) },
  {
    key: 'walk',
    label: 'Ходьба',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return toxic(s, { bob: c.bob, sw: c.sw * 2.5, sac: 0, lunge: 0, pop: false });
    },
  },
  {
    key: 'attack',
    label: 'Атака · пузырь',
    labels: ['пузырь надувается', 'выброс пузыря'],
    draw: (s, i) =>
      i === 0
        ? toxic(s, { bob: 0, sw: 0, sac: 3, lunge: 0, pop: false })
        : toxic(s, { bob: 1, sw: 0, sac: 0.5, lunge: 3, pop: true }),
  },
];

/* ---------- 5. ТАРАН (tank) 80 ---------- */
interface TAP { bob: number; lg: number; fist: number; fwd: number; lunge: number }
function tank(s: Shapes, o: TAP): Drawing {
  const g = bag(s);
  const { bob: b, lg, fist: fu, fwd: fw, lunge: L } = o;
  g.all(s.limb([[22 + L, 28 + b, 4], [16 + L, 36 + b, 3.4], [14 + L + fw * 0.4, 44 + b - fu, 3.2]], 'flesh'));
  g.add(s.E(13 + L + fw * 0.4, 45 + b - fu, 4.5, 4), 'flesh');
  g.all(s.limb([[30 + L, 50 + b, 6], [28 + L, 55, 5], [28 + L + lg, 58, 4.4]], 'sinew'));
  g.all(s.limb([[42 + L, 50 + b, 6], [42 + L, 55, 5], [42 - lg, 58, 4.4]], 'sinew'));
  g.add(s.E(36 + L, 32 + b, 20, 16), 'sinew');
  g.add(s.E(28 + L, 28 + b, 6, 4), 'flesh');
  g.add(s.E(43 + L, 28 + b, 6, 4), 'flesh');
  g.add(s.E(34 + L, 41 + b, 8, 2), 'dark');
  g.add(s.E(18 + L, 26 + b, 7, 7), 'sinew');
  g.add(s.E(52 + L, 26 + b, 7, 7), 'sinew');
  g.add(s.E(36 + L, 12 + b, 7, 6.5), 'flesh');
  g.add(s.B(36 + L, 8 + b, 7, 1.6, 0.8), 'dark');
  g.add(s.E(32 + L, 11 + b, 1.2, 1), 'eye');
  g.add(s.E(40 + L, 11 + b, 1.2, 1), 'eye');
  const fx = 57 + L + fw, fy = 42 + b - fu;
  g.all(s.limb([[50 + L, 28 + b, 4], [55 + L, 36 + b - fu * 0.5, 3.4], [fx - 2, fy, 3]], 'sinew'));
  g.add(s.E(fx, fy, 5, 4.5), 'flesh');
  g.add(s.Pg([[fx + 3, fy - 3], [fx + 8, fy - 6], [fx + 5, fy - 1]]), 'bone');
  g.add(s.Pg([[fx + 4, fy + 1], [fx + 9, fy + 2], [fx + 4, fy + 4]]), 'bone');
  g.add(s.Pg([[fx - 1, fy + 3], [fx, fy + 8], [fx + 2, fy + 3]]), 'bone');
  return { parts: g.parts, shadow: s.E(36, 58, 24, 4) };
}

const tankAnims: AnimDef[] = [
  { key: 'idle', label: 'Покой', labels: IDLE_LABELS, draw: (s, i) => tank(s, { bob: i, lg: 0, fist: i * 0.5, fwd: 0, lunge: 0 }) },
  {
    key: 'walk',
    label: 'Ходьба · тяжёлый шаг',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return tank(s, { bob: c.bob, lg: c.sw * 2.2, fist: c.arm * 1.5, fwd: c.arm, lunge: 0 });
    },
  },
  {
    key: 'attack',
    label: 'Атака · удар кулаком',
    labels: ['замах', 'удар'],
    draw: (s, i) =>
      i === 0
        ? tank(s, { bob: 0, lg: 0, fist: 4, fwd: -3, lunge: -1 })
        : tank(s, { bob: 2, lg: 0, fist: -3, fwd: 6, lunge: 3 }),
  },
];

/* ---------- 6. КОВЁР (buffer) 68 ---------- */
interface WVP { bob: number; ph: number; th: number; lunge: number }
function weaver(s: Shapes, o: WVP): Drawing {
  const g = bag(s);
  const { bob: b, ph, th, lunge: L } = o;
  for (let k = 0; k < 3; k++) {
    const hx = 28 + k * 5 + L, fx = hx + 5 * Math.cos(ph + k * 2.1) - 3;
    g.all(s.limb([[hx, 42 + b, 1.3], [(hx + fx) / 2, 47 + b, 1.1], [fx, 58, 0.8]], 'dark'));
  }
  g.add(s.E(44 + L, 38 + b, 12, 10), 'rag');
  g.all(s.limb([[34 + L, 36 + b, 0.8], [52 + L, 40 + b, 0.8]], 'dark'));
  g.all(s.limb([[36 + L, 44 + b, 0.8], [50 + L, 33 + b, 0.8]], 'dark'));
  g.add(s.Pg([[38 + L, 46 + b], [34 + L, 54 + b], [40 + L, 52 + b], [41 + L, 58 + b], [46 + L, 48 + b]]), 'rag');
  g.add(s.Pg([[50 + L, 46 + b], [56 + L, 53 + b], [52 + L, 51 + b], [55 + L, 57 + b], [58 + L, 47 + b]]), 'wax');
  for (let k = 0; k < 3; k++) {
    const hx = 30 + k * 5 + L, fx = hx + 5 * Math.cos(ph + Math.PI + k * 2.1) - 3;
    g.all(s.limb([[hx, 42 + b, 1.3], [(hx + fx) / 2, 47 + b, 1.1], [fx, 58, 0.8]], 'chitin'));
  }
  g.add(s.E(26 + L, 36 + b, 7, 7.5), 'chitin');
  g.add(s.E(18 + L, 34 + b, 5.5, 5), 'chitin');
  g.add(s.E(15 + L, 31 + b, 1, 1), 'eye');
  g.add(s.E(20 + L, 30 + b, 0.9, 0.9), 'eye');
  g.all(s.limb([[17 + L, 38 + b, 1.4], [12 + L, 42 + b, 1.1], [9 + L, 46 + b, 0.7]], 'bone'));
  g.all(s.limb([[17 + L, 36 + b, 1.4], [11 + L, 34 + b, 1.1], [8 + L, 31 + b, 0.7]], 'bone'));
  for (let k = 0; k < th; k++) {
    const a = -0.9 + (k * 1.8) / Math.max(th - 1, 1);
    const tx = 54 + L + Math.cos(a) * 14, ty = 38 + b + Math.sin(a) * 14;
    g.all(s.limb([[52 + L, 38 + b, 0.8], [tx, ty, 0.5]], 'wax'));
  }
  return { parts: g.parts, shadow: s.E(34, 58, 18, 3.5) };
}

const weaverAnims: AnimDef[] = [
  { key: 'idle', label: 'Покой', labels: IDLE_LABELS, draw: (s, i) => weaver(s, { bob: i, ph: 0, th: 0, lunge: 0 }) },
  {
    key: 'walk',
    label: 'Ходьба · тройные ноги',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return weaver(s, { bob: c.bob, ph: i * (Math.PI / 2), th: 0, lunge: 0 });
    },
  },
  {
    key: 'attack',
    label: 'Атака · прядь',
    labels: ['плетение', 'выброс прядей'],
    draw: (s, i) => (i === 0 ? weaver(s, { bob: 0, ph: 0, th: 3, lunge: 0 }) : weaver(s, { bob: 1, ph: 1, th: 7, lunge: 2 })),
  },
];

/* ---------- 7. БОМБЕР (bomber) 60 ---------- */
interface BMP { bob: number; tilt: number; swell: number; fuse: number; arms: number; sway: number }
function bomber(s: Shapes, o: BMP): Drawing {
  const g = bag(s);
  const { bob: b, tilt, swell, fuse, arms, sway } = o;
  g.all(s.limb([[24, 50 + b, 2.4], [23, 54, 2], [23 + sway, 56, 2]], 'dark'));
  g.all(s.limb([[36, 50 + b, 2.4], [37, 54, 2], [37 - sway, 56, 2]], 'dark'));
  g.all(s.limb([[16, 36 + b, 2], [11, 40 + b, 1.8], [9, 38 + b - arms, 1.6]], 'stone'));
  g.add(s.E(30, 34 + b, 16 + swell, 16 + swell, tilt), 'stone');
  g.add(s.ring(30, 36 + b, 15 + swell, 4, 1.2), 'dark');
  g.add(s.E(34, 28 + b, 4, 3.6), 'eye');
  g.add(s.E(35, 29 + b, 1.6, 1.6), 'dark');
  g.all(s.limb([[30, 18 + b, 1.2], [32, 12 + b, 1.1], [36, 8 + b, 1]], 'rag'));
  const fr = 1.6 + fuse * 0.5;
  g.add(s.E(36, 7 + b, fr, fr), 'ember');
  g.all(s.limb([[44, 36 + b, 2], [49, 40 + b, 1.8], [52, 38 + b - arms, 1.6]], 'stone'));
  return { parts: g.parts, shadow: s.E(30, 57, 14 + swell * 0.5, 3) };
}

const bomberAnims: AnimDef[] = [
  {
    key: 'idle',
    label: 'Покой',
    labels: IDLE_LABELS,
    draw: (s, i) => bomber(s, { bob: i, tilt: 0, swell: 0, fuse: i, arms: 0, sway: 0 }),
  },
  {
    key: 'walk',
    label: 'Ходьба · переваливание',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return bomber(s, { bob: c.bob, tilt: c.sw * 0.08, swell: 0, fuse: 0, arms: c.arm, sway: c.sw * 2 });
    },
  },
  {
    key: 'attack',
    label: 'Атака · самоподрыв',
    labels: ['поджог фитиля', 'самоподрыв'],
    draw: (s, i) =>
      i === 0
        ? bomber(s, { bob: 0, tilt: 0, swell: 0, fuse: 2, arms: 0, sway: 0 })
        : bomber(s, { bob: 1, tilt: 0, swell: 3, fuse: 1, arms: 4, sway: 0 }),
  },
];

/* ---------- 8. СПРИНТЕР (sprinter) 64 ---------- */
interface SPR { bob: number; hx: number; hy: number; fx: number; fy: number; arch: number }
function sprinter(s: Shapes, o: SPR): Drawing {
  const g = bag(s);
  const { bob: b, hx, hy, fx, fy, arch } = o;
  g.all(leg(s, 22, 44 + b, fx - 6, fy - 2, -1, 'chitin', 2.6));
  g.all(s.limb([[15, 38 + b, 2.8], [8, 35 + b, 2], [2, 33 + b, 1.2]], 'flesh'));
  g.all(s.limb([[16, 40 + b, 4.6], [26, 34 + b - arch, 5.4], [36, 31 + b - arch, 5], [45, 28 + b, 4.2]], 'flesh'));
  g.add(s.E(34, 33 + b - arch, 9, 6.5, -0.3), 'flesh');
  g.add(s.E(50, 25 + b, 6, 4.6, 0.35), 'flesh');
  g.add(s.Pg([[52, 21 + b], [63, 25 + b], [53, 27 + b]]), 'flesh');
  g.add(s.Pg([[55, 28 + b], [60, 30 + b], [55, 30 + b]]), 'bone');
  g.add(s.E(49, 23 + b, 1.2, 1.2), 'eye');
  g.all(arm(s, 38, 35 + b - arch, hx, hy, -1, 'flesh', 2.6));
  g.add(s.Pg([[hx, hy - 1.5], [hx + 4, hy - 2.5], [hx + 1, hy + 1]]), 'bone');
  g.add(s.Pg([[hx, hy + 0.5], [hx + 4, hy + 1.5], [hx + 1, hy + 3]]), 'bone');
  g.all(leg(s, 22, 44 + b, fx, fy, 1, 'flesh', 3));
  return { parts: g.parts, shadow: s.E(32, 58, 22, 3.5) };
}

const sprinterAnims: AnimDef[] = [
  {
    key: 'idle',
    label: 'Покой · стойка',
    labels: IDLE_LABELS,
    draw: (s, i) => sprinter(s, { bob: i, hx: 46, hy: 44 - i, fx: 18, fy: 58, arch: 0 }),
  },
  {
    key: 'walk',
    label: 'Бег',
    labels: ['задние ноги — вперёд', 'проход в полёте', 'передние — назад', 'проход, пятка вверх'],
    draw: (s, i) => {
      const hxs = [54, 46, 36, 44], hys = [40, 45, 46, 44];
      const fxs = [14, 24, 34, 26], fys = [58, 57, 58, 53];
      const bobs = [0, -1, 0, -1], arches = [0, 1, 0, 1];
      return sprinter(s, { bob: bobs[i], hx: hxs[i], hy: hys[i], fx: fxs[i], fy: fys[i], arch: arches[i] });
    },
  },
  {
    key: 'attack',
    label: 'Атака · рывок с прогибом',
    labels: ['присед', 'рывок'],
    draw: (s, i) =>
      i === 0
        ? sprinter(s, { bob: 4, hx: 48, hy: 50, fx: 12, fy: 58, arch: -2 })
        : sprinter(s, { bob: -1, hx: 62, hy: 38, fx: 4, fy: 56, arch: 3 }),
  },
];

/* ---------- 9. РЫХЛИТЕЛЬ (burrower) 72 ---------- */
function blade(s: Shapes, cx: number, cy: number, m: string): Part {
  return s.P(s.Pg([[cx - 3, cy - 1], [cx + 3, cy - 2], [cx + 4, cy + 4], [cx - 1, cy + 6], [cx - 4, cy + 3]]), m);
}
function burBody(s: Shapes, dy: number, ca: number[], cb: number[], rear: number[]): Part[] {
  const g = bag(s);
  const Y = (y: number) => y + dy;
  g.all(s.limb([[44, Y(50), 3], [42, Y(56), 2.6], [rear[0], rear[1], 2.2]], 'chitin'));
  g.all(s.limb([[18, Y(44), 2.6], [(18 + cb[0]) / 2, (Y(44) + cb[1]) / 2 + 1, 2], [cb[0], cb[1], 1.8]], 'chitin'));
  g.parts.push(blade(s, cb[0], cb[1], 'chitin'));
  g.add(s.E(30, Y(43), 18, 7), 'flesh');
  g.add(s.E(50, Y(46), 4, 4), 'flesh');
  g.add(s.E(20, Y(35), 5, 4), 'chitin');
  g.add(s.E(29, Y(33), 5, 4.5), 'chitin');
  g.add(s.E(38, Y(34), 5, 4), 'chitin');
  g.add(s.E(46, Y(37), 4, 3), 'chitin');
  g.add(s.E(12, Y(40), 6, 5.5), 'flesh');
  g.add(s.E(9, Y(38), 1, 1), 'eye');
  g.all(s.limb([[17, Y(46), 3], [11, Y(49), 2.4], [ca[0], ca[1], 2]], 'flesh'));
  g.parts.push(blade(s, ca[0], ca[1], 'bone'));
  return g.parts;
}
interface BUP { ca: number[]; cb: number[]; rear: number[]; dy?: number; clipY?: number; mound?: number }
function burrower(s: Shapes, o: BUP): Drawing {
  let parts = burBody(s, o.dy ?? 0, o.ca, o.cb, o.rear);
  if (o.clipY !== undefined) {
    const cy = o.clipY;
    parts = parts.map((p) => ({ ...p, f: s.clip(p.f, cy) }));
  }
  const g = bag(s);
  g.all(parts);
  if (o.mound !== undefined) g.add(s.E(34, o.mound, 18, 5), 'rag');
  return { parts: g.parts, shadow: s.E(34, 58, 22, 3.5) };
}
function burrowerCrouch(i: number, walk: boolean): BUP {
  const c = walk ? cyc(i) : { sw: i === 1 ? -0.6 : 0.6, arm: 0, bob: 0 };
  return {
    ca: [6 + c.sw * 3, 52 - c.sw * 2],
    cb: [10 - c.sw * 3, 56 + c.sw * 1.5],
    rear: [47 - c.sw * 2, 58],
    dy: c.bob + (walk ? 0 : i === 1 ? 1 : 0),
  };
}

const burrowerAnims: AnimDef[] = [
  {
    key: 'idle',
    label: 'Покой · пригнут',
    labels: IDLE_LABELS,
    draw: (s, i) => burrower(s, burrowerCrouch(i, false)),
  },
  {
    key: 'walk',
    label: 'Ходьба · подкоп',
    labels: WALK_LABELS,
    draw: (s, i) => burrower(s, burrowerCrouch(i, true)),
  },
  {
    key: 'emerge',
    label: 'Выход из земли',
    labels: ['из-под земли', 'выбирается'],
    draw: (s, i) =>
      i === 0
        ? burrower(s, { ca: [14, 42], cb: [24, 50], rear: [48, 56], dy: 6, clipY: 49, mound: 56 })
        : burrower(s, { ca: [8, 54], cb: [18, 52], rear: [47, 58], dy: 2, clipY: 56, mound: 58 }),
  },
  {
    key: 'jump',
    label: 'Прыжок',
    labels: ['отталкивание', 'падение'],
    draw: (s, i) =>
      i === 0
        ? burrower(s, { ca: [6, 30], cb: [14, 26], rear: [52, 40], dy: -12 })
        : burrower(s, { ca: [2, 46], cb: [12, 44], rear: [40, 52], dy: -6 }),
  },
];

/* ---------- 10. СБОРЩИК (collector) 68 ---------- */
interface COP { bob: number; sw: number; look: number; hands: number[][]; sack: number }
const COL_SH: number[][] = [
  [35, 27],
  [36, 31],
  [28, 27],
  [27, 31],
];
function collector(s: Shapes, o: COP): Drawing {
  const g = bag(s);
  const { bob: b, sw, look, hands, sack } = o;
  g.all(leg(s, 30, 46 + b, 28 + sw, 57, -1, 'rag', 2));
  g.all(leg(s, 34, 46 + b, 38 - sw, 57, 1, 'rag', 2.2));
  g.add(s.E(28 + sw, 57.5, 2.5, 1.2), 'dark');
  g.add(s.E(38 - sw, 57.5, 2.5, 1.2), 'dark');
  // дальние руки
  for (let k = 2; k < 4; k++) g.all(arm(s, COL_SH[k][0], COL_SH[k][1] + b, hands[k][0], hands[k][1] + b, -1, 'flesh', 1.5));
  g.add(s.E(48, 44 + b + sack, 9, 9), 'wax');
  g.add(s.ring(48, 44 + b + sack, 9, 9, 1.2), 'rag');
  g.add(s.Pg([[43, 36 + b + sack], [47, 33 + b + sack], [51, 36 + b + sack], [47, 38 + b + sack]]), 'rag');
  g.add(s.E(31, 30 + b, 8, 11, 0.1), 'rag');
  g.add(s.Pg([[24, 38 + b], [20, 50 + b], [30, 44 + b], [34, 50 + b], [38, 40 + b]]), 'rag');
  g.add(s.E(31, 17 + b, 5.8, 6.4), 'flesh');
  g.add(s.Pg([[25, 16 + b], [31, 6 + b], [38, 14 + b], [36, 12 + b]]), 'rag');
  g.add(s.E(29 + look, 16 + b, 1, 1.2), 'eye');
  g.add(s.E(34 + look, 16 + b, 1, 1.2), 'eye');
  g.add(s.B(31 + look * 0.5, 21 + b, 2.5, 0.5, 0.3), 'dark');
  // ближние руки
  for (let k = 0; k < 2; k++) g.all(arm(s, COL_SH[k][0], COL_SH[k][1] + b, hands[k][0], hands[k][1] + b, 1, 'flesh', 1.6));
  g.add(s.E(hands[0][0], hands[0][1] + b, 1.6, 1.6), 'flesh');
  g.add(s.E(hands[1][0], hands[1][1] + b, 1.6, 1.6), 'flesh');
  return { parts: g.parts, shadow: s.E(34, 58, 16, 3.5) };
}

const collectorAnims: AnimDef[] = [
  {
    key: 'idle',
    label: 'Покой · озирается',
    labels: IDLE_LABELS,
    draw: (s, i) =>
      collector(s, {
        bob: i,
        sw: 0,
        look: i ? 1 : -1,
        hands: [
          [44, 37],
          [46, 44],
          [28, 40],
          [27, 44],
        ],
        sack: 0,
      }),
  },
  {
    key: 'walk',
    label: 'Ходьба · с добычей',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return collector(s, {
        bob: c.bob,
        sw: c.sw * 2.5,
        look: 0,
        hands: [
          [44, 36 + c.arm * 1.5],
          [47, 42],
          [30, 40 - c.arm * 2],
          [27, 44],
        ],
        sack: c.arm * 0.8,
      });
    },
  },
  {
    key: 'attack',
    label: 'Атака · хват',
    labels: ['тянется к добыче', 'прижимает мешок'],
    draw: (s, i) =>
      i === 0
        ? collector(s, {
            bob: 0,
            sw: 0,
            look: 1,
            hands: [
              [60, 30],
              [58, 40],
              [46, 22],
              [50, 48],
            ],
            sack: 0,
          })
        : collector(s, {
            bob: 1,
            sw: 0,
            look: -1,
            hands: [
              [50, 38],
              [48, 46],
              [40, 30],
              [42, 46],
            ],
            sack: 2,
          }),
  },
];

/* ---------- 11. ОСА (wasp) 64 ---------- */
interface WSP { bob: number; fa: number; tipX: number; tipY: number }
function wingPoly(s: Shapes, hx: number, hy: number, a: number): SDF {
  const tx = hx + 15 * Math.cos(a), ty = hy + 15 * Math.sin(a);
  return s.Pg([[hx - 3, hy], [tx, ty], [hx + 3, hy + 2]]);
}
function wasp(s: Shapes, o: WSP): Drawing {
  const g = bag(s);
  const { bob: b, fa, tipX, tipY } = o;
  g.add(wingPoly(s, 32, 27 + b, fa + 0.35), 'stone');
  g.add(s.E(24, 34 + b, 10, 5.5, 0.15), 'wax');
  g.add(s.E(20, 34 + b, 1.4, 5.5, 0.15), 'dark');
  g.add(s.E(26, 34 + b, 1.2, 5.2, 0.15), 'dark');
  g.add(s.E(36, 30 + b, 6, 5.5), 'chitin');
  g.add(s.E(44, 28 + b, 4.5, 4.5), 'chitin');
  g.add(s.E(46, 26 + b, 1.6, 1.8), 'eye');
  g.all(s.limb([[43, 24 + b, 0.5], [48, 18 + b, 0.4]], 'dark'));
  g.all(s.limb([[30, 38 + b, 0.8], [26, 44 + b, 0.8]], 'dark'));
  g.all(s.limb([[34, 38 + b, 0.8], [40, 44 + b, 0.8]], 'dark'));
  g.add(wingPoly(s, 34, 28 + b, fa), 'wing');
  g.add(s.Pg([[19, 34 + b], [tipX, tipY], [19, 37 + b]]), 'bone');
  return { parts: g.parts, shadow: s.E(30, 56, 8, 1.8) };
}
const WASP_UP = -2.1, WASP_DOWN = 0.4;

const waspAnims: AnimDef[] = [
  {
    key: 'idle',
    label: 'Зависание',
    labels: ['взмах вверх', 'взмах вниз'],
    draw: (s, i) => wasp(s, { bob: i ? 1 : 0, fa: i ? WASP_DOWN : WASP_UP, tipX: 11, tipY: 37 }),
  },
  {
    key: 'walk',
    label: 'Полёт',
    labels: ['верхняя фаза', 'подъём корпуса', 'нижняя фаза', 'подъём корпуса'],
    draw: (s, i) => {
      const fas = [WASP_UP, -0.9, WASP_DOWN, -0.9];
      const bobs = [0, -1, 0, 1];
      return wasp(s, { bob: bobs[i], fa: fas[i], tipX: 11, tipY: 37 });
    },
  },
  {
    key: 'attack',
    label: 'Атака · жало',
    labels: ['жало поднято', 'укол'],
    draw: (s, i) => (i === 0 ? wasp(s, { bob: -1, fa: WASP_UP, tipX: 12, tipY: 28 }) : wasp(s, { bob: 2, fa: -0.9, tipX: 2, tipY: 44 })),
  },
];

/* ---------- 12. РЕЗОНАТОР (resonator) 64 ---------- */
interface RSP { bob: number; rings: number; legs: number }
function resonator(s: Shapes, o: RSP): Drawing {
  const g = bag(s);
  const { bob: b, rings, legs: lg } = o;
  g.all(s.limb([[22, 38 + b, 1.8], [16, 46 + b + lg, 1.6], [14, 56, 1.2]], 'stone'));
  g.all(s.limb([[32, 40 + b, 1.8], [34, 48 + b - lg, 1.4], [30, 56, 1.2]], 'stone'));
  const H: number[][] = [[18, 36], [16, 26], [26, 18], [36, 18], [38, 28], [36, 40], [26, 44]];
  const c = [27, 31];
  const mats = ['wing', 'stone', 'wing', 'stone', 'chitin', 'wing', 'stone'];
  for (let k = 0; k < H.length; k++) {
    const a = H[k], bb = H[(k + 1) % H.length];
    g.add(s.Pg([[c[0], c[1] + b], [a[0], a[1] + b], [bb[0], bb[1] + b]]), mats[k]);
  }
  g.add(s.E(27, 31 + b, 3, 3), 'coral');
  g.add(s.Pg([[36, 28 + b], [54, 20 + b], [54, 44 + b], [36, 38 + b]]), 'stone');
  g.add(s.E(54, 32 + b, 2.4, 9), 'dark');
  g.add(s.ring(54, 32 + b, 2.4, 9, 1.6), 'wing');
  for (let n = 0; n < rings; n++) g.add(s.ring(54, 32 + b, 6 + n * 4.5, 11 + n * 5, 1.8), 'bone');
  return { parts: g.parts, shadow: s.E(30, 58, 16, 3.5) };
}

const resonatorAnims: AnimDef[] = [
  { key: 'idle', label: 'Покой', labels: IDLE_LABELS, draw: (s, i) => resonator(s, { bob: i, rings: 0, legs: 0 }) },
  {
    key: 'walk',
    label: 'Ходьба',
    labels: WALK_LABELS,
    draw: (s, i) => {
      const c = cyc(i);
      return resonator(s, { bob: c.bob, rings: 0, legs: c.sw * 2 });
    },
  },
  {
    key: 'attack',
    label: 'Атака · звуковые кольца',
    labels: ['волна I', 'волна II', 'волна III'],
    draw: (s, i) => resonator(s, { bob: 0, rings: i + 1, legs: 0 }),
  },
];

/* ---------- 13. ЗМЕЯ (serpentine) 68 ---------- */
interface SRP { ph: number; rise: number; strike: number }
function serpent(s: Shapes, o: SRP): Drawing {
  const g = bag(s);
  const { ph, rise, strike } = o;
  const N = 9;
  const J: number[][] = [];
  for (let j = 0; j <= N; j++) {
    const t = j / N;
    const x = 6 + t * 40 + strike * t * t * 6;
    const y = 52 + Math.sin(t * Math.PI * 2.2 + ph) * 5 * (1 - 0.2 * t) - rise * Math.pow(t, 2) * 1.2;
    J.push([x, y, 4.6 - t * 2.6]);
  }
  for (let j = 0; j < N; j++) {
    g.all(s.limb([J[j], J[j + 1]], j % 2 === 0 ? 'moss' : 'slime'));
  }
  const [hx, hy] = [J[N][0], J[N][1]];
  g.add(s.E(hx - 1, hy - 4, 9, 8, 0.3), 'coral');
  g.add(s.E(hx - 1, hy - 4, 5, 6, 0.3), 'dark');
  g.add(s.E(hx + 3, hy - 2, 5.5, 4, 0.2), 'moss');
  g.add(s.E(hx + 4, hy - 3, 1.1, 1.1), 'eye');
  g.all(s.limb([[hx + 8, hy - 1, 0.4], [hx + 11, hy + 0.5, 0.3]], 'eye'));
  return { parts: g.parts, shadow: s.E(34, 58, 24, 3) };
}

const serpentAnims: AnimDef[] = [
  { key: 'idle', label: 'Покой · покачивание', labels: IDLE_LABELS, draw: (s, i) => serpent(s, { ph: i * Math.PI, rise: 0, strike: 0 }) },
  {
    key: 'walk',
    label: 'Ползучий цикл',
    labels: ['волна · гребень', 'волна · спад', 'волна · впадина', 'волна · подъём'],
    draw: (s, i) => serpent(s, { ph: i * (Math.PI / 2), rise: 0, strike: 0 }),
  },
  {
    key: 'attack',
    label: 'Атака · бросок',
    labels: ['свёрнута', 'поднята', 'удар'],
    draw: (s, i) =>
      i === 0
        ? serpent(s, { ph: 0.5, rise: 0, strike: -0.5 })
        : i === 1
          ? serpent(s, { ph: 0, rise: 14, strike: 0 })
          : serpent(s, { ph: 0, rise: 4, strike: 1 }),
  },
];

export const MINIONS: EnemyDef[] = [
  {
    id: 'zombie',
    name: 'Роевой',
    role: 'Zombie · медленная толпа',
    kind: 'enemy',
    size: 64,
    blurb: 'Сутулая фигура с вытянутыми руками. Ползёт толпой и хватает всё, что попадётся.',
    anims: zombieAnims,
  },
  {
    id: 'shield',
    name: 'Щитоносец',
    role: 'Shield · ходячий бастион',
    kind: 'enemy',
    size: 72,
    blurb: 'Широкий корпус за баклером до половины тела. Шлем с прорезью — видно только глаза.',
    anims: shieldAnims,
  },
  {
    id: 'spitter',
    name: 'Плевун',
    role: 'Spitter · стрелок',
    kind: 'enemy',
    size: 64,
    blurb: 'Комкообразное тело и раскрытая глотка-жерло. Перед выстрелом набирает воздух.',
    anims: spitterAnims,
  },
  {
    id: 'toxic',
    name: 'Токсик',
    role: 'Toxic · ядовитый',
    kind: 'enemy',
    size: 68,
    blurb: 'Раздутый живот в пузырях слизи и толстые ноги. Перед атакой надувает пузырь на спине.',
    anims: toxicAnims,
  },
  {
    id: 'tank',
    name: 'Таран',
    role: 'Tank · гора мышц',
    kind: 'enemy',
    size: 80,
    blurb: 'Короткие ноги, шипастые кулаки и медленная тяжёлая поступь.',
    anims: tankAnims,
  },
  {
    id: 'buffer',
    name: 'Ковёр',
    role: 'Buffer · ткацкий монстр',
    kind: 'enemy',
    size: 68,
    blurb: 'Жвалы-клешни и лохмотья ткани. В атаке выбрасывает пряди и усиливает союзников.',
    anims: weaverAnims,
  },
  {
    id: 'bomber',
    name: 'Бомбер',
    role: 'Bomber · самоподрыв',
    kind: 'enemy',
    size: 60,
    blurb: 'Сферическое тело на коротких лапках. Фитиль-антенна поджигается перед взрывом.',
    anims: bomberAnims,
  },
  {
    id: 'sprinter',
    name: 'Спринтер',
    role: 'Sprinter · хищник-таран',
    kind: 'enemy',
    size: 64,
    blurb: 'Наклонённый вперёд корпус, длинные задние ноги и когти. Рывок с прогибом.',
    anims: sprinterAnims,
  },
  {
    id: 'burrower',
    name: 'Рыхлитель',
    role: 'Burrower · подземный',
    kind: 'enemy',
    size: 72,
    blurb: 'Когтистые лопаты и панцирь-сегменты. Выползает из земли и прыгает на цель.',
    anims: burrowerAnims,
  },
  {
    id: 'collector',
    name: 'Сборщик',
    role: 'Collector · многорукий вор',
    kind: 'enemy',
    size: 68,
    blurb: 'Четыре тонкие руки, мешок с награбленным и жадный взгляд по сторонам.',
    anims: collectorAnims,
  },
  {
    id: 'wasp',
    name: 'Оса',
    role: 'Wasp · летающая',
    kind: 'enemy',
    size: 64,
    blurb: 'Острые крылья в двух фазах взмаха и жало. Тень под ней меньше самой осы.',
    anims: waspAnims,
  },
  {
    id: 'resonator',
    name: 'Резонатор',
    role: 'Resonator · живой кристалл',
    kind: 'enemy',
    size: 64,
    blurb: 'Гранёный корпус с рупором-устьем. В атаке пульсирует кольцами звука.',
    anims: resonatorAnims,
  },
  {
    id: 'serpentine',
    name: 'Змея',
    role: 'Serpentine · безногая',
    kind: 'enemy',
    size: 68,
    blurb: 'Тело S-волной и голова с открытым капюшоном-гривой. Бросается из засады.',
    anims: serpentAnims,
  },
];
