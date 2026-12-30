// objects2.mjs — painters for sprites s13..s24 (types 7..12) and the hero token.
import {
  rr, ri, pick, lin, rad, ell, poly, line, fillRR, strokeRR, roundRectPath,
  speckle, crack, moss, rust, rivet, flame, greenGlow, contactShadow,
  stoneBlock, woodFace, ironFace, softBlob,
} from './kit.mjs';

const sh = (ctx, W, H, rx, ry, cy = 0.82, a = 0.55) =>
  contactShadow(ctx, W / 2, H * cy, rx, ry, a);

// Draw a chain link at x,y rotated
function link(ctx, x, y, ang, s = 1, alt = false) {
  ctx.save();
  ctx.translate(x, y); ctx.rotate(ang);
  ctx.beginPath(); ctx.ellipse(0, 0, 4.6 * s, 2.9 * s, 0, 0, Math.PI * 2);
  ctx.strokeStyle = '#17140f'; ctx.lineWidth = 3.4 * s; ctx.stroke();
  ctx.beginPath(); ctx.ellipse(0, 0, 4.6 * s, 2.9 * s, 0, 0, Math.PI * 2);
  ctx.strokeStyle = alt ? '#6b6352' : '#4a4436'; ctx.lineWidth = 1.9 * s; ctx.stroke();
  ctx.beginPath(); ctx.ellipse(-0.6 * s, -0.7 * s, 3.4 * s, 1.8 * s, 0, Math.PI * 1.05, Math.PI * 1.7);
  ctx.strokeStyle = 'rgba(214,204,180,0.45)'; ctx.lineWidth = 0.8 * s; ctx.stroke();
  ctx.restore();
}

// ============ 7) chains with hook — coil pile ============
export function p13(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.42, H * 0.24, 0.8, 0.6);
  // coiled strands along winding paths
  const paths = [
    [[16, 60], [30, 40], [52, 44], [58, 62], [44, 74], [26, 70], [22, 56], [36, 50], [48, 58]],
    [[40, 30], [58, 22], [74, 32], [70, 48], [56, 50]],
    [[30, 78], [48, 82], [66, 76], [78, 82]],
  ];
  for (const pts of paths) {
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
      const d = Math.hypot(x1 - x0, y1 - y0);
      const n = Math.max(1, Math.round(d / 6));
      for (let k = 0; k < n; k++) {
        const t = k / n;
        link(ctx, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, Math.atan2(y1 - y0, x1 - x0), rr(rng, 0.9, 1.1), (i + k) % 2);
      }
    }
  }
  // large hook
  ctx.save();
  ctx.translate(W * 0.74, H * 0.62); ctx.rotate(0.5);
  ctx.strokeStyle = '#191610'; ctx.lineWidth = 8; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(0, -26); ctx.lineTo(0, 6); ctx.arc(8, 6, 9, Math.PI, Math.PI * 0.15, false); ctx.stroke();
  ctx.strokeStyle = '#5d5646'; ctx.lineWidth = 4.4;
  ctx.beginPath(); ctx.moveTo(0, -26); ctx.lineTo(0, 6); ctx.arc(8, 6, 9, Math.PI, Math.PI * 0.15, false); ctx.stroke();
  ctx.strokeStyle = 'rgba(216,206,182,0.45)'; ctx.lineWidth = 1.4;
  ctx.beginPath(); ctx.moveTo(-1.4, -24); ctx.lineTo(-1.4, 4); ctx.stroke();
  ctx.restore();
  // ring
  ell(ctx, W * 0.3, H * 0.3, 8, 8, null, '#211d15', 5);
  ell(ctx, W * 0.3, H * 0.3, 8, 8, null, '#6b6352', 2.4);
  rust(ctx, rng, W * 0.5, H * 0.6, 34, 22, 12);
  moss(ctx, rng, W * 0.24, H * 0.9, 14, 4.5, 0.6);
}

