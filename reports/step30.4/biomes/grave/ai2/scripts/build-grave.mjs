// Grave biome asset pipeline.
// raw AI paintings (art/raw) -> keyed sprites, silhouettes, graded floor, composed arena, manifest.
// Run: node scripts/build-grave.mjs
import fs from 'node:fs';
import path from 'node:path';
import pngjs from 'pngjs';
import jpeg from 'jpeg-js';

const { PNG } = pngjs;
const ROOT = process.cwd();
const RAW = path.join(ROOT, 'art/raw');
const OUT = path.join(ROOT, 'src/assets/grave');
const OUT_SPR = path.join(OUT, 'sprites');
const OUT_SIL = path.join(OUT, 'silhouettes');
const PREV = path.join(ROOT, 'art/preview');
const MANIFEST = path.join(ROOT, 'src/data/graveManifest.ts');
for (const d of [OUT, OUT_SPR, OUT_SIL, PREV, path.dirname(MANIFEST)]) fs.mkdirSync(d, { recursive: true });

const FLOOR_FILE = process.env.FLOOR || 'floor2.png';
const ARENA = 1024;

// ---------------------------------------------------------------- utils
const clamp = (v, lo = 0, hi = 1) => (v < lo ? lo : v > hi ? hi : v);
const smooth = (e0, e1, x) => {
  const t = clamp((x - e0) / (e1 - e0));
  return t * t * (3 - 2 * t);
};
const luma = (r, g, b) => 0.299 * r + 0.587 * g + 0.114 * b;
const hex = (rgb) => '#' + rgb.map((v) => Math.round(clamp(v) * 255).toString(16).padStart(2, '0')).join('');
function mulberry32(a) {
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function makeNoise(seed, cells) {
  const r = mulberry32(seed);
  const n = cells + 1;
  const g = new Float32Array(n * n);
  for (let i = 0; i < g.length; i++) g[i] = r();
  return (u, v) => {
    const x = clamp(u) * cells, y = clamp(v) * cells;
    const xi = Math.min(cells - 1, Math.floor(x)), yi = Math.min(cells - 1, Math.floor(y));
    let fx = x - xi, fy = y - yi;
    fx = fx * fx * (3 - 2 * fx);
    fy = fy * fy * (3 - 2 * fy);
    const a = g[yi * n + xi], b = g[yi * n + xi + 1], c = g[(yi + 1) * n + xi], d = g[(yi + 1) * n + xi + 1];
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
  };
}

// ---------------------------------------------------------------- IO
// image = { w, h, d: Float32Array RGBA premultiplied, 0..1 }
function readImage(file) {
  const buf = fs.readFileSync(file);
  let w, h, src;
  if (buf[0] === 0x89) {
    const p = PNG.sync.read(buf);
    w = p.width; h = p.height; src = p.data;
  } else {
    const j = jpeg.decode(buf, { useTArray: true, formatAsRGBA: true });
    w = j.width; h = j.height; src = j.data;
  }
  const d = new Float32Array(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    const a = src[i * 4 + 3] / 255;
    d[i * 4] = (src[i * 4] / 255) * a;
    d[i * 4 + 1] = (src[i * 4 + 1] / 255) * a;
    d[i * 4 + 2] = (src[i * 4 + 2] / 255) * a;
    d[i * 4 + 3] = a;
  }
  return { w, h, d };
}
function toBytes(img, opaque = false) {
  const { w, h, d } = img;
  const out = Buffer.alloc(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    const a = opaque ? 1 : d[i * 4 + 3];
    if (a <= 0.002) continue;
    out[i * 4] = Math.round(clamp(d[i * 4] / a) * 255);
    out[i * 4 + 1] = Math.round(clamp(d[i * 4 + 1] / a) * 255);
    out[i * 4 + 2] = Math.round(clamp(d[i * 4 + 2] / a) * 255);
    out[i * 4 + 3] = Math.round(clamp(a) * 255);
  }
  return out;
}
function writePNG(file, img, opaque = false) {
  const png = new PNG({ width: img.w, height: img.h });
  png.data = toBytes(img, opaque);
  fs.writeFileSync(file, PNG.sync.write(png, { colorType: 6 }));
}
function writeJPG(file, img, quality = 93) {
  const enc = jpeg.encode({ data: toBytes(img, true), width: img.w, height: img.h }, quality);
  fs.writeFileSync(file, enc.data);
}

// ---------------------------------------------------------------- filters
function cubicW(x) {
  x = Math.abs(x);
  if (x < 1) return 1.5 * x * x * x - 2.5 * x * x + 1;
  if (x < 2) return -0.5 * x * x * x + 2.5 * x * x - 4 * x + 2;
  return 0;
}
function makeWeights(srcLen, dstLen) {
  const scale = srcLen / dstLen, fsc = Math.max(1, scale), support = 2 * fsc;
  const res = new Array(dstLen);
  for (let i = 0; i < dstLen; i++) {
    const center = (i + 0.5) * scale;
    const lo = Math.floor(center - support), hi = Math.ceil(center + support);
    const idx = [], wts = [];
    let sum = 0;
    for (let j = lo; j <= hi; j++) {
      const wt = cubicW((j + 0.5 - center) / fsc);
      if (wt === 0) continue;
      idx.push(Math.min(srcLen - 1, Math.max(0, j)));
      wts.push(wt);
      sum += wt;
    }
    for (let k = 0; k < wts.length; k++) wts[k] /= sum;
    res[i] = { idx: Int32Array.from(idx), w: Float32Array.from(wts) };
  }
  return res;
}
function resize(img, dw, dh) {
  const { w: sw, h: sh, d } = img;
  const wx = makeWeights(sw, dw), wy = makeWeights(sh, dh);
  const tmp = new Float32Array(dw * sh * 4);
  for (let y = 0; y < sh; y++) {
    const row = y * sw;
    for (let x = 0; x < dw; x++) {
      const { idx, w } = wx[x];
      let r = 0, g = 0, b = 0, a = 0;
      for (let k = 0; k < idx.length; k++) {
        const p = (row + idx[k]) * 4, q = w[k];
        r += d[p] * q; g += d[p + 1] * q; b += d[p + 2] * q; a += d[p + 3] * q;
      }
      const o = (y * dw + x) * 4;
      tmp[o] = r; tmp[o + 1] = g; tmp[o + 2] = b; tmp[o + 3] = a;
    }
  }
  const out = new Float32Array(dw * dh * 4);
  for (let y = 0; y < dh; y++) {
    const { idx, w } = wy[y];
    for (let x = 0; x < dw; x++) {
      let r = 0, g = 0, b = 0, a = 0;
      for (let k = 0; k < idx.length; k++) {
        const p = (idx[k] * dw + x) * 4, q = w[k];
        r += tmp[p] * q; g += tmp[p + 1] * q; b += tmp[p + 2] * q; a += tmp[p + 3] * q;
      }
      a = clamp(a);
      const o = (y * dw + x) * 4;
      out[o] = clamp(r, 0, a); out[o + 1] = clamp(g, 0, a); out[o + 2] = clamp(b, 0, a); out[o + 3] = a;
    }
  }
  return { w: dw, h: dh, d: out };
}
function gaussKernel(sigma) {
  const r = Math.max(1, Math.ceil(sigma * 3));
  const k = new Float32Array(2 * r + 1);
  let s = 0;
  for (let i = -r; i <= r; i++) {
    const v = Math.exp(-(i * i) / (2 * sigma * sigma));
    k[i + r] = v;
    s += v;
  }
  for (let i = 0; i < k.length; i++) k[i] /= s;
  return { k, r };
}
function blurChannels(src, w, h, ch, sigma) {
  const { k, r } = gaussKernel(sigma);
  const tmp = new Float32Array(src.length), out = new Float32Array(src.length);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++)
      for (let c = 0; c < ch; c++) {
        let s = 0;
        for (let i = -r; i <= r; i++) {
          const xx = x + i < 0 ? 0 : x + i >= w ? w - 1 : x + i;
          s += src[(y * w + xx) * ch + c] * k[i + r];
        }
        tmp[(y * w + x) * ch + c] = s;
      }
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++)
      for (let c = 0; c < ch; c++) {
        let s = 0;
        for (let i = -r; i <= r; i++) {
          const yy = y + i < 0 ? 0 : y + i >= h ? h - 1 : y + i;
          s += tmp[(yy * w + x) * ch + c] * k[i + r];
        }
        out[(y * w + x) * ch + c] = s;
      }
  return out;
}
function unsharp(img, sigma, amount) {
  const b = blurChannels(img.d, img.w, img.h, 4, sigma);
  const d = img.d, out = new Float32Array(d.length);
  for (let i = 0; i < img.w * img.h; i++) {
    const a = clamp(d[i * 4 + 3] + amount * (d[i * 4 + 3] - b[i * 4 + 3]));
    out[i * 4 + 3] = a;
    for (let c = 0; c < 3; c++) out[i * 4 + c] = clamp(d[i * 4 + c] + amount * (d[i * 4 + c] - b[i * 4 + c]), 0, a);
  }
  return { w: img.w, h: img.h, d: out };
}
function trim(img, th = 0.004, pad = 1) {
  const { w, h, d } = img;
  let x0 = w, y0 = h, x1 = -1, y1 = -1;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++)
      if (d[(y * w + x) * 4 + 3] > th) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
      }
  if (x1 < 0) return img;
  x0 = Math.max(0, x0 - pad); y0 = Math.max(0, y0 - pad);
  x1 = Math.min(w - 1, x1 + pad); y1 = Math.min(h - 1, y1 + pad);
  return crop(img, x0, y0, x1 - x0 + 1, y1 - y0 + 1);
}
function crop(img, x0, y0, w, h) {
  const out = new Float32Array(w * h * 4);
  for (let y = 0; y < h; y++) out.set(img.d.subarray(((y0 + y) * img.w + x0) * 4, ((y0 + y) * img.w + x0 + w) * 4), y * w * 4);
  return { w, h, d: out };
}
function rotateFlip(src, deg, flip) {
  const t = (deg * Math.PI) / 180, c = Math.cos(t), s = Math.sin(t);
  const W = src.w, H = src.h, sd = src.d;
  const nw = Math.ceil(Math.abs(W * c) + Math.abs(H * s)) + 4;
  const nh = Math.ceil(Math.abs(W * s) + Math.abs(H * c)) + 4;
  const out = new Float32Array(nw * nh * 4);
  const cx = W / 2, cy = H / 2, ncx = nw / 2, ncy = nh / 2;
  for (let y = 0; y < nh; y++)
    for (let x = 0; x < nw; x++) {
      const dx = x + 0.5 - ncx, dy = y + 0.5 - ncy;
      let sx = c * dx + s * dy + cx;
      const sy = -s * dx + c * dy + cy;
      if (flip) sx = W - sx;
      const fx = sx - 0.5, fy = sy - 0.5;
      const x0 = Math.floor(fx), y0 = Math.floor(fy), ax = fx - x0, ay = fy - y0;
      let r = 0, g = 0, b = 0, a = 0;
      for (let k = 0; k < 4; k++) {
        const xx = x0 + (k & 1), yy = y0 + (k >> 1);
        if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
        const wgt = (k & 1 ? ax : 1 - ax) * (k >> 1 ? ay : 1 - ay);
        const p = (yy * W + xx) * 4;
        r += sd[p] * wgt; g += sd[p + 1] * wgt; b += sd[p + 2] * wgt; a += sd[p + 3] * wgt;
      }
      const o = (y * nw + x) * 4;
      out[o] = r; out[o + 1] = g; out[o + 2] = b; out[o + 3] = a;
    }
  return { w: nw, h: nh, d: out };
}
function grade(img, { gain = 1, sat = 1, tint = [1, 1, 1], contrast = 1, pivot = 0.42 }) {
  const { w, h, d } = img;
  const out = new Float32Array(d.length);
  for (let i = 0; i < w * h; i++) {
    const a = d[i * 4 + 3];
    if (a <= 0) continue;
    let r = d[i * 4] / a, g = d[i * 4 + 1] / a, b = d[i * 4 + 2] / a;
    const L = luma(r, g, b);
    r = L + (r - L) * sat; g = L + (g - L) * sat; b = L + (b - L) * sat;
    r = (r - pivot) * contrast + pivot; g = (g - pivot) * contrast + pivot; b = (b - pivot) * contrast + pivot;
    out[i * 4] = clamp(r * gain * tint[0]) * a;
    out[i * 4 + 1] = clamp(g * gain * tint[1]) * a;
    out[i * 4 + 2] = clamp(b * gain * tint[2]) * a;
    out[i * 4 + 3] = a;
  }
  return { w, h, d: out };
}
function compositeOver(dst, spr, left, top) {
  for (let y = 0; y < spr.h; y++) {
    const ty = top + y;
    if (ty < 0 || ty >= dst.h) continue;
    for (let x = 0; x < spr.w; x++) {
      const tx = left + x;
      if (tx < 0 || tx >= dst.w) continue;
      const p = (y * spr.w + x) * 4, a = spr.d[p + 3];
      if (a <= 0) continue;
      const q = (ty * dst.w + tx) * 4, ia = 1 - a;
      dst.d[q] = spr.d[p] + dst.d[q] * ia;
      dst.d[q + 1] = spr.d[p + 1] + dst.d[q + 1] * ia;
      dst.d[q + 2] = spr.d[p + 2] + dst.d[q + 2] * ia;
      dst.d[q + 3] = a + dst.d[q + 3] * ia;
    }
  }
}
function applyShadow(dst, spr, left, top, { dx, dy, sigma, opacity, color = [0.045, 0.038, 0.03] }) {
  const pad = Math.ceil(sigma * 3) + Math.max(Math.abs(dx), Math.abs(dy)) + 2;
  const W = spr.w + pad * 2, H = spr.h + pad * 2;
  const m = new Float32Array(W * H);
  for (let y = 0; y < spr.h; y++)
    for (let x = 0; x < spr.w; x++) m[(y + pad + dy) * W + (x + pad + dx)] = spr.d[(y * spr.w + x) * 4 + 3];
  const b = blurChannels(m, W, H, 1, sigma);
  for (let y = 0; y < H; y++) {
    const ty = top - pad + y;
    if (ty < 0 || ty >= dst.h) continue;
    for (let x = 0; x < W; x++) {
      const tx = left - pad + x;
      if (tx < 0 || tx >= dst.w) continue;
      const s = Math.min(1, b[y * W + x]) * opacity;
      if (s <= 0.001) continue;
      const q = (ty * dst.w + tx) * 4;
      dst.d[q] = dst.d[q] * (1 - s) + color[0] * s;
      dst.d[q + 1] = dst.d[q + 1] * (1 - s) + color[1] * s;
      dst.d[q + 2] = dst.d[q + 2] * (1 - s) + color[2] * s;
    }
  }
}
function hueSatVal(r, g, b) {
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), c = mx - mn;
  let h = 0;
  if (c > 1e-6) {
    if (mx === r) h = 60 * (((g - b) / c) % 6);
    else if (mx === g) h = 60 * ((b - r) / c + 2);
    else h = 60 * ((r - g) / c + 4);
  }
  if (h < 0) h += 360;
  return [h, mx > 0 ? c / mx : 0, mx];
}
function hsvToRgb(h, s, v) {
  const c = v * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = v - c;
  let r = 0, g = 0, b = 0;
  if (h < 60) [r, g, b] = [c, x, 0];
  else if (h < 120) [r, g, b] = [x, c, 0];
  else if (h < 180) [r, g, b] = [0, c, x];
  else if (h < 240) [r, g, b] = [0, x, c];
  else if (h < 300) [r, g, b] = [x, 0, c];
  else [r, g, b] = [c, 0, x];
  return [r + m, g + m, b + m];
}
// residual magenta/crimson from keying thin twigs & soil -> warm umber (what the painter intended)
function fixPink(img) {
  const { w, h, d } = img;
  let fixed = 0;
  for (let i = 0; i < w * h; i++) {
    const a = d[i * 4 + 3];
    if (a <= 0) continue;
    const r = d[i * 4] / a, g = d[i * 4 + 1] / a, b = d[i * 4 + 2] / a;
    const [hh, s, v] = hueSatVal(r, g, b);
    if (s < 0.1) continue;
    let t = 0;
    if (hh >= 280) t = smooth(280, 312, hh);
    else if (hh < 22) t = 1 - smooth(9, 22, hh);
    if (t <= 0) continue;
    const [nr, ng, nb] = hsvToRgb(27, Math.min(s, 0.5) * 0.72, v * 0.9);
    d[i * 4] = (r + (nr - r) * t) * a;
    d[i * 4 + 1] = (g + (ng - g) * t) * a;
    d[i * 4 + 2] = (b + (nb - b) * t) * a;
    fixed++;
  }
  return fixed;
}
// "orange" = saturated, bright, hue 15..45deg (browns of the soil are not counted: low value / low saturation)
const isOrange = (r, g, b) => {
  const [h, s, v] = hueSatVal(r, g, b);
  return h >= 15 && h <= 45 && s > 0.55 && v > 0.42;
};

