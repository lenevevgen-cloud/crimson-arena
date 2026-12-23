/**
 * Документированная палитра сцены «Пепельная Арена».
 *
 * КЛЮЧЕВОЙ ПРИНЦИП: сцена рисуется в ИНДЕКСНОМ буфере, где каждый пиксель хранит
 * индекс в таблице `SCENE_PALETTE`. Поэтому в сцене физически не может появиться
 * цвет, которого нет в этой таблице — ни градиента, ни полупрозрачного блендинга.
 *
 * Базовые цвета (жёсткое ТЗ):
 *   #141018 — пол арены
 *   #1c1f2e — контур / самый тёмный тон (чистого #000000 в сцене нет)
 *   #4a5b8c — ядро стальной базы
 *   #6b7fb0 — светлая сталь
 *   #e2653f — тёплый оранжевый
 *   #f2a25c — тёплый блик
 *   #9fd8f0 — холодный циан (рим, дымка, аварийные огни)
 *   #d4a437 — золото: ТОЛЬКО премиум-акцент, в фоне сцены не используется
 *
 * Все остальные тон�� — ДОКУМЕНТИРОВАННЫЕ СМЕСИ: mix(A, B, t) = A + (B - A) * t
 * с фиксированным округлением (детерминизм). Формула записана в поле `formula`.
 */

export type Rgb = [number, number, number];

export const CORE_HEX = {
  FLOOR: '#141018',
  INK: '#1c1f2e',
  STEEL: '#4a5b8c',
  STEEL_L: '#6b7fb0',
  ORANGE: '#e2653f',
  ORANGE_L: '#f2a25c',
  CYAN: '#9fd8f0',
  GOLD: '#d4a437',
} as const;

