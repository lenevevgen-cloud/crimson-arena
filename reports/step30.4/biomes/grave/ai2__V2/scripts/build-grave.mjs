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

const OUT_EXPORT = path.join(ROOT, 'art/export');
fs.mkdirSync(OUT_EXPORT, { recursive: true });

// 16:9 floor painting (straight wall band, right-angle corners) -> game arena canvas 1280x720
const FLOOR_FILE = process.env.FLOOR || 'floor4.png';
const AW = 1280;
const AH = 720;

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
// lossless PNG; opaque images are stored as RGB, sprites/masks as RGBA. Returns the encoded buffer.
function writePNG(file, img, opaque = false) {
  const png = new PNG({ width: img.w, height: img.h });
  png.data = toBytes(img, opaque);
  const buf = PNG.sync.write(png, { colorType: opaque ? 2 : 6, inputColorType: 6, deflateLevel: 9, filterType: -1 });
  fs.writeFileSync(file, buf);
  return buf;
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

// Source layout from the previous 1024×1024 arena (open field x 135–895, y 145–845).
// It is transferred proportionally into the 1280×720 field and then relaxed:
// no overlaps, nothing on the wall, the central 28% of the field stays empty.
// group id, sprite key, centre x/y (1024² space), scale, rotation (deg), mirror
const LAYOUT_1024 = [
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

// ---------------------------------------------------------------- 2. floor: 16:9 painting -> 1280x720
console.time('floor');
function detectWallBounds(img, th = 0.16) {
  const { w, h, d } = img;
  const L = (x, y) => {
    const p = (y * w + x) * 4;
    return luma(d[p], d[p + 1], d[p + 2]);
  };
  const colMean = (x) => {
    let s = 0, n = 0;
    for (let y = Math.floor(h * 0.15); y < h * 0.85; y += 2) { s += L(x, y); n++; }
    return s / n;
  };
  const rowMean = (y) => {
    let s = 0, n = 0;
    for (let x = Math.floor(w * 0.15); x < w * 0.85; x += 2) { s += L(x, y); n++; }
    return s / n;
  };
  let l = 0; while (l < w / 4 && colMean(l) < th) l++;
  let r = w - 1; while (r > (w * 3) / 4 && colMean(r) < th) r--;
  let t = 0; while (t < h / 4 && rowMean(t) < th) t++;
  let b = h - 1; while (b > (h * 3) / 4 && rowMean(b) < th) b--;
  return { l, r, t, b };
}
const floorSrc = readImage(path.join(RAW, FLOOR_FILE));
const WB = detectWallBounds(floorSrc);
const wbW = WB.r - WB.l + 1, wbH = WB.b - WB.t + 1;
// cover the canvas with the outer wall rectangle (slightly > 1:1): only the dark margin / outer wall rim is cropped
const fScale = Math.max(AW / wbW, AH / wbH);
const cropW = Math.min(floorSrc.w, Math.round(AW / fScale));
const cropH = Math.min(floorSrc.h, Math.round(AH / fScale));
const cropX = clamp(Math.round((WB.l + WB.r + 1) / 2 - cropW / 2), 0, floorSrc.w - cropW);
const cropY = clamp(Math.round((WB.t + WB.b + 1) / 2 - cropH / 2), 0, floorSrc.h - cropH);
let floor = resize(crop(floorSrc, cropX, cropY, cropW, cropH), AW, AH);
floor = unsharp(floor, 1.1, 0.42);
console.log(
  `floor: src ${floorSrc.w}x${floorSrc.h}, outer wall l${WB.l} t${WB.t} r${WB.r} b${WB.b}, crop ${cropX},${cropY} ${cropW}x${cropH} -> ${AW}x${AH}, scale ${fScale.toFixed(4)}`,
);

// walkable field = inner edge of the wall band incl. pillar heads (verified on art/preview/floor_bounds.png)
const IN = {
  x0: Number(process.env.IN_X0 || 82),
  y0: Number(process.env.IN_Y0 || 100),
  x1: Number(process.env.IN_X1 || 1208),
  y1: Number(process.env.IN_Y1 || 646),
};
const inW = IN.x1 - IN.x0, inH = IN.y1 - IN.y0;
const CZ_PCT = 28;
const kz = Math.sqrt(CZ_PCT / 100);
const CZ = {
  x0: Math.round((IN.x0 + IN.x1) / 2 - (inW * kz) / 2),
  y0: Math.round((IN.y0 + IN.y1) / 2 - (inH * kz) / 2),
  x1: Math.round((IN.x0 + IN.x1) / 2 + (inW * kz) / 2),
  y1: Math.round((IN.y0 + IN.y1) / 2 + (inH * kz) / 2),
};
const insideIN = (x, y) => x >= IN.x0 && x < IN.x1 && y >= IN.y0 && y < IN.y1;

const meanL = (img, R) => {
  let s = 0, n = 0;
  for (let y = R.y0; y < R.y1; y++)
    for (let x = R.x0; x < R.x1; x++) {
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
for (let y = 0; y < AH; y++)
  for (let x = 0; x < AW; x++) {
    const p = (y * AW + x) * 4;
    let r = floor.d[p] * gain, g = floor.d[p + 1] * gain, b = floor.d[p + 2] * gain;
    const u = x / AW, v = y / AH;
    // large-scale light/dark blotches + corner falloff
    const blot = 1 + (nBig(u, v) - 0.5) * 0.16 + (nMid(u, v) - 0.5) * 0.08;
    const dx = (x - AW / 2) / (AW / 2), dy = (y - AH / 2) / (AH / 2);
    const vig = 1 - 0.14 * smooth(0.55, 1.42, Math.hypot(dx, dy));
    const m = nMoss(u, v);
    const k = blot * vig;
    r *= k * (1 - 0.03 * m);
    g *= k * (1 + 0.012 * m);
    b *= k * (1 - 0.02 * m);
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
const wallMean = () => {
  let s = 0, n = 0;
  for (let y = 0; y < AH; y += 2)
    for (let x = 0; x < AW; x += 2) {
      if (insideIN(x, y)) continue;
      const p = (y * AW + x) * 4;
      s += luma(floor.d[p], floor.d[p + 1], floor.d[p + 2]);
      n++;
    }
  return s / n;
};
// the wall band must read clearly lighter than the floor: lift only the band outside the walkable rect,
// multiplicatively (dark joints stay dark, stone faces brighten) with a soft 14px ramp at the inner edge
const floorL0 = meanL(floor, IN), wallL0 = wallMean();
const wallGain = clamp((floorL0 * 1.15) / wallL0, 1, 1.6);
for (let y = 0; y < AH; y++)
  for (let x = 0; x < AW; x++) {
    if (insideIN(x, y)) continue;
    const ddx = Math.max(IN.x0 - x, 0, x - (IN.x1 - 1)), ddy = Math.max(IN.y0 - y, 0, y - (IN.y1 - 1));
    const k = 1 + (wallGain - 1) * smooth(0, 14, Math.hypot(ddx, ddy));
    const p = (y * AW + x) * 4;
    let r = floor.d[p] * k, g = floor.d[p + 1] * k, b = floor.d[p + 2] * k;
    const L = luma(r, g, b);
    if (L > 0.78) {
      const t = 0.78 + (1 - Math.exp(-(L - 0.78) * 4)) * 0.22;
      r *= t / L; g *= t / L; b *= t / L;
    }
    floor.d[p] = clamp(r); floor.d[p + 1] = clamp(g); floor.d[p + 2] = clamp(b);
  }
console.timeEnd('floor');
const floorL = meanL(floor, IN);
const wallL = wallMean();
console.log(`wall band lift x${wallGain.toFixed(2)}: ${Math.round(wallL0 * 255)} -> ${Math.round(wallL * 255)} (floor ${Math.round(floorL * 255)})`);
console.log(`floor luma raw ${rawFloorL.toFixed(3)} -> ${floorL.toFixed(3)} (gain ${gain.toFixed(2)}), wall band ${wallL.toFixed(3)}, orange fixed ${orangeFixed}`);
const floorPngBuf = writePNG(path.join(OUT, 'floor.png'), floor, true);

// ---------------------------------------------------------------- 3. layout: proportional transfer 1024² -> 1280x720 + constraint relaxation
console.time('arena');
const OLD_IN = { x0: 135, y0: 145, x1: 895, y1: 845 };
const mapX = (x) => IN.x0 + ((x - OLD_IN.x0) / (OLD_IN.x1 - OLD_IN.x0)) * inW;
const mapY = (y) => IN.y0 + ((y - OLD_IN.y0) / (OLD_IN.y1 - OLD_IN.y0)) * inH;
const instances = LAYOUT_1024.map(([group, key, ox, oy, s, rot, flip]) => {
  const src = hires[key];
  if (!src) throw new Error('missing sprite ' + key);
  const spr = makeSized(src.img, TYPES[src.type].L, s, rot, flip);
  const px = mapX(ox), py = mapY(oy);
  return { group, key, type: src.type, s, rot, flip, spr, w: spr.w, h: spr.h, px, py, x: px, y: py, left: 0, top: 0 };
});
const GAP = 8, EDGE = 6;
function relax(items, iters = 6000) {
  const inMid = (a) => a.x + a.w / 2 > CZ.x0 && a.x - a.w / 2 < CZ.x1; // top/bottom band above/below the free centre
  const stuck = new Map(); // pair -> iterations in conflict
  for (let it = 0; it < iters; it++) {
    let moved = false;
    for (let i = 0; i < items.length; i++)
      for (let j = i + 1; j < items.length; j++) {
        const a = items[i], b = items[j];
        const dx = b.x - a.x, dy = b.y - a.y;
        const ox = (a.w + b.w) / 2 + GAP - Math.abs(dx);
        const oy = (a.h + b.h) / 2 + GAP - Math.abs(dy);
        if (ox <= 0 || oy <= 0) continue;
        moved = true;
        const pk = i * 100 + j;
        const cnt = (stuck.get(pk) || 0) + 1;
        stuck.set(pk, cnt);
        let preferX = inMid(a) && inMid(b) ? ox < oy * 2.5 : ox < oy;
        // a pair pinned against the wall / centre on one axis keeps fighting the clamp: separate it on the other axis
        if (cnt > 120) preferX = !preferX;
        if (cnt > 600) preferX = ((cnt >> 7) & 1) === 0;
        if (preferX) {
          const s = ((dx >= 0 ? 1 : -1) * (ox + 0.02)) / 2;
          a.x -= s; b.x += s;
        } else {
          const s = ((dy >= 0 ? 1 : -1) * (oy + 0.02)) / 2;
          a.y -= s; b.y += s;
        }
      }
    for (const a of items) {
      const l = a.x - a.w / 2, r = a.x + a.w / 2, t = a.y - a.h / 2, btm = a.y + a.h / 2;
      if (r > CZ.x0 - GAP && l < CZ.x1 + GAP && btm > CZ.y0 - GAP && t < CZ.y1 + GAP) {
        moved = true;
        const pl = r - (CZ.x0 - GAP), pr = CZ.x1 + GAP - l, pu = btm - (CZ.y0 - GAP), pd = CZ.y1 + GAP - t;
        const m = Math.min(pl, pr, pu, pd);
        if (m === pu) a.y -= pu + 0.02;
        else if (m === pd) a.y += pd + 0.02;
        else if (m === pl) a.x -= pl + 0.02;
        else a.x += pr + 0.02;
      }
      const minX = IN.x0 + EDGE + a.w / 2, maxX = IN.x1 - EDGE - a.w / 2;
      const minY = IN.y0 + EDGE + a.h / 2, maxY = IN.y1 - EDGE - a.h / 2;
      const nx = Math.min(maxX, Math.max(minX, a.x)), ny = Math.min(maxY, Math.max(minY, a.y));
      if (Math.abs(nx - a.x) > 1e-6 || Math.abs(ny - a.y) > 1e-6) {
        moved = true;
        a.x = nx; a.y = ny;
      }
    }
    if (!moved) return it;
  }
  return iters;
}
const relaxIters = relax(instances);
for (const it of instances) {
  it.left = Math.round(it.x - it.w / 2);
  it.top = Math.round(it.y - it.h / 2);
}
console.log(`layout relaxed in ${relaxIters} iterations`);
for (const it of instances) {
  const cx = it.left + it.w / 2, cy = it.top + it.h / 2;
  console.log(
    `  ${it.group} ${it.key.padEnd(14)} prop ${it.px.toFixed(0).padStart(4)},${it.py.toFixed(0).padStart(4)} -> ${cx.toFixed(0).padStart(4)},${cy.toFixed(0).padStart(4)}  ${it.w}x${it.h}  shift ${Math.hypot(cx - it.px, cy - it.py).toFixed(0)}px`,
  );
}

// ---------------------------------------------------------------- 4. arena composition + collision mask
const arena = { w: AW, h: AH, d: floor.d.slice() };
for (const it of instances) {
  const tall = TYPES[it.type].tall;
  applyShadow(arena, it.spr, it.left, it.top, tall ? { dx: 5, dy: 8, sigma: 6, opacity: 0.62 } : { dx: 2, dy: 3, sigma: 3, opacity: 0.5 });
  applyShadow(arena, it.spr, it.left, it.top, { dx: 0, dy: 2, sigma: 1.8, opacity: 0.38 });
}
[...instances].sort((a, b) => a.top + a.h - (b.top + b.h)).forEach((it) => compositeOver(arena, it.spr, it.left, it.top));
console.timeEnd('arena');
const arenaPngBuf = writePNG(path.join(OUT, 'arena.png'), arena, true);

const MASK_RGB = [0.45, 0.92, 1.0];
const mask = { w: AW, h: AH, d: new Float32Array(AW * AH * 4) };
const setSolid = (q) => {
  mask.d[q * 4] = MASK_RGB[0]; mask.d[q * 4 + 1] = MASK_RGB[1]; mask.d[q * 4 + 2] = MASK_RGB[2]; mask.d[q * 4 + 3] = 1;
};
for (let y = 0; y < AH; y++) for (let x = 0; x < AW; x++) if (!insideIN(x, y)) setSolid(y * AW + x); // walls = perimeter collision
const owner = new Int16Array(AW * AH).fill(-1);
let pixelOverlaps = 0, pixelsOnWall = 0;
instances.forEach((it, idx) => {
  for (let y = 0; y < it.h; y++)
    for (let x = 0; x < it.w; x++) {
      if (it.spr.d[(y * it.w + x) * 4 + 3] < 0.5) continue;
      const tx = it.left + x, ty = it.top + y;
      if (tx < 0 || ty < 0 || tx >= AW || ty >= AH) { pixelsOnWall++; continue; }
      const q = ty * AW + tx;
      if (!insideIN(tx, ty)) pixelsOnWall++;
      if (owner[q] !== -1 && owner[q] !== idx) pixelOverlaps++;
      owner[q] = idx;
      setSolid(q);
    }
});
const maskPngBuf = writePNG(path.join(OUT, 'arena_mask.png'), mask);
for (const f of ['arena.jpg', 'floor.jpg']) fs.rmSync(path.join(OUT, f), { force: true });

// ---------------------------------------------------------------- 5. stats, palette, checks
let orange = 0;
for (let i = 0; i < AW * AH; i++) if (isOrange(arena.d[i * 4], arena.d[i * 4 + 1], arena.d[i * 4 + 2])) orange++;
const orangePct = (orange / (AW * AH)) * 100;
let czCov = 0, czN = 0, outCov = 0, outN = 0;
for (let y = IN.y0; y < IN.y1; y++)
  for (let x = IN.x0; x < IN.x1; x++) {
    const on = owner[y * AW + x] !== -1 ? 1 : 0;
    if (x >= CZ.x0 && x < CZ.x1 && y >= CZ.y0 && y < CZ.y1) { czCov += on; czN++; } else { outCov += on; outN++; }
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
  return cents
    .map((c, i) => ({ hex: hex(c), share: +(counts[i] / samples.length).toFixed(3), l: luma(...c) }))
    .sort((a, b) => a.l - b.l)
    .map(({ hex: h, share }) => ({ hex: h, share }));
}
const samples = [];
for (let y = 4; y < AH - 4; y += 6) for (let x = 4; x < AW - 4; x += 6) { const p = (y * AW + x) * 4; samples.push([arena.d[p], arena.d[p + 1], arena.d[p + 2]]); }
const palette = kmeans(samples, 12);

const groupIds = [...new Set(instances.map((i) => i.group))];
const groupsInfo = groupIds.map((g) => {
  const its = instances.filter((i) => i.group === g);
  const x0 = Math.min(...its.map((i) => i.left)), y0 = Math.min(...its.map((i) => i.top));
  const x1 = Math.max(...its.map((i) => i.left + i.w)), y1 = Math.max(...its.map((i) => i.top + i.h));
  return { id: g, items: its.length, bbox: { x: x0, y: y0, w: x1 - x0, h: y1 - y0 } };
});

const checks = [];
const check = (id, label, ok, detail) => {
  checks.push({ id, label, ok: !!ok, detail });
  console.log(`${ok ? '  OK  ' : '  FAIL'} ${label} — ${detail}`);
};
const ihdr = (buf) => `${buf.readUInt32BE(16)}×${buf.readUInt32BE(20)}`;
const outsideItems = instances.filter((it) => it.left < IN.x0 || it.top < IN.y0 || it.left + it.w > IN.x1 || it.top + it.h > IN.y1);
let bboxOverlaps = 0, minGap = Infinity, closest = '';
for (let i = 0; i < instances.length; i++)
  for (let j = i + 1; j < instances.length; j++) {
    const a = instances[i], b = instances[j];
    const gx = Math.max(a.left - (b.left + b.w), b.left - (a.left + a.w));
    const gy = Math.max(a.top - (b.top + b.h), b.top - (a.top + a.h));
    const gap = Math.max(gx, gy);
    if (gap < 0) bboxOverlaps++;
    if (gap < minGap) { minGap = gap; closest = `${a.key}↔${b.key}`; }
  }
console.log(`closest pair: ${closest} (${minGap}px)`);
const czHits = instances.filter((it) => it.left < CZ.x1 && it.left + it.w > CZ.x0 && it.top < CZ.y1 && it.top + it.h > CZ.y0);
let wallMaskOk = true;
for (let y = 0; y < AH && wallMaskOk; y++) for (let x = 0; x < AW; x++) if (!insideIN(x, y) && mask.d[(y * AW + x) * 4 + 3] < 1) { wallMaskOk = false; break; }
const groupSizes = groupsInfo.map((g) => g.items);
const lens = instances.map((it) => Math.round(TYPES[it.type].L * it.s));
const typesOnArena = new Set(instances.map((i) => i.type));

console.log('checks:');
check('arena-size', 'arena.png ровно 1280×720', ihdr(arenaPngBuf) === '1280×720', ihdr(arenaPngBuf) + ', PNG без потерь');
check('floor-size', 'floor.png ровно 1280×720', ihdr(floorPngBuf) === '1280×720', ihdr(floorPngBuf) + ', PNG без потерь');
check('mask-size', 'маска коллизий 1280×720', ihdr(maskPngBuf) === '1280×720', ihdr(maskPngBuf));
check('inside', 'спрайты в границах поля, не на стене', outsideItems.length === 0 && pixelsOnWall === 0, `${instances.length - outsideItems.length}/${instances.length} внутри поля, пикселей на стене: ${pixelsOnWall}`);
check('no-overlap', 'спрайты не пересекаются', bboxOverlaps === 0 && pixelOverlaps === 0, `пересечений рамок: ${bboxOverlaps}, пикселей: ${pixelOverlaps}, мин. зазор ${minGap} px`);
check('center-free', `центр ${CZ_PCT}% площади свободен`, czHits.length === 0 && czCov === 0, `предметов в центре: ${czHits.length}, занято ${((czCov / czN) * 100).toFixed(1)}%`);
check('wall-collision', 'стены = коллизия по периметру', wallMaskOk, `полосы: верх ${IN.y0}, низ ${AH - IN.y1}, лево ${IN.x0}, право ${AW - IN.x1} px`);
check('count', 'предметов 18–24', instances.length >= 18 && instances.length <= 24, `${instances.length} предметов`);
check('groups', 'группы по 2–3 предмета', groupSizes.every((g) => g >= 2 && g <= 3), `${groupsInfo.length} групп (${groupSizes.join(', ')})`);
check('length', 'длина предметов 60–120 px', lens.every((l) => l >= 60 && l <= 120), `${Math.min(...lens)}–${Math.max(...lens)} px, герой 68 px`);
check('types', 'все 12 видов на арене', typesOnArena.size === Object.keys(TYPES).length, `${typesOnArena.size} видов`);
check('orange', 'оранжевый < 3%', orangePct < 3, `${orangePct.toFixed(2)}%`);
check(
  'wall-light',
  'стена заметно светлее пола',
  wallL > floorL * 1.08,
  `стена ${Math.round(wallL * 255)} / пол ${Math.round(floorL * 255)} из 255 (+${Math.round((wallL / floorL - 1) * 100)}%)`,
);

// ---------------------------------------------------------------- 6. previews (review only)
function drawRect(img, x0, y0, x1, y1, col, alpha = 1, th = 1) {
  const put = (x, y) => {
    if (x < 0 || y < 0 || x >= img.w || y >= img.h) return;
    const p = (y * img.w + x) * 4;
    for (let c = 0; c < 3; c++) img.d[p + c] = img.d[p + c] * (1 - alpha) + col[c] * alpha;
  };
  for (let t = 0; t < th; t++) {
    for (let x = x0; x <= x1; x++) { put(x, y0 + t); put(x, y1 - t); }
    for (let y = y0; y <= y1; y++) { put(x0 + t, y); put(x1 - t, y); }
  }
}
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
const fb = { w: AW, h: AH, d: floor.d.slice() };
for (let x = 0; x < AW; x += 50) drawRect(fb, x, 0, x, AH - 1, [1, 1, 1], x % 100 === 0 ? 0.45 : 0.18);
for (let y = 0; y < AH; y += 50) drawRect(fb, 0, y, AW - 1, y, [1, 1, 1], y % 100 === 0 ? 0.45 : 0.18);
drawRect(fb, IN.x0, IN.y0, IN.x1 - 1, IN.y1 - 1, [1, 0.95, 0.3], 1, 2);
drawRect(fb, CZ.x0, CZ.y0, CZ.x1 - 1, CZ.y1 - 1, [1, 0.6, 0.2], 1, 2);
writePNG(path.join(PREV, 'floor_bounds.png'), fb, true);
const ac = { w: AW, h: AH, d: arena.d.slice() };
drawRect(ac, IN.x0, IN.y0, IN.x1 - 1, IN.y1 - 1, [1, 0.95, 0.3], 1, 2);
drawRect(ac, CZ.x0, CZ.y0, CZ.x1 - 1, CZ.y1 - 1, [1, 0.6, 0.2], 1, 2);
for (const it of instances) drawRect(ac, it.left, it.top, it.left + it.w - 1, it.top + it.h - 1, [0.55, 1, 0.55], 0.9, 1);
writePNG(path.join(PREV, 'arena_checks.png'), ac, true);
writePNG(path.join(PREV, 'arena_tl_2x.png'), resize(crop(arena, 40, 60, 480, 300), 960, 600), true);
writePNG(path.join(PREV, 'arena_br_2x.png'), resize(crop(arena, 760, 400, 480, 300), 960, 600), true);

// ---------------------------------------------------------------- 7. exports: layout.json, README, manifest, zip
const layoutObj = {
  biome: 'grave',
  arena: { w: AW, h: AH },
  heroSize: 68,
  coordinates: 'px, origin top-left; x/y = sprite centre; left/top = sprite top-left corner',
  playable: { ...IN, note: 'walkable rect = inner edge of the wall band (incl. pillar heads)' },
  walls: {
    collision: 'everything outside playable',
    rects: [
      { side: 'top', x: 0, y: 0, w: AW, h: IN.y0 },
      { side: 'bottom', x: 0, y: IN.y1, w: AW, h: AH - IN.y1 },
      { side: 'left', x: 0, y: IN.y0, w: IN.x0, h: inH },
      { side: 'right', x: IN.x1, y: IN.y0, w: AW - IN.x1, h: inH },
    ],
  },
  centerZone: { ...CZ, areaPct: CZ_PCT, objects: czHits.length },
  shadowHint: {
    tall: { offsetX: 5, offsetY: 8, blur: 6, opacity: 0.62 },
    flat: { offsetX: 2, offsetY: 3, blur: 3, opacity: 0.5 },
  },
  groups: groupsInfo,
  objects: instances.map((it) => ({
    group: it.group,
    sprite: `grave_${it.key}`,
    type: it.type,
    x: it.left + it.w / 2,
    y: it.top + it.h / 2,
    left: it.left,
    top: it.top,
    w: it.w,
    h: it.h,
    scale: it.s,
    rotation: it.rot,
    flipX: it.flip,
    tall: TYPES[it.type].tall,
    file: `sprites/grave_${it.key}.png`,
    silhouette: `silhouettes/grave_${it.key}_sil.png`,
  })),
};
const layoutText = JSON.stringify(layoutObj, null, 2) + '\n';
fs.writeFileSync(path.join(OUT, 'layout.json'), layoutText);

const readme = [
  'GRAVE — биом «Кладбище» для top-down шутера',
  '============================================',
  `arena.png       — арена целиком ${AW}×${AH}: пол + стены + ${instances.length} предмета (${groupsInfo.length} групп), мягкие тени запечены`,
  `floor.png       — фон ${AW}×${AH}: пол со стенами без предметов`,
  `arena_mask.png  — маска коллизий ${AW}×${AH}: непрозрачно = твёрдое (стены по периметру + силуэты предметов), прозрачно = проходимо`,
  `sprites/        — ${spriteList.length} спрайтов (12 видов × 2 варианта), прозрачный фон, без тени, 60–120 px по длинной стороне`,
  'silhouettes/    — силуэты тех же спрайтов (чёрный, альфа = форма)',
  'layout.json     — раскладка: x/y центра, left/top, w/h, поворот, отражение, группа; игровая зона, стены, свободный центр',
  '',
  `Игровая зона (внутренний край стены): x ${IN.x0}–${IN.x1}, y ${IN.y0}–${IN.y1}`,
  `Свободный центр (${CZ_PCT}% площади поля): x ${CZ.x0}–${CZ.x1}, y ${CZ.y0}–${CZ.y1}`,
  '',
  'Тень в движке (в спрайтах её нет):',
  '  высокие предметы — смещение (5, 8), blur 6, непрозрачность 62%',
  '  плоские предметы — смещение (2, 3), blur 3, непрозрачность 50%',
  'Герой: 68 px. Свет — сверху-слева. Все изображения — PNG без потерь.',
  '',
].join('\n');
fs.writeFileSync(path.join(OUT, 'README.txt'), readme);

const manifest = {
  biome: 'grave',
  arena: { w: AW, h: AH, playable: IN, centerZone: CZ },
  floorSource: { file: FLOOR_FILE, w: floorSrc.w, h: floorSrc.h, crop: { x: cropX, y: cropY, w: cropW, h: cropH }, scale: +fScale.toFixed(4) },
  heroSize: 68,
  types: Object.entries(TYPES).map(([id, t]) => ({ id, ru: t.ru, en: t.en, length: t.L, tall: t.tall })),
  sprites: spriteList,
  layout: layoutObj.objects.map(({ file: _f, silhouette: _s, tall: _t, ...o }) => o),
  palette,
  stats: {
    objects: instances.length,
    groups: groupsInfo.length,
    orangePct: +orangePct.toFixed(2),
    floorLuma: +floorL.toFixed(3),
    wallLuma: +wallL.toFixed(3),
    centerCoveragePct: +((czCov / czN) * 100).toFixed(1),
    outerCoveragePct: +((outCov / outN) * 100).toFixed(1),
    centerZonePct: CZ_PCT,
  },
  checks,
};
fs.writeFileSync(
  MANIFEST,
  `// AUTO-GENERATED by scripts/build-grave.mjs — do not edit by hand\nexport const grave = ${JSON.stringify(manifest, null, 2)} as const;\n\nexport type GraveManifest = typeof grave;\nexport default grave;\n`,
);

// store-only ZIP (PNG is already deflated)
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();
const crc32 = (buf) => {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
};
function makeZip(entries) {
  const now = new Date();
  const time = (now.getHours() << 11) | (now.getMinutes() << 5) | Math.floor(now.getSeconds() / 2);
  const date = ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate();
  const parts = [], central = [];
  let offset = 0;
  for (const [nameStr, data] of entries) {
    const name = Buffer.from(nameStr, 'utf8');
    const crc = crc32(data);
    const lh = Buffer.alloc(30);
    lh.writeUInt32LE(0x04034b50, 0); lh.writeUInt16LE(20, 4); lh.writeUInt16LE(0x0800, 6); lh.writeUInt16LE(0, 8);
    lh.writeUInt16LE(time, 10); lh.writeUInt16LE(date, 12); lh.writeUInt32LE(crc, 14);
    lh.writeUInt32LE(data.length, 18); lh.writeUInt32LE(data.length, 22); lh.writeUInt16LE(name.length, 26); lh.writeUInt16LE(0, 28);
    parts.push(lh, name, data);
    const ch = Buffer.alloc(46);
    ch.writeUInt32LE(0x02014b50, 0); ch.writeUInt16LE(20, 4); ch.writeUInt16LE(20, 6); ch.writeUInt16LE(0x0800, 8); ch.writeUInt16LE(0, 10);
    ch.writeUInt16LE(time, 12); ch.writeUInt16LE(date, 14); ch.writeUInt32LE(crc, 16);
    ch.writeUInt32LE(data.length, 20); ch.writeUInt32LE(data.length, 24); ch.writeUInt16LE(name.length, 28);
    ch.writeUInt32LE(offset, 42);
    central.push(ch, name);
    offset += 30 + name.length + data.length;
  }
  const cd = Buffer.concat(central);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0); end.writeUInt16LE(entries.length, 8); end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(cd.length, 12); end.writeUInt32LE(offset, 16);
  return Buffer.concat([...parts, cd, end]);
}
const zipEntries = [
  ['grave/arena.png', arenaPngBuf],
  ['grave/floor.png', floorPngBuf],
  ['grave/arena_mask.png', maskPngBuf],
  ...spriteList.flatMap((s) => [
    [`grave/sprites/${s.id}.png`, fs.readFileSync(path.join(OUT_SPR, `${s.id}.png`))],
    [`grave/silhouettes/${s.id}_sil.png`, fs.readFileSync(path.join(OUT_SIL, `${s.id}_sil.png`))],
  ]),
  ['grave/layout.json', Buffer.from(layoutText)],
  ['grave/README.txt', Buffer.from(readme)],
];
const zipBuf = makeZip(zipEntries);
fs.writeFileSync(path.join(OUT_EXPORT, 'grave_biome_kit.zip'), zipBuf);

const failed = checks.filter((c) => !c.ok);
console.log(
  `files: arena.png ${(arenaPngBuf.length / 1024).toFixed(0)} KB, floor.png ${(floorPngBuf.length / 1024).toFixed(0)} KB, mask ${(maskPngBuf.length / 1024).toFixed(0)} KB, zip ${(zipBuf.length / 1024).toFixed(0)} KB (${zipEntries.length} files)`,
);
console.log('stats', manifest.stats);
console.log(failed.length ? `CHECKS FAILED: ${failed.map((c) => c.id).join(', ')}` : `ALL ${checks.length} CHECKS PASSED`);
if (failed.length) process.exitCode = 1;
