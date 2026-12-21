/**
 * 64x64 battle sprite — "VANGUARD" heavy pulse trooper, right-facing side view.
 *
 * Authored as layered parts (back to front). Each part is a list of horizontal
 * runs [y, x, "chars"] in sprite coordinates, so every pixel is placed
 * explicitly — no scaling, no anti-aliasing, no procedural blobs.
 *
 * Legend
 *   .  transparent            #  outline (darkest tone)
 *   steel   d deep · s shadow · b base · l light · h highlight
 *   orange  o shadow · O base · L light
 *   cloth   f shadow · F base · B light
 *   gold    g shadow · G base · Y light
 *   cyan    c rim/visor · v visor core · w glow halo
 *   trim    t shadow · T base · u light   (orange in the base skin, gold in premium)
 *   k       inset panel        (steel shadow in the base skin, black in premium)
 */
import { CORE, TONE, hexToRgb, type RGB } from './palette';

export const SPRITE_SIZE = 64;
export type Skin = 'base' | 'premium';
export type Run = [y: number, x: number, s: string];

export const CHARACTER = {
  id: 'vanguard',
  name: 'Vanguard',
  role: 'Heavy pulse trooper',
  // The repository shipped no class description, so this is the stand-in.
  // Replace this one block to re-skin the character for another class.
  description:
    'Front-line breacher in sealed plate armour: finned helmet with a wrap-around visor, ' +
    'respirator snout, layered pauldron, power pack with antenna, and a heavy pulse rifle ' +
    'with a vented barrel and an energy cell. Braced wide stance.',
};

/** Diagonal fabric weave: every 4th cloth pixel is pulled one tone darker. */
const weave = (y: number, x: number, s: string): string =>
  [...s].map((ch, i) => (ch === 'F' && (x + i + y) % 4 === 0 ? 'f' : ch)).join('');

const antenna: Run[] = [
  [7, 16, '#'],
  [8, 15, '#L#'],
  [9, 15, '#O#'],
  [10, 15, '###'],
  [11, 15, '#b#'],
  [12, 15, '#b#'],
  [13, 15, '#b#'],
  [14, 15, '#b#'],
  [15, 15, '#b#'],
  [16, 15, '#b#'],
  [17, 15, '#b#'],
  [18, 15, '#b#'],
  [19, 15, '#b#'],
  [20, 15, '#b#'],
  [21, 15, '#b#'],
];

const backpack: Run[] = [
  [22, 15, '#######'],
  [23, 14, '#llllll#'],
  [24, 13, '#llbbbbb#'],
  [25, 13, '#lbbbbbl#'],
  [26, 13, '#lbb#bbb#'],
  [27, 13, '#lbb#sss#'],
  [28, 13, '#lbb#bbb#'],
  [29, 13, '#lbb#sss#'],
  [30, 13, '#lbb#bbb#'],
  [31, 13, '#lbb#sss#'],
  [32, 13, '#lbbbbbs#'],
  [33, 13, '#OLbbbbs#'],
  [34, 13, '#OObbbss#'],
  [35, 14, '#oObbs#'],
  [36, 14, '#sssss#'],
  [37, 15, '######'],
];

const farLeg: Run[] = [
  [44, 20, '#######'],
  [45, 19, '#bssssss#'],
  [46, 19, '#bssssss#'],
  [47, 18, '#bsssssss#'],
  [48, 18, '#bsssssss#'],
  [49, 17, '#bsssssss#'],
  [50, 17, '#bsssssss#'],
  [51, 16, '#bsssoosss#'],
  [52, 16, '#bsssoosss#'],
  [53, 16, '#bsssoooss#'],
  [54, 15, '#bssssso##.#'],
  [55, 15, '#bssssss#.#'],
  [56, 14, '#bssssssb#'],
  [57, 14, '#bssssssb#'],
  [58, 13, '#bsssssssb#'],
  [59, 12, '#bbbbbbbbbb#'],
  [60, 11, '#lbbbbbbbbbbb#'],
  [61, 11, '#bbbbbbbbbbbbb#'],
  [62, 11, '#sssssssssssss#'],
  [63, 12, '#############'],
];

