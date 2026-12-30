// objects1.mjs — painters for sprites s01..s12 (types 1..6 + rack).
// All painters draw inside W×H with clean alpha (no background fill).
import {
  rr, ri, pick, lin, rad, ell, poly, line, fillRR, roundRectPath,
  speckle, crack, moss, rust, rivet, flame, greenGlow, contactShadow,
  stoneBlock, woodFace, ironFace, glassVessel, softBlob,
} from './kit.mjs';

const sh = (ctx, W, H, rx, ry, cy = 0.82, a = 0.55) =>
  contactShadow(ctx, W / 2, H * cy, rx, ry, a);

// small glass flask centered at (x,y), overall ~ s px tall
function flask(ctx, rng, x, y, s, liq = 'rgba(70,150,108,0.75)', broken = false) {
  const w = s * 0.62, h = s;
  ctx.save();
  ctx.translate(x, y);
  // body
  ctx.beginPath();
  ctx.moveTo(-w * 0.16, -h * 0.5);
  ctx.lineTo(-w * 0.16, -h * 0.28);
  ctx.bezierCurveTo(-w * 0.55, -h * 0.12, -w * 0.5, h * 0.34, 0, h * 0.42);
  ctx.bezierCurveTo(w * 0.5, h * 0.34, w * 0.55, -h * 0.12, w * 0.16, -h * 0.28);
  ctx.lineTo(w * 0.16, -h * 0.5);
  ctx.closePath();
  const g = lin(ctx, 0, -h * 0.5, 0, h * 0.42, [
    [0, 'rgba(220,244,236,0.4)'], [0.4, 'rgba(160,206,194,0.18)'],
    [0.55, liq], [1, 'rgba(12,44,34,0.9)'],
  ]);
  ctx.fillStyle = g; ctx.fill();
  ctx.strokeStyle = 'rgba(220,242,234,0.5)'; ctx.lineWidth = Math.max(0.8, s * 0.05); ctx.stroke();
  // mouth
  fillRR(ctx, -w * 0.2, -h * 0.56, w * 0.4, h * 0.09, 1.5, 'rgba(120,116,104,0.9)');
  // shine
  line(ctx, [[-w * 0.22, -h * 0.1], [-w * 0.3, h * 0.18]], 'rgba(245,255,250,0.5)', Math.max(0.8, s * 0.05));
  if (broken) {
    line(ctx, [[-w * 0.3, -h * 0.05], [w * 0.05, h * 0.1], [-w * 0.1, h * 0.3]], 'rgba(235,250,244,0.65)', 1);
  }
  ctx.restore();
}

// ============ 1) broken reservoir / flask-tank ============
export function p01(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.46, H * 0.3, 0.78, 0.6);
  ctx.save();
  ctx.translate(W / 2, H * 0.52);
  ctx.rotate(-0.16);
  // cradle timbers
  woodFace(ctx, rng, -66, 20, 132, 12, { tone: -0.4 });
  woodFace(ctx, rng, -58, -30, 10, 62, { tone: -0.2 });
  woodFace(ctx, rng, 48, -30, 10, 62, { tone: -0.2 });
  // glass cylinder
  const bodyPath = (c) => { roundRectPath(c, -58, -34, 116, 62, 26); };
  glassVessel(ctx, rng, bodyPath, { bx: -58, by: -34, bw: 116, bh: 62 });
  // jagged smashed hole
  poly(ctx, [[6, -34], [20, -34], [16, -22], [30, -18], [18, -10], [24, 2], [8, -4], [-2, -14], [10, -20]],
    'rgba(10,26,20,0.92)');
  for (let i = 0; i < 7; i++) {
    const ax = rr(rng, -4, 26), ay = rr(rng, -32, 0);
    poly(ctx, [[ax, ay], [ax + rr(rng, 4, 9), ay + rr(rng, 2, 7)], [ax + rr(rng, -2, 4), ay + rr(rng, 6, 11)]],
      'rgba(190,228,214,0.75)', 'rgba(230,250,242,0.5)', 0.6);
  }
  // metal bands
  ironFace(ctx, rng, -62, -36, 12, 66, { r: 4 });
  ironFace(ctx, rng, 50, -36, 12, 66, { r: 4 });
  ironFace(ctx, rng, -8, -36, 9, 66, { r: 3 });
  for (const bx of [-56, 56, -3.5]) for (const by of [-28, 22]) rivet(ctx, bx, by, 2);
  // valve wheel + pipe at right
  line(ctx, [[60, 6], [74, 12], [78, 26]], '#2c2922', 6);
  line(ctx, [[60, 6], [74, 12], [78, 26]], 'rgba(190,180,158,0.35)', 2);
  ctx.save(); ctx.translate(80, 28);
  ctx.strokeStyle = '#5b5346'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(0, 0, 8, 0, Math.PI * 2); ctx.stroke();
  for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(i * Math.PI / 2) * 8, Math.sin(i * Math.PI / 2) * 8); ctx.stroke(); }
  ctx.restore();
  // curled hose
  ctx.strokeStyle = '#241f18'; ctx.lineWidth = 4.5; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(-60, 26); ctx.bezierCurveTo(-84, 40, -70, 58, -92, 56); ctx.stroke();
  ctx.strokeStyle = 'rgba(170,160,140,0.28)'; ctx.lineWidth = 1.4; ctx.stroke();
  ctx.restore();
  // spill glow outside transform (right-bottom)
  softBlob(ctx, W * 0.74, H * 0.8, 34, 16, [[0, 'rgba(16,40,30,0.95)'], [0.7, 'rgba(20,54,40,0.7)'], [1, 'rgba(20,54,40,0)']]);
  greenGlow(ctx, W * 0.74, H * 0.79, 30, 0.55);
  ell(ctx, W * 0.74, H * 0.79, 30, 12, null, 'rgba(206,238,224,0.35)', 1.4);
  // shards
  for (let i = 0; i < 9; i++) {
    const sx = rr(rng, W * 0.18, W * 0.9), sy = rr(rng, H * 0.66, H * 0.92);
    poly(ctx, [[sx, sy], [sx + rr(rng, 3, 8), sy + rr(rng, -2, 3)], [sx + rr(rng, 1, 5), sy + rr(rng, 3, 7)]],
      'rgba(178,214,202,0.55)');
  }
  moss(ctx, rng, W * 0.24, H * 0.86, 20, 7, 0.7);
}