// ============ 7b) hanging chain with anchor plate + manacle ============
export function p14(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.34, H * 0.14, 0.95, 0.5);
  const cx = W / 2;
  // wall anchor bracket
  ironFace(ctx, rng, cx - 14, 3, 28, 16, { r: 3 });
  for (const rx of [cx - 8, cx + 8]) { rivet(ctx, rx, 8, 2.1); rivet(ctx, rx, 15, 2.1); }
  ell(ctx, cx, 22, 5, 5, null, '#17140f', 3.4);
  ell(ctx, cx, 22, 5, 5, null, '#7a725e', 1.8);
  // swagged chain along a gentle S-curve
  const pts = [];
  for (let i = 0; i <= 15; i++) {
    const t = i / 15;
    pts.push([cx + Math.sin(t * Math.PI * 1.25) * 13 - t * 4, 26 + t * (H * 0.58)]);
  }
  for (let i = 0; i < pts.length - 1; i++) {
    const [x0, y0] = pts[i], [x1, y1] = pts[i + 1];
    const ang = Math.atan2(y1 - y0, x1 - x0) + Math.PI / 2;
    link(ctx, (x0 + x1) / 2, (y0 + y1) / 2, ang, 1.15, i % 2);
  }
  // heavy open manacle at the end
  const [ex, ey] = pts[pts.length - 1];
  ctx.save(); ctx.translate(ex, ey + 13); ctx.rotate(-0.2);
  ctx.strokeStyle = '#15120d'; ctx.lineWidth = 9; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.arc(0, 0, 11, 0.5, Math.PI * 1.9); ctx.stroke();
  ctx.strokeStyle = '#5d5646'; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.arc(0, 0, 11, 0.5, Math.PI * 1.9); ctx.stroke();
  ctx.strokeStyle = 'rgba(216,206,182,0.4)'; ctx.lineWidth = 1.4;
  ctx.beginPath(); ctx.arc(-1, -1, 11, 3.6, 5.2); ctx.stroke();
  fillRR(ctx, -4, -15, 9, 7, 2, '#4d4738');
  rivet(ctx, 1, -11, 2);
  ell(ctx, 0, 2, 2.2, 2.2, '#0c0a07');
  ctx.restore();
  // short loose tail
  for (let i = 0; i < 4; i++) link(ctx, ex + 12 + i * 5, ey + 22 + Math.sin(i) * 2, Math.PI / 2.4, 0.8, i % 2);
  moss(ctx, rng, cx - 6, 6, 12, 4, 0.7);
  rust(ctx, rng, cx, H * 0.45, 18, 26, 10);
}

// ============ 8) tripod with retort over fire ============
export function p15(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.38, H * 0.14, 0.95, 0.6);
  const cx = W / 2;
  // warm ground pool from fire
  softBlob(ctx, cx, H * 0.86, 34, 16, [[0, 'rgba(255,140,50,0.16)'], [1, 'rgba(214,100,30,0)']]);
  // tripod legs
  const top = [cx, H * 0.3];
  const feet = [[cx - 30, H * 0.92], [cx + 30, H * 0.92], [cx + 4, H * 0.96]];
  for (const f of feet) {
    line(ctx, [top, f], '#17140f', 6);
    line(ctx, [top, [f[0] - 1.2, f[1] - 1]], '#5d5646', 2.6);
    fillRR(ctx, f[0] - 6, f[1] - 3, 12, 5, 2, '#2c2820');
    moss(ctx, rng, f[0], f[1] + 1, 7, 2.6, 0.5);
  }
  // top ring + chain
  ell(ctx, cx, H * 0.3, 9, 4, null, '#4a4436', 3.4);
  line(ctx, [[cx, H * 0.32], [cx, H * 0.44]], '#3a352c', 2.4);
  // retort (round flask with angled neck)
  ctx.save();
  ctx.translate(cx, H * 0.56);
  ctx.beginPath(); ctx.arc(0, 4, 17, 0, Math.PI * 2);
  const g = rad(ctx, -5, -2, 2, 18, [[0, 'rgba(214,240,232,0.4)'], [0.4, 'rgba(120,180,158,0.2)'], [0.62, 'rgba(58,138,100,0.75)'], [1, 'rgba(14,46,35,0.92)']]);
  ctx.fillStyle = g; ctx.fill();
  ctx.strokeStyle = 'rgba(214,240,232,0.55)'; ctx.lineWidth = 1.6; ctx.stroke();
  // neck tilted
  ctx.save(); ctx.rotate(-0.5);
  fillRR(ctx, -4, -26, 8, 16, 3, 'rgba(150,196,182,0.3)');
  strokeRR(ctx, -4, -26, 8, 16, 3, 'rgba(220,244,236,0.5)', 1.2);
  ctx.restore();
  line(ctx, [[-7, -2], [-10, 8]], 'rgba(240,255,250,0.5)', 2);
  // bubbles
  ell(ctx, 4, 8, 2, 2, 'rgba(190,240,214,0.7)');
  ell(ctx, -3, 11, 1.4, 1.4, 'rgba(190,240,214,0.6)');
  ctx.restore();
  // logs + fire
  line(ctx, [[cx - 12, H * 0.86], [cx + 10, H * 0.8]], '#3a2814', 5);
  line(ctx, [[cx - 10, H * 0.8], [cx + 12, H * 0.87]], '#4a3218', 5);
  flame(ctx, cx, H * 0.86, 11, rng);
}