// ---------------------------------------------------------------- keying
function median(arr) {
  const s = Float32Array.from(arr).sort();
  return s[s.length >> 1];
}
function keySheet(img) {
  const { w, h, d } = img;
  const S = [[], [], []];
  const push = (x, y) => {
    const p = (y * w + x) * 4;
    S[0].push(d[p]); S[1].push(d[p + 1]); S[2].push(d[p + 2]);
  };
  for (let x = 0; x < w; x += 2) for (const y of [2, 4, h - 5, h - 3]) push(x, y);
  for (let y = 0; y < h; y += 2) for (const x of [2, 4, w - 5, w - 3]) push(x, y);
  const K = S.map(median);
  const mK = Math.min(K[0], K[2]) - K[1];
  const out = new Float32Array(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    const r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2];
    const m = Math.min(r, b) - g;
    const araw = clamp(1 - m / mK);
    const a = clamp((araw - 0.14) / 0.78);
    if (a <= 0) continue;
    let fr = r, fg = g, fb = b;
    if (araw < 0.999) {
      const u = Math.max(araw, 0.06);
      fr = (r - (1 - u) * K[0]) / u;
      fg = (g - (1 - u) * K[1]) / u;
      fb = (b - (1 - u) * K[2]) / u;
    }
    fr = clamp(fr); fg = clamp(fg); fb = clamp(fb);
    const sp = Math.min(fr, fb) - fg; // magenta spill
    if (sp > 0) { fr -= sp; fb -= sp; }
    out[i * 4] = fr * a; out[i * 4 + 1] = fg * a; out[i * 4 + 2] = fb * a; out[i * 4 + 3] = a;
  }
  return { w, h, d: out, K };
}
function extractObjects(keyed, cols, rows, minArea = 30) {
  const { w, h, d } = keyed;
  const lab = new Int32Array(w * h).fill(-1);
  const comps = [];
  const stack = new Int32Array(w * h);
  for (let i = 0; i < w * h; i++) {
    if (lab[i] !== -1 || d[i * 4 + 3] < 0.3) continue;
    const id = comps.length;
    let sp = 0;
    stack[sp++] = i;
    lab[i] = id;
    let area = 0, sx = 0, sy = 0, x0 = w, y0 = h, x1 = -1, y1 = -1;
    while (sp) {
      const p = stack[--sp];
      const x = p % w, y = (p / w) | 0;
      area++; sx += x; sy += y;
      if (x < x0) x0 = x;
      if (x > x1) x1 = x;
      if (y < y0) y0 = y;
      if (y > y1) y1 = y;
      for (let oy = -1; oy <= 1; oy++)
        for (let ox = -1; ox <= 1; ox++) {
          if (!ox && !oy) continue;
          const nx = x + ox, ny = y + oy;
          if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
          const q = ny * w + nx;
          if (lab[q] === -1 && d[q * 4 + 3] >= 0.3) {
            lab[q] = id;
            stack[sp++] = q;
          }
        }
    }
    comps.push({ id, area, cx: sx / area, cy: sy / area, x0, y0, x1, y1 });
  }
  const cells = Array.from({ length: cols * rows }, () => ({ ids: new Set(), x0: w, y0: h, x1: -1, y1: -1, area: 0 }));
  for (const c of comps) {
    if (c.area < minArea) continue;
    const col = Math.min(cols - 1, Math.floor(c.cx / (w / cols)));
    const row = Math.min(rows - 1, Math.floor(c.cy / (h / rows)));
    const cell = cells[row * cols + col];
    cell.ids.add(c.id);
    cell.area += c.area;
    cell.x0 = Math.min(cell.x0, c.x0); cell.y0 = Math.min(cell.y0, c.y0);
    cell.x1 = Math.max(cell.x1, c.x1); cell.y1 = Math.max(cell.y1, c.y1);
  }
  return cells.map((cell) => {
    const pad = 4;
    const x0 = Math.max(0, cell.x0 - pad), y0 = Math.max(0, cell.y0 - pad);
    const x1 = Math.min(w - 1, cell.x1 + pad), y1 = Math.min(h - 1, cell.y1 + pad);
    const cw = x1 - x0 + 1, ch = y1 - y0 + 1;
    const out = new Float32Array(cw * ch * 4);
    for (let y = 0; y < ch; y++)
      for (let x = 0; x < cw; x++) {
        const si = (y0 + y) * w + (x0 + x);
        const l = lab[si];
        if (l !== -1 && !cell.ids.has(l)) continue;
        for (let c = 0; c < 4; c++) out[(y * cw + x) * 4 + c] = d[si * 4 + c];
      }
    return { w: cw, h: ch, d: out, area: cell.area };
  });
}