// ============ 1b) upright cracked reservoir ============
export function p02(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.4, H * 0.16, 0.9, 0.62);
  const cx = W / 2;
  // splayed stand legs
  for (const [lx, ly] of [[cx - 30, H * 0.9], [cx + 30, H * 0.9], [cx, H * 0.94]]) {
    line(ctx, [[cx + rr(rng, -8, 8), H * 0.62], [lx, ly]], '#26231d', 7);
    line(ctx, [[cx - 2, H * 0.62], [lx - 1, ly]], 'rgba(186,176,152,0.3)', 2);
    fillRR(ctx, lx - 7, ly - 3, 14, 5, 2, '#33302a');
    moss(ctx, rng, lx, ly + 1, 9, 3.5, 0.6);
  }
  // cylinder body
  const bx = cx - 34, by = H * 0.16, bw = 68, bh = H * 0.52;
  glassVessel(ctx, rng, (c) => roundRectPath(c, bx, by, bw, bh, 24), { bx, by, bw, bh });
  // broken top rim: jagged missing glass
  poly(ctx, [[bx + 6, by + 4], [bx + bw * 0.4, by - 6], [bx + bw * 0.55, by + 8], [bx + bw * 0.72, by - 2], [bx + bw - 8, by + 6],
  [bx + bw - 12, by + 22], [bx + 10, by + 20]], 'rgba(12,30,23,0.9)');
  for (let i = 0; i < 6; i++) {
    const ax = rr(rng, bx + 10, bx + bw - 14);
    poly(ctx, [[ax, by + rr(rng, -2, 8)], [ax + 6, by + rr(rng, 8, 16)], [ax - 2, by + rr(rng, 10, 18)]], 'rgba(196,232,218,0.7)');
  }
  // bands + rivets
  for (const yy of [by + 6, by + bh * 0.52, by + bh - 8]) {
    ironFace(ctx, rng, bx - 4, yy - 5, bw + 8, 10, { r: 4 });
    for (const xx of [bx + 6, cx, bx + bw - 6]) rivet(ctx, xx, yy, 2);
  }
  // side pipe + gauge
  line(ctx, [[bx + bw, by + bh * 0.4], [bx + bw + 14, by + bh * 0.4], [bx + bw + 14, by + bh * 0.72]], '#3a352c', 6);
  line(ctx, [[bx + bw, by + bh * 0.4 - 1.5], [bx + bw + 14, by + bh * 0.4 - 1.5]], 'rgba(196,186,162,0.4)', 1.6);
  ell(ctx, bx + bw + 15, by + bh * 0.36, 7, 7, rad(ctx, bx + bw + 13, by + bh * 0.34, 1, 8, [[0, '#d8d2c0'], [1, '#575144']]), '#211e18', 2);
  line(ctx, [[bx + bw + 15, by + bh * 0.36], [bx + bw + 18, by + bh * 0.33]], '#2a261e', 1.4);
  // base spill
  greenGlow(ctx, cx, H * 0.88, 26, 0.5);
  softBlob(ctx, cx, H * 0.9, 26, 9, [[0, 'rgba(14,38,28,0.9)'], [1, 'rgba(14,38,28,0)']]);
  for (let i = 0; i < 6; i++) {
    poly(ctx, [[rr(rng, cx - 30, cx + 30), H * rr(rng, 0.86, 0.95)], [rr(rng, cx - 26, cx + 34), H * rr(rng, 0.88, 0.97)], [rr(rng, cx - 20, cx + 28), H * rr(rng, 0.9, 0.98)]], 'rgba(180,216,202,0.5)');
  }
}