export function hexToRgb(hex: string): Rgb {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function rgbToHex(c: Rgb): string {
  return '#' + c.map((v) => Math.max(0, Math.min(255, v)).toString(16).padStart(2, '0')).join('');
}

/** Линейное смешивание: t = 0 → a, t = 1 → b. Округление фиксированное. */
export function mix(a: Rgb, b: Rgb, t: number): Rgb {
  const k = Math.max(0, Math.min(1, t));
  return [
    Math.round(a[0] + (b[0] - a[0]) * k),
    Math.round(a[1] + (b[1] - a[1]) * k),
    Math.round(a[2] + (b[2] - a[2]) * k),
  ];
}

export function mixHex(aHex: string, bHex: string, t: number): string {
  return rgbToHex(mix(hexToRgb(aHex), hexToRgb(bHex), t));
}

export interface PaletteEntry {
  key: string;
  hex: string;
  formula: string;
  note: string;
}

function mixEntry(
  key: string,
  a: string,
  b: string,
  t: number,
  note: string,
  formula?: string
): PaletteEntry {
  return {
    key,
    hex: mixHex(a, b, t),
    formula: formula ?? `mix(${a}, ${b}, ${t.toFixed(2)})`,
    note,
  };
}

/**
 * Полная таблица сцены. Порядок фиксирован — индексы используются в `LIT_CHAIN`.
 */
export const SCENE_PALETTE: PaletteEntry[] = [
  { key: 'FLOOR', hex: CORE_HEX.FLOOR, formula: 'core #141018', note: 'Пол арены — база сцены' },
  mixEntry('FLOOR_D1', CORE_HEX.FLOOR, CORE_HEX.INK, 0.3, 'Уплотнённый грунт, лёгкая тень рельефа'),
  mixEntry('FLOOR_D2', CORE_HEX.FLOOR, CORE_HEX.INK, 0.55, 'Тень рельефа, дно воронки в средней зоне'),
  mixEntry('FLOOR_D3', CORE_HEX.FLOOR, CORE_HEX.INK, 0.8, 'Дно воронки и контактные тени — самый тёмный тон сцены'),
  { key: 'INK', hex: CORE_HEX.INK, formula: 'core #1c1f2e', note: 'Контур, обгоревший металл, провалы обшивки' },
  mixEntry('PACKED', CORE_HEX.STEEL, CORE_HEX.FLOOR, 0.78, 'Утрамбованный холодный грунт, лёгкий синеватый подтон'),
  mixEntry('ASH', CORE_HEX.STEEL, CORE_HEX.FLOOR, 0.45, 'Пепельные наносы, светлее и холоднее пола'),
  mixEntry('STEEL_D1', CORE_HEX.INK, CORE_HEX.STEEL, 0.28, 'Сталь в тени — борт обломка, тёмная обшивка'),
  mixEntry('STEEL_D2', CORE_HEX.INK, CORE_HEX.STEEL, 0.58, 'Сталь в полутени — верхние плоскости обломков'),
  { key: 'STEEL', hex: CORE_HEX.STEEL, formula: 'core #4a5b8c', note: 'Базовая сталь — корпус обломков, ящики, штурвал' },
  { key: 'STEEL_L', hex: CORE_HEX.STEEL_L, formula: 'core #6b7fb0', note: 'Светлая сталь — рёбра, кромки, блики от горизонта' },
  mixEntry('STEEL_W', CORE_HEX.STEEL_L, CORE_HEX.ORANGE_L, 0.3, 'Сталь, подсвеченная огнём (смешение тёплого и холодного)'),
  mixEntry('STEEL_W2', CORE_HEX.STEEL_L, CORE_HEX.ORANGE_L, 0.62, 'Сталь в отсвете костра — сильнее тёплая'),
  mixEntry('SCREE', CORE_HEX.STEEL, CORE_HEX.INK, 0.45, 'Мятый металл, проволока, мелкий мусор'),
  mixEntry('RUST', CORE_HEX.ORANGE, CORE_HEX.INK, 0.8, 'Ржавчина и обугленное железо'),
  mixEntry('DUST_W0', CORE_HEX.ORANGE, CORE_HEX.INK, 0.9, 'Выброшенный тёплый грунт — обод воронки'),
  mixEntry('DUST_W1', CORE_HEX.ORANGE, CORE_HEX.INK, 0.72, 'Тёплый грунт с подсветкой, выброс из воронки'),
  mixEntry('DUST_W2', CORE_HEX.ORANGE, CORE_HEX.INK, 0.52, 'Прогретый выброс грунта, ореол у трещин'),
  mixEntry('EMBER', CORE_HEX.ORANGE, CORE_HEX.INK, 0.4, 'Тлеющий уголь в разломе корпуса'),
  mixEntry('EMBER_HOT', CORE_HEX.ORANGE, CORE_HEX.ORANGE_L, 0.55, 'Раскалённый уголь, искры из разлома'),
  { key: 'ORANGE', hex: CORE_HEX.ORANGE, formula: 'core #e2653f', note: 'Пламя, отметки ящиков, ржавые потёки' },
  { key: 'ORANGE_L', hex: CORE_HEX.ORANGE_L, formula: 'core #f2a25c', note: 'Горячий блик пламени, подсветка краёв' },
  mixEntry('FIRE_HOT', CORE_HEX.ORANGE_L, CORE_HEX.CYAN, 0.72, 'Белое ядро пламени'),
  mixEntry('CYAN_DIM2', CORE_HEX.CYAN, CORE_HEX.FLOOR, 0.82, 'Глухая дымка у горизонта'),
  mixEntry('CYAN_DIM', CORE_HEX.CYAN, CORE_HEX.FLOOR, 0.55, 'Дымка, ореол аварийных огней'),
  { key: 'CYAN', hex: CORE_HEX.CYAN, formula: 'core #9fd8f0', note: 'Аварийные огни, дымка, блики на стали' },
  mixEntry('CYAN_WARM', CORE_HEX.CYAN, CORE_HEX.ORANGE_L, 0.4, 'Смешанный свет: аварийный огонь в отсвете костра'),
  mixEntry('LIT_F0', CORE_HEX.FLOOR, '#302630', 0.42, 'Пол в слабом отсвете костра (уровень 1)'),
  mixEntry('LIT_F1', CORE_HEX.FLOOR, '#4f3132', 0.32, 'Пол в отсвете костра (уровень 2)'),
  mixEntry('LIT_F2', CORE_HEX.FLOOR, '#7c4036', 0.45, 'Пол в сильном отсвете костра (уровень 3)'),
  { key: 'GOLD', hex: CORE_HEX.GOLD, formula: 'core #d4a437', note: 'Премиум-акцент. В фоне сцены НЕ используется' },
];

/** Ключ → индекс палитры. */
export const P = SCENE_PALETTE.reduce((acc, e, i) => {
  acc[e.key as keyof typeof acc] = i;
  return acc;
}, {} as Record<string, number>);

/** HEX всех тонов палитры (в порядке индексов) — для финальной конвертации в RGBA. */
export const SCENE_HEX: string[] = SCENE_PALETTE.map((e) => e.hex);

/**
 * Цепочка освещения: для каждого тона — до трёх «следующих» (ярче/теплее) тонов.
 * Свет костра реализован переходом по цепочке, поэтому новых цветов не появляется.
 */
export const LIT_CHAIN: number[][] = SCENE_PALETTE.map((e) => {
  switch (e.key) {
    case 'FLOOR':
      return [P.LIT_F0, P.LIT_F1, P.LIT_F2];
    case 'FLOOR_D1':
      return [P.FLOOR, P.LIT_F0, P.LIT_F1];
    case 'FLOOR_D2':
      return [P.FLOOR_D1, P.FLOOR, P.LIT_F0];
    case 'FLOOR_D3':
      return [P.FLOOR_D2, P.FLOOR_D1, P.FLOOR];
    case 'INK':
      return [P.FLOOR_D3, P.FLOOR_D2, P.FLOOR_D1];
    case 'PACKED':
      return [P.FLOOR_D1, P.LIT_F0, P.LIT_F1];
    case 'ASH':
      return [P.PACKED, P.FLOOR, P.LIT_F0];
    case 'STEEL_D1':
      return [P.STEEL_D2, P.STEEL, P.STEEL_W];
    case 'STEEL_D2':
      return [P.STEEL, P.STEEL_L, P.STEEL_W];
    case 'STEEL':
      return [P.STEEL_L, P.STEEL_W, P.STEEL_W2];
    case 'STEEL_L':
      return [P.STEEL_W, P.STEEL_W2, P.STEEL_W2];
    case 'STEEL_W':
    case 'STEEL_W2':
      return [P.STEEL_W2, P.STEEL_W2, P.STEEL_W2];
    case 'SCREE':
      return [P.STEEL_D1, P.STEEL_D2, P.STEEL];
    case 'RUST':
      return [P.DUST_W0, P.DUST_W1, P.DUST_W2];
    case 'DUST_W0':
      return [P.DUST_W1, P.DUST_W2, P.EMBER];
    case 'DUST_W1':
      return [P.DUST_W2, P.EMBER, P.EMBER_HOT];
    case 'DUST_W2':
      return [P.EMBER, P.EMBER_HOT, P.ORANGE];
    case 'EMBER':
      return [P.EMBER_HOT, P.ORANGE, P.ORANGE_L];
    case 'EMBER_HOT':
      return [P.ORANGE, P.ORANGE_L, P.FIRE_HOT];
    case 'ORANGE':
      return [P.ORANGE_L, P.FIRE_HOT, P.CYAN_WARM];
    case 'ORANGE_L':
      return [P.FIRE_HOT, P.CYAN_WARM, P.CYAN_WARM];
    case 'FIRE_HOT':
      return [P.CYAN_WARM, P.CYAN_WARM, P.CYAN_WARM];
    case 'CYAN_DIM2':
      return [P.CYAN_DIM, P.CYAN, P.CYAN_WARM];
    case 'CYAN_DIM':
      return [P.CYAN, P.CYAN_WARM, P.CYAN_WARM];
    case 'CYAN':
    case 'CYAN_WARM':
      return [P.CYAN_WARM, P.CYAN_WARM, P.CYAN_WARM];
    case 'LIT_F0':
      return [P.LIT_F1, P.LIT_F2, P.LIT_F2];
    case 'LIT_F1':
    case 'LIT_F2':
      return [P.LIT_F2, P.LIT_F2, P.LIT_F2];
    default:
      return [P.P, P.P, P.P];
  }
});

/** Индексы, которые запрещено использовать в фоне сцены (премиум-акцент). */
export const PREMIUM_ONLY = new Set<number>([P.GOLD]);