// ---------------------------------------------------------------- catalogue
const TYPES = {
  cross: { ru: 'Крест каменный', en: 'Stone cross', L: 86, tall: true },
  headstone: { ru: 'Скруглённая плита', en: 'Rounded headstone', L: 80, tall: true },
  slab: { ru: 'Надгробная плита лежачая', en: 'Lying grave slab', L: 110, tall: false },
  broken: { ru: 'Сломанное надгробие', en: 'Broken tombstone', L: 84, tall: true },
  obelisk: { ru: 'Обелиск', en: 'Obelisk', L: 114, tall: true },
  sarcophagus: { ru: 'Саркофаг каменный', en: 'Stone sarcophagus', L: 120, tall: true },
  fence: { ru: 'Секция кованой ограды', en: 'Wrought-iron fence', L: 120, tall: true },
  skull: { ru: 'Череп в земле', en: 'Skull in the ground', L: 70, tall: false },
  bones: { ru: 'Россыпь костей', en: 'Scattered bones', L: 88, tall: false },
  root: { ru: 'Сухой корень', en: 'Dry root', L: 104, tall: false },
  bush: { ru: 'Увядший куст', en: 'Withered bush', L: 92, tall: false },
  lantern: { ru: 'Кладбищенский фонарь', en: 'Graveyard lantern', L: 92, tall: true },
};
const STONE_ORDER = ['cross', 'headstone', 'slab', 'broken', 'obelisk', 'sarcophagus'];
const MIXED_ORDER = ['fence', 'lantern', 'skull', 'bones', 'root', 'bush'];
const SHEETS = [
  { file: 'sheetA.png', variant: 'a', order: STONE_ORDER },
  { file: 'sheetA2.png', variant: 'b', order: STONE_ORDER },
  { file: 'sheetB.png', variant: 'a', order: MIXED_ORDER },
  { file: 'sheetB2.png', variant: 'b', order: MIXED_ORDER },
];
// sprites are pulled toward the scene light: a bit darker, warmer, less saturated (like the reference)
const GRADES = {
  stone: { gain: Number(process.env.SG || 0.88), sat: 0.82, tint: [1.0, 0.975, 0.915], contrast: 1.05 },
  organic: { gain: Number(process.env.OG || 0.96), sat: 0.86, tint: [1.0, 0.975, 0.92], contrast: 1.03 },
};
const ORGANIC = new Set(['skull', 'bones', 'root', 'bush']);