// ============ 2) lab table with instruments ============
export function p03(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.46, H * 0.2, 0.86, 0.55);
  const tx = 12, ty = H * 0.2, tw = W - 24, th = H * 0.42;
  // legs behind
  for (const [lx, ly] of [[tx + 12, ty + th - 4], [tx + tw - 12, ty + th - 4], [tx + 26, ty + th + 22], [tx + tw - 26, ty + th + 22]]) {
    woodFace(ctx, rng, lx - 5, ly, 10, H * 0.22, { tone: -0.5 });
  }
  // table top (oblique rounded slab)
  poly(ctx, [[tx + 8, ty], [tx + tw - 10, ty - 6], [tx + tw, ty + th - 12], [tx + 16, ty + th]],
    lin(ctx, tx, ty, tx, ty + th, [[0, '#6b5234'], [0.5, '#543e27'], [1, '#332516']]), 'rgba(16,10,5,0.6)', 1.4);
  ctx.save();
  poly(ctx, [[tx + 8, ty], [tx + tw - 10, ty - 6], [tx + tw, ty + th - 12], [tx + 16, ty + th]]); ctx.clip();
  for (let i = 1; i < 6; i++) {
    const yy = ty + (th * i) / 6;
    line(ctx, [[tx + 4, yy + 6], [tx + tw - 6, yy - 4]], 'rgba(28,19,10,0.55)', 1.4);
  }
  speckle(ctx, rng, tx, ty - 6, tw, th + 8, 60, ['#8a6c44', '#241809', '#a08050'], 0.5, 1.8, 0.06, 0.2);
  // green spill on top
  softBlob(ctx, tx + tw * 0.72, ty + th * 0.5, 30, 16, [[0, 'rgba(46,128,88,0.75)'], [0.7, 'rgba(34,96,68,0.4)'], [1, 'rgba(34,96,68,0)']]);
  greenGlow(ctx, tx + tw * 0.72, ty + th * 0.5, 26, 0.4);
  ctx.restore();
  // front apron
  poly(ctx, [[tx + 16, ty + th], [tx + tw, ty + th - 12], [tx + tw - 2, ty + th + 6], [tx + 16, ty + th + 12]], '#2c1f12');
  // instruments: retort stand
  const sx = tx + tw * 0.3, sy = ty + th * 0.62;
  ell(ctx, sx, sy + 6, 12, 4, '#2b271f');
  line(ctx, [[sx, sy + 6], [sx, ty - 14]], '#4a4438', 3.4);
  line(ctx, [[sx - 1, sy + 6], [sx - 1, ty - 14]], 'rgba(200,190,168,0.4)', 1);
  line(ctx, [[sx, ty - 8], [sx + 20, ty - 12]], '#6b6353', 2.6);
  // hanging flask
  flask(ctx, rng, sx + 24, ty + 2, 22);
  // free flasks
  flask(ctx, rng, tx + tw * 0.62, ty + th * 0.42, 26, 'rgba(86,150,120,0.7)');
  flask(ctx, rng, tx + tw * 0.85, ty + th * 0.6, 18, 'rgba(150,120,60,0.7)');
  // brass tube / tool
  line(ctx, [[tx + 18, ty + th * 0.4], [tx + 52, ty + th * 0.2]], '#8a7448', 4);
  line(ctx, [[tx + 18, ty + th * 0.4 - 1], [tx + 52, ty + th * 0.2 - 1]], 'rgba(232,210,150,0.5)', 1.2);
  ell(ctx, tx + 16, ty + th * 0.42, 5, 4, '#5c4d2e');
  // scattered tools
  line(ctx, [[tx + tw * 0.45, ty + th * 0.85], [tx + tw * 0.58, ty + th * 0.7]], '#3a352c', 2.4);
  ell(ctx, tx + tw * 0.44, ty + th * 0.87, 4, 3, '#4a4438');
  // drip from edge
  softBlob(ctx, tx + tw * 0.78, ty + th + 12, 5, 9, [[0, 'rgba(52,140,96,0.8)'], [1, 'rgba(52,140,96,0)']]);
  moss(ctx, rng, tx + 20, H * 0.92, 16, 5, 0.6);
}