/** Base skin: tattered orange waist sash hanging behind the hip. */
const sash: Run[] = [
  [40, 17, '#######'],
  [41, 16, '#oLOOOO#'],
  [42, 16, '#oOOOOo#'],
  [43, 15, '#ooOOOo#'],
  [44, 15, '#oOoOoo#'],
  [45, 14, '#ooOooo#'],
  [46, 14, '#oOoOoo#'],
  [47, 13, '#oooooo#'],
  [48, 13, '#ooooo##'],
  [49, 12, '#oooo#.#'],
  [50, 12, '#oo#...#'],
  [51, 12, '###'],
];

/** Premium skin: shoulder cape in dark steel cloth with a gold hem. */
const cape: Run[] = (
  [
    [21, 21, '#####'],
    [22, 18, '########'],
    [23, 15, '#bFFFFFF#'],
    [24, 12, '#bFFFFFFFF#'],
    [25, 10, '#bFFfFFFFFF#'],
    [26, 8, '#bFFFFBfFFFFFF#'],
    [27, 7, '#bFFFFFfFFFFFFF#'],
    [28, 6, '#bFFFFFFBfFFFFFF#'],
    [29, 5, '#bFFFFFFfFFFFFFFF#'],
    [30, 5, '#bFFFFFFFFBfFFFFF#'],
    [31, 4, '#bFFFfFFfFFFFFFFF#'],
    [32, 4, '#bFFFBFFfFFFFFFFF#'],
    [33, 4, '#bFFFfFFfFFFFFFFF#'],
    [34, 4, '#bFFFBFFfFFFFFFFF#'],
    [35, 3, '#bFFFFFfFFfFFFFFFF#'],
    [36, 3, '#bFFFFFBFFfFFFFFFF#'],
    [37, 3, '#bFFFFFfFFfFFFFFFF#'],
    [38, 3, '#bFFFFFBFFfFFFFFFF#'],
    [39, 3, '#bFFFFfFFfFFFFFFFF#'],
    [40, 3, '#bFFFFBFFfFFFFFFFF#'],
    [41, 3, '#bFFFFfFFfFFFFFFFF#'],
    [42, 3, '#bFFFFBFFfFFFFFFF#'],
    [43, 3, '#bFFFFFfFFfFFFFFF#'],
    [44, 3, '#bFFFFFBFFfFFFF#'],
    [45, 3, '#bFFFFFfFFfFFFF#'],
    [46, 3, '#YGgGGgGGgGGGg#'],
    [47, 3, '#gGGg#.#gGGg#'],
    [47, 16, '##'],
    [48, 4, '####'],
    [48, 11, '####'],
  ] as Run[]
).map(([y, x, s]) => (y >= 43 && y <= 45 ? [y, x, weave(y, x, s)] : [y, x, s]) as Run);

const nearLeg: Run[] = [
  [44, 31, '##########'],
  [45, 30, '#llbbbbbbb#'],
  [46, 30, '#llbbbbblbb#'],
  [47, 30, '#llbbbbbblbb#'],
  [48, 30, '#lbbbbbbbbbb#'],
  [49, 31, '#bbbbbbbbbb#'],
  [50, 31, '#bbbbbbbbbb#'],
  [51, 32, '#bblllllllc#'],
  [52, 32, '#bbllllllcc#'],
  [53, 32, '#bbllllllbc#'],
  [54, 32, '#sskkkkkkb##'],
  [55, 32, '#sssbbbbb#'],
  [56, 32, '#ssssbbbb#'],
  [57, 32, '#sssbbbbc#'],
  [58, 32, '#bbbbbbbbc#'],
  [59, 31, '#bbbbbbbbbbc#'],
  [60, 31, '#lbbbbbbbbOOc#'],
  [61, 31, '#bbbbbbbbbOOcc#'],
  [62, 31, '#ssssssssssss##'],
  [63, 32, '##############'],
];

