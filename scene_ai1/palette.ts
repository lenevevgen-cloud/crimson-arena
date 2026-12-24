// Ядро палитры «Пепельная арена». Вне этого списка и линейных смесей двух тонов — ничего.

export type Hex = string;

export const CORE: Record<string, Hex> = {
  darkest: '#1c1f2e',
  steel: '#4a5b8c',
  steelLight: '#6b7fb0',
  orange: '#e2653f',
  orangeLight: '#f2a25c',
  cyan: '#9fd8f0',
  gold: '#d4a437',
};

export const CORE_ORDER = [
  'darkest',
  'steel',
  'steelLight',
  'orange',
  'orangeLight',
  'cyan',
  'gold',
] as const;

export const CORE_ROLE: Record<string, string> = {
  darkest: 'контуры, тени, самый тёмный тон',
  steel: 'базовый металл, тёмный сине-серый',
  steelLight: 'освещённые плоскости металла',
  orange: 'уголь, огонь, телеграф опасности',
  orangeLight: 'горячий блик акцента',
  cyan: 'энергия, иней, холодный свет, инфолинии',
  gold: 'ТОЛЬКО премиум-метки интерфейса · в игровом арте не используется',
};

/** Округление half-to-even (банка Ярдли): 0.5 → ближайший чётный. */
export function rte(x: number): number {
  const q = Math.floor(x);
  const f = x - q;
  if (f > 0.5) return q + 1;
  if (f < 0.5) return q;
  return q % 2 === 0 ? q : q + 1;
}

const hexCache = new Map<string, [number, number, number]>();

export function rgb(hex: Hex): [number, number, number] {
  const hit = hexCache.get(hex);
  if (hit) return hit;
  const v = hex.replace('#', '');
  const out: [number, number, number] = [
    parseInt(v.slice(0, 2), 16),
    parseInt(v.slice(2, 4), 16),
    parseInt(v.slice(4, 6), 16),
  ];
  hexCache.set(hex, out);
  return out;
}

const clamp = (n: number) => Math.max(0, Math.min(255, n));

export function hex(r: number, g: number, b: number): Hex {
  const c = (n: number) => clamp(rte(n)).toString(16).padStart(2, '0');
  return `#${c(r)}${c(g)}${c(b)}`;
}

/** Линейная смесь двух ядерных тонов (и только их). */
export function mix(a: Hex, b: Hex, t: number): Hex {
  const [ar, ag, ab] = rgb(a);
  const [br, bg, bb] = rgb(b);
  return hex(ar + (br - ar) * t, ag + (bg - ag) * t, ab + (bb - ab) * t);
}

export const lum = (c: Hex) => {
  const [r, g, b] = rgb(c);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};

/**
 * Тон с заданным сдвигом яркости относительно базы (для декалей: ±10).
 * Смесь только двух тонов: база → steelLight (светлее) / darkest (темнее).
 */
export function tint(base: Hex, delta: number): Hex {
  const target = lum(base) + delta;
  const to = delta >= 0 ? CORE.steelLight : CORE.darkest;
  const span = lum(to) - lum(base);
  if (span === 0) return base;
  const t = Math.max(0, Math.min(1, (target - lum(base)) / span));
  return mix(base, to, t);
}

/** Тональный набор одной темы: пол, его свет/тень, тело препятствий и декора. */
export type Art = {
  base: Hex;
  floorLight: Hex;
  floorDark: Hex;
  seam: Hex;
  obj: Hex;
  objLight: Hex;
  objDark: Hex;
  outline: Hex;
};

export function art(base: Hex): Art {
  return {
    base,
    floorLight: mix(base, CORE.steelLight, 0.3),
    floorDark: mix(base, CORE.darkest, 0.45),
    seam: mix(base, CORE.darkest, 0.68),
    obj: mix(CORE.steel, base, 0.3),
    objLight: mix(CORE.steelLight, base, 0.2),
    objDark: mix(CORE.darkest, base, 0.3),
    outline: mix(CORE.darkest, base, 0.12),
  };
}

/** Свет сверху-слева: верхняя кромка светлее, нижняя и правая — в тени. */
export const TOP_LIGHT = CORE.steelLight;

/** Фактические базы пола уровней (реальные значения игры). */
export const LEVEL_BASE: Record<number, Hex> = {
  1: '#1c1e23', // швы/бетон (28,30,35)
  2: mix(CORE.steel, CORE.darkest, 0.55), // дерево — предложенный тон
  3: CORE.steel, // сталь #4a5b8c
  4: mix(CORE.darkest, CORE.orange, 0.2), // земля — предложенный тон
  5: '#1c1e23', // пепел (28,30,35)
  6: '#606c7c', // (96,108,124)
  7: '#322a24', // (50,42,36)
  8: '#967c54', // песок (150,124,84)
  9: '#383640', // (56,54,64)
  10: '#682228', // (104,34,40)
};
