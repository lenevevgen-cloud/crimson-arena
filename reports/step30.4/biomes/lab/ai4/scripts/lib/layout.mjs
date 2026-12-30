// layout.mjs — LAYOUT recalculated for the 1280×720 build canvas.
// Coordinates are in arena pixels. Sprites form clusters of 2–3 along the
// walls and in the mid ring; the central rect (~28% of area) stays empty.
import { SPRITE_DEFS } from './sprites.mjs';

export const ARENA_W = 1280;
export const ARENA_H = 720;
export const FLOOR_W = 1536; // regenerated wide background (16:9)
export const FLOOR_H = 864;

export const WALL_BAND = 72; // perimeter collision band (== mask)
// Placement box limits: clear of the collision mask with a small gap.
export const LIMITS = { x0: WALL_BAND + 8, y0: WALL_BAND + 6, x1: ARENA_W - WALL_BAND - 4, y1: ARENA_H - WALL_BAND - 4 };
// Central free region: 718×360 = 258 480 px = 28.04 % of 1280×720.
export const CENTER = { x: 281, y: 180, w: 718, h: 360 };
export const HERO = { size: 68, x: 606, y: 326 };

// id, top-left in arena space, group
const L = [
  // —— west wall, top → bottom ——
  { id: 's07', x: 80, y: 128, group: 'g1' },
  { id: 's17', x: 92, y: 216, group: 'g1' },
  { id: 's13', x: 180, y: 218, group: 'g1' },
  { id: 's05', x: 86, y: 330, group: 'g2' },
  { id: 's18', x: 210, y: 346, group: 'g2' },
  { id: 's09', x: 150, y: 452, group: 'g2' },
  { id: 's06', x: 80, y: 550, group: 'g3' },
  { id: 's19', x: 222, y: 554, group: 'g3' },
  // —— east wall, top → bottom ——
  { id: 's02', x: 1064, y: 78, group: 'g6' },
  { id: 's03', x: 1036, y: 232, group: 'g6' },
  { id: 's21', x: 1010, y: 356, group: 'g7' },
  { id: 's15', x: 1076, y: 352, group: 'g7' },
  { id: 's01', x: 1038, y: 486, group: 'g7' },
  // —— north wall row ——
  { id: 's12', x: 300, y: 86, group: 'g4' },
  { id: 's08', x: 452, y: 80, group: 'g4' },
  { id: 's24', x: 576, y: 78, group: 'g5' },
  { id: 's22', x: 734, y: 80, group: 'g5' },
  { id: 's04', x: 828, y: 82, group: 'g5' },
  // —— south wall row ——
  { id: 's11', x: 292, y: 544, group: 'g8' },
  { id: 's14', x: 392, y: 548, group: 'g8' },
  { id: 's20', x: 498, y: 552, group: 'g8' },
  { id: 's16', x: 614, y: 546, group: 'g9' },
  { id: 's23', x: 748, y: 542, group: 'g9' },
  { id: 's10', x: 886, y: 556, group: 'g9' },
];

export const GROUPS = [
  { id: 'g1', title: 'Северо-западный завал с колонной', items: ['s07', 's17', 's13'] },
  { id: 'g2', title: 'Клеть у западной лужи', items: ['s05', 's18', 's09'] },
  { id: 'g3', title: 'Юго-западный подвал', items: ['s06', 's19'] },
  { id: 'g4', title: 'Северные стенды', items: ['s12', 's08'] },
  { id: 'g5', title: 'Северная стена: механизмы и верстак', items: ['s24', 's22', 's04'] },
  { id: 'g6', title: 'Северо-восточный резервуар', items: ['s02', 's03'] },
  { id: 'g7', title: 'Восточный очаг и разлив', items: ['s21', 's15', 's01'] },
  { id: 'g8', title: 'Южные стойки и кадка', items: ['s11', 's14', 's20'] },
  { id: 'g9', title: 'Южные механизмы и бой', items: ['s16', 's23', 's10'] },
];

const defById = new Map(SPRITE_DEFS.map((d) => [d.id, d]));

export function buildEntries() {
  return L.map((p) => {
    const def = defById.get(p.id);
    if (!def) throw new Error(`LAYOUT references unknown sprite ${p.id}`);
    return {
      id: def.id,
      type: def.type,
      variant: def.variant,
      name: def.name,
      slug: def.slug,
      file: `sprites/${def.id}-${def.slug}.png`,
      silhouette: `silhouettes/${def.id}-${def.slug}.png`,
      x: p.x,
      y: p.y,
      w: def.w,
      h: def.h,
      group: p.group,
      footprint: { cx: Math.round(p.x + def.w / 2), cy: Math.round(p.y + def.h * 0.82), rx: Math.round(def.w * 0.42), ry: Math.round(def.h * 0.2) },
    };
  });
}

function rectIntersection(a, b) {
  const x0 = Math.max(a.x, b.x), y0 = Math.max(a.y, b.y);
  const x1 = Math.min(a.x + a.w, b.x + b.w), y1 = Math.min(a.y + a.h, b.y + b.h);
  if (x1 <= x0 || y1 <= y0) return 0;
  return (x1 - x0) * (y1 - y0);
}

// Validate all geometric checks. Returns { ok, violations, entries }.
export function validateLayout(entries = buildEntries()) {
  const violations = [];
  const centerRect = CENTER;
  for (const e of entries) {
    if (e.x < LIMITS.x0 || e.y < LIMITS.y0 || e.x + e.w > LIMITS.x1 || e.y + e.h > LIMITS.y1) {
      violations.push(`bounds: ${e.id} box [${e.x},${e.y},${e.w},${e.h}] outside limits [${LIMITS.x0},${LIMITS.y0}..${LIMITS.x1},${LIMITS.y1}]`);
    }
    const hit = rectIntersection(e, centerRect);
    if (hit > 0) violations.push(`center-28%: ${e.id} intersects free center by ${hit}px²`);
  }
  for (let i = 0; i < entries.length; i++) {
    for (let j = i + 1; j < entries.length; j++) {
      const area = rectIntersection(entries[i], entries[j]);
      if (area > 0) violations.push(`overlap: ${entries[i].id} × ${entries[j].id} intersect ${area}px²`);
    }
  }
  const groupIds = new Set(GROUPS.map((g) => g.id));
  for (const e of entries) if (!groupIds.has(e.group)) violations.push(`group: ${e.id} -> unknown ${e.group}`);
  const grouped = GROUPS.flatMap((g) => g.items);
  if (grouped.length !== entries.length || new Set(grouped).size !== entries.length) {
    violations.push('groups: every sprite must appear exactly once in GROUPS');
  }
  return { ok: violations.length === 0, violations, entries };
}

export const centerAreaPct = (CENTER.w * CENTER.h) / (ARENA_W * ARENA_H) * 100;