const torso: Run[] = [
  [20, 27, '##########'],
  [21, 26, '#llbbbbbbb#'],
  [22, 24, '#lbbbbbbbbbbc#'],
  [23, 22, '##lbbbbbbbbbbbbbc#'],
  [24, 21, '#llbbbbbbbbbbbbbbc#'],
  [25, 21, '#lbbbbbbbbbbbbbbLbc#'],
  [26, 21, '#lbbbbbbbbbbbbbbOcc#'],
  [27, 21, '#bbbbbbbbbbbbbbbObc#'],
  [28, 21, '#bbbbbbbbbbbbbbbbbc#'],
  [29, 21, '#sbbbbbbbbbbbbbbbbc#'],
  [30, 21, '#sbbbbbbbbbbbbbbbbc#'],
  [31, 22, '#sbbbbbbbbbbbbbc#'],
  [32, 22, '#sbbbbbbbbbbbbbc#'],
  [33, 22, '#sbbbbbbbbbbbbc#'],
  [34, 23, '#ssbbbbbbbbbbc#'],
  [35, 23, '#ssbbbbbbbbbbs#'],
  [36, 23, '#sssbbbbbbbbss#'],
  [37, 23, '#sssbbbbbbbbss#'],
  [38, 22, '#uTT#TTTT#TTTTTu#'],
  [39, 22, '#tttttt#uTuttttt#'],
  [40, 22, '#tttttt#ttttttttt#'],
  [41, 21, '#lbbbbbbbbbbbbbbc#'],
  [42, 21, '#lbsbbbbbbbbbbbsc#'],
  [43, 21, '#lbbbbbb#bbbbbbbc#'],
  [44, 21, '#lbbbbbb#bbbbbbbs#'],
  [45, 21, '#sbbbbbb#sbbbbbs#'],
  [46, 22, '########'],
  [46, 30, '#########'],
];

const helmet: Run[] = [
  [3, 21, '##'],
  [4, 21, '#uu#'],
  [5, 22, '#uTt#'],
  [6, 23, '#uTtt#'],
  [7, 24, '#uTtt#####'],
  [8, 25, '#uTtbllllcc#'],
  [9, 25, '#uTtbbllllbc#'],
  [10, 25, '#Ttbbblllbbbc#'],
  [11, 25, '#tbbbbb####bc#'],
  [12, 24, '#lbbblb#vvvvcc#'],
  [13, 24, '#lbbbbl#vvvvvc#'],
  [14, 24, '#bbbbb#########'],
  [15, 24, '#bbbbbb#oLLLoo#'],
  [16, 24, '#sbbbbb#oOOOOoo#'],
  [17, 25, '#sbbbbb#soooo#'],
  [18, 25, '#ssssss#####'],
  [19, 26, '##########'],
];

const helmetP: Run[] = [
  [3, 21, '##'],
  [4, 21, '#YY#'],
  [5, 22, '#YGg#'],
  [6, 23, '#YGGg#'],
  [7, 24, '#YGGg#####'],
  [8, 25, '#YGGgbllllcc#'],
  [9, 25, '#YGggbllllbc#'],
  [10, 25, '#Gggbblllbbbc#'],
  [11, 25, '#gbbbbbwwwwbc#'],
  [12, 24, '#hbbblb#vvvvcc#'],
  [13, 24, '#hbbbbl#vvvvvc#'],
  [14, 24, '#bbbbb#wwwww####'],
  [15, 24, '#bbbbbb#gYYYgg#'],
  [16, 24, '#sbbbbb#gGGGGgg#'],
  [17, 25, '#sbbbbb#sgggg#'],
  [18, 25, '#ddssss#####'],
  [19, 26, '##########'],
];