// ============ 8b) bent tripod, smoking retort, embers ============
export function p16(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.42, H * 0.2, 0.86, 0.55);
  const cx = W * 0.46;
  softBlob(ctx, cx, H * 0.8, 30, 13, [[0, 'rgba(255,130,45,0.12)'], [1, 'rgba(214,100,30,0)']]);
  // legs (one bent)
  line(ctx, [[cx, H * 0.34], [cx - 26, H * 0.8]], '#17140f', 5.4);
  line(ctx, [[cx, H * 0.34], [cx + 8, H * 0.62], [cx + 30, H * 0.82]], '#17140f', 5.4);
  line(ctx, [[cx, H * 0.34], [cx + 2, H * 0.84]], '#211d16', 5.4);
  line(ctx, [[cx - 1, H * 0.34], [cx - 25, H * 0.79]], 'rgba(190,180,156,0.32)', 1.6);
  ell(ctx, cx, H * 0.33, 8, 3.6, null, '#57503f', 3);
  // tilted retort
  ctx.save(); ctx.translate(cx + 2, H * 0.52); ctx.rotate(0.32);
  ell(ctx, 0, 4, 15, 14, rad(ctx, -4, 0, 2, 16, [[0, 'rgba(220,244,236,0.38)'], [0.5, 'rgba(110,172,150,0.22)'], [0.7, 'rgba(52,128,94,0.7)'], [1, 'rgba(12,42,32,0.9)']]), 'rgba(214,240,232,0.5)', 1.5);
  fillRR(ctx, -3.5, -22, 7, 13, 3, 'rgba(150,196,182,0.28)');
  line(ctx, [[-6, 0], [-9, 8]], 'rgba(240,255,250,0.45)', 1.8);
  ctx.restore();
  // smoke wisps
  for (let i = 0; i < 3; i++) {
    ctx.beginPath();
    const sx = cx + 8 + i * 5, sy = H * 0.3;
    ctx.moveTo(sx, sy);
    ctx.bezierCurveTo(sx - 8, sy - 12, sx + 10, sy - 20, sx + rr(rng, -4, 8), sy - 32 - i * 4);
    ctx.strokeStyle = `rgba(190,190,182,${0.16 - i * 0.03})`; ctx.lineWidth = 3 - i * 0.5; ctx.stroke();
  }
  // ember bed + small flame
  for (let i = 0; i < 7; i++) ell(ctx, cx + rr(rng, -12, 12), H * 0.82 + rr(rng, -3, 3), rr(rng, 1.4, 2.6), rr(rng, 1, 2), pick(rng, ['#c65a22', '#e08a34', '#7d3416']));
  flame(ctx, cx, H * 0.84, 8, rng, 0.9);
  // scattered tongs
  line(ctx, [[W * 0.72, H * 0.86], [W * 0.9, H * 0.78]], '#332f27', 2.6);
  ell(ctx, W * 0.7, H * 0.87, 4, 2.6, '#4a4436');
}

// ============ 9) mossy stone fragment ============
export function p17(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.42, H * 0.2, 0.86, 0.55);
  // main jagged block
  const pts = [
    [W * 0.18, H * 0.4], [W * 0.34, H * 0.16], [W * 0.66, H * 0.14], [W * 0.86, H * 0.34],
    [W * 0.8, H * 0.7], [W * 0.58, H * 0.84], [W * 0.26, H * 0.78], [W * 0.12, H * 0.58],
  ];
  poly(ctx, pts, lin(ctx, W * 0.2, H * 0.15, W * 0.8, H * 0.85, [[0, '#a8a290'], [0.45, '#7c786a'], [1, '#4c493f']]), 'rgba(24,22,18,0.55)', 1.4);
  // lit top facets
  poly(ctx, [pts[0], pts[1], pts[2], [W * 0.5, H * 0.42], [W * 0.3, H * 0.5]], 'rgba(226,220,202,0.16)');
  poly(ctx, [[W * 0.5, H * 0.42], pts[2], pts[3], [W * 0.72, H * 0.52]], 'rgba(226,220,202,0.1)');
  // dark bottom facet
  poly(ctx, [[W * 0.3, H * 0.5], [W * 0.5, H * 0.42], [W * 0.72, H * 0.52], pts[4], pts[5], pts[6]], 'rgba(10,9,7,0.28)');
  ctx.save();
  poly(ctx, pts); ctx.clip();
  speckle(ctx, rng, 0, 0, W, H, 70, ['#cfc8b4', '#8d8878', '#57534a', '#3c3932'], 0.4, 1.8, 0.06, 0.22);
  crack(ctx, rng, W * 0.4, H * 0.2, 30, 1.2, 4, 'rgba(24,22,18,0.6)', 1.2);
  crack(ctx, rng, W * 0.62, H * 0.5, 24, -0.6, 3, 'rgba(24,22,18,0.5)', 1);
  ctx.restore();
  // moss caps
  moss(ctx, rng, W * 0.36, H * 0.24, 18, 8, 1.1);
  moss(ctx, rng, W * 0.7, H * 0.66, 16, 7, 0.9);
  moss(ctx, rng, W * 0.3, H * 0.82, 18, 6, 0.9);
  // small fragments
  stoneBlock(ctx, rng, W * 0.82, H * 0.78, 14, 11, { moss: true, base: [94, 92, 84] });
  stoneBlock(ctx, rng, W * 0.06, H * 0.74, 12, 9, { base: [102, 98, 88] });
}

