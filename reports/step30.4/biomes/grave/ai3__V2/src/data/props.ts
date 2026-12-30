import placements from "./placements.json";
import spritesMeta from "./sprites.json";
import stats from "./stats.json";
import floorUrl from "../assets/arena/floor.webp";

export const FLOOR = floorUrl;

const spriteFiles = import.meta.glob("../assets/arena/sprites/*.webp", {
  eager: true,
  import: "default",
}) as Record<string, string>;
const silhouetteFiles = import.meta.glob("../assets/arena/silhouettes/*.webp", {
  eager: true,
  import: "default",
}) as Record<string, string>;

function pick(files: Record<string, string>, id: string): string {
  const key = Object.keys(files).find((k) => k.endsWith(`/${id}.webp`));
  if (!key) throw new Error(`asset not found: ${id}`);
  return files[key];
}

type SpriteMeta = { w: number; h: number; aspect: number };
const meta = spritesMeta as unknown as Record<string, SpriteMeta>;

export const ARENA_W = placements.arena.w;
export const ARENA_H = placements.arena.h;
/** центральная зона, которую оставляем свободнее: [x0, y0, x1, y1] */
export const CENTER_ZONE = placements.centerZone as [number, number, number, number];
export const PLAY_AREA = placements.playArea as [number, number, number, number];
export const STATS = stats as {
  items: number;
  types: number;
  sizeMin: number;
  sizeMax: number;
  hero: number;
  arenaW: number;
  arenaH: number;
  masterW: number;
  masterH: number;
  orangePct: number;
  centerCover: number;
  wholeCover: number;
  tileLumaMin: number;
  tileLumaMax: number;
  tileLumaSpread: number;
  lumaFloor: number;
  lumaArena: number;
  lumaArenaP2: number;
  lumaArenaP98: number;
  heroPctOfWidth: number;
};
export const HERO_SIZE = STATS.hero;
export const HERO_START: [number, number] = [
  placements.heroAt[0],
  placements.heroAt[1],
];

export type PropDef = {
  id: string;
  title: string;
  note: string;
  sprite: string;
  silhouette: string;
  w: number;
  h: number;
  aspect: number;
  placedMin: number;
  placedMax: number;
  count: number;
};

const COPY: Record<string, [string, string]> = {
  stone_cross: ["Крест каменный", "Сбитые лучи, мох в трещинах, ступенчатое основание."],
  rounded_slab: ["Скруглённая плита", "Арочный верх, стёртая резьба, лишайник по кромке."],
  ledger_slab: ["Надгробная плита лежачая", "Плита вровень с землёй, медальон и трещины по диагонали."],
  broken_headstone: ["Сломанное надгробие", "Верх расколот, обломки лежат рядом в траве."],
  obelisk: ["Обелиск", "Гранёный столб на пьедестале, самый высокий силуэт."],
  sarcophagus: ["Саркофаг каменный", "Тяжёлый короб с резной крышкой и крестом."],
  iron_fence: ["Секция кованой ограды", "Копья, завитки, каменные столбы, рыжая ржавчина."],
  skull_ground: ["Череп в земле", "Полузасыпан, комья и мох на челюсти."],
  bone_scatter: ["Россыпь костей", "Грудная клетка, бедренные и мелкие кости."],
  dry_root: ["Сухой корень", "Переплетённые корни, вывернутые из земли."],
  withered_bush: ["Увядший куст", "Сухие ветки с редкими бурыми листьями."],
  lantern: ["Кладбищенский фонарь", "Кованый фонарь на каменной тумбе, тёплый огонь внутри."],
  rubble: ["Бой камня", "Куча битых блоков и плит с мхом."],
  arched_stele: ["Стела с крестом", "Короткая плита с рельефным крестом."],
  urn: ["Надгробная урна", "Расколотая ваза на низком постаменте."],
  broken_fence: ["Сломанная ограда", "Секция вывернута, не хватает прутьев."],
};

export const PROPS: PropDef[] = Object.keys(meta).map((id) => {
  const m = meta[id];
  const sizes = placements.items.filter((p) => p.id === id).map((p) => p.size);
  const [title, note] = COPY[id] ?? [id, ""];
  return {
    id,
    title,
    note,
    sprite: pick(spriteFiles, id),
    silhouette: pick(silhouetteFiles, id),
    w: m.w,
    h: m.h,
    aspect: m.aspect,
    placedMin: sizes.length ? Math.min(...sizes) : 0,
    placedMax: sizes.length ? Math.max(...sizes) : 0,
    count: sizes.length,
  };
});

const propById = new Map(PROPS.map((p) => [p.id, p]));

export type Placement = {
  uid: string;
  id: string;
  title: string;
  x: number;
  y: number;
  size: number;
  rot: number;
  flip: boolean;
  sprite: string;
  silhouette: string;
  aspect: number;
  w: number;
  h: number;
};

export const PLACEMENTS: Placement[] = placements.items.map((it, i) => {
  const def = propById.get(it.id)!;
  const flip = Boolean((it as { flip?: boolean }).flip);
  const rot = it.rot ?? 0;
  return {
    uid: `${it.id}-${i}`,
    id: it.id,
    title: def.title,
    x: it.x,
    y: it.y,
    size: it.size,
    rot,
    flip,
    sprite: def.sprite,
    silhouette: def.silhouette,
    aspect: def.aspect,
    w: def.aspect >= 1 ? it.size : it.size * def.aspect,
    h: def.aspect >= 1 ? it.size / def.aspect : it.size,
  };
});

export const PALETTE: { hex: string; name: string }[] = [
  { hex: "#241c13", name: "умбра" },
  { hex: "#3b3020", name: "земля" },
  { hex: "#5a4831", name: "грунт" },
  { hex: "#7d6849", name: "охра" },
  { hex: "#565c3a", name: "мох" },
  { hex: "#8f8776", name: "камень" },
  { hex: "#cfc1a4", name: "кость" },
  { hex: "#26221d", name: "железо" },
  { hex: "#a4552a", name: "ржавчина · ≤3%" },
];