const rifle: Run[] = [
  [25, 38, '#######'],
  [26, 37, '#llllllc#'],
  [27, 37, '#bbbbbbcc#'],
  [28, 32, '################'],
  [29, 31, '#lllllllllllllll#'],
  [29, 48, '##########'],
  [29, 58, '#####'],
  [30, 31, '#lbbbbbbbbbbbbbb#'],
  [30, 48, 'lllOOOOlll'],
  [30, 58, '#bbb#'],
  [31, 27, '####'],
  [31, 31, '#lbbbbbbbbbbbbbb#'],
  [31, 48, 'bbbOOOObbb'],
  [31, 58, '#b#b#'],
  [32, 26, '#ssss'],
  [32, 31, '#bbbbbb#bbbbOLbb#'],
  [32, 48, 'sssOOOsss'],
  [32, 58, '#b#b#'],
  [33, 26, '#ssss'],
  [33, 31, '#bbbbbb#bbbbbbbb#'],
  [33, 48, 'lbbbbbbbbb'],
  [33, 58, '#sss#'],
  [34, 26, '#ssss'],
  [34, 31, '#sbbbbbbbbbbbbbs#'],
  [34, 48, 'bbbbbbbbbb'],
  [34, 58, '#####'],
  [35, 26, '#####'],
  [35, 31, '#sssssssssssssss#'],
  [35, 48, 'sbbbbbbbbs'],
  [36, 32, '###############'],
  [36, 48, '##########'],
  [36, 50, '#sss#'],
  [37, 50, '#sbs#'],
  [38, 50, '#####'],
  [37, 42, '#oLOo#'],
  [38, 42, '#oOOo#'],
  [39, 42, '#oooo#'],
  [40, 42, '######'],
];

const rifleP: Run[] = [
  [25, 38, '#######'],
  [26, 37, '#hhhhhhc#'],
  [27, 37, '#llllllcc#'],
  [28, 32, '################'],
  [29, 31, '#lllllllllllllll#'],
  [29, 48, '##########'],
  [29, 58, '#####'],
  [30, 31, '#lbbbbbbbbbbbbbb#'],
  [30, 48, 'lllLLLLlll'],
  [30, 58, '#bbb#'],
  [31, 27, '####'],
  [31, 31, '#lbbbbbbbbbbbbbb#'],
  [31, 48, 'bbbLLLLbbb'],
  [31, 58, '#b#b#'],
  [32, 26, '#sGss'],
  [32, 31, '#bbbbbb#bbbbLLbb#'],
  [32, 48, 'sssOOOsss'],
  [32, 58, '#b#b#'],
  [33, 26, '#sGss'],
  [33, 31, '#bbbbbb#bbbbbbbb#'],
  [33, 48, 'lbYYbbbbbb'],
  [33, 58, '#sss#'],
  [34, 26, '#ssss'],
  [34, 31, '#sbbbbbbbbbbbbbs#'],
  [34, 48, 'bbGGbbbbbb'],
  [34, 58, '#####'],
  [35, 26, '#####'],
  [35, 31, '#ddddsssssssssss#'],
  [35, 48, 'sbbbbbbbbs'],
  [36, 32, '###############'],
  [36, 48, '##########'],
  [36, 50, '#sss#'],
  [37, 50, '#sbs#'],
  [38, 50, '#####'],
  [37, 42, '#OLLO#'],
  [38, 42, '#oLLo#'],
  [39, 42, '#oOOo#'],
  [40, 42, '######'],
];

const upperArm: Run[] = [
  [33, 27, '#lbbbb#'],
  [34, 27, '#lbbbb#'],
  [35, 27, '#sbbbb#'],
  [36, 27, '#ss'],
  [37, 27, '#ss'],
];

