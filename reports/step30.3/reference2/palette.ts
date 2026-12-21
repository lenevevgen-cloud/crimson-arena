/**
 * Palette for the whole asset set.
 *
 * CORE colours are the exact hex values from the brief. Every other tone used by
 * the sprites is DERIVED by mixing core colours with each other (never with
 * white, never with pure black), so the set stays hue-locked and contains no
 * #000000 pixel.
 */

export type RGB = [number, number, number];

export const hexToRgb = (hex: string): RGB => {
  const h = hex.replace('#', '');
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
};

export const rgbToHex = (c: RGB): string =>
  '#' + c.map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');

/** Linear mix of two colours, t = 0 → a, t = 1 → b. */
export const mix = (a: RGB, b: RGB, t: number): RGB => [
  a[0] + (b[0] - a[0]) * t,
  a[1] + (b[1] - a[1]) * t,
  a[2] + (b[2] - a[2]) * t,
];

export const CORE = {
  darkest: '#1c1f2e', // outline + deepest shadow (darkest allowed tone)
  steel: '#4a5b8c',
  steelLight: '#6b7fb0',
  orange: '#e2653f',
  orangeLight: '#f2a25c',
  cyan: '#9fd8f0',
  gold: '#d4a437', // premium tier only
  floor: '#141018', // arena floor, background only
} as const;

const C = Object.fromEntries(Object.entries(CORE).map(([k, v]) => [k, hexToRgb(v)])) as Record<
  keyof typeof CORE,
  RGB
>;

/** Derived tones — every entry is a mix of CORE colours. */
export const TONE = {
  steelDeep: mix(C.steel, C.darkest, 0.65), // premium: 5th steel tone
  steelShadow: mix(C.steel, C.darkest, 0.4),
  steel: C.steel,
  steelLight: C.steelLight,
  steelHi: mix(C.steelLight, C.cyan, 0.4), // premium specular
  orangeShadow: mix(C.orange, C.darkest, 0.4),
  orange: C.orange,
  orangeLight: C.orangeLight,
  clothShadow: mix(C.darkest, C.steel, 0.3),
  clothBase: mix(C.darkest, C.steel, 0.55),
  clothLight: C.steel,
  goldShadow: mix(C.gold, C.darkest, 0.4),
  gold: C.gold,
  goldLight: mix(C.gold, C.orangeLight, 0.5),
  glowMid: mix(C.cyan, C.steel, 0.5), // halo around glowing parts
  cyan: C.cyan,
  darkest: C.darkest,
} as const satisfies Record<string, RGB>;

export type ToneName = keyof typeof TONE;

export const toneHex = (name: ToneName): string => rgbToHex(TONE[name]);

export interface PaletteEntry {
  name: string;
  hex: string;
  tier: 'core' | 'derived' | 'premium';
  recipe?: string;
}

export const PALETTE_TABLE: PaletteEntry[] = [
  { name: 'Darkest (outline)', hex: CORE.darkest, tier: 'core' },
  { name: 'Steel base', hex: CORE.steel, tier: 'core' },
  { name: 'Steel light', hex: CORE.steelLight, tier: 'core' },
  { name: 'Orange', hex: CORE.orange, tier: 'core' },
  { name: 'Orange light', hex: CORE.orangeLight, tier: 'core' },
  { name: 'Cyan rim', hex: CORE.cyan, tier: 'core' },
  { name: 'Gold', hex: CORE.gold, tier: 'premium' },
  { name: 'Steel shadow', hex: toneHex('steelShadow'), tier: 'derived', recipe: 'steel 60% + darkest 40%' },
  { name: 'Steel deep', hex: toneHex('steelDeep'), tier: 'premium', recipe: 'steel 35% + darkest 65%' },
  { name: 'Steel highlight', hex: toneHex('steelHi'), tier: 'premium', recipe: 'steel light 60% + cyan 40%' },
  { name: 'Orange shadow', hex: toneHex('orangeShadow'), tier: 'derived', recipe: 'orange 60% + darkest 40%' },
  { name: 'Cloth shadow', hex: toneHex('clothShadow'), tier: 'derived', recipe: 'darkest 70% + steel 30%' },
  { name: 'Cloth base', hex: toneHex('clothBase'), tier: 'derived', recipe: 'darkest 45% + steel 55%' },
  { name: 'Gold shadow', hex: toneHex('goldShadow'), tier: 'premium', recipe: 'gold 60% + darkest 40%' },
  { name: 'Gold light', hex: toneHex('goldLight'), tier: 'premium', recipe: 'gold 50% + orange light 50%' },
  { name: 'Glow halo', hex: toneHex('glowMid'), tier: 'premium', recipe: 'cyan 50% + steel 50%' },
];