// ============ 9b) rubble cluster with moss and roots ============
export function p18(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.44, H * 0.2, 0.88, 0.55);
  const stones = [
    [14, 34, 22, 18, true], [30, 22, 20, 16, true], [44, 32, 18, 15, false],
    [24, 44, 20, 14, true], [40, 46, 16, 12, true], [8, 48, 14, 11, false],
  ];
  for (const [x, y, w, h, m] of stones) stoneBlock(ctx, rng, x, y, w, h, { moss: m, base: [rr(rng, 88, 110), rr(rng, 86, 106), rr(rng, 78, 96)] });
  moss(ctx, rng, 26, 26, 16, 7, 1);
  moss(ctx, rng, 44, 44, 12, 5, 0.8);
  // dry roots
  for (let i = 0; i < 4; i++) {
    ctx.beginPath();
    const sx = rr(rng, 10, 50), sy = rr(rng, 18, 30);
    ctx.moveTo(sx, sy);
    ctx.bezierCurveTo(sx + rr(rng, -14, 14), sy + 10, sx + rr(rng, -16, 16), sy + 22, sx + rr(rng, -10, 18), sy + 34);
    ctx.strokeStyle = pick(rng, ['#3a2c1c', '#4a3824', '#2c2114']); ctx.lineWidth = rr(rng, 1, 2); ctx.stroke();
  }
}

// ============ 10) wooden barrel ============
export function p19(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.36, H * 0.14, 0.94, 0.55);
  const cx = W / 2, top = H * 0.16, bw = W * 0.62, bh = H * 0.68;
  // body
  const bg = lin(ctx, cx - bw / 2, 0, cx + bw / 2, 0, [[0, '#332515'], [0.3, '#6a4f2e'], [0.62, '#543d22'], [1, '#241a0e']]);
  ctx.beginPath();
  ctx.moveTo(cx - bw * 0.42, top);
  ctx.bezierCurveTo(cx - bw * 0.58, top + bh * 0.25, cx - bw * 0.56, top + bh * 0.75, cx - bw * 0.4, top + bh);
  ctx.lineTo(cx + bw * 0.4, top + bh);
  ctx.bezierCurveTo(cx + bw * 0.56, top + bh * 0.75, cx + bw * 0.58, top + bh * 0.25, cx + bw * 0.42, top);
  ctx.closePath();
  ctx.fillStyle = bg; ctx.fill();
  // staves
  ctx.save(); ctx.clip();
  for (let i = -2; i <= 2; i++) line(ctx, [[cx + i * bw * 0.17, top + 4], [cx + i * bw * 0.15, top + bh - 2]], 'rgba(24,16,8,0.55)', 1.4);
  speckle(ctx, rng, cx - bw / 2, top, bw, bh, 30, ['#8a6a40', '#1c1208'], 0.4, 1.3, 0.06, 0.18);
  // wet sheen
  line(ctx, [[cx - bw * 0.28, top + bh * 0.3], [cx - bw * 0.3, top + bh * 0.7]], 'rgba(214,196,158,0.18)', 2);
  ctx.restore();
  // bands
  for (const by of [top + bh * 0.18, top + bh * 0.52, top + bh * 0.86]) {
    fillRR(ctx, cx - bw * 0.5, by - 3, bw, 6, 2, lin(ctx, cx - bw / 2, 0, cx + bw / 2, 0, [[0, '#211d16'], [0.5, '#6b6352'], [1, '#191610']]));
    for (const rx of [cx - bw * 0.36, cx + bw * 0.36]) rivet(ctx, rx, by, 1.7);
  }
  // top lid ellipse
  ell(ctx, cx, top + 2, bw * 0.42, bh * 0.1, lin(ctx, 0, top - 6, 0, top + 8, [[0, '#7d6038'], [1, '#3a2a16']]), 'rgba(14,9,4,0.7)', 1.4);
  line(ctx, [[cx - bw * 0.2, top + 1], [cx + bw * 0.2, top + 3]], 'rgba(24,16,8,0.6)', 1.2);
  ell(ctx, cx + bw * 0.1, top + 2, 2.4, 1.8, '#241a0e');
  moss(ctx, rng, cx - bw * 0.3, top + bh + 2, 9, 3, 0.6);
  moss(ctx, rng, cx + bw * 0.28, top + bh + 1, 8, 2.6, 0.5);
}