const forearm: Run[] = [
  [34, 31, '#######'],
  [35, 30, '#llllll#'],
  [36, 29, '#llbbbbb#'],
  [37, 29, '#lbbbbbb#'],
  [38, 30, '#sbbbbb#'],
  [39, 31, '######'],
];

const forearmP: Run[] = [
  [34, 31, '#######'],
  [35, 30, '#llllll#'],
  [36, 29, '#llbYYbb#'],
  [37, 29, '#lbGGbbb#'],
  [38, 30, '#sbbbbb#'],
  [39, 31, '######'],
];

const hand: Run[] = [
  [35, 37, '######'],
  [36, 37, '#bbbs#'],
  [37, 37, '#bbss#'],
  [38, 37, '#ssss#'],
  [39, 37, '######'],
];

const arm: Run[] = [
  [21, 26, '#######'],
  [22, 24, '##llllll##'],
  [23, 23, '#lllllllll#'],
  [24, 22, '#llllllllllc#'],
  [25, 22, '#llbbbbbbbbc#'],
  [26, 22, '#lbbbbbbblbc#'],
  [27, 22, '#bsbbbbbbblc#'],
  [28, 22, '#uTTTTTTTTTu#'],
  [29, 22, '#ttttttttttt#'],
  [30, 23, '##bbbbbbbb##'],
  [31, 24, '#sbbbbbbbb#'],
  [32, 25, '##ssssss##'],
  ...upperArm,
  ...forearm,
  ...hand,
];

const armP: Run[] = [
  [21, 26, '#######'],
  [22, 24, '##hhhhll##'],
  [23, 23, '#hhwvvvvwll#'],
  [24, 22, '#hbbbbbbbbbc#'],
  [25, 22, '#lbbbGYGbbbc#'],
  [26, 22, '#lbbbbYbbblc#'],
  [27, 22, '#bsbbbbbbblc#'],
  [28, 22, '#uYYYYYYYYYu#'],
  [29, 22, '#kkkkkkkkkkk#'],
  [30, 23, '##bbbbbbbb##'],
  [31, 24, '#dsbbbbbbb#'],
  [32, 25, '##ddssss##'],
  ...upperArm,
  ...forearmP,
  ...hand,
];

export interface PartDef {
  name: string;
  skin: Skin | 'both';
  runs: Run[];
}

/** Draw order: back to front. */
export const PARTS: PartDef[] = [
  { name: 'cape', skin: 'premium', runs: cape },
  { name: 'antenna', skin: 'both', runs: antenna },
  { name: 'backpack', skin: 'both', runs: backpack },
  { name: 'farLeg', skin: 'both', runs: farLeg },
  { name: 'sash', skin: 'base', runs: sash },
  { name: 'nearLeg', skin: 'both', runs: nearLeg },
  { name: 'torso', skin: 'both', runs: torso },
  { name: 'helmet', skin: 'base', runs: helmet },
  { name: 'helmetP', skin: 'premium', runs: helmetP },
  { name: 'rifle', skin: 'base', runs: rifle },
  { name: 'rifleP', skin: 'premium', runs: rifleP },
  { name: 'arm', skin: 'base', runs: arm },
  { name: 'armP', skin: 'premium', runs: armP },
];

export interface Sprite64 {
  size: number;
  /** rows of single-character cells, '.' = transparent */
  chars: string[];
  /** index into PARTS for every pixel, -1 = transparent */
  part: Int8Array;
}

export const CELL_CHARS = '.#dsblhoOLfFBgGYcvwtTuk'.split('');
const VALID = new Set(CELL_CHARS);

