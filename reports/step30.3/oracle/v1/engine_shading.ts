// Оракул затенения движка v1: shadeLayer, directionalDepth, maxYFromSolid, PixelGrid.part (фиктивные части).
// reference/engine.ts не меняется: скрипт пишет временную копию с дополнительным экспортом в /tmp.
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/oracle/v1/engine_shading.ts > /tmp/oracle_v1_shading.json
import { readFileSync, writeFileSync } from 'node:fs';
const src = readFileSync('/home/user/crimson-arena/reports/step30.3/reference/engine.ts', 'utf8');
writeFileSync('/tmp/tsx_oracle/engine_export.ts', src + '\nexport { shadeLayer, directionalDepth, maxYFromSolid };\n');
const E: any = require('/tmp/tsx_oracle/engine_export.ts');
const { Painter, PixelGrid, computeEdgeDist, C } = E;

function mulberry(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rnd = mulberry(77001);
const ri = (a: number, b: number) => Math.floor(a + rnd() * (b - a + 1));
const rf = (a: number, b: number) => Math.round((a + rnd() * (b - a)) * 1000) / 1000;

const KINDS = ['steel', 'steelDark', 'orange', 'suit', 'visor', 'gold', 'plain'];
const out: any = { shade: [], dd: [], parts: [] };

// directionalDepth: случайные запросы на случайных solid-масках
for (let k = 0; k < 4; k++) {
  const W = k < 2 ? 64 : 192;
  const solid = new Uint8Array(W * W);
  for (let i = 0; i < 5; i++) {
    const cx = ri(0, W - 1), cy = ri(0, W - 1), r = ri(4, W / 3);
    for (let y = Math.max(0, cy - r); y < Math.min(W, cy + r); y++)
      for (let x = Math.max(0, cx - r); x < Math.min(W, cx + r); x++)
        if ((x - cx) ** 2 + (y - cy) ** 2 <= r * r) solid[y * W + x] = 1;
  }
  const q: any[] = [];
  for (let n = 0; n < 60; n++) {
    const x = ri(0, W - 1), y = ri(0, W - 1);
    const ang = rnd() * Math.PI * 2;
    const ux = Math.round(Math.cos(ang) * 1000) / 1000, uy = Math.round(Math.sin(ang) * 1000) / 1000;
    const maxR = ri(1, 24);
    q.push({ x, y, ux, uy, maxR, res: E.directionalDepth(x, y, ux, uy, solid, W, W, maxR) });
  }
  out.dd.push({ W, solid: Array.from(solid), q, maxY: E.maxYFromSolid(solid, W, W) });
}

// shadeLayer: случайные формы, каждый вид материала, батл/портрет, S=1/3
for (let n = 0; n < 84; n++) {
  const kind = KINDS[n % KINDS.length];
  const portrait = (n >> 3) % 2 === 1;
  const W = portrait ? 192 : 64;
  const S = portrait ? 3 : 1;
  const base = kind === 'orange' ? C.OD : kind === 'gold' ? C.G : kind === 'visor' ? C.CY : C.SD;
  const tmp = new Uint8Array(W * W);
  const blobs = ri(1, 4);
  for (let b = 0; b < blobs; b++) {
    const cx = ri(0, W - 1), cy = ri(0, W - 1), r = ri(3, W / 3);
    for (let y = Math.max(0, cy - r); y < Math.min(W, cy + r); y++)
      for (let x = Math.max(0, cx - r); x < Math.min(W, cx + r); x++)
        if ((x - cx) ** 2 + (y - cy) ** 2 <= r * r) tmp[y * W + x] = rnd() < 0.85 ? base : ri(1, 7);
  }
  const solid = new Uint8Array(W * W);
  for (let i = 0; i < tmp.length; i++) solid[i] = tmp[i] ? 1 : 0;
  const dist = computeEdgeDist(solid, W, W);
  const rim = [undefined, true, false][n % 3];
  const inTmp = Array.from(tmp);
  E.shadeLayer(tmp, solid, dist, W, W, S, { kind, rim }, portrait);
  out.shade.push({ W, S, kind, portrait, rim: rim === undefined ? null : rim, tmp: inTmp, solid: Array.from(solid), dist: Array.from(dist), expect: Array.from(tmp) });
}

// PixelGrid.part с фиктивными частями: details, микродетали (steel/suit), кольцо контура
type Shape = { mat: any; draw: (p: any) => void; details?: (p: any, l: any) => void };
const shapes: Shape[] = [
  { mat: { kind: 'steel' }, draw: (p) => { p.ellipse(32, 22, 11, 10, C.SD); p.rect(21, 30, 22, 14, C.SD); },
    details: (p, l) => { p.rect(24, 36, 16, 2, C.SL); l.rawLine(22, 26, 40, 26, C.INK); } },
  { mat: { kind: 'steelDark' }, draw: (p) => { p.poly([[10, 50], [24, 20], [40, 20], [54, 50]], C.SD); },
    details: (p, l) => { l.dline(16, 46, 48, 30, C.INK); } },
  { mat: { kind: 'orange' }, draw: (p) => { p.disc(32, 40, 9, C.OD); p.rect(26, 26, 12, 6, C.OD); } },
  { mat: { kind: 'suit' }, draw: (p) => { p.ellipse(32, 36, 16, 22, C.SD); p.rect(18, 50, 28, 8, C.SD); },
    details: (p) => { p.strap(20, 30, 44, 56, 2, C.SL, C.INK); } },
  { mat: { kind: 'gold' }, draw: (p) => { p.rect(28, 12, 8, 40, C.G); p.disc(32, 20, 6, C.G); } },
  { mat: { kind: 'visor' }, draw: (p) => { p.rect(20, 24, 24, 8, C.CY); } },
  { mat: { kind: 'plain', rim: false }, draw: (p) => { p.line(12, 12, 52, 52, 6, C.SD); } },
  { mat: { kind: 'steel', rim: false }, draw: (p) => { p.ellipse(30, 30, 24, 24, C.SD); },
    details: (p, l) => { p.rect(10, 28, 30, 2, C.INK); } },
];
for (const grid of [64, 192]) {
  for (let si = 0; si < shapes.length; si++) {
    for (const premium of [false, true]) {
      const g = new PixelGrid(grid, premium);
      g.part({ mat: shapes[si].mat, draw: shapes[si].draw, details: shapes[si].details });
      out.parts.push({ grid, si, premium, expect: Array.from(g.buf) });
    }
  }
}

console.log(JSON.stringify(out));
