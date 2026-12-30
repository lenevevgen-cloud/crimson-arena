// kit.mjs — small software-painting toolkit built on @napi-rs/canvas.
// One cohesive painterly manner for floor props: volumetric gradients,
// textured stone / rust / wet wood / glass, grounding shadows and moss.
import { createCanvas } from '@napi-rs/canvas';

export const SS = 3; // supersampling for sprite art

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const rr = (rng, a, b) => a + rng() * (b - a);
export const ri = (rng, a, b) => Math.floor(rr(rng, a, b + 1));
export const pick = (rng, arr) => arr[Math.floor(rng() * arr.length)];
export const clamp = (v, a = 0, b = 255) => Math.max(a, Math.min(b, v));

export function makeCanvas(w, h) {
  const c = createCanvas(Math.max(1, Math.round(w)), Math.max(1, Math.round(h)));
  const ctx = c.getContext('2d');
  return { c, ctx };
}

export async function encodePng(canvas) {
  return await canvas.encode('png');
}

// ---------- paths & shapes ----------
export function roundRectPath(ctx, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
export function fillRR(ctx, x, y, w, h, r, fill) {
  roundRectPath(ctx, x, y, w, h, r);
  ctx.fillStyle = fill; ctx.fill();
}
export function strokeRR(ctx, x, y, w, h, r, stroke, lw = 1) {
  roundRectPath(ctx, x, y, w, h, r);
  ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke();
}
export function ell(ctx, cx, cy, rx, ry, fill, stroke = null, lw = 1) {
  ctx.beginPath();
  ctx.ellipse(cx, cy, Math.max(0.1, rx), Math.max(0.1, ry), 0, 0, Math.PI * 2);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
}
export function poly(ctx, pts, fill, stroke = null, lw = 1) {
  ctx.beginPath();
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  ctx.closePath();
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
}
export function line(ctx, pts, color, width = 1, cap = 'round') {
  if (pts.length < 2) return;
  ctx.beginPath();
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = cap; ctx.lineJoin = 'round';
  ctx.stroke();
}
export function lin(ctx, x0, y0, x1, y1, stops) {
  const g = ctx.createLinearGradient(x0, y0, x1, y1);
  for (const [p, c] of stops) g.addColorStop(p, c);
  return g;
}
export function rad(ctx, x, y, r0, r1, stops) {
  const g = ctx.createRadialGradient(x, y, r0, x, y, Math.max(0.1, r1));
  for (const [p, c] of stops) g.addColorStop(p, c);
  return g;
}

// Soft radial blob (ellipse) with gradient stops
export function softBlob(ctx, cx, cy, rx, ry, stops) {
  ctx.save();
  ctx.translate(cx, cy);
  ctx.scale(rx, ry);
  const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
  for (const [p, c] of stops) g.addColorStop(p, c);
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.arc(0, 0, 1, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

// Grounding contact shadow — objects grow from the stone
export function contactShadow(ctx, cx, cy, rx, ry, alpha = 0.55) {
  softBlob(ctx, cx + rx * 0.06, cy + ry * 0.16, rx * 1.08, ry * 0.92, [
    [0, `rgba(8,7,5,${alpha})`],
    [0.55, `rgba(8,7,5,${alpha * 0.55})`],
    [1, 'rgba(8,7,5,0)'],
  ]);
}

// Fine speckle / grain inside a rectangle (caller clips if needed)
export function speckle(ctx, rng, x, y, w, h, n, colors, rMin = 0.4, rMax = 1.6, aMin = 0.05, aMax = 0.22) {
  for (let i = 0; i < n; i++) {
    const px = rr(rng, x, x + w), py = rr(rng, y, y + h);
    const r = rr(rng, rMin, rMax);
    ctx.globalAlpha = rr(rng, aMin, aMax);
    ctx.fillStyle = pick(rng, colors);
    ctx.beginPath(); ctx.arc(px, py, r, 0, Math.PI * 2); ctx.fill();
  }
  ctx.globalAlpha = 1;
}

// Irregular crack polyline
export function crack(ctx, rng, x, y, len, ang, segs, color = 'rgba(18,15,12,0.55)', lw = 1.1) {
  const pts = [[x, y]];
  let px = x, py = y, a = ang;
  const step = len / segs;
  for (let i = 0; i < segs; i++) {
    a += rr(rng, -0.55, 0.55);
    px += Math.cos(a) * step * rr(rng, 0.7, 1.25);
    py += Math.sin(a) * step * rr(rng, 0.7, 1.25);
    pts.push([px, py]);
  }
  line(ctx, pts, color, lw);
  if (rng() < 0.5 && pts.length > 3) {
    const b = pts[ri(rng, 1, pts.length - 2)];
    crack(ctx, rng, b[0], b[1], len * 0.4, ang + rr(rng, -1.4, 1.4), Math.max(2, segs - 2), color, lw * 0.7);
  }
}

// Moss cluster: soft dark-olive bed + many tiny drab specks
export function moss(ctx, rng, cx, cy, rx, ry, density = 1) {
  softBlob(ctx, cx, cy, rx * 1.15, ry * 1.2, [
    [0, 'rgba(46,56,30,0.55)'],
    [0.7, 'rgba(48,58,32,0.32)'],
    [1, 'rgba(48,58,32,0)'],
  ]);
  const n = Math.round(26 * density * (rx / 14 + ry / 14) / 2 + 18 * density);
  const cols = ['#5a6b3a', '#6b7a45', '#46532c', '#7c8a52', '#39451f', '#8a945e'];
  for (let i = 0; i < n; i++) {
    const a = rng() * Math.PI * 2;
    const d = Math.sqrt(rng());
    const x = cx + Math.cos(a) * rx * d;
    const y = cy + Math.sin(a) * ry * d;
    ctx.globalAlpha = rr(rng, 0.5, 0.95);
    ctx.fillStyle = pick(rng, cols);
    ctx.beginPath();
    ctx.ellipse(x, y, rr(rng, 0.7, 2.1), rr(rng, 0.6, 1.7), rng() * 3, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
}

// Rust blotch cluster
export function rust(ctx, rng, cx, cy, rx, ry, n = 14) {
  const cols = ['#6e4a2c', '#7d5530', '#54371f', '#8a5e34', '#3f2c1b', '#96683c'];
  for (let i = 0; i < n; i++) {
    const a = rng() * Math.PI * 2, d = Math.sqrt(rng());
    const x = cx + Math.cos(a) * rx * d, y = cy + Math.sin(a) * ry * d;
    softBlob(ctx, x, y, rr(rng, 2, rx * 0.5), rr(rng, 1.6, ry * 0.5), [
      [0, pick(rng, cols) + 'cc'],
      [1, 'rgba(60,40,22,0)'],
    ]);
  }
}

// Iron rivet with lit top
export function rivet(ctx, x, y, r = 2.2) {
  ell(ctx, x, y, r, r, rad(ctx, x - r * 0.3, y - r * 0.35, r * 0.1, r * 1.15, [
    [0, '#b9b2a2'], [0.45, '#6f6a5e'], [1, '#2b2822'],
  ]));
}

// Warm fire / lamp flame. (x,y) is the flame base; s is the overall scale in px.
// Orange is reserved exclusively for these small warm accents.
export function flame(ctx, x, y, s, rng, strength = 1) {
  const flick = 1 + rr(rng, -0.1, 0.12);
  // warm light pool on the ground
  softBlob(ctx, x, y + s * 0.3, s * 2.4, s * 1.5, [
    [0, `rgba(255,150,55,${0.15 * strength})`],
    [0.55, `rgba(214,102,34,${0.06 * strength})`],
    [1, 'rgba(214,102,34,0)'],
  ]);
  // outer orange teardrop
  softBlob(ctx, x, y - s * 0.52, s * 0.58 * flick, s * 0.92, [
    [0, 'rgba(255,200,104,0.95)'],
    [0.38, 'rgba(255,140,42,0.88)'],
    [0.78, 'rgba(208,76,20,0.42)'],
    [1, 'rgba(180,60,16,0)'],
  ]);
  // bright inner core
  softBlob(ctx, x, y - s * 0.4, s * 0.28 * flick, s * 0.52, [
    [0, 'rgba(255,250,220,0.98)'],
    [0.55, 'rgba(255,216,116,0.92)'],
    [1, 'rgba(255,170,60,0)'],
  ]);
}

// Muted alchemical green glow — dark source, restrained emission
export function greenGlow(ctx, x, y, r, a = 0.5) {
  softBlob(ctx, x, y, r, r * 0.82, [
    [0, `rgba(96,178,128,${a * 0.55})`],
    [0.45, `rgba(58,128,92,${a * 0.32})`],
    [1, 'rgba(40,96,70,0)'],
  ]);
  softBlob(ctx, x, y, r * 0.34, r * 0.28, [
    [0, `rgba(150,222,176,${a * 0.5})`],
    [1, 'rgba(120,200,150,0)'],
  ]);
}

// ---------- materials ----------
// Painterly beveled stone block. x,y,w,h is the block face box.
export function stoneBlock(ctx, rng, x, y, w, h, opt = {}) {
  const light = opt.light ?? 1;
  const base = opt.base ?? [104, 100, 90];
  const g = lin(ctx, x, y, x + w * 0.25, y + h, [
    [0, `rgb(${clamp(base[0] + 26 * light)},${clamp(base[1] + 24 * light)},${clamp(base[2] + 20 * light)})`],
    [0.5, `rgb(${base[0]},${base[1]},${base[2]})`],
    [1, `rgb(${base[0] - 26},${base[1] - 25},${base[2] - 22})`],
  ]);
  fillRR(ctx, x, y, w, h, opt.r ?? 3, g);
  // top-left lit bevel
  line(ctx, [[x + 2, y + h - 3], [x + 2, y + 2], [x + w - 3, y + 2]], `rgba(214,208,190,${0.28 * light})`, Math.max(1, h * 0.045));
  // bottom-right shadow bevel
  line(ctx, [[x + w - 2, y + 3], [x + w - 2, y + h - 2], [x + 3, y + h - 2]], 'rgba(12,10,8,0.42)', Math.max(1, h * 0.05));
  // grain
  ctx.save(); roundRectPath(ctx, x + 1, y + 1, w - 2, h - 2, opt.r ?? 3); ctx.clip();
  speckle(ctx, rng, x, y, w, h, Math.round(w * h / 260), ['#c9c2ae', '#8d8878', '#57534a', '#3c3932'], 0.4, 1.7, 0.05, 0.2);
  if (opt.cracks !== false && rng() < 0.8) {
    crack(ctx, rng, rr(rng, x + w * 0.2, x + w * 0.8), y + 2, rr(rng, h * 0.5, h * 1.1), rr(rng, 1.2, 1.9), ri(rng, 3, 5), 'rgba(20,17,13,0.5)', 1);
  }
  if (opt.moss) moss(ctx, rng, x + rr(rng, w * 0.2, w * 0.8), y + h * rr(rng, 0.75, 1.0), w * 0.32, h * 0.22, 0.8);
  ctx.restore();
}

// Wet weathered wood plank / beam
export function woodFace(ctx, rng, x, y, w, h, opt = {}) {
  const tone = opt.tone ?? 0; // 0 normal, 1 dark wet, -1 worn light
  const g = lin(ctx, x, y, x, y + h, [
    [0, `rgb(${74 + tone * 10},${56 + tone * 7},${37 + tone * 4})`],
    [0.55, `rgb(${58 + tone * 8},${42 + tone * 6},${27 + tone * 3})`],
    [1, `rgb(${34 + tone * 5},${25 + tone * 4},${16 + tone * 2})`],
  ]);
  fillRR(ctx, x, y, w, h, opt.r ?? 2.5, g);
  ctx.save(); roundRectPath(ctx, x, y, w, h, opt.r ?? 2.5); ctx.clip();
  // grain lines along long axis
  const horizontal = w >= h;
  const lines = Math.max(3, Math.round((horizontal ? h : w) / 7));
  for (let i = 0; i < lines; i++) {
    ctx.globalAlpha = rr(rng, 0.18, 0.4);
    ctx.strokeStyle = pick(rng, ['#241a10', '#6b5236', '#17100a', '#7d6240']);
    ctx.lineWidth = rr(rng, 0.6, 1.6);
    ctx.beginPath();
    if (horizontal) {
      const yy = y + (i + 0.5) * h / lines + rr(rng, -2, 2);
      ctx.moveTo(x - 4, yy);
      for (let xx = x; xx <= x + w + 4; xx += 12) ctx.lineTo(xx, yy + Math.sin(xx * 0.05 + i) * rr(rng, 0.6, 2.2) + rr(rng, -1, 1));
    } else {
      const xx = x + (i + 0.5) * w / lines + rr(rng, -2, 2);
      ctx.moveTo(xx, y - 4);
      for (let yy = y; yy <= y + h + 4; yy += 12) ctx.lineTo(xx + Math.sin(yy * 0.05 + i) * rr(rng, 0.6, 2.2) + rr(rng, -1, 1), yy);
    }
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
  // wet sheen
  if (opt.wet !== false) {
    line(ctx, [[x + 3, y + h * 0.28], [x + w - 4, y + h * 0.22]], 'rgba(214,196,158,0.16)', Math.max(1, h * 0.05));
  }
  speckle(ctx, rng, x, y, w, h, Math.round(w * h / 420), ['#1c130b', '#8a6c44', '#0e0a06'], 0.4, 1.3, 0.05, 0.16);
  ctx.restore();
  // edge
  strokeRR(ctx, x + 0.5, y + 0.5, w - 1, h - 1, opt.r ?? 2.5, 'rgba(12,8,5,0.55)', 1);
}

// Dark wrought iron / rusted metal plate
export function ironFace(ctx, rng, x, y, w, h, opt = {}) {
  const g = lin(ctx, x, y, x + w * 0.3, y + h, [
    [0, '#6c675c'], [0.35, '#47433a'], [0.7, '#332f28'], [1, '#1d1b17'],
  ]);
  fillRR(ctx, x, y, w, h, opt.r ?? 2, g);
  ctx.save(); roundRectPath(ctx, x, y, w, h, opt.r ?? 2); ctx.clip();
  if (opt.rust !== false) rust(ctx, rng, x + w * 0.5, y + h * 0.5, w * 0.55, h * 0.55, Math.round((w * h) / 900) + 6);
  speckle(ctx, rng, x, y, w, h, Math.round(w * h / 500), ['#8f8878', '#211e19', '#7a5230'], 0.4, 1.4, 0.05, 0.2);
  ctx.restore();
  line(ctx, [[x + 1.5, y + h - 2], [x + 1.5, y + 1.5], [x + w - 2, y + 1.5]], 'rgba(206,198,180,0.30)', 1.1);
  line(ctx, [[x + w - 1.5, y + 2], [x + w - 1.5, y + h - 1.5], [x + 2, y + h - 1.5]], 'rgba(0,0,0,0.5)', 1.2);
}

// Glass vessel body (path provided by caller) with muted green liquid
export function glassVessel(ctx, rng, pathFn, opt = {}) {
  ctx.save();
  pathFn(ctx);
  const g = lin(ctx, 0, 0, 0, 100, [
    [0, 'rgba(206,236,228,0.30)'],
    [0.25, 'rgba(150,200,190,0.16)'],
    [0.6, opt.liquidTop ?? 'rgba(52,128,92,0.55)'],
    [1, opt.liquidBot ?? 'rgba(16,52,40,0.85)'],
  ]);
  // gradient coords are in current user space; caller sets transform, so use bounding box via opt
  const bx = opt.bx ?? 0, by = opt.by ?? 0, bw = opt.bw ?? 100, bh = opt.bh ?? 100;
  const gg = lin(ctx, bx, by, bx + bw * 0.3, by + bh, [
    [0, 'rgba(214,240,232,0.34)'],
    [0.3, 'rgba(150,202,190,0.16)'],
    [0.55, opt.liquidTop ?? 'rgba(56,134,96,0.58)'],
    [1, opt.liquidBot ?? 'rgba(14,48,37,0.88)'],
  ]);
  ctx.fillStyle = gg; ctx.fill();
  ctx.clip();
  // inner liquid glow
  softBlob(ctx, bx + bw * 0.5, by + bh * 0.72, bw * 0.55, bh * 0.4, [
    [0, 'rgba(94,190,138,0.4)'], [1, 'rgba(60,140,100,0)'],
  ]);
  speckle(ctx, rng, bx, by, bw, bh, 14, ['#dff4ec', '#7fd0b0'], 0.5, 1.4, 0.1, 0.3);
  ctx.restore();
  // glass rim
  pathFn(ctx);
  ctx.strokeStyle = 'rgba(216,240,232,0.55)'; ctx.lineWidth = 1.6; ctx.stroke();
  // specular streak
  ctx.save();
  pathFn(ctx); ctx.clip();
  line(ctx, [[bx + bw * 0.24, by + bh * 0.18], [bx + bw * 0.18, by + bh * 0.62]], 'rgba(240,255,250,0.45)', Math.max(1.4, bw * 0.05));
  line(ctx, [[bx + bw * 0.34, by + bh * 0.2], [bx + bw * 0.31, by + bh * 0.42]], 'rgba(240,255,250,0.28)', Math.max(1, bw * 0.03));
  ctx.restore();
}
