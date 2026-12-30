import arenaJpg from '../assets/grave/arena.jpg';
import floorJpg from '../assets/grave/floor.jpg';
import maskPng from '../assets/grave/arena_mask.png';
import { grave } from '../data/graveManifest';

const spriteMods = import.meta.glob('../assets/grave/sprites/*.png', { eager: true, import: 'default' }) as Record<string, string>;
const silMods = import.meta.glob('../assets/grave/silhouettes/*.png', { eager: true, import: 'default' }) as Record<string, string>;

export const ASSETS = { arenaJpg, floorJpg, maskPng };

export const spriteSrc = (id: string) => spriteMods[`../assets/grave/sprites/${id}.png`];
export const silSrc = (id: string) => silMods[`../assets/grave/silhouettes/${id}_sil.png`];

export type SpriteInfo = (typeof grave.sprites)[number];
export type LayoutItem = (typeof grave.layout)[number];
export type TypeInfo = (typeof grave.types)[number];

export const typeInfo = (id: string): TypeInfo => grave.types.find((t) => t.id === id) ?? grave.types[0];

export { grave };
