import { Pix, rng, seedOf } from './engine';
import { CORE, mix, tint, type Art, type Hex } from './palette';

type P = Art;

const line = (p: Pix, x0: number, y0: number, x1: number, y1: number, c: Hex) => {
  const dx = Math.abs(x1 - x0);
  const dy = -Math.abs(y1 - y0);
  const sx = x0 < x1 ? 1 : -1;
  const sy = y0 < y1 ? 1 : -1;
  let err = dx + dy;
  let x = x0;
  let y = y0;
  for (;;) {
    p.set(x, y, c);
    if (x === x1 && y === y1) break;
    const e2 = 2 * err;
    if (e2 >= dy) {
      err += dy;
      x += sx;
    }
    if (e2 <= dx) {
      err += dx;
      y += sy;
    }
  }
};

/** Тональный «мешок»: сверху свет, снизу тень. */
function lump(p: Pix, x: number, y: number, w: number, h: number, P: P) {
  p.rect(x, y, w, h, P.obj);
  p.hline(x, y, w, P.objLight);
  p.hline(x, y + h - 1, w, P.objDark);
  p.vline(x, y, h, P.objDark);
  p.vline(x + w - 1, y, h, P.objDark);
}

/** Плита/ящик со светлой верхней кромкой и тенью справа-снизу. */
function slab(p: Pix, x: number, y: number, w: number, h: number, P: P, body = P.obj) {
  p.rect(x, y, w, h, body);
  p.hline(x, y, w, P.objLight);
  p.hline(x, y + h - 1, w, P.objDark);
  p.vline(x, y, h, P.objLight);
  p.vline(x + w - 1, y, h, P.objDark);
}

export type Role = 'фон' | 'украшение' | 'зона';

export type DecorDef = {
  id: string;
  name: string;
  role: Role;
  silhouette: string;
  w: number;
  h: number;
  where: string;
  lum: 'дим' | 'средний' | 'яркая';
  draw: (p: Pix, P: P) => void;
};