// ============ 2b) smaller wrecked bench ============
export function p04(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.44, H * 0.2, 0.88, 0.5);
  const bx = 14, by = H * 0.3, bw = W - 28, bh = H * 0.34;
  // propped broken leg
  ctx.save(); ctx.translate(bx + 16, by + bh); ctx.rotate(0.18);
  woodFace(ctx, rng, -4, 0, 9, H * 0.26, { tone: -0.6 }); ctx.restore();
  woodFace(ctx, rng, bx + bw - 22, by + bh - 2, 9, H * 0.24, { tone: -0.4 });
  // top
  poly(ctx, [[bx, by + 6], [bx + bw - 8, by], [bx + bw, by + bh - 8], [bx + 10, by + bh]],
    lin(ctx, bx, by, bx, by + bh, [[0, '#5f482c'], [1, '#2e2113']]), 'rgba(14,9,4,0.6)', 1.3);
  ctx.save(); poly(ctx, [[bx, by + 6], [bx + bw - 8, by], [bx + bw, by + bh - 8], [bx + 10, by + bh]]); ctx.clip();
  speckle(ctx, rng, bx, by, bw, bh, 46, ['#84663e', '#201608'], 0.5, 1.7, 0.07, 0.2);
  // split gap
  line(ctx, [[bx + bw * 0.55, by + 2], [bx + bw * 0.5, by + bh - 4]], 'rgba(8,5,2,0.8)', 3);
  softBlob(ctx, bx + bw * 0.3, by + bh * 0.55, 22, 11, [[0, 'rgba(58,120,92,0.6)'], [1, 'rgba(40,90,70,0)']]);
  ctx.restore();
  // vise
  const vx = bx + bw * 0.74, vy = by + bh * 0.4;
  ironFace(ctx, rng, vx - 12, vy - 6, 24, 14, { r: 2 });
  line(ctx, [[vx + 10, vy], [vx + 22, vy + 2]], '#6b6353', 3);
  ell(ctx, vx + 24, vy + 2, 4, 4, '#474136', '#1c1915', 1.4);
  // mortar + bottle
  ell(ctx, bx + bw * 0.24, by + bh * 0.52, 9, 6, rad(ctx, bx + bw * 0.22, by + bh * 0.48, 1, 9, [[0, '#9a9384'], [1, '#474238']]));
  line(ctx, [[bx + bw * 0.24 + 4, by + bh * 0.5 - 4], [bx + bw * 0.24 + 12, by + bh * 0.5 - 14]], '#6f685a', 2.4);
  flask(ctx, rng, bx + bw * 0.44, by + bh * 0.42, 18, 'rgba(96,158,116,0.7)');
  // fallen plank
  ctx.save(); ctx.translate(W * 0.3, H * 0.9); ctx.rotate(-0.12);
  woodFace(ctx, rng, -34, -4, 68, 8, { tone: -0.3 }); ctx.restore();
  moss(ctx, rng, bx + 8, H * 0.9, 14, 5, 0.6);
}

// ============ 3) iron cage ============
export function p05(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.42, H * 0.18, 0.88, 0.6);
  const cx = W / 2;
  // cage footprint corners (oblique box)
  const A = [cx - 34, H * 0.3], B = [cx + 26, H * 0.24], C = [cx + 42, H * 0.52], D = [cx - 22, H * 0.6];
  const A2 = [A[0] + 2, H * 0.86], B2 = [B[0] + 2, H * 0.8], C2 = [C[0] + 2, H * 0.92], D2 = [D[0] + 2, H * 0.98];
  // interior darkness + faint containment glow
  poly(ctx, [A2, B2, C2, D2], 'rgba(10,12,10,0.85)');
  softBlob(ctx, cx + 6, H * 0.86, 26, 10, [[0, 'rgba(70,150,104,0.35)'], [1, 'rgba(40,100,72,0)']]);
  // front + side faces (dark interior)
  poly(ctx, [D, C, C2, D2], 'rgba(20,19,16,0.92)');
  poly(ctx, [B, C, C2, B2], 'rgba(28,26,22,0.95)');
  // top rim
  poly(ctx, [A, B, C, D], 'rgba(58,54,46,0.35)', '#17150f', 2);
  // top grid bars
  const bar = (p, q, wd = 2.2) => { line(ctx, [p, q], '#17150f', wd + 1.2); line(ctx, [p, q], '#6c6657', wd); line(ctx, [[p[0] - 0.6, p[1] - 0.6], [q[0] - 0.6, q[1] - 0.6]], 'rgba(214,206,184,0.4)', 0.7); };
  for (let i = 1; i < 5; i++) {
    const t = i / 5;
    bar([A[0] + (D[0] - A[0]) * t, A[1] + (D[1] - A[1]) * t], [B[0] + (C[0] - B[0]) * t, B[1] + (C[1] - B[1]) * t], 1.8);
    bar([A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t], [D[0] + (C[0] - D[0]) * t, D[1] + (C[1] - D[1]) * t], 1.8);
  }
  // front vertical bars
  for (let i = 0; i <= 5; i++) {
    const t = i / 5;
    const top = [D[0] + (C[0] - D[0]) * t, D[1] + (C[1] - D[1]) * t];
    const bot = [D2[0] + (C2[0] - D2[0]) * t, D2[1] + (C2[1] - D2[1]) * t];
    bar(top, bot, 2.4);
  }
  // side bars
  for (let i = 1; i < 4; i++) {
    const t = i / 4;
    bar([B[0] + (C[0] - B[0]) * t, B[1] + (C[1] - B[1]) * t], [B2[0] + (C2[0] - B2[0]) * t, B2[1] + (C2[1] - B2[1]) * t], 2);
  }
  // corner posts + rivets
  for (const [p, q] of [[A, A2], [B, B2], [C, C2], [D, D2]]) bar(p, q, 3.4);
  for (const p of [A, B, C, D, D2, C2]) rivet(ctx, p[0], p[1], 2.2);
  // chain draped over corner to ground
  ctx.strokeStyle = '#3a352c'; ctx.lineWidth = 2;
  for (let i = 0; i < 9; i++) {
    const t = i / 8;
    const lx = C[0] + 6 + Math.sin(t * 5) * 3, ly = C[1] + t * (C2[1] - C[1] + 14);
    ctx.save(); ctx.translate(lx, ly); ctx.rotate(t * 1.2);
    ctx.beginPath(); ctx.ellipse(0, 0, 3.4, 2.1, 0, 0, Math.PI * 2);
    ctx.strokeStyle = i % 2 ? '#57503f' : '#2f2b23'; ctx.lineWidth = 1.8; ctx.stroke(); ctx.restore();
  }
  // hook on ground
  ctx.strokeStyle = '#4a4438'; ctx.lineWidth = 4; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.arc(C[0] + 12, H * 0.95, 7, 0.3, Math.PI * 1.5); ctx.stroke();
  moss(ctx, rng, D2[0] - 4, D2[1] + 2, 12, 4, 0.7);
  rust(ctx, rng, cx, H * 0.6, 30, 22, 8);
}