// group id, sprite key, centre x/y, scale, rotation (deg), mirror
const LAYOUT = [
  // C1 top-left corner
  ['C1', 'headstone_a', 190, 205, 1, 0, false],
  ['C1', 'broken_b', 272, 222, 0.95, 0, false],
  ['C1', 'bush_a', 166, 294, 1, 0, false],
  // C2 along the top wall
  ['C2', 'fence_a', 468, 170, 1, 0, false],
  ['C2', 'lantern_a', 562, 166, 1, 0, false],
  // C3 top-right corner
  ['C3', 'cross_b', 778, 200, 0.95, 0, false],
  ['C3', 'obelisk_a', 852, 210, 1, 0, false],
  ['C3', 'root_a', 846, 308, 1, 25, true],
  // C4 left wall
  ['C4', 'slab_b', 206, 470, 1, 0, false],
  ['C4', 'skull_a', 192, 552, 1, -8, false],
  // C5 right wall
  ['C5', 'sarcophagus_b', 838, 520, 1, 0, false],
  ['C5', 'bones_a', 836, 616, 0.95, 15, false],
  // C6 bottom-left corner
  ['C6', 'bush_b', 174, 702, 1, 0, true],
  ['C6', 'broken_a', 202, 788, 1, 0, false],
  ['C6', 'cross_a', 274, 768, 1, 0, false],
  // C7 along the bottom wall
  ['C7', 'lantern_b', 392, 806, 1, 0, false],
  ['C7', 'fence_b', 484, 814, 1, 0, false],
  // C8 bottom-right corner
  ['C8', 'root_b', 716, 802, 0.95, -30, false],
  ['C8', 'headstone_b', 792, 800, 1, 0, false],
  ['C8', 'obelisk_b', 856, 770, 1, 0, false],
  // M1 mid zone, upper
  ['M1', 'bones_b', 556, 300, 0.9, -20, false],
  ['M1', 'slab_a', 642, 268, 0.95, 4, false],
  // M2 mid zone, lower
  ['M2', 'skull_b', 560, 742, 1, 10, true],
  ['M2', 'sarcophagus_a', 642, 720, 0.95, 0, false],
];