export const DECOR: Record<string, DecorDef> = {
  /* ── 1 · ash_outpost ─────────────────────────────── */
  sandbags: {
    id: 'sandbags',
    name: 'Мешки с песком',
    role: 'украшение',
    silhouette: 'ступенчатый холмик из трёх рядов закруглённых мешков, сужение к верху',
    w: 40,
    h: 24,
    where: 'углы арены, у стен, перед барьерами',
    lum: 'средний',
    draw: (p, P) => {
      const rows = [
        { y: 16, xs: [1, 14, 27] },
        { y: 9, xs: [7, 20, 33] },
        { y: 2, xs: [13, 26] },
      ];
      for (const r of rows) for (const x of r.xs) lump(p, x, r.y, 12, 7, P);
      for (const x of [7, 20, 33]) p.vline(x + 5, 9, 7, P.objDark);
      p.outline(CORE.darkest);
    },
  },
  mesh: {
    id: 'mesh',
    name: 'Обрывок сетки',
    role: 'фон',
    silhouette: 'прямоугольная решётка на двух стойках, рваный нижний край',
    w: 32,
    h: 28,
    where: 'вдоль длинных стен, изгородь зоны высадки',
    lum: 'дим',
    draw: (p, P) => {
      p.rect(0, 0, 2, 28, P.obj);
      p.rect(30, 0, 2, 28, P.obj);
      p.hline(0, 0, 32, P.objLight);
      for (let y = 2; y < 28; y++)
        for (let x = 3; x < 30; x++) {
          const cut = 20 + ((x * 7) % 5) * 1.4;
          if (y > cut) continue;
          if ((x + y) % 6 === 0 || (x - y + 60) % 6 === 0) p.set(x, y, P.objDark);
        }
      p.outline(CORE.darkest);
    },
  },
  ashVortex: {
    id: 'ashVortex',
    name: 'Пепельная воронка',
    role: 'украшение',
    silhouette: 'круг с тёмным провалом в центре и размытой кромкой',
    w: 36,
    h: 36,
    where: 'центр свободных промежутков, след от обвала',
    lum: 'дим',
    draw: (p, P) => {
      p.disc(18, 18, 16, tint(P.base, 6));
      p.ring(18, 18, 14, 16, tint(P.base, -6));
      p.disc(18, 18, 7, mix(P.base, CORE.darkest, 0.7));
      p.disc(18, 18, 3, CORE.darkest);
      const r = rng(seedOf('vortex'));
      for (let a = 0; a < 40; a++) {
        const ang = a * 0.55;
        const rad = 4 + a * 0.28;
        p.set(18 + Math.round(Math.cos(ang) * rad), 18 + Math.round(Math.sin(ang) * rad), tint(P.base, 9));
      }
      p.dither(3, 3, 30, 30, tint(P.base, -8), 0.05, r);
    },
  },
  brokenBarrier: {
    id: 'brokenBarrier',
    name: 'Битый барьер',
    role: 'фон',
    silhouette: 'две стойки и перекладина с разрывом и рваным концом',
    w: 44,
    h: 20,
    where: 'перегородка прохода, обломок у стены',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 2, 4, 4, 16, P);
      slab(p, 38, 6, 4, 14, P);
      slab(p, 4, 6, 20, 5, P);
      slab(p, 30, 9, 10, 5, P);
      for (let i = 0; i < 3; i++) p.set(26 + i, 8 + (i % 2), P.objDark);
      p.hline(5, 6, 18, P.objLight);
      p.outline(CORE.darkest);
    },
  },

  /* ── 2 · ash_depot ───────────────────────────────── */
  plankDeck: {
    id: 'plankDeck',
    name: 'Настил из досок',
    role: 'фон',
    silhouette: 'три длинные доски со смещёнными стыками',
    w: 48,
    h: 32,
    where: 'проходы между штабелями, погрузочная полоса',
    lum: 'дим',
    draw: (p, P) => {
      const r = rng(seedOf('deck'));
      for (let i = 0; i < 3; i++) {
        const y = 1 + i * 11;
        p.rect(0, y, 48, 10, P.obj);
        p.hline(0, y, 48, P.objLight);
        p.hline(0, y + 9, 48, P.objDark);
        const j = 14 + ((i * 17) % 20);
        p.vline(j, y, 10, P.seam);
        for (let k = 0; k < 7; k++) {
          const gx = Math.floor(r() * 44);
          p.hline(gx, y + 3 + Math.floor(r() * 5), 2 + Math.floor(r() * 4), P.seam);
        }
      }
      p.outline(CORE.darkest);
    },
  },
  crateStack: {
    id: 'crateStack',
    name: 'Штабель на поддоне',
    role: 'украшение',
    silhouette: 'широкая низкая пирамида из двух ящиков со смещением',
    w: 44,
    h: 36,
    where: 'вдоль стен склада, не пересекает проходы',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 20, 44, 14, P);
      slab(p, 5, 4, 32, 14, P);
      p.hline(1, 26, 42, P.seam);
      p.hline(6, 10, 30, P.seam);
      p.rect(16, 20, 4, 14, P.objDark);
      p.rect(16, 4, 4, 14, P.objDark);
      p.rect(0, 34, 44, 2, P.objDark);
      p.outline(CORE.darkest);
    },
  },
  barrelTip: {
    id: 'barrelTip',
    name: 'Опрокинутая бочка',
    role: 'украшение',
    silhouette: 'горизонтальный цилиндр с двумя ободами и тёмным торцом',
    w: 36,
    h: 26,
    where: 'в углах, у выездных ворот',
    lum: 'дим',
    draw: (p, P) => {
      p.rect(6, 6, 22, 15, P.obj);
      p.disc(7, 13, 7, P.objDark);
      p.disc(29, 13, 7, P.objDark);
      p.disc(29, 13, 4, mix(P.base, CORE.darkest, 0.65));
      p.hline(7, 6, 22, P.objLight);
      p.vline(13, 6, 15, P.objLight);
      p.vline(21, 6, 15, P.objLight);
      p.hline(6, 20, 22, P.objDark);
      p.outline(CORE.darkest);
    },
  },
  pallet: {
    id: 'pallet',
    name: 'Пустой поддон',
    role: 'фон',
    silhouette: 'реетчатая площадка: четыре доски на трёх блоках',
    w: 40,
    h: 24,
    where: 'рядом со штабелями, разметка склада',
    lum: 'дим',
    draw: (p, P) => {
      for (let i = 0; i < 4; i++) {
        const x = i * 10;
        p.rect(x, 2, 9, 14, P.obj);
        p.hline(x, 2, 9, P.objLight);
        p.hline(x, 15, 9, P.objDark);
      }
      for (const x of [1, 16, 31]) p.rect(x, 17, 8, 5, P.objDark);
      p.outline(CORE.darkest);
    },
  },

  /* ── 3 · ash_reactor ─────────────────────────────── */
  coolPanel: {
    id: 'coolPanel',
    name: 'Остывшая панель',
    role: 'фон',
    silhouette: 'квадратная плита с заклёпками и тремя прорезями',
    w: 40,
    h: 40,
    where: 'на полу реакторного зала, вдоль стен',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 0, 40, 40, P);
      p.frame(3, 3, 34, 34, mix(P.obj, CORE.darkest, 0.55));
      for (const [x, y] of [
        [6, 6],
        [33, 6],
        [6, 33],
        [33, 33],
      ]) {
        p.disc(x, y, 2, P.objLight);
        p.set(x + 1, y + 1, P.objDark);
      }
      for (let i = 0; i < 3; i++) p.hline(10, 16 + i * 4, 20, mix(P.obj, CORE.darkest, 0.6));
      p.set(31, 26, CORE.cyan);
      p.set(12, 30, mix(CORE.cyan, CORE.steel, 0.55));
      p.outline(CORE.darkest);
    },
  },
  cableBox: {
    id: 'cableBox',
    name: 'Кабель-короб',
    role: 'украшение',
    silhouette: 'низкий ящик с крышкой и змейкой кабеля, выходящего вправо',
    w: 36,
    h: 28,
    where: 'у колонн, вдоль технической полосы',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 4, 26, 19, P);
      p.hline(1, 10, 24, P.seam);
      p.rect(10, 14, 6, 5, P.objDark);
      for (let i = 0; i < 10; i++) {
        const y = 14 + Math.round(Math.sin(i * 0.7) * 4);
        p.set(26 + i, y, P.objDark);
        p.set(26 + i, y + 1, mix(P.obj, CORE.darkest, 0.4));
      }
      p.outline(CORE.darkest);
    },
  },
  valve: {
    id: 'valve',
    name: 'Вентиль на трубе',
    role: 'украшение',
    silhouette: 'круглое колесо на ножке с квадратным основанием',
    w: 28,
    h: 28,
    where: 'у стен, вход в контур охлаждения',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 8, 18, 13, 9, P);
      p.rect(13, 12, 3, 7, P.obj);
      p.ring(14, 10, 7, 9, P.obj);
      for (let a = 0; a < 8; a++) {
        const x = 14 + Math.round(Math.cos((a / 8) * Math.PI * 2) * 7);
        const y = 10 + Math.round(Math.sin((a / 8) * Math.PI * 2) * 7);
        line(p, 14, 10, x, y, P.objDark);
      }
      p.ring(14, 10, 7, 9, P.objLight);
      for (let a = 4; a < 8; a++) {
        const x = 14 + Math.round(Math.cos((a / 8) * Math.PI * 2) * 8);
        const y = 10 + Math.round(Math.sin((a / 8) * Math.PI * 2) * 8);
        p.set(x, y, P.obj);
      }
      p.disc(14, 10, 3, P.objLight);
      p.set(15, 11, P.objDark);
      p.outline(CORE.darkest);
    },
  },
  hazardStripe: {
    id: 'hazardStripe',
    name: 'Штриховая зона',
    role: 'зона',
    silhouette: 'длинная прямоугольная полоса в рамке',
    w: 48,
    h: 16,
    where: 'край реакторной ямы — ЕДИНСТВЕННАЯ яркая зона уровня',
    lum: 'яркая',
    draw: (p, P) => {
      const hot = mix(P.base, CORE.orange, 0.45);
      const cold = mix(P.base, CORE.darkest, 0.4);
      for (let y = 1; y < 15; y++)
        for (let x = 1; x < 47; x++) p.set(x, y, ((x - y * 2 + 48) % 14 < 7) ? hot : cold);
      p.frame(0, 0, 48, 16, mix(P.base, CORE.darkest, 0.75));
      p.hline(1, 1, 46, P.objLight);
    },
  },

  /* ── 4 · ash_yard ────────────────────────────────── */
  darkStains: {
    id: 'darkStains',
    name: 'Тёмные пятна',
    role: 'фон',
    silhouette: 'россыпь бесформенных луж без контура',
    w: 44,
    h: 32,
    where: 'по всему двору, особенно у стен',
    lum: 'дим',
    draw: (p, P) => {
      const r = rng(seedOf('stains'));
      const blobs = [
        [10, 12, 9],
        [26, 9, 7],
        [34, 22, 6],
        [16, 25, 6],
      ];
      for (const [cx, cy, rad] of blobs) {
        p.disc(cx, cy, rad, mix(P.base, CORE.darkest, 0.55));
        p.disc(cx, cy, Math.max(2, rad - 4), mix(P.base, CORE.darkest, 0.72));
      }
      p.dither(2, 2, 40, 28, mix(P.base, CORE.darkest, 0.45), 0.06, r);
    },
  },
  rustFence: {
    id: 'rustFence',
    name: 'Ржавый забор',
    role: 'фон',
    silhouette: 'секция сетки на двух стойках с провалом сверху',
    w: 48,
    h: 36,
    where: 'граница двора, изгородь у ворот',
    lum: 'дим',
    draw: (p, P) => {
      const rust = mix(P.obj, CORE.orange, 0.24);
      p.rect(0, 0, 3, 36, rust);
      p.rect(45, 0, 3, 36, rust);
      p.hline(0, 0, 48, P.objLight);
      for (const y of [5, 17, 29]) p.hline(3, y, 42, rust);
      for (let x = 4; x < 45; x += 6) {
        const top = x > 18 && x < 30 ? 13 : 2;
        p.vline(x, top, 34 - top, mix(rust, CORE.darkest, 0.35));
      }
      p.outline(CORE.darkest);
    },
  },
  burntShrub: {
    id: 'burntShrub',
    name: 'Обугленный куст',
    role: 'украшение',
    silhouette: 'веер ветвей от толстого стволика, без листьев',
    w: 36,
    h: 32,
    where: 'вдоль периметра, у песчаных завалов',
    lum: 'дим',
    draw: (p, P) => {
      const c = mix(P.obj, CORE.darkest, 0.55);
      const c2 = mix(P.obj, CORE.darkest, 0.25);
      p.rect(17, 24, 3, 8, c);
      const branches = [
        [18, 25, 6, 12],
        [18, 25, 30, 14],
        [18, 25, 10, 4],
        [18, 25, 26, 3],
        [18, 22, 3, 20],
        [18, 22, 33, 22],
        [8, 12, 4, 6],
        [28, 15, 33, 8],
      ];
      for (const [x0, y0, x1, y1] of branches) line(p, x0, y0, x1, y1, c);
      for (const [x0, y0, x1, y1] of branches.slice(0, 4)) line(p, x0, y0 - 1, x1 - 1, y1 - 1, c2);
      p.outline(CORE.darkest);
    },
  },
  ashSweep: {
    id: 'ashSweep',
    name: 'Пепельный разгон',
    role: 'зона',
    silhouette: 'низкая куча пепла с полосами от метлы',
    w: 40,
    h: 24,
    where: 'угол двора — прибранная пепельная полоса',
    lum: 'дим',
    draw: (p, P) => {
      for (let x = 0; x < 40; x++) {
        const top = 8 + Math.round(Math.sin(x / 7) * 4) + Math.round(Math.sin(x / 2.5) * 1.5);
        for (let y = top; y < 24; y++) p.set(x, y, tint(P.base, y === top ? 9 : 5));
      }
      for (let i = 0; i < 4; i++) p.hline(3, 14 + i * 3, 34 - i * 5, tint(P.base, -7));
      p.dither(0, 6, 40, 18, tint(P.base, 10), 0.1, rng(seedOf('sweep')));
    },
  },

  /* ── 5 · ash_lair ────────────────────────────────── */
  brazier: {
    id: 'brazier',
    name: 'Жаровня с углями',
    role: 'зона',
    silhouette: 'чаша на трёх ножках с кучей углей',
    w: 36,
    h: 36,
    where: 'перед входом в логово — ЕДИНСТВЕННАЯ яркая зона уровня',
    lum: 'яркая',
    draw: (p, P) => {
      line(p, 8, 34, 15, 22, P.objDark);
      line(p, 27, 34, 20, 22, P.objDark);
      line(p, 17, 35, 17, 24, P.objDark);
      p.rect(5, 14, 26, 9, P.obj);
      p.hline(5, 14, 26, P.objLight);
      p.hline(5, 22, 26, P.objDark);
      p.disc(17, 13, 10, mix(P.obj, CORE.darkest, 0.5));
      const r = rng(seedOf('brazier'));
      for (let i = 0; i < 46; i++) {
        const x = 8 + Math.floor(r() * 19);
        const y = 7 + Math.floor(r() * 9);
        const v = r();
        p.set(x, y, v > 0.86 ? CORE.orangeLight : v > 0.45 ? CORE.orange : mix(P.base, CORE.darkest, 0.5));
      }
      p.set(14, 9, CORE.orangeLight);
      p.set(21, 11, CORE.orangeLight);
      p.outline(CORE.darkest);
    },
  },
  emberRing: {
    id: 'emberRing',
    name: 'Кольцо углей',
    role: 'зона',
    silhouette: 'широкое кольцо-обод с пустым центром',
    w: 64,
    h: 64,
    where: 'пол вокруг логова — граница спавна босса',
    lum: 'яркая',
    draw: (p, P) => {
      p.ring(32, 32, 24, 31, mix(P.base, CORE.darkest, 0.4));
      const r = rng(seedOf('ember'));
      for (let i = 0; i < 190; i++) {
        const a = r() * Math.PI * 2;
        const rad = 25 + r() * 5;
        const x = 32 + Math.round(Math.cos(a) * rad);
        const y = 32 + Math.round(Math.sin(a) * rad);
        const v = r();
        p.set(x, y, v > 0.9 ? CORE.orangeLight : v > 0.66 ? CORE.orange : mix(P.base, CORE.darkest, 0.62));
      }
      p.ring(32, 32, 31, 32, mix(P.base, CORE.darkest, 0.7));
    },
  },
  bonePile: {
    id: 'bonePile',
    name: 'Костяная куча',
    role: 'украшение',
    silhouette: 'россыпь вытянутых костей с узлами на концах',
    w: 32,
    h: 24,
    where: 'в глубине логова, у жаровен',
    lum: 'дим',
    draw: (p, P) => {
      const bone = mix(P.objLight, P.base, 0.45);
      const dark = mix(bone, CORE.darkest, 0.45);
      const parts = [
        [2, 16, 14, 3],
        [16, 8, 13, 3],
        [6, 4, 11, 3],
        [12, 20, 16, 3],
      ];
      for (const [x, y, w] of parts) {
        p.rect(x, y, w, 3, bone);
        p.hline(x, y, w, mix(bone, CORE.steelLight, 0.5));
        p.disc(x, y + 1, 2, bone);
        p.disc(x + w - 1, y + 1, 2, bone);
        p.hline(x, y + 2, w, dark);
      }
      p.disc(26, 17, 4, bone);
      p.set(25, 16, dark);
      p.set(28, 16, dark);
      p.outline(CORE.darkest);
    },
  },
  altarStone: {
    id: 'altarStone',
    name: 'Каменный жертвенник',
    role: 'фон',
    silhouette: 'низкий параллелепипед с выемкой сверху',
    w: 40,
    h: 32,
    where: 'центр логова, за кольцом углей',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 2, 6, 36, 24, P);
      p.rect(2, 6, 36, 5, P.objLight);
      p.rect(14, 13, 12, 7, mix(P.base, CORE.darkest, 0.65));
      p.hline(14, 13, 12, P.objDark);
      p.hline(3, 29, 34, P.objDark);
      for (let i = 0; i < 6; i++) p.set(6 + i * 5, 24 + (i % 2), mix(P.obj, CORE.darkest, 0.5));
      p.outline(CORE.darkest);
    },
  },

  /* ── 6 · lab ─────────────────────────────────────── */
  dustFilm: {
    id: 'dustFilm',
    name: 'Пепельная пыль на стали',
    role: 'фон',
    silhouette: 'прямоугольный лист с неровной плёнкой пыли',
    w: 44,
    h: 32,
    where: 'рабочие столы, накрытые поверхности',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 0, 44, 32, P);
      const r = rng(seedOf('dust'));
      for (let y = 4; y < 30; y++)
        for (let x = 4; x < 42; x++) {
          const w = (x - 4) / 38 + (y - 4) / 26;
          if (r() < w * 0.75) p.set(x, y, tint(P.base, 8));
        }
      p.hline(4, 4, 36, P.objLight);
      p.outline(CORE.darkest);
    },
  },
  cableRun: {
    id: 'cableRun',
    name: 'Кабельная линия',
    role: 'фон',
    silhouette: 'три параллельные змейки с двумя хомутами',
    w: 48,
    h: 20,
    where: 'вдоль палубы лаборатории, к колоннам',
    lum: 'дим',
    draw: (p, P) => {
      const cols = [mix(P.obj, CORE.darkest, 0.5), P.obj, mix(P.objLight, P.base, 0.35)];
      for (let k = 0; k < 3; k++)
        for (let x = 0; x < 48; x++) {
          const y = 6 + k * 4 + Math.round(Math.sin((x + k * 9) / 8) * 2);
          p.set(x, y, cols[k]);
          p.set(x, y + 1, mix(cols[k], CORE.darkest, 0.35));
        }
      for (const x of [12, 34]) p.rect(x, 4, 4, 13, mix(P.obj, CORE.darkest, 0.3));
      p.hline(12, 4, 4, P.objLight);
      p.hline(34, 4, 4, P.objLight);
    },
  },
  specimenCase: {
    id: 'specimenCase',
    name: 'Шкаф образцов',
    role: 'украшение',
    silhouette: 'ящик с тёмным окном и замком сбоку',
    w: 36,
    h: 30,
    where: 'у стен лаборатории, не на проходах',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 3, 36, 25, P);
      p.rect(5, 8, 17, 14, mix(P.base, CORE.darkest, 0.7));
      p.frame(5, 8, 17, 14, P.objDark);
      p.set(9, 12, CORE.cyan);
      p.set(10, 13, mix(CORE.cyan, CORE.steel, 0.5));
      p.set(16, 17, CORE.cyan);
      p.rect(27, 13, 5, 7, P.objLight);
      p.vline(27, 13, 7, P.objDark);
      p.outline(CORE.darkest);
    },
  },
  ventGrate: {
    id: 'ventGrate',
    name: 'Вентиляционная решётка',
    role: 'украшение',
    silhouette: 'квадрат в рамке с горизонтальными рёбрами',
    w: 32,
    h: 32,
    where: 'в полу, под рабочими зонами',
    lum: 'дим',
    draw: (p, P) => {
      p.rect(0, 0, 32, 32, mix(P.obj, CORE.darkest, 0.55));
      p.frame(0, 0, 32, 32, P.obj);
      p.hline(0, 0, 32, P.objLight);
      for (let i = 0; i < 6; i++) {
        const y = 4 + i * 4;
        p.hline(4, y, 24, P.obj);
        p.hline(4, y, 24, P.objLight);
        p.hline(4, y + 1, 24, mix(P.obj, CORE.darkest, 0.7));
      }
      for (const [x, y] of [
        [2, 2],
        [28, 2],
        [2, 28],
        [28, 28],
      ])
        p.set(x, y, P.objLight);
      p.outline(CORE.darkest);
    },
  },

  /* ── 7 · dock ────────────────────────────────────── */
  ashyBoards: {
    id: 'ashyBoards',
    name: 'Доски с пеплом в щелях',
    role: 'фон',
    silhouette: 'две широкие доски с засыпанными стыками',
    w: 48,
    h: 32,
    where: 'настил пирса, погрузочный настил',
    lum: 'дим',
    draw: (p, P) => {
      const r = rng(seedOf('boards'));
      const ash = tint(P.base, 8);
      for (let i = 0; i < 3; i++) {
        const y = 1 + i * 11;
        p.rect(0, y, 48, 10, mix(P.obj, P.base, 0.35));
        p.hline(0, y, 48, P.objLight);
        p.hline(0, y + 9, 48, P.objDark);
        p.hline(0, y + 10, 48, ash);
        p.dither(0, y + 1, 48, 8, ash, 0.14, r);
        const j = 12 + ((i * 19) % 24);
        for (let k = 0; k < 10; k++) p.set(j, y + k, mix(P.seam, ash, 0.5));
      }
      p.outline(CORE.darkest);
    },
  },
  bollard: {
    id: 'bollard',
    name: 'Швартовый кнехт',
    role: 'украшение',
    silhouette: 'толстый столб с расширенной головой и обмоткой каната',
    w: 28,
    h: 32,
    where: 'край пирса, у швартовочных точек',
    lum: 'дим',
    draw: (p, P) => {
      p.rect(4, 26, 20, 5, P.objDark);
      p.rect(9, 8, 10, 19, P.obj);
      p.disc(14, 8, 7, P.obj);
      p.hline(8, 3, 13, P.objLight);
      p.disc(14, 7, 6, mix(P.obj, P.base, 0.2));
      p.hline(8, 4, 13, P.objLight);
      for (let i = 0; i < 3; i++) p.hline(8, 15 + i * 3, 13, mix(P.objLight, P.base, 0.5));
      for (let i = 0; i < 3; i++) p.hline(8, 16 + i * 3, 13, P.objDark);
      p.vline(9, 8, 19, P.objDark);
      p.outline(CORE.darkest);
    },
  },
  chain: {
    id: 'chain',
    name: 'Швартовая цепь',
    role: 'фон',
    silhouette: 'ряд переплетённых звеньев горизонтально',
    w: 44,
    h: 24,
    where: 'на палубе у борта, петлями у кнехтов',
    lum: 'дим',
    draw: (p, P) => {
      for (let i = 0; i < 6; i++) {
        const cx = 5 + i * 7;
        const c = i % 2 ? P.obj : mix(P.objLight, P.base, 0.3);
        if (i % 2) {
          p.ring(cx, 12, 4, 6, c);
          p.hline(cx - 6, 12, 13, P.objDark);
        } else {
          p.ring(cx, 12, 3, 5, c);
          p.vline(cx, 6, 13, P.objDark);
        }
      }
      p.outline(CORE.darkest);
    },
  },
  ropeCoil: {
    id: 'ropeCoil',
    name: 'Смотанный трос',
    role: 'украшение',
    silhouette: 'спираль-бухта с дыркой в центре',
    w: 30,
    h: 26,
    where: 'угол пирса, рядом с кнехтом',
    lum: 'дим',
    draw: (p, P) => {
      const rope = mix(P.objLight, P.base, 0.5);
      p.ring(15, 13, 9, 12, rope);
      p.ring(15, 13, 5, 8, mix(rope, CORE.darkest, 0.3));
      p.ring(15, 13, 1, 4, mix(rope, CORE.darkest, 0.55));
      for (let a = 0; a < 24; a++) {
        const ang = (a / 24) * Math.PI * 2;
        p.set(15 + Math.round(Math.cos(ang) * 11), 13 + Math.round(Math.sin(ang) * 11), mix(rope, CORE.darkest, 0.4));
      }
      p.outline(CORE.darkest);
    },
  },

  /* ── 8 · wasteland ───────────────────────────────── */
  dune: {
    id: 'dune',
    name: 'Дюна с пеплом',
    role: 'фон',
    silhouette: 'низкая волна с гребнем и полутенью справа',
    w: 56,
    h: 28,
    where: 'по краям пустоши, между камнями',
    lum: 'дим',
    draw: (p, P) => {
      for (let x = 0; x < 56; x++) {
        const top = Math.round(11 + Math.sin(x / 11) * 6 + Math.sin(x / 3.3) * 2);
        for (let y = top; y < 28; y++) {
          const t = (y - top) / Math.max(1, 28 - top);
          p.set(x, y, y === top ? tint(P.base, 10) : y === top + 1 ? tint(P.base, 6) : tint(P.base, -Math.round(t * 9)));
        }
      }
      const r = rng(seedOf('dune'));
      for (let x = 0; x < 56; x++) {
        const top = Math.round(11 + Math.sin(x / 11) * 6 + Math.sin(x / 3.3) * 2);
        if (r() < 0.5) p.set(x, top - 1, mix(P.base, CORE.steelLight, 0.4));
      }
      p.dither(0, 14, 56, 14, tint(P.base, -8), 0.07, r);
    },
  },
  dryTrunk: {
    id: 'dryTrunk',
    name: 'Сухой ствол',
    role: 'украшение',
    silhouette: 'лежачее бревно с тремя обломанными сучьями',
    w: 44,
    h: 30,
    where: 'на открытых участках пустоши',
    lum: 'дим',
    draw: (p, P) => {
      const wood = mix(P.obj, P.base, 0.45);
      const dark = mix(wood, CORE.darkest, 0.5);
      for (let x = 4; x < 38; x++) {
        const th = 6 - Math.round((x - 4) / 8);
        const cy = 20 - Math.round((x - 4) / 9);
        for (let y = cy - th; y <= cy + th; y++) p.set(x, y, y === cy - th ? mix(wood, CORE.steelLight, 0.35) : y > cy ? dark : wood);
      }
      line(p, 12, 16, 8, 5, dark);
      line(p, 24, 14, 30, 6, dark);
      line(p, 30, 13, 36, 17, dark);
      p.disc(4, 20, 4, wood);
      p.disc(4, 20, 2, dark);
      p.outline(CORE.darkest);
    },
  },
  rock: {
    id: 'rock',
    name: 'Валун',
    role: 'фон',
    silhouette: 'угловой камень со срезанной верхней гранью',
    w: 34,
    h: 26,
    where: 'рассыпан по пустоши, у границ арены',
    lum: 'дим',
    draw: (p, P) => {
      const body = mix(P.obj, P.base, 0.35);
      p.disc(14, 15, 10, body);
      p.disc(21, 14, 8, body);
      p.disc(9, 18, 7, body);
      p.rect(8, 6, 14, 6, body);
      for (let x = 8; x < 24; x++) p.set(x, 6, mix(body, CORE.steelLight, 0.4));
      for (let y = 6; y < 24; y++) p.set(24 - Math.round((y - 6) / 3), y, mix(body, CORE.darkest, 0.45));
      p.dither(4, 8, 26, 16, mix(body, CORE.darkest, 0.35), 0.12, rng(seedOf('rock')));
      p.outline(CORE.darkest);
    },
  },
  thornBush: {
    id: 'thornBush',
    name: 'Сухой колючий куст',
    role: 'украшение',
    silhouette: 'комок коротких колючих линий, разлетающихся веером',
    w: 36,
    h: 28,
    where: 'вдоль периметра пустоши',
    lum: 'дим',
    draw: (p, P) => {
      const c = mix(P.obj, P.base, 0.3);
      const d = mix(c, CORE.darkest, 0.45);
      const r = rng(seedOf('thorns'));
      for (let i = 0; i < 34; i++) {
        const a = r() * Math.PI * 2;
        const len = 4 + Math.floor(r() * 7);
        const x0 = 17 + Math.round(Math.cos(a) * 3);
        const y0 = 15 + Math.round(Math.sin(a) * 3);
        line(p, x0, y0, x0 + Math.round(Math.cos(a) * len), y0 + Math.round(Math.sin(a) * len), r() < 0.4 ? d : c);
      }
      p.disc(17, 16, 3, d);
      p.outline(CORE.darkest);
    },
  },

  /* ── 9 · crypt ───────────────────────────────────── */
  runes: {
    id: 'runes',
    name: 'Руны низкой яркости',
    role: 'зона',
    silhouette: 'каменная плита с гравировкой в одном углу',
    w: 40,
    h: 40,
    where: 'ОДНА зона крипты — холодная точка уровня',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 0, 40, 40, P, mix(P.obj, P.base, 0.3));
      const dim = mix(CORE.cyan, CORE.darkest, 0.62);
      const glyphs = [
        [[6, 6], [6, 14], [12, 6], [12, 14], [6, 10], [12, 10]],
        [[24, 6], [30, 6], [27, 6], [27, 14], [24, 14], [30, 14]],
        [[6, 24], [12, 24], [6, 30], [12, 30], [9, 24], [9, 31]],
        [[24, 24], [30, 30], [30, 24], [24, 30]],
      ];
      for (const g of glyphs)
        for (const [x, y] of g) {
          p.set(x, y, dim);
          p.set(x + 1, y, mix(dim, CORE.darkest, 0.35));
        }
      p.outline(CORE.darkest);
    },
  },
  stoneBlocks: {
    id: 'stoneBlocks',
    name: 'Каменные блоки',
    role: 'фон',
    silhouette: 'три блока кладки со смещённым швом',
    w: 44,
    h: 36,
    where: 'у стен крипты, обвалы',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 18, 20, 17, P, mix(P.obj, P.base, 0.25));
      slab(p, 22, 18, 22, 17, P, mix(P.obj, P.base, 0.4));
      slab(p, 7, 1, 26, 15, P, mix(P.obj, P.base, 0.32));
      for (const [x, y, w] of [
        [0, 18, 20],
        [22, 18, 22],
        [7, 1, 26],
      ]) {
        p.hline(x, y + 4, w, mix(P.obj, CORE.darkest, 0.4));
        p.hline(x, y + 9, w, mix(P.obj, CORE.darkest, 0.3));
      }
      p.outline(CORE.darkest);
    },
  },
  crackedSlab: {
    id: 'crackedSlab',
    name: 'Треснувшая плита',
    role: 'фон',
    silhouette: 'прямоугольник с диагональным разломом и сколами углов',
    w: 40,
    h: 34,
    where: 'в полах крипты, по диагонали залов',
    lum: 'дим',
    draw: (p, P) => {
      slab(p, 0, 0, 40, 34, P, mix(P.obj, P.base, 0.3));
      const c = mix(P.base, CORE.darkest, 0.7);
      line(p, 8, 0, 19, 14, c);
      line(p, 19, 14, 15, 24, c);
      line(p, 19, 14, 31, 20, c);
      line(p, 31, 20, 33, 33, c);
      line(p, 9, 0, 20, 14, mix(P.objLight, P.base, 0.4));
      p.rect(0, 0, 4, 3, mix(P.base, CORE.darkest, 0.55));
      p.rect(36, 30, 4, 4, mix(P.base, CORE.darkest, 0.55));
      p.outline(CORE.darkest);
    },
  },
  ashClump: {
    id: 'ashClump',
    name: 'Сгусток пепла',
    role: 'украшение',
    silhouette: 'мелкая неправильная кучка с осыпью',
    w: 30,
    h: 22,
    where: 'в углах и у колонн, повсюду в серии',
    lum: 'дим',
    draw: (p, P) => {
      const r = rng(seedOf('clump'));
      p.disc(13, 14, 8, tint(P.base, 7));
      p.disc(20, 15, 6, tint(P.base, 5));
      p.disc(9, 16, 5, tint(P.base, 5));
      for (let x = 0; x < 30; x++) {
        const top = 10 + Math.round(Math.abs(Math.sin(x / 6)) * 5);
        if (r() < 0.6 && x > 3 && x < 26) p.set(x, top, tint(P.base, 10));
      }
      p.dither(2, 12, 26, 9, tint(P.base, -7), 0.2, r);
      p.dither(4, 6, 22, 6, tint(P.base, 9), 0.12, r);
    },
  },

  /* ── 10 · throne ─────────────────────────────────── */
  banner: {
    id: 'banner',
    name: 'Знамя у стены',
    role: 'фон',
    silhouette: 'вертикальное полотнище на перекладине с рваным низом',
    w: 28,
    h: 64,
    where: 'вдоль обеих стен тронного зала, парами',
    lum: 'дим',
    draw: (p, P) => {
      const cloth = mix(CORE.steel, P.base, 0.5);
      const fold = mix(cloth, CORE.darkest, 0.4);
      p.rect(4, 5, 20, 50, cloth);
      for (let x = 4; x < 24; x++) {
        const wob = Math.round(Math.sin(x / 3) * 1.5);
        const bottom = 55 + wob;
        for (let y = 5; y <= bottom; y++) if (x >= 17 && x <= 21) p.set(x, y, fold);
      }
      for (let x = 4; x < 24; x++) {
        const wob = Math.round(Math.sin(x / 3) * 1.5);
        p.set(x, 56 + wob, mix(cloth, CORE.darkest, 0.55));
        p.set(x, 57 + wob, fold);
      }
      p.rect(0, 0, 28, 5, P.obj);
      p.hline(0, 0, 28, P.objLight);
      p.rect(0, 3, 3, 6, P.objDark);
      p.rect(25, 3, 3, 6, P.objDark);
      p.rect(9, 20, 10, 12, mix(cloth, CORE.steelLight, 0.45));
      p.rect(12, 23, 4, 6, mix(cloth, CORE.darkest, 0.5));
      p.outline(CORE.darkest);
    },
  },
  ashCircle: {
    id: 'ashCircle',
    name: 'Пепельный круг у трона',
    role: 'зона',
    silhouette: 'широкий круглый обод из пепла',
    w: 72,
    h: 72,
    where: 'перед троном — граница финальной сцены',
    lum: 'средний',
    draw: (p, P) => {
      p.ring(36, 36, 28, 35, tint(P.base, 9));
      p.ring(36, 36, 30, 33, tint(P.base, 4));
      const r = rng(seedOf('ashring'));
      for (let i = 0; i < 260; i++) {
        const a = r() * Math.PI * 2;
        const rad = 28 + r() * 7;
        p.set(36 + Math.round(Math.cos(a) * rad), 36 + Math.round(Math.sin(a) * rad), r() < 0.4 ? tint(P.base, -8) : tint(P.base, 10));
      }
      for (let i = 0; i < 60; i++) {
        const a = r() * Math.PI * 2;
        const rad = 10 + r() * 17;
        if (r() < 0.5) p.set(36 + Math.round(Math.cos(a) * rad), 36 + Math.round(Math.sin(a) * rad), tint(P.base, -6));
      }
    },
  },
  columnTrim: {
    id: 'columnTrim',
    name: 'Окантовка колонны (наложить на 64×64)',
    role: 'украшение',
    silhouette: 'квадрат в рамке с четырьмя угловыми метками',
    w: 64,
    h: 64,
    where: 'верхняя кромка колонн тронного зала — смесь, не gold',
    lum: 'средний',
    draw: (p, P) => {
      const brass = mix(CORE.orangeLight, CORE.steel, 0.42);
      const brassHi = mix(CORE.orangeLight, CORE.steelLight, 0.3);
      p.rect(0, 0, 64, 64, P.objDark);
      p.rect(4, 4, 56, 56, mix(P.obj, P.base, 0.3));
      p.frame(4, 4, 56, 56, brass);
      p.hline(5, 5, 54, brassHi);
      p.rect(4, 4, 10, 3, brassHi);
      p.rect(50, 57, 10, 3, mix(brass, CORE.darkest, 0.4));
      for (const [x, y] of [
        [4, 4],
        [56, 4],
        [4, 56],
        [56, 56],
      ]) {
        p.rect(x, y, 4, 4, brassHi);
        p.set(x + 1, y + 1, brass);
      }
      p.rect(20, 20, 24, 24, mix(P.obj, CORE.darkest, 0.35));
      p.hline(20, 20, 24, mix(P.objLight, P.base, 0.3));
      p.outline(CORE.darkest);
    },
  },
  dais: {
    id: 'dais',
    name: 'Подиум трона',
    role: 'зона',
    silhouette: 'широкая ступень с выступающим центром',
    w: 64,
    h: 40,
    where: 'под троном, у задней стены',
    lum: 'средний',
    draw: (p, P) => {
      p.rect(0, 8, 64, 32, mix(P.obj, CORE.darkest, 0.35));
      p.hline(0, 8, 64, P.obj);
      p.rect(6, 2, 52, 26, mix(P.obj, P.base, 0.25));
      p.hline(6, 2, 52, P.objLight);
      p.rect(6, 24, 52, 4, mix(P.obj, CORE.darkest, 0.5));
      p.rect(16, 8, 32, 14, mix(P.obj, CORE.steelLight, 0.25));
      p.hline(16, 8, 32, mix(CORE.steelLight, P.base, 0.3));
      p.frame(16, 8, 32, 14, mix(P.obj, CORE.darkest, 0.45));
      p.hline(0, 39, 64, mix(P.obj, CORE.darkest, 0.6));
      p.outline(CORE.darkest);
    },
  },
};