// ============ 3b) collapsed round cage ============
export function p06(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.46, H * 0.26, 0.72, 0.6);
  const cx = W * 0.46, cy = H * 0.6;
  // dark interior ellipse
  ell(ctx, cx, cy + 8, 60, 26, 'rgba(12,13,11,0.9)');
  softBlob(ctx, cx - 8, cy + 12, 40, 14, [[0, 'rgba(64,138,98,0.3)'], [1, 'rgba(40,96,70,0)']]);
  // dome ribs (arcs)
  for (let i = 0; i < 7; i++) {
    const t = i / 6;
    const rx = 14 + t * 48;
    ctx.beginPath();
    ctx.ellipse(cx + (1 - t) * 6, cy, rx, 30 - t * 4, -0.06, Math.PI * 1.02, Math.PI * 1.98);
    ctx.strokeStyle = '#14120e'; ctx.lineWidth = 4; ctx.stroke();
    ctx.strokeStyle = i % 2 ? '#67604f' : '#4d473a'; ctx.lineWidth = 2.2; ctx.stroke();
    ctx.strokeStyle = 'rgba(210,200,178,0.3)'; ctx.lineWidth = 0.7; ctx.stroke();
  }
  // cross bands
  for (const yy of [cy - 14, cy - 2, cy + 10]) {
    ctx.beginPath(); ctx.ellipse(cx, yy, 58 - Math.abs(yy - cy) * 0.7, 12, 0, 0, Math.PI * 2);
    ctx.strokeStyle = '#241f18'; ctx.lineWidth = 3.4; ctx.stroke();
    ctx.strokeStyle = 'rgba(150,140,118,0.4)'; ctx.lineWidth = 1; ctx.stroke();
  }
  // thick base rim
  ell(ctx, cx, cy + 12, 62, 24, null, '#211d16', 6);
  ell(ctx, cx, cy + 12, 62, 24, null, '#5d5646', 2.4);
  rust(ctx, rng, cx, cy, 56, 26, 16);
  // trailing chain + ring to the right
  const pts = [];
  for (let i = 0; i <= 12; i++) {
    const t = i / 12;
    pts.push([cx + 58 + t * 52, cy + 14 + Math.sin(t * 4.2) * 12 + t * 8]);
  }
  for (let i = 0; i < pts.length - 1; i++) {
    const [x, y] = pts[i];
    ctx.save(); ctx.translate(x, y); ctx.rotate(Math.atan2(pts[i + 1][1] - y, pts[i + 1][0] - x));
    ctx.beginPath(); ctx.ellipse(0, 0, 4.6, 2.8, 0, 0, Math.PI * 2);
    ctx.strokeStyle = i % 2 ? '#57503f' : '#2c2820'; ctx.lineWidth = 2.2; ctx.stroke();
    ctx.restore();
  }
  const last = pts[pts.length - 1];
  ell(ctx, last[0] + 6, last[1] + 2, 8, 8, null, '#4a4438', 4);
  ell(ctx, last[0] + 6, last[1] + 2, 8, 8, null, 'rgba(190,180,158,0.4)', 1.2);
  moss(ctx, rng, cx - 40, cy + 26, 18, 6, 0.8);
}

