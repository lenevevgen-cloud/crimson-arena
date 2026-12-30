import arenaPng from '../assets/grave/arena.png';
import floorPng from '../assets/grave/floor.png';
import maskPng from '../assets/grave/arena_mask.png';
import layoutRaw from '../assets/grave/layout.json?raw';
import readmeRaw from '../assets/grave/README.txt?raw';
import { grave } from '../data/graveManifest';

const spriteMods = import.meta.glob('../assets/grave/sprites/*.png', { eager: true, import: 'default' }) as Record<string, string>;
const silMods = import.meta.glob('../assets/grave/silhouettes/*.png', { eager: true, import: 'default' }) as Record<string, string>;

/** All images are lossless PNG files produced by scripts/build-grave.mjs and served as-is. */
export const ASSETS = { arenaPng, floorPng, maskPng };

/** layout.json / README.txt exactly as written by the build script. */
export { layoutRaw, readmeRaw };

export const spriteSrc = (id: string) => spriteMods[`../assets/grave/sprites/${id}.png`];
export const silSrc = (id: string) => silMods[`../assets/grave/silhouettes/${id}_sil.png`];

export type SpriteInfo = (typeof grave.sprites)[number];
export type LayoutItem = (typeof grave.layout)[number];
export type TypeInfo = (typeof grave.types)[number];

export const typeInfo = (id: string): TypeInfo => grave.types.find((t) => t.id === id) ?? grave.types[0];

export { grave };
