// Оракул примитивов движка v1: случайные наборы операций Painter и computeEdgeDist, выход — эталонные буферы.
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/oracle/v1/engine_primitives.ts > /tmp/oracle_v1_prims.json
import { Painter, computeEdgeDist, C } from '../../reference/engine.ts';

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

const out: any = { cases: [], edge: [], samples: [] };
const rnd = mulberry(20260101);
const ri = (a: number, b: number) => Math.floor(a + rnd() * (b - a + 1));
const rf = (a: number, b: number) => Math.round((a + rnd() * (b - a)) * 1000) / 1000;
const COLORS = [1, 2, 3, 4, 5, 6, 7];

function randomOp(S: number, W: number) {
  const k = ri(0, 9);
  const c = COLORS[ri(0, COLORS.length - 1)];
  const lim = W / S;
  if (k === 0) return { op: 'px', x: rf(-2, W + 2), y: rf(-2, W + 2), c };
  if (k === 1) return { op: 'rawRect', x: rf(-3, W), y: rf(-3, W), w: rf(0, 12), h: rf(0, 12), c };
  if (k === 2) return { op: 'rect', x: rf(-2, lim), y: rf(-2, lim), w: rf(0, 14), h: rf(0, 14), c };
  if (k === 3) {
    const n = ri(3, 7);
    const pts = Array.from({ length: n }, () => [rf(-3, lim + 3), rf(-3, lim + 3)]);
    return { op: 'poly', pts, c };
  }
  if (k === 4) return { op: 'ellipse', cx: rf(0, lim), cy: rf(0, lim), rx: rf(0.5, 12), ry: rf(0.5, 12), c };
  if (k === 5) return { op: 'disc', cx: rf(0, lim), cy: rf(0, lim), r: rf(0.5, 10), c };
  if (k === 6) return { op: 'line', x0: rf(0, lim), y0: rf(0, lim), x1: rf(0, lim), y1: rf(0, lim), w: rf(0.5, 5), c };
  if (k === 7) return { op: 'dline', x0: rf(0, lim), y0: rf(0, lim), x1: rf(0, lim), y1: rf(0, lim), c };
  if (k === 8) return { op: 'rawLine', x0: rf(-2, W + 2), y0: rf(-2, W + 2), x1: rf(-2, W + 2), y1: rf(-2, W + 2), c };
  return { op: 'strap', x0: rf(0, lim), y0: rf(0, lim), x1: rf(0, lim), y1: rf(0, lim), w: rf(1, 5), fill: c, border: 1 };
}

// Серии случайных операций на сетках 64 (S=1) и 192 (S=3), с маской и без неё.
const grids = [{ W: 64, S: 1 }, { W: 192, S: 3 }];
for (let g = 0; g < grids.length; g++) {
  for (let rep = 0; rep < 12; rep++) {
    const { W, S } = grids[g];
    const ops: any[] = [];
    for (let i = 0; i < 25; i++) ops.push(randomOp(S, W));
    const withMask = rep % 3 === 1;
    const withDist = rep % 3 === 2;
    const buf = new Uint8Array(W * W);
    const p = new Painter(W, W, S, buf);
    const mask = new Uint8Array(W * W);
    const dist = new Int16Array(W * W);
    for (let i = 0; i < W * W; i++) {
      mask[i] = rnd() < 0.8 ? 1 : 0;
      dist[i] = ri(0, 6);
    }
    if (withMask) p.mask = mask;
    if (withDist) { p.dist = dist; p.minDist = rep % 2 ? 2 : 1; }
    for (const o of ops) {
      switch (o.op) {
        case 'px': p.px(o.x, o.y, o.c); break;
        case 'rawRect': p.rawRect(o.x, o.y, o.w, o.h, o.c); break;
        case 'rect': p.rect(o.x, o.y, o.w, o.h, o.c); break;
        case 'poly': p.poly(o.pts, o.c); break;
        case 'ellipse': p.ellipse(o.cx, o.cy, o.rx, o.ry, o.c); break;
        case 'disc': p.disc(o.cx, o.cy, o.r, o.c); break;
        case 'line': p.line(o.x0, o.y0, o.x1, o.y1, o.w, o.c); break;
        case 'dline': p.dline(o.x0, o.y0, o.x1, o.y1, o.c); break;
        case 'rawLine': p.rawLine(o.x0, o.y0, o.x1, o.y1, o.c); break;
        case 'strap': p.strap(o.x0, o.y0, o.x1, o.y1, o.w, o.fill, o.border); break;
      }
    }
    out.cases.push({ W, S, withMask, withDist, minDist: withDist ? p.minDist : 0,
      mask: withMask ? Array.from(mask) : null, dist: withDist ? Array.from(dist) : null,
      ops, expect: Array.from(buf) });
  }
}

// interiorSample: детерминированная выборка по xorshift
for (let k = 0; k < 10; k++) {
  const W = k < 5 ? 64 : 192;
  const S = k < 5 ? 1 : 3;
  const buf = new Uint8Array(W * W);
  for (let i = 0; i < W * W; i++) buf[i] = rnd() < 0.7 ? 1 + ri(0, 6) : 0;
  const p = new Painter(W, W, S, buf);
  const seed = ri(1, 2 ** 31);
  const count = ri(1, 6);
  const pts = p.interiorSample(count, seed, buf);
  out.samples.push({ W, S, seed, count, buf: Array.from(buf), pts });
}

// computeEdgeDist на случайных «блобах»
for (let k = 0; k < 6; k++) {
  const W = k < 3 ? 64 : 192;
  const solid = new Uint8Array(W * W);
  for (let i = 0; i < 6; i++) {
    const cx = ri(0, W - 1), cy = ri(0, W - 1), r = ri(4, W / 4);
    for (let y = Math.max(0, cy - r); y < Math.min(W, cy + r); y++)
      for (let x = Math.max(0, cx - r); x < Math.min(W, cx + r); x++)
        if ((x - cx) ** 2 + (y - cy) ** 2 <= r * r) solid[y * W + x] = 1;
  }
  const dist = computeEdgeDist(solid, W, W);
  out.edge.push({ W, solid: Array.from(solid), dist: Array.from(dist) });
}

console.log(JSON.stringify(out));