// ---------------------------------------------------------------- 1. sprites
console.time('sprites');
const hires = {};
for (const sh of SHEETS) {
  const img = readImage(path.join(RAW, sh.file));
  const keyed = keySheet(img);
  const objs = extractObjects(keyed, 3, 2);
  console.log(
    sh.file,
    img.w + 'x' + img.h,
    'bg',
    keyed.K.map((v) => Math.round(v * 255)).join(','),
    '| objects:',
    objs.map((o) => `${o.w}x${o.h}`).join(' '),
  );
  objs.forEach((o, i) => {
    const type = sh.order[i];
    const key = `${type}_${sh.variant}`;
    const pinkPx = type === 'lantern' ? 0 : fixPink(o);
    if (pinkPx > 200) console.log(`  ${key}: despilled ${pinkPx} px`);
    hires[key] = { img: grade(o, ORGANIC.has(type) ? GRADES.organic : GRADES.stone), type, variant: sh.variant };
  });
}
function makeSized(src, L, scale = 1, rot = 0, flip = false) {
  const factor = (L * scale) / Math.max(src.w, src.h);
  let im = src;
  if (rot || flip) im = trim(rotateFlip(src, rot, flip), 0.002, 2);
  const dw = Math.max(1, Math.round(im.w * factor)), dh = Math.max(1, Math.round(im.h * factor));
  return trim(unsharp(resize(im, dw, dh), 0.6, 0.32));
}
const silhouette = (spr) => {
  const d = new Float32Array(spr.d.length);
  for (let i = 0; i < spr.w * spr.h; i++) d[i * 4 + 3] = spr.d[i * 4 + 3] >= 0.5 ? 1 : spr.d[i * 4 + 3] * 2 * 0.999;
  return { w: spr.w, h: spr.h, d };
};
const meanOpaqueLuma = (img) => {
  let s = 0, n = 0;
  for (let i = 0; i < img.w * img.h; i++) {
    const a = img.d[i * 4 + 3];
    if (a < 0.95) continue;
    s += luma(img.d[i * 4] / a, img.d[i * 4 + 1] / a, img.d[i * 4 + 2] / a);
    n++;
  }
  return n ? s / n : 0;
};
const spriteList = [];
const spriteImgs = [];
for (const type of Object.keys(TYPES)) {
  for (const variant of ['a', 'b']) {
    const key = `${type}_${variant}`;
    const h = hires[key];
    if (!h) continue;
    const spr = makeSized(h.img, TYPES[type].L);
    const id = `grave_${key}`;
    writePNG(path.join(OUT_SPR, `${id}.png`), spr);
    writePNG(path.join(OUT_SIL, `${id}_sil.png`), silhouette(spr));
    spriteImgs.push(spr);
    spriteList.push({ id, key, type, variant, w: spr.w, h: spr.h, luma: +meanOpaqueLuma(spr).toFixed(3) });
  }
}
console.timeEnd('sprites');
console.log(spriteList.map((s) => `${s.key}:${s.w}x${s.h} L${s.luma}`).join('  '));