// ============ 10b) open tub with glowing green liquid ============
export function p20(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.44, H * 0.2, 0.86, 0.6);
  const cx = W / 2, cy = H * 0.58, rx = W * 0.4, ry = H * 0.27;
  // tub belly
  ctx.beginPath();
  ctx.moveTo(cx - rx - 3, cy + 2);
  ctx.bezierCurveTo(cx - rx * 0.92, cy + ry * 1.7, cx + rx * 0.92, cy + ry * 1.7, cx + rx + 3, cy + 2);
  ctx.closePath();
  ctx.fillStyle = lin(ctx, 0, cy, 0, cy + ry * 1.6, [[0, '#6a4f2e'], [0.6, '#4a3620'], [1, '#22180d']]); ctx.fill();
  for (let i = -4; i <= 4; i++) {
    const sx = cx + i * rx * 0.21;
    line(ctx, [[sx, cy + 4], [sx + i * 0.6, cy + ry * 1.45]], 'rgba(18,12,6,0.55)', 1.6);
    line(ctx, [[sx + 1.2, cy + 5], [sx + 1.2 + i * 0.6, cy + ry * 1.4]], 'rgba(150,118,74,0.22)', 1);
  }
  // iron band around the belly
  ctx.beginPath(); ctx.ellipse(cx, cy + ry * 0.78, rx * 0.99, ry * 0.46, 0, 0.05, Math.PI - 0.05); ctx.strokeStyle = '#211d16'; ctx.lineWidth = 6; ctx.stroke();
  ctx.beginPath(); ctx.ellipse(cx, cy + ry * 0.78, rx * 0.99, ry * 0.46, 0, 0.05, Math.PI - 0.05); ctx.strokeStyle = 'rgba(150,140,118,0.5)'; ctx.lineWidth = 2; ctx.stroke();
  // thick wooden rim with stave ends
  ell(ctx, cx, cy, rx + 4, ry + 4, lin(ctx, cx - rx, cy - ry, cx + rx, cy + ry, [[0, '#7d6038'], [0.5, '#5d4527'], [1, '#332516']]), 'rgba(12,8,4,0.85)', 2);
  for (let i = 0; i < 14; i++) {
    const a = (i / 14) * Math.PI * 2;
    line(ctx, [[cx + Math.cos(a) * (rx - 1), cy + Math.sin(a) * (ry - 1)], [cx + Math.cos(a) * (rx + 4), cy + Math.sin(a) * (ry + 4)]], 'rgba(20,13,6,0.6)', 1.4);
  }
  // dark liquid with depth and muted inner glow
  ell(ctx, cx, cy, rx - 5, ry - 5, rad(ctx, cx, cy - ry * 0.35, 2, rx, [[0, '#21573f'], [0.5, '#143d2d'], [1, '#081d15']]), 'rgba(8,14,10,0.9)', 1.6);
  greenGlow(ctx, cx, cy + 1, rx * 0.7, 0.55);
  ell(ctx, cx, cy, rx - 6, ry - 6, null, 'rgba(206,238,224,0.32)', 1.4);
  ell(ctx, cx - rx * 0.18, cy - ry * 0.12, rx * 0.28, ry * 0.2, null, 'rgba(190,236,214,0.25)', 1.1);
  ell(ctx, cx + rx * 0.26, cy + ry * 0.14, rx * 0.18, ry * 0.12, null, 'rgba(190,236,214,0.18)', 1);
  // broken tilted stave
  ctx.save(); ctx.translate(cx + rx * 1.02, cy + ry * 0.4); ctx.rotate(0.42);
  woodFace(ctx, rng, -4, -16, 8, 32, { tone: -0.25 }); ctx.restore();
  moss(ctx, rng, cx - rx * 0.72, cy + ry * 1.42, 12, 4, 0.7);
  moss(ctx, rng, cx + rx * 0.5, cy + ry * 1.45, 10, 3.4, 0.6);
}

// ============ 11) lamp on stand with warm fire ============
export function p21(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.3, H * 0.1, 0.95, 0.55);
  const cx = W / 2;
  softBlob(ctx, cx, H * 0.2, 26, 30, [[0, 'rgba(255,150,55,0.14)'], [1, 'rgba(214,100,30,0)']]);
  // base + pole
  ell(ctx, cx, H * 0.94, 12, 4, '#2c2820');
  line(ctx, [[cx, H * 0.92], [cx, H * 0.26]], '#191610', 4.4);
  line(ctx, [[cx - 1.2, H * 0.9], [cx - 1.2, H * 0.28]], 'rgba(200,190,166,0.4)', 1.2);
  // tripod feet
  for (const dx of [-10, 10]) line(ctx, [[cx, H * 0.9], [cx + dx, H * 0.97]], '#2c2820', 3.4);
  // lamp cage
  const ly = H * 0.16;
  fillRR(ctx, cx - 9, ly - 8, 18, 22, 4, 'rgba(40,36,28,0.9)');
  // glass warm
  fillRR(ctx, cx - 6, ly - 4, 12, 14, 3, rad(ctx, cx, ly + 2, 1, 10, [[0, 'rgba(255,214,130,0.95)'], [0.6, 'rgba(232,140,52,0.55)'], [1, 'rgba(120,60,20,0.25)']]));
  flame(ctx, cx, ly + 8, 6, rng, 1);
  // cage bars
  for (const dx of [-8, 0, 8]) line(ctx, [[cx + dx, ly - 7], [cx + dx, ly + 13]], '#17140f', 2);
  // cap + finial
  poly(ctx, [[cx - 11, ly - 7], [cx, ly - 15], [cx + 11, ly - 7]], '#3a352c', 'rgba(0,0,0,0.5)', 1);
  ell(ctx, cx, ly - 16, 2.6, 2.6, '#57503f');
  // hook
  ctx.beginPath(); ctx.arc(cx, ly - 19, 3, Math.PI, Math.PI * 2); ctx.strokeStyle = '#3a352c'; ctx.lineWidth = 1.8; ctx.stroke();
  rust(ctx, rng, cx, H * 0.6, 8, 20, 5);
}