// ============ 4) fallen column fragment ============
export function p07(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.47, H * 0.24, 0.74, 0.5);
  ctx.save();
  ctx.translate(W / 2, H * 0.52);
  ctx.rotate(-0.1);
  // rubble bed
  for (let i = 0; i < 7; i++) stoneBlock(ctx, rng, rr(rng, -78, 66), rr(rng, 8, 26), rr(rng, 10, 22), rr(rng, 8, 16), { moss: rng() < 0.5, base: [96, 94, 86] });
  // shaft — weathered fluted stone
  const sg = lin(ctx, 0, -16, 0, 18, [[0, '#c2bcaa'], [0.3, '#9b9686'], [0.72, '#777264'], [1, '#514e44']]);
  fillRR(ctx, -54, -15, 112, 31, 9, sg);
  ctx.save(); roundRectPath(ctx, -54, -15, 112, 31, 9); ctx.clip();
  speckle(ctx, rng, -54, -15, 112, 31, 90, ['#d8d2c0', '#8d8878', '#57534a', '#3c3932'], 0.4, 1.6, 0.06, 0.2);
  for (let i = 0; i < 7; i++) {
    const yy = -11 + i * 3.7;
    line(ctx, [[-50, yy + 0.9], [55, yy + 0.9 + rr(rng, -0.4, 0.4)]], 'rgba(34,32,27,0.42)', 2.2);
    line(ctx, [[-50, yy - 0.5], [55, yy - 0.5 + rr(rng, -0.4, 0.4)]], 'rgba(232,226,208,0.28)', 1);
  }
  crack(ctx, rng, -12, -14, 26, 1.45, 4, 'rgba(26,24,20,0.55)', 1.1);
  crack(ctx, rng, 30, 14, 20, -1.7, 3, 'rgba(26,24,20,0.5)', 1);
  ctx.restore();
  // capital (left): abacus slab + echinus + worn leaf carving
  stoneBlock(ctx, rng, -86, -21, 15, 42, { r: 3, base: [118, 114, 102] });
  poly(ctx, [[-71, -17], [-58, -13], [-58, 13], [-71, 17]], lin(ctx, -71, -17, -58, 17, [[0, '#b4ae9c'], [1, '#7c786a']]), 'rgba(30,28,24,0.5)', 1.2);
  for (let i = 0; i < 3; i++) {
    const ly = -9 + i * 9;
    ctx.beginPath(); ctx.moveTo(-60, ly - 3); ctx.quadraticCurveTo(-69, ly - 5, -68, ly + 1); ctx.quadraticCurveTo(-66, ly + 5, -59, ly + 4);
    ctx.fillStyle = i % 2 ? '#9d9786' : '#aaa492'; ctx.fill();
    ctx.strokeStyle = 'rgba(40,38,32,0.4)'; ctx.lineWidth = 0.8; ctx.stroke();
  }
  line(ctx, [[-84, -18], [-73, -18]], 'rgba(232,226,208,0.35)', 1.2);
  // broken right end — jagged fracture with dark core
  poly(ctx, [[58, -15], [70, -12], [65, -3], [75, 4], [64, 16], [58, 15]], '#6a665a', 'rgba(24,22,18,0.65)', 1.4);
  poly(ctx, [[58, -8], [64, -6], [61, 2], [66, 6], [59, 10], [58, 9]], 'rgba(30,28,24,0.55)');
  crack(ctx, rng, 20, -14, 34, 1.2, 4, 'rgba(28,26,22,0.6)', 1.1);
  crack(ctx, rng, -20, 16, 26, -1.1, 3, 'rgba(28,26,22,0.5)', 1);
  // rebar
  line(ctx, [[66, -2], [80, -6]], '#3a352c', 2.6);
  rust(ctx, rng, 60, 6, 12, 8, 6);
  ctx.restore();
  moss(ctx, rng, W * 0.3, H * 0.82, 26, 8, 0.9);
  moss(ctx, rng, W * 0.72, H * 0.8, 18, 6, 0.7);
}

// ============ 4b) standing broken column stump ============
export function p08(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.36, H * 0.14, 0.92, 0.6);
  const cx = W / 2;
  // plinth tiers
  stoneBlock(ctx, rng, cx - 34, H * 0.74, 68, 14, { r: 3, base: [98, 95, 86], moss: true });
  stoneBlock(ctx, rng, cx - 27, H * 0.64, 54, 12, { r: 3, base: [106, 102, 92] });
  // shaft — chipped and weathered
  const sy = H * 0.24, shH = H * 0.42;
  const sg = lin(ctx, cx - 16, 0, cx + 16, 0, [[0, '#6b675a'], [0.32, '#aaa492'], [0.68, '#8b8677'], [1, '#545045']]);
  fillRR(ctx, cx - 16, sy, 32, shH, 7, sg);
  ctx.save(); roundRectPath(ctx, cx - 16, sy, 32, shH, 7); ctx.clip();
  speckle(ctx, rng, cx - 16, sy, 32, shH, 46, ['#d2ccba', '#868173', '#514e44', '#38352e'], 0.4, 1.5, 0.07, 0.22);
  for (let i = 0; i < 6; i++) {
    const xx = cx - 13 + i * 5.2;
    line(ctx, [[xx + 0.8, sy + 4], [xx + rr(rng, -1, 1) + 0.8, sy + shH - 3]], 'rgba(34,32,27,0.4)', 2);
    line(ctx, [[xx - 0.5, sy + 4], [xx + rr(rng, -1, 1) - 0.5, sy + shH - 3]], 'rgba(228,222,204,0.26)', 0.9);
  }
  crack(ctx, rng, cx - 4, sy + 6, 24, 1.5, 4, 'rgba(24,22,18,0.6)', 1.1);
  ctx.restore();
  // chipped side facet
  poly(ctx, [[cx + 16, sy + 10], [cx + 16, sy + 27], [cx + 9, sy + 20]], 'rgba(28,26,22,0.5)');
  // jagged broken top with dark fracture core
  poly(ctx, [[cx - 17, sy + 5], [cx - 13, sy - 9], [cx - 5, sy - 3], [cx + 2, sy - 13], [cx + 9, sy - 4], [cx + 17, sy - 8], [cx + 17, sy + 7]],
    '#96917f', 'rgba(28,26,22,0.65)', 1.3);
  poly(ctx, [[cx - 8, sy - 2], [cx + 1, sy - 6], [cx + 8, sy - 2], [cx + 4, sy + 6], [cx - 5, sy + 6]], 'rgba(30,28,24,0.6)');
  // bent rebar
  line(ctx, [[cx + 4, sy - 10], [cx + 7, sy - 20], [cx + 12, sy - 24]], '#3a352c', 2.4);
  rust(ctx, rng, cx + 9, sy - 18, 5, 4, 4);
  // fallen drum fragment + rubble
  ctx.save(); ctx.translate(cx + 30, H * 0.9); ctx.rotate(0.2);
  fillRR(ctx, -9, -7, 18, 14, 5, lin(ctx, -9, -7, 9, 7, [[0, '#a29c8a'], [1, '#666256']]));
  line(ctx, [[-6, -2], [6, -2]], 'rgba(40,38,32,0.45)', 1.4);
  ctx.restore();
  stoneBlock(ctx, rng, cx - 46, H * 0.86, 16, 11, { moss: true, base: [92, 90, 82] });
  stoneBlock(ctx, rng, cx + 12, H * 0.88, 12, 9, { base: [104, 100, 90] });
  moss(ctx, rng, cx - 12, sy + 2, 12, 5, 0.85);
  moss(ctx, rng, cx - 24, H * 0.76, 12, 4, 0.7);
}