// ---------------------------------------------------------------- 2. floor
console.time('floor');
let floor = readImage(path.join(RAW, FLOOR_FILE));
if (floor.w !== ARENA || floor.h !== ARENA) floor = resize(floor, ARENA, ARENA);
floor = unsharp(floor, 1.1, 0.42);
const IN = { x0: 135, y0: 145, x1: 895, y1: 845 }; // open floor (inside walls & rubble)
const meanL = (img, R) => {
  let s = 0, n = 0;
  for (let y = R.y0; y <= R.y1; y++)
    for (let x = R.x0; x <= R.x1; x++) {
      const p = (y * img.w + x) * 4;
      s += luma(img.d[p], img.d[p + 1], img.d[p + 2]);
      n++;
    }
  return s / n;
};
const rawFloorL = meanL(floor, IN);
const TARGET_L = Number(process.env.FL || 0.335);
const gain = clamp(TARGET_L / rawFloorL, 0.85, 1.6);
const nBig = makeNoise(7, 4), nMid = makeNoise(21, 9), nMoss = makeNoise(5, 6);
let orangeFixed = 0;
for (let y = 0; y < ARENA; y++)
  for (let x = 0; x < ARENA; x++) {
    const p = (y * ARENA + x) * 4;
    let r = floor.d[p] * gain, g = floor.d[p + 1] * gain, b = floor.d[p + 2] * gain;
    const u = x / ARENA, v = y / ARENA;
    // large-scale light/dark blotches + corner falloff
    const blot = 1 + (nBig(u, v) - 0.5) * 0.16 + (nMid(u, v) - 0.5) * 0.08;
    const dx = (x - 512) / 512, dy = (y - 500) / 512;
    const vig = 1 - 0.14 * smooth(0.55, 1.42, Math.hypot(dx, dy));
    // damp, slightly greener shade in low areas, warmer dust in lit areas
    const m = nMoss(u, v);
    const k = blot * vig;
    r *= k * (1 - 0.03 * m);
    g *= k * (1 + 0.012 * m);
    b *= k * (1 - 0.02 * m);
    // soft shoulder
    const L = luma(r, g, b);
    if (L > 0.78) {
      const t = 0.78 + (1 - Math.exp(-(L - 0.78) * 4)) * 0.22;
      r *= t / L; g *= t / L; b *= t / L;
    }
    r = clamp(r); g = clamp(g); b = clamp(b);
    if (isOrange(r, g, b)) {
      const [, s, val] = hueSatVal(r, g, b);
      const f = 0.5 / s;
      r = val - (val - r) * f; g = val - (val - g) * f; b = val - (val - b) * f;
      orangeFixed++;
    }
    floor.d[p] = r; floor.d[p + 1] = g; floor.d[p + 2] = b; floor.d[p + 3] = 1;
  }