// ============ 11b) standing lantern ============
export function p22(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.34, H * 0.12, 0.95, 0.55);
  const cx = W / 2;
  softBlob(ctx, cx, H * 0.3, 30, 34, [[0, 'rgba(255,150,55,0.15)'], [1, 'rgba(214,100,30,0)']]);
  // post + feet
  line(ctx, [[cx, H * 0.46], [cx, H * 0.92]], '#1c1913', 5);
  line(ctx, [[cx - 1.4, H * 0.48], [cx - 1.4, H * 0.9]], 'rgba(196,186,160,0.38)', 1.3);
  for (const dx of [-13, 13]) line(ctx, [[cx, H * 0.9], [cx + dx, H * 0.97]], '#2c2820', 4);
  ell(ctx, cx, H * 0.96, 14, 4, '#26231d');
  // lantern body (hexagonal)
  const ly = H * 0.26, lw = 26, lh = 30;
  poly(ctx, [[cx - lw / 2, ly - lh / 2 + 5], [cx - lw / 3, ly - lh / 2], [cx + lw / 3, ly - lh / 2], [cx + lw / 2, ly - lh / 2 + 5],
  [cx + lw / 2 - 3, ly + lh / 2], [cx - lw / 2 + 3, ly + lh / 2]],
    rad(ctx, cx, ly, 2, 20, [[0, 'rgba(255,206,120,0.95)'], [0.55, 'rgba(224,128,44,0.6)'], [1, 'rgba(96,48,16,0.35)']]), '#17140f', 2.4);
  // flame inside the glass, then frame bars silhouette over it
  flame(ctx, cx, ly + 7, 7.5, rng, 1);
  // frame bars
  line(ctx, [[cx, ly - lh / 2], [cx, ly + lh / 2]], 'rgba(20,17,12,0.9)', 2.2);
  line(ctx, [[cx - lw / 2 + 2, ly - lh / 2 + 6], [cx - lw / 2 + 4, ly + lh / 2 - 2]], 'rgba(20,17,12,0.9)', 2);
  line(ctx, [[cx + lw / 2 - 2, ly - lh / 2 + 6], [cx + lw / 2 - 4, ly + lh / 2 - 2]], 'rgba(20,17,12,0.9)', 2);
  // cap
  poly(ctx, [[cx - 12, ly - lh / 2], [cx, ly - lh / 2 - 9], [cx + 12, ly - lh / 2]], '#453f33', 'rgba(0,0,0,0.5)', 1);
  ell(ctx, cx, ly - lh / 2 - 10, 2.4, 2.4, '#6b6352');
  // hanging ring
  ell(ctx, cx, ly - lh / 2 - 14, 3.4, 3.4, null, '#4a4436', 1.8);
  rust(ctx, rng, cx, H * 0.7, 10, 18, 5);
  moss(ctx, rng, cx - 10, H * 0.96, 8, 2.6, 0.5);
}

// Gear helper
function gear(ctx, x, y, r, teeth, fill = '#5d5646') {
  ctx.save(); ctx.translate(x, y);
  ctx.beginPath();
  for (let i = 0; i < teeth; i++) {
    const a0 = (i / teeth) * Math.PI * 2, a1 = ((i + 0.32) / teeth) * Math.PI * 2, a2 = ((i + 0.68) / teeth) * Math.PI * 2, a3 = ((i + 1) / teeth) * Math.PI * 2;
    ctx.lineTo(Math.cos(a0) * r * 0.82, Math.sin(a0) * r * 0.82);
    ctx.lineTo(Math.cos(a1) * r, Math.sin(a1) * r);
    ctx.lineTo(Math.cos(a2) * r, Math.sin(a2) * r);
    ctx.lineTo(Math.cos(a3) * r * 0.82, Math.sin(a3) * r * 0.82);
  }
  ctx.closePath();
  ctx.fillStyle = fill; ctx.fill();
  ctx.strokeStyle = '#17140f'; ctx.lineWidth = 2; ctx.stroke();
  ell(ctx, 0, 0, r * 0.34, r * 0.34, '#26231d', '#8d8468', 1.6);
  ctx.restore();
}

function valve(ctx, x, y, r) {
  ctx.save(); ctx.translate(x, y);
  ctx.strokeStyle = '#6b6352'; ctx.lineWidth = 2.6;
  ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
  for (let i = 0; i < 4; i++) {
    ctx.beginPath(); ctx.moveTo(0, 0);
    ctx.lineTo(Math.cos(i * Math.PI / 2) * r, Math.sin(i * Math.PI / 2) * r); ctx.stroke();
  }
  ell(ctx, 0, 0, 2.4, 2.4, '#8d8468');
  ctx.restore();
}