// ============ 5) wooden crate ============
export function p09(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.4, H * 0.16, 0.9, 0.55);
  const x = W * 0.14, y = H * 0.2, w = W * 0.72, h = H * 0.62;
  // front face
  woodFace(ctx, rng, x, y + h * 0.34, w, h * 0.66, { tone: -0.25 });
  // top face (oblique)
  poly(ctx, [[x, y + h * 0.34], [x + w * 0.16, y], [x + w * 1.02, y + h * 0.08], [x + w, y + h * 0.42]],
    lin(ctx, x, y, x + w, y + h * 0.4, [[0, '#7d603c'], [1, '#4a3620']]), 'rgba(16,10,5,0.55)', 1.3);
  // top planks
  line(ctx, [[x + w * 0.34, y + h * 0.12], [x + w * 0.3, y + h * 0.4]], 'rgba(26,17,8,0.6)', 1.6);
  line(ctx, [[x + w * 0.66, y + h * 0.08], [x + w * 0.64, y + h * 0.42]], 'rgba(26,17,8,0.6)', 1.6);
  // front planks + diagonal brace
  line(ctx, [[x + w * 0.33, y + h * 0.36], [x + w * 0.33, y + h]], 'rgba(24,16,8,0.6)', 1.5);
  line(ctx, [[x + w * 0.66, y + h * 0.38], [x + w * 0.66, y + h]], 'rgba(24,16,8,0.6)', 1.5);
  line(ctx, [[x + 4, y + h - 4], [x + w - 4, y + h * 0.4]], '#3a2a16', 7);
  line(ctx, [[x + 4, y + h - 5], [x + w - 4, y + h * 0.38]], 'rgba(150,118,74,0.5)', 2);
  // corner irons + nails
  for (const [nx, ny] of [[x + 3, y + h * 0.38], [x + w - 3, y + h * 0.44], [x + 4, y + h - 4], [x + w - 4, y + h - 4]]) rivet(ctx, nx, ny, 2);
  moss(ctx, rng, x + 6, y + h + 1, 12, 4, 0.7);
  moss(ctx, rng, x + w - 8, y + h, 10, 3.5, 0.6);
}

// ============ 5b) broken open crate ============
export function p10(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.44, H * 0.16, 0.88, 0.55);
  const x = W * 0.12, y = H * 0.34, w = W * 0.72, h = H * 0.5;
  // bottom box
  woodFace(ctx, rng, x, y, w, h, { tone: -0.4 });
  // dark interior
  fillRR(ctx, x + 5, y + 4, w - 10, h * 0.5, 3, 'rgba(14,9,5,0.9)');
  // broken standing planks
  const planks = [
    [x + 2, y - 22, 9, 30, -0.22], [x + w * 0.3, y - 30, 9, 38, 0.12],
    [x + w * 0.62, y - 24, 9, 32, -0.08], [x + w - 10, y - 16, 9, 24, 0.26],
  ];
  for (const [px, py, pw, ph, rot] of planks) {
    ctx.save(); ctx.translate(px + pw / 2, py + ph / 2); ctx.rotate(rot);
    woodFace(ctx, rng, -pw / 2, -ph / 2, pw, ph, { tone: -0.2 }); ctx.restore();
  }
  // fallen plank
  ctx.save(); ctx.translate(W * 0.82, H * 0.86); ctx.rotate(0.3);
  woodFace(ctx, rng, -20, -4, 40, 8, { tone: -0.3 }); ctx.restore();
  // bottles / rubble inside
  flask(ctx, rng, x + w * 0.36, y + h * 0.42, 16, 'rgba(90,150,116,0.7)');
  flask(ctx, rng, x + w * 0.6, y + h * 0.46, 13, 'rgba(140,112,58,0.7)');
  stoneBlock(ctx, rng, x + w * 0.72, y + h * 0.5, 10, 8, { base: [90, 88, 80] });
  moss(ctx, rng, x + 4, y + h + 2, 14, 4.5, 0.8);
  moss(ctx, rng, W * 0.8, H * 0.9, 12, 4, 0.6);
}