console.timeEnd('floor');
const floorL = meanL(floor, IN);
const wallL =
  (meanL(floor, { x0: 30, y0: 30, x1: 990, y1: 95 }) +
    meanL(floor, { x0: 30, y0: 920, x1: 990, y1: 985 }) +
    meanL(floor, { x0: 30, y0: 100, x1: 95, y1: 920 }) +
    meanL(floor, { x0: 935, y0: 100, x1: 995, y1: 920 })) /
  4;
console.log(`floor luma raw ${rawFloorL.toFixed(3)} -> ${floorL.toFixed(3)} (gain ${gain.toFixed(2)}), wall band ${wallL.toFixed(3)}, orange fixed px ${orangeFixed}`);
writeJPG(path.join(OUT, 'floor.jpg'), floor, 93);

// ---------------------------------------------------------------- 3. arena
console.time('arena');
const arena = { w: ARENA, h: ARENA, d: floor.d.slice() };
const instances = LAYOUT.map(([group, key, x, y, s, rot, flip]) => {
  const h = hires[key];
  if (!h) throw new Error('missing sprite ' + key);
  const spr = makeSized(h.img, TYPES[h.type].L, s, rot, flip);
  return { group, key, type: h.type, x, y, s, rot, flip, spr, left: Math.round(x - spr.w / 2), top: Math.round(y - spr.h / 2) };
});
for (const it of instances) {
  const tall = TYPES[it.type].tall;
  applyShadow(arena, it.spr, it.left, it.top, tall ? { dx: 5, dy: 8, sigma: 6, opacity: 0.62 } : { dx: 2, dy: 3, sigma: 3, opacity: 0.5 });
  applyShadow(arena, it.spr, it.left, it.top, { dx: 0, dy: 2, sigma: 1.8, opacity: 0.38 });
}
[...instances].sort((a, b) => a.top + a.spr.h - (b.top + b.spr.h)).forEach((it) => compositeOver(arena, it.spr, it.left, it.top));
const mask = { w: ARENA, h: ARENA, d: new Float32Array(ARENA * ARENA * 4) };
for (const it of instances)
  for (let y = 0; y < it.spr.h; y++)
    for (let x = 0; x < it.spr.w; x++) {
      const tx = it.left + x, ty = it.top + y;
      if (tx < 0 || ty < 0 || tx >= ARENA || ty >= ARENA) continue;
      const a = it.spr.d[(y * it.spr.w + x) * 4 + 3];
      const q = (ty * ARENA + tx) * 4;
      const na = Math.max(mask.d[q + 3], a >= 0.5 ? 1 : 0);
      mask.d[q] = 0.45 * na; mask.d[q + 1] = 0.92 * na; mask.d[q + 2] = 1.0 * na; mask.d[q + 3] = na;
    }
console.timeEnd('arena');
writeJPG(path.join(OUT, 'arena.jpg'), arena, 93);
writePNG(path.join(OUT, 'arena_mask.png'), mask);

// ---------------------------------------------------------------- 4. stats & palette
let orange = 0;
for (let i = 0; i < ARENA * ARENA; i++) if (isOrange(arena.d[i * 4], arena.d[i * 4 + 1], arena.d[i * 4 + 2])) orange++;
const orangePct = (orange / (ARENA * ARENA)) * 100;
const cw = IN.x1 - IN.x0, chh = IN.y1 - IN.y0;
const side = Math.sqrt(cw * chh * 0.28);
const CZ = {
  x0: Math.round((IN.x0 + IN.x1) / 2 - side / 2),
  y0: Math.round((IN.y0 + IN.y1) / 2 - side / 2),
  x1: Math.round((IN.x0 + IN.x1) / 2 + side / 2),
  y1: Math.round((IN.y0 + IN.y1) / 2 + side / 2),
};
let czCov = 0, czN = 0, outCov = 0, outN = 0;
for (let y = IN.y0; y <= IN.y1; y++)
  for (let x = IN.x0; x <= IN.x1; x++) {
    const on = mask.d[(y * ARENA + x) * 4 + 3] > 0.5 ? 1 : 0;
    if (x >= CZ.x0 && x <= CZ.x1 && y >= CZ.y0 && y <= CZ.y1) { czCov += on; czN++; } else { outCov += on; outN++; }
  }