function gauge(ctx, rng, x, y, r) {
  ell(ctx, x, y, r, r, rad(ctx, x - r * 0.3, y - r * 0.3, 1, r, [[0, '#e2dcc8'], [1, '#6f6a5c']]), '#1c1915', 2);
  const a = -2.2 + rng() * 1.4;
  line(ctx, [[x, y], [x + Math.cos(a) * r * 0.62, y + Math.sin(a) * r * 0.62]], '#2a261e', 1.4);
  ell(ctx, x, y, 1.6, 1.6, '#2a261e');
}

// ============ 12) stand with mechanisms and pipes ============
export function p23(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.42, H * 0.14, 0.95, 0.62);
  const cx = W / 2;
  // riveted base plate
  ironFace(ctx, rng, cx - 46, H * 0.86, 92, 12, { r: 3 });
  for (const bx of [cx - 40, cx - 20, cx, cx + 20, cx + 40]) rivet(ctx, bx, H * 0.92, 2);
  // upright frame
  ironFace(ctx, rng, cx - 40, H * 0.16, 9, H * 0.72, { r: 2 });
  ironFace(ctx, rng, cx + 31, H * 0.16, 9, H * 0.72, { r: 2 });
  ironFace(ctx, rng, cx - 44, H * 0.14, 88, 9, { r: 2 });
  // big gear
  gear(ctx, cx - 8, H * 0.4, 20, 10, '#6b6352');
  gear(ctx, cx + 22, H * 0.52, 12, 8, '#57503f');
  // cylinder / piston
  ironFace(ctx, rng, cx - 30, H * 0.6, 26, 30, { r: 4 });
  line(ctx, [[cx - 17, H * 0.6], [cx - 17, H * 0.46]], '#8d8468', 4);
  // pipes
  ctx.strokeStyle = '#26231d'; ctx.lineWidth = 7; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(cx + 34, H * 0.86); ctx.lineTo(cx + 34, H * 0.3); ctx.quadraticCurveTo(cx + 34, H * 0.22, cx + 24, H * 0.22); ctx.lineTo(cx + 6, H * 0.22); ctx.stroke();
  ctx.strokeStyle = '#6f6858'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(cx + 34, H * 0.85); ctx.lineTo(cx + 34, H * 0.3); ctx.quadraticCurveTo(cx + 34, H * 0.23, cx + 24, H * 0.23); ctx.lineTo(cx + 8, H * 0.23); ctx.stroke();
  valve(ctx, cx + 34, H * 0.56, 7);
  gauge(ctx, rng, cx - 22, H * 0.26, 7);
  // green glass tube
  fillRR(ctx, cx + 8, H * 0.62, 8, 22, 4, rad(ctx, cx + 12, H * 0.7, 1, 8, [[0, 'rgba(140,220,176,0.85)'], [1, 'rgba(30,90,64,0.9)']]));
  line(ctx, [[cx + 8, H * 0.64], [cx + 8, H * 0.82]], 'rgba(220,248,236,0.5)', 1);
  // small chain
  for (let i = 0; i < 5; i++) link(ctx, cx - 44, H * 0.26 + i * 7, Math.PI / 2, 0.7, i % 2);
  moss(ctx, rng, cx - 40, H * 0.97, 14, 4, 0.7);
  moss(ctx, rng, cx + 38, H * 0.97, 12, 3.6, 0.6);
  rust(ctx, rng, cx, H * 0.5, 42, 34, 12);
}

// ============ 12b) wall pipe mechanism ============
export function p24(ctx, W, H, rng) {
  sh(ctx, W, H, W * 0.46, H * 0.2, 0.9, 0.55);
  // back plate
  ironFace(ctx, rng, 14, H * 0.2, W - 28, H * 0.62, { r: 5 });
  for (const [rx, ry] of [[22, H * 0.28], [W - 22, H * 0.28], [22, H * 0.74], [W - 22, H * 0.74]]) rivet(ctx, rx, ry, 2.4);
  // pipe runs
  const pipe = (pts) => {
    ctx.strokeStyle = '#17140f'; ctx.lineWidth = 11; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke();
    ctx.strokeStyle = '#5d5646'; ctx.lineWidth = 6.5;
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke();
    ctx.strokeStyle = 'rgba(214,204,180,0.35)'; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.moveTo(pts[0][0] - 1, pts[0][1] - 1.4); for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0] - 1, pts[i][1] - 1.4); ctx.stroke();
  };
  pipe([[28, H * 0.42], [W * 0.3, H * 0.42], [W * 0.36, H * 0.56], [W * 0.62, H * 0.56], [W * 0.7, H * 0.4], [W - 28, H * 0.4]]);
  pipe([[W * 0.2, H * 0.82], [W * 0.2, H * 0.62], [W * 0.34, H * 0.62]]);
  pipe([[W * 0.8, H * 0.82], [W * 0.8, H * 0.58]]);
  // valves + gauge + gear
  valve(ctx, W * 0.3, H * 0.42, 9);
  valve(ctx, W * 0.7, H * 0.4, 8);
  gauge(ctx, rng, W * 0.5, H * 0.34, 9);
  gear(ctx, W * 0.52, H * 0.68, 14, 9, '#6b6352');
  // pressure cylinder
  ironFace(ctx, rng, W * 0.16, H * 0.3, 16, 26, { r: 4 });
  // hanging chain + hook
  for (let i = 0; i < 6; i++) link(ctx, W - 34, H * 0.52 + i * 7, Math.PI / 2, 0.75, i % 2);
  ctx.strokeStyle = '#4a4436'; ctx.lineWidth = 3.4; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.arc(W - 34, H * 0.52 + 48, 6, 0.2, Math.PI * 1.5); ctx.stroke();
  // moss at wall joints top
  moss(ctx, rng, 30, H * 0.2, 16, 6, 0.8);
  moss(ctx, rng, W - 30, H * 0.2, 16, 6, 0.8);
  rust(ctx, rng, W / 2, H * 0.5, 56, 26, 14);
}