// ============ 6) standing bottle rack ============
export function p11(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.36, H * 0.14, 0.94, 0.55);
  const cx = W / 2;
  // feet
  line(ctx, [[cx - 26, H * 0.94], [cx - 12, H * 0.5]], '#3a2c1a', 5);
  line(ctx, [[cx + 26, H * 0.94], [cx + 12, H * 0.5]], '#3a2c1a', 5);
  line(ctx, [[cx - 2, H * 0.94], [cx - 2, H * 0.18]], '#4a3822', 5);
  line(ctx, [[cx - 3.4, H * 0.92], [cx - 3.4, H * 0.2]], 'rgba(160,130,86,0.4)', 1.4);
  // shelves
  for (const sy of [H * 0.4, H * 0.66]) {
    woodFace(ctx, rng, cx - 34, sy, 68, 7, { tone: -0.2 });
  }
  // top rail
  woodFace(ctx, rng, cx - 30, H * 0.16, 60, 6, { tone: -0.1 });
  // bottles on shelves
  const spots = [
    [cx - 20, H * 0.4 - 2, 20, 'rgba(70,150,108,0.78)'],
    [cx - 2, H * 0.4 - 3, 24, 'rgba(120,170,150,0.7)'],
    [cx + 17, H * 0.4 - 1, 17, 'rgba(150,120,64,0.72)'],
    [cx - 16, H * 0.66 - 2, 18, 'rgba(96,160,118,0.75)'],
    [cx + 4, H * 0.66 - 3, 22, 'rgba(60,128,96,0.8)'],
    [cx + 21, H * 0.66 - 1, 15, 'rgba(170,140,80,0.7)'],
  ];
  for (const [x, y, s, c] of spots) flask(ctx, rng, x, y - s * 0.32, s, c);
  // hanging ladle
  line(ctx, [[cx + 26, H * 0.2], [cx + 26, H * 0.34]], '#57503f', 2);
  ell(ctx, cx + 26, H * 0.37, 4, 5, '#6b6353');
  moss(ctx, rng, cx - 26, H * 0.95, 9, 3, 0.6);
  moss(ctx, rng, cx + 25, H * 0.95, 9, 3, 0.6);
}

// ============ 6b) fallen bottle rack / tray ============
export function p12(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.46, H * 0.24, 0.72, 0.55);
  ctx.save();
  ctx.translate(W / 2, H * 0.52);
  ctx.rotate(0.08);
  // frame tray
  woodFace(ctx, rng, -58, -30, 116, 60, { tone: -0.35, r: 4 });
  fillRR(ctx, -50, -22, 100, 44, 3, 'rgba(16,11,6,0.75)');
  // slats
  for (let i = -2; i <= 2; i++) line(ctx, [[i * 20, -22], [i * 20, 22]], 'rgba(96,74,46,0.8)', 4);
  // bottles nested
  flask(ctx, rng, -34, -4, 26, 'rgba(74,150,110,0.78)');
  flask(ctx, rng, -6, 2, 30, 'rgba(110,172,150,0.7)');
  flask(ctx, rng, 22, -2, 24, 'rgba(150,122,66,0.72)');
  flask(ctx, rng, 42, 6, 18, 'rgba(86,150,112,0.7)');
  // broken one + shards
  flask(ctx, rng, -46, 16, 16, 'rgba(80,140,104,0.6)', true);
  for (let i = 0; i < 6; i++) poly(ctx, [[rr(rng, -60, 64), rr(rng, 24, 40)], [rr(rng, -56, 68), rr(rng, 26, 42)], [rr(rng, -58, 66), rr(rng, 28, 44)]], 'rgba(186,222,208,0.5)');
  ctx.restore();
  // detached plank
  ctx.save(); ctx.translate(W * 0.16, H * 0.9); ctx.rotate(-0.2);
  woodFace(ctx, rng, -22, -4, 44, 8, { tone: -0.2 }); ctx.restore();
  softBlob(ctx, W * 0.7, H * 0.86, 22, 9, [[0, 'rgba(46,120,86,0.6)'], [1, 'rgba(34,90,66,0)']]);
  greenGlow(ctx, W * 0.7, H * 0.85, 18, 0.4);
  moss(ctx, rng, W * 0.3, H * 0.88, 18, 5, 0.7);
}