export function composeSprite(skin: Skin): Sprite64 {
  const N = SPRITE_SIZE;
  const grid: string[][] = Array.from({ length: N }, () => Array(N).fill('.'));
  const part = new Int8Array(N * N).fill(-1);
  PARTS.forEach((p, pi) => {
    if (p.skin !== 'both' && p.skin !== skin) return;
    for (const [y, x, s] of p.runs) {
      if (y < 0 || y >= N || x < 0 || x + s.length > N) {
        throw new Error(`part ${p.name}: run [${y},${x},"${s}"] leaves the 64x64 grid`);
      }
      for (let i = 0; i < s.length; i++) {
        if (!VALID.has(s[i])) throw new Error(`part ${p.name}: unknown cell '${s[i]}'`);
        if (s[i] === '.') continue;
        grid[y][x + i] = s[i];
        part[y * N + x + i] = pi;
      }
    }
  });
  return { size: N, chars: grid.map((r) => r.join('')), part };
}

const rgb = (hex: string): RGB => hexToRgb(hex);

export function colorFor(ch: string, skin: Skin): RGB | null {
  const premium = skin === 'premium';
  switch (ch) {
    case '.':
      return null;
    case '#':
      return TONE.darkest;
    case 'd':
      return TONE.steelDeep;
    case 's':
      return TONE.steelShadow;
    case 'b':
      return TONE.steel;
    case 'l':
      return TONE.steelLight;
    case 'h':
      return TONE.steelHi;
    case 'o':
      return TONE.orangeShadow;
    case 'O':
      return TONE.orange;
    case 'L':
      return TONE.orangeLight;
    case 'f':
      return TONE.clothShadow;
    case 'F':
      return TONE.clothBase;
    case 'B':
      return TONE.clothLight;
    case 'g':
      return TONE.goldShadow;
    case 'G':
      return TONE.gold;
    case 'Y':
      return TONE.goldLight;
    case 'c':
    case 'v':
      return TONE.cyan;
    case 'w':
      return TONE.glowMid;
    case 't':
      return premium ? TONE.goldShadow : TONE.orangeShadow;
    case 'T':
      return premium ? TONE.gold : TONE.orange;
    case 'u':
      return premium ? TONE.goldLight : TONE.orangeLight;
    case 'k':
      return premium ? TONE.darkest : TONE.steelShadow;
    default:
      throw new Error(`unknown cell '${ch}'`);
  }
}

/** Flat RGBA buffer, row-major, 4 bytes per pixel. */
export interface Bitmap {
  w: number;
  h: number;
  data: Uint8ClampedArray;
}

export function spriteToBitmap(s: Sprite64, skin: Skin): Bitmap {
  const N = s.size;
  const data = new Uint8ClampedArray(N * N * 4);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      const c = colorFor(s.chars[y][x], skin);
      if (!c) continue;
      const o = (y * N + x) * 4;
      data[o] = c[0];
      data[o + 1] = c[1];
      data[o + 2] = c[2];
      data[o + 3] = 255;
    }
  }
  return { w: N, h: N, data };
}

/** Flat single-colour silhouette (for the small-size readability test). */
export function spriteSilhouette(s: Sprite64, color: string = CORE.steelLight): Bitmap {
  const N = s.size;
  const c = rgb(color);
  const data = new Uint8ClampedArray(N * N * 4);
  for (let y = 0; y < N; y++) {
    for (let x = 0; x < N; x++) {
      if (s.chars[y][x] === '.') continue;
      const o = (y * N + x) * 4;
      data[o] = c[0];
      data[o + 1] = c[1];
      data[o + 2] = c[2];
      data[o + 3] = 255;
    }
  }
  return { w: N, h: N, data };
}

export function bitmapBounds(b: Bitmap): { x0: number; y0: number; x1: number; y1: number } {
  let x0 = b.w,
    y0 = b.h,
    x1 = -1,
    y1 = -1;
  for (let y = 0; y < b.h; y++) {
    for (let x = 0; x < b.w; x++) {
      if (b.data[(y * b.w + x) * 4 + 3] === 0) continue;
      if (x < x0) x0 = x;
      if (x > x1) x1 = x;
      if (y < y0) y0 = y;
      if (y > y1) y1 = y;
    }
  }
  return { x0, y0, x1, y1 };
}