function kmeans(samples, k, iters = 16) {
  const rnd = mulberry32(99);
  let cents = [];
  for (let i = 0; i < k; i++) cents.push(samples[Math.floor(rnd() * samples.length)].slice());
  const assign = new Int32Array(samples.length);
  for (let it = 0; it < iters; it++) {
    for (let i = 0; i < samples.length; i++) {
      let best = 0, bd = 1e9;
      for (let c = 0; c < k; c++) {
        const dr = samples[i][0] - cents[c][0], dg = samples[i][1] - cents[c][1], db = samples[i][2] - cents[c][2];
        const dd = dr * dr + dg * dg + db * db;
        if (dd < bd) { bd = dd; best = c; }
      }
      assign[i] = best;
    }
    const sums = Array.from({ length: k }, () => [0, 0, 0, 0]);
    for (let i = 0; i < samples.length; i++) {
      const s = sums[assign[i]];
      s[0] += samples[i][0]; s[1] += samples[i][1]; s[2] += samples[i][2]; s[3]++;
    }
    cents = sums.map((s, c) => (s[3] ? [s[0] / s[3], s[1] / s[3], s[2] / s[3]] : cents[c]));
  }
  const counts = new Array(k).fill(0);
  for (const a of assign) counts[a]++;
  return cents.map((c, i) => ({ hex: hex(c), share: +(counts[i] / samples.length).toFixed(3), l: luma(...c) })).sort((a, b) => a.l - b.l);
}
const samples = [];
for (let y = 24; y < 1000; y += 6) for (let x = 24; x < 1000; x += 6) { const p = (y * ARENA + x) * 4; samples.push([arena.d[p], arena.d[p + 1], arena.d[p + 2]]); }
const palette = kmeans(samples, 12).map(({ hex: h, share }) => ({ hex: h, share }));

// ---------------------------------------------------------------- 5. previews (for review only)
function contactSheet(imgs, file, scale = 2, cols = 6, cell = 250) {
  const rows = Math.ceil(imgs.length / cols), W = cols * cell, H = rows * cell;
  const img = { w: W, h: H, d: new Float32Array(W * H * 4) };
  for (let i = 0; i < W * H; i++) { img.d[i * 4] = 0.46; img.d[i * 4 + 1] = 0.44; img.d[i * 4 + 2] = 0.41; img.d[i * 4 + 3] = 1; }
  imgs.forEach((s, i) => {
    const up = resize(s, s.w * scale, s.h * scale);
    const cx = (i % cols) * cell + cell / 2, cy = Math.floor(i / cols) * cell + cell / 2;
    compositeOver(img, up, Math.round(cx - up.w / 2), Math.round(cy - up.h / 2));
  });
  writePNG(file, img, true);
}
contactSheet(spriteImgs, path.join(PREV, 'sprites.png'));
writePNG(path.join(PREV, 'arena_tl_2x.png'), resize(crop(arena, 100, 120, 420, 420), 840, 840), true);
writePNG(path.join(PREV, 'arena_br_2x.png'), resize(crop(arena, 520, 520, 420, 420), 840, 840), true);

// ---------------------------------------------------------------- 6. manifest
const groups = [...new Set(LAYOUT.map((l) => l[0]))];
const manifest = {
  biome: 'grave',
  arena: { w: ARENA, h: ARENA, playable: IN, centerZone: CZ },
  heroSize: 68,
  types: Object.entries(TYPES).map(([id, t]) => ({ id, ru: t.ru, en: t.en, length: t.L, tall: t.tall })),
  sprites: spriteList,
  layout: instances.map((it) => ({
    group: it.group,
    sprite: `grave_${it.key}`,
    type: it.type,
    x: it.x,
    y: it.y,
    left: it.left,
    top: it.top,
    w: it.spr.w,
    h: it.spr.h,
    scale: it.s,
    rotation: it.rot,
    flipX: it.flip,
  })),
  palette,
  stats: {
    objects: instances.length,
    groups: groups.length,
    orangePct: +orangePct.toFixed(2),
    floorLuma: +floorL.toFixed(3),
    wallLuma: +wallL.toFixed(3),
    centerCoveragePct: +((czCov / czN) * 100).toFixed(1),
    outerCoveragePct: +((outCov / outN) * 100).toFixed(1),
    centerZonePct: 28,
  },
};
fs.writeFileSync(
  MANIFEST,
  `// AUTO-GENERATED by scripts/build-grave.mjs — do not edit by hand\nexport const grave = ${JSON.stringify(manifest, null, 2)} as const;\n\nexport type GraveManifest = typeof grave;\nexport default grave;\n`,
);
console.log('stats', manifest.stats);
console.log('palette', palette.map((p) => p.hex).join(' '));