// ============ HERO TOKEN (rendered at 136, shown at 68) ============
export function heroPaint(ctx, W, H, rng) {
  const cx = W / 2;
  // shadow
  softBlob(ctx, cx, H * 0.86, W * 0.3, H * 0.1, [[0, 'rgba(6,6,4,0.6)'], [1, 'rgba(6,6,4,0)']]);
  // cloak body (shoulders → base)
  poly(ctx, [
    [cx - 30, H * 0.86], [cx - 24, H * 0.5], [cx - 14, H * 0.34],
    [cx + 14, H * 0.34], [cx + 24, H * 0.5], [cx + 30, H * 0.86],
  ], lin(ctx, cx - 26, H * 0.3, cx + 26, H * 0.9, [[0, '#3c5a50'], [0.5, '#2c463e'], [1, '#1a2c27']]));
  // cloak folds
  for (const fx of [-16, -6, 6, 16]) {
    line(ctx, [[cx + fx * 0.7, H * 0.42], [cx + fx, H * 0.84]], 'rgba(8,16,14,0.4)', 2.4);
    line(ctx, [[cx + fx * 0.7 - 1, H * 0.44], [cx + fx - 1, H * 0.82]], 'rgba(150,190,176,0.16)', 1);
  }
  // shoulders / mantle
  ell(ctx, cx - 15, H * 0.4, 12, 8, '#335047');
  ell(ctx, cx + 15, H * 0.4, 12, 8, '#274038');
  // leather belt + buckle
  fillRR(ctx, cx - 24, H * 0.62, 48, 8, 3, '#4a3520');
  fillRR(ctx, cx - 5, H * 0.61, 10, 10, 2, '#8a7448');
  fillRR(ctx, cx - 2.5, H * 0.635, 5, 5, 1, '#3a2c16');
  // hood
  ell(ctx, cx, H * 0.26, 17, 19, rad(ctx, cx - 5, H * 0.2, 2, 20, [[0, '#4a6a5e'], [0.6, '#2c463e'], [1, '#16241f']]));
  // face shadow
  ell(ctx, cx, H * 0.28, 10.5, 12, rad(ctx, cx, H * 0.3, 1, 12, [[0, '#1a140e'], [1, '#0a0806']]));
  // faint eyes glint
  ell(ctx, cx - 3.4, H * 0.27, 1.3, 1.6, 'rgba(190,230,205,0.85)');
  ell(ctx, cx + 3.4, H * 0.27, 1.3, 1.6, 'rgba(190,230,205,0.85)');
  // hood rim light
  ctx.beginPath(); ctx.ellipse(cx, H * 0.26, 17, 19, 0, Math.PI * 1.05, Math.PI * 1.75);
  ctx.strokeStyle = 'rgba(170,214,196,0.5)'; ctx.lineWidth = 2; ctx.stroke();
  // strap + vial
  line(ctx, [[cx - 16, H * 0.42], [cx + 14, H * 0.66]], '#5c4226', 4);
  ctx.save(); ctx.translate(cx + 16, H * 0.68);
  fillRR(ctx, -3.4, -6, 7, 12, 3, rad(ctx, 0, 0, 1, 6, [[0, 'rgba(150,230,180,0.95)'], [1, 'rgba(34,104,72,0.95)']]));
  fillRR(ctx, -2, -8, 4, 3, 1, '#6b6352');
  ctx.restore();
  softBlob(ctx, cx + 16, H * 0.68, 8, 8, [[0, 'rgba(110,220,160,0.35)'], [1, 'rgba(110,220,160,0)']]);
  // boots
  fillRR(ctx, cx - 16, H * 0.84, 11, 7, 3, '#241a10');
  fillRR(ctx, cx + 5, H * 0.84, 11, 7, 3, '#241a10');
}
