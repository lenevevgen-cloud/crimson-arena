import { dashedCircle, dashedRect, drawNumber, Pix } from './engine';
import { CORE, mix, tint, type Art } from './palette';
import { DECOR } from './decor';
import { drawFloor, type FloorCfg } from './tiles';

export const ARENA = { w: 448, h: 272, wall: 8 };

export type ObKind = 'C' | 'K'; // C — колонна 64×64, K — ящик 48×48
export type SceneDef = {
  level: number;
  start: [number, number];
  obstacles: { k: ObKind; x: number; y: number }[];
  decor: { id: string; x: number; y: number }[];
  zones: { x: number; y: number; w: number; h: number; name: string }[];
  bright?: { x: number; y: number; w: number; h: number; name: string };
};

const DIM_CYAN = mix(CORE.cyan, CORE.darkest, 0.6);
const DIM_ORANGE = mix(CORE.orange, CORE.darkest, 0.3);

function column(p: Pix, x: number, y: number, P: Art) {
  p.rect(x + 4, y + 4, 64, 64, mix(P.base, CORE.darkest, 0.45)); // тень справа-снизу
  p.rect(x, y, 60, 60, P.objDark);
  p.rect(x, y, 58, 58, P.obj);
  p.rect(x + 6, y + 6, 46, 46, mix(P.obj, CORE.steelLight, 0.22));
  p.hline(x + 6, y + 6, 46, P.objLight);
  p.vline(x + 6, y + 6, 46, P.objLight);
  p.hline(x + 6, y + 51, 46, P.objDark);
  p.vline(x + 51, y + 6, 46, P.objDark);
  p.rect(x + 20, y + 20, 18, 18, mix(P.obj, CORE.darkest, 0.3));
  p.hline(x + 20, y + 20, 18, P.objLight);
  p.outline(CORE.darkest);
}

function crate(p: Pix, x: number, y: number, P: Art) {
  p.rect(x + 3, y + 3, 48, 48, mix(P.base, CORE.darkest, 0.45));
  p.rect(x, y, 46, 46, P.obj);
  p.hline(x, y, 46, P.objLight);
  p.vline(x, y, 46, P.objLight);
  p.hline(x, y + 45, 46, P.objDark);
  p.vline(x + 45, y, 46, P.objDark);
  p.frame(x + 4, y + 4, 38, 38, mix(P.obj, CORE.darkest, 0.5));
  p.hline(x + 4, y + 22, 38, mix(P.obj, CORE.darkest, 0.5));
  p.vline(x + 22, y + 4, 38, mix(P.obj, CORE.darkest, 0.5));
  p.hline(x + 6, y + 6, 12, P.objLight);
  p.outline(CORE.darkest);
}

export function drawScene(p: Pix, sc: SceneDef, P: Art, floor: FloorCfg) {
  const { w, h, wall } = ARENA;

  // 1 · пол по всей внутренней площади
  drawFloor(p, P, floor, w - wall * 2, h - wall * 2, wall, wall);

  // 2 · тематические зоны: полутон ±6 (в пределах правила 2) + пунктир инфолинией
  for (const z of sc.zones) {
    const c = tint(P.base, 6);
    for (let y = z.y; y < z.y + z.h; y++)
      for (let x = z.x; x < z.x + z.w; x++) p.blend(x, y, c, 0.45);
    dashedRect(p, z.x, z.y, z.w, z.h, DIM_CYAN, 5);
  }

  // 3 · препятствия: стальное семейство, без orange и cyan
  for (const o of sc.obstacles) (o.k === 'C' ? column : crate)(p, o.x, o.y, P);

  // 4 · декор (без коллизий, поверх пола и зон)
  for (const d of sc.decor) {
    const def = DECOR[d.id];
    if (!def) continue;
    const sp = new Pix(def.w, def.h);
    def.draw(sp, P);
    p.blit(sp, d.x, d.y);
  }

  // 5 · точка старта + радиус спокойствия 120 px
  const [sx, sy] = sc.start;
  p.hline(sx - 7, sy, 15, DIM_CYAN);
  p.vline(sx, sy - 7, 15, DIM_CYAN);
  p.set(sx, sy, CORE.cyan);
  dashedCircle(p, sx, sy, 120, DIM_CYAN, 7);

  // 6 · единственная яркая зона экрана
  if (sc.bright) {
    const b = sc.bright;
    dashedCircle(p, b.x + b.w / 2, b.y + b.h / 2, Math.max(b.w, b.h) / 2 + 14, DIM_ORANGE, 7);
  }

  // 7 · стены: свет сверху-слева — верх и лево светлее, низ и право в тени
  const wallTone = mix(CORE.steel, CORE.darkest, 0.55);
  const wallLit = mix(wallTone, CORE.steelLight, 0.55);
  const wallDark = mix(wallTone, CORE.darkest, 0.5);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      if (x >= wall && x < w - wall && y >= wall && y < h - wall) continue;
      p.set(x, y, wallTone);
    }
  p.hline(0, 0, w, wallLit);
  p.vline(0, 0, h, wallLit);
  p.hline(0, h - 1, w, wallDark);
  p.vline(w - 1, 0, h, wallDark);
  p.hline(0, wall - 1, w, wallDark);
  p.vline(wall - 1, 0, h, wallDark);
  p.hline(0, h - wall, w, wallLit);
  p.vline(w - wall, 0, h, wallLit);
  p.frame(0, 0, w, h, CORE.darkest);
  p.frame(wall, wall, w - wall * 2, h - wall * 2, mix(P.base, CORE.darkest, 0.55));

  // 8 · номера зон (растровые цифры, не шрифт)
  let n = 1;
  for (const z of sc.zones) {
    drawNumber(p, n, z.x + 3, z.y + 3, DIM_CYAN, 1);
    n++;
  }
  if (sc.bright) drawNumber(p, 9, sc.bright.x + 3, sc.bright.y + 3, DIM_ORANGE, 1);
}
