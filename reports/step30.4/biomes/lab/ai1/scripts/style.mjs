// Style unification: pulls the extracted props into the same painted manner
// as the stone/moss background (no sticker edges, no hard cartoon outlines,
// muted olive palette, painterly grain, shadows baked at the base).
import {
  boxBlur, clamp, clonePNG, composite, crop, components, lerp, mulberry32,
  newPNG, stampOpaque,
} from "./lablib.mjs";

const lum = (r, g, b) => 0.2126 * r + 0.7152 * g + 0.0722 * b;
const smooth = (a, b, x) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};

/**
 * Softens dark contour pixels by blending them toward the colour of the
 * nearest "midtone" pixel. This removes the clean sticker outline while
 * keeping the drawing readable.
 */
function softenContours(rgba, strength = 0.8) {
  const { width: w, height: h, data: d } = rgba;
  // seed: midtone pixels only
  const seed = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) {
    const L = lum(d[i * 4], d[i * 4 + 1], d[i * 4 + 2]);
    if (L >= 62 && L <= 178) seed[i] = 1;
  }
  const out = clonePNG(rgba);
  const OWNER = new Int32Array(w * h).fill(-1);
  const DIST = new Int32Array(w * h).fill(1e9);
  const q = new Int32Array(w * h);
  let qh = 0, qt = 0;
  for (let i = 0; i < w * h; i++) if (seed[i]) { OWNER[i] = i; DIST[i] = 0; q[qt++] = i; }
  const R = 6;
  while (qh < qt) {
    const i = q[qh++];
    const x = i % w, y = (i - x) / w;
    if (DIST[i] >= R) continue;
    for (let dy = -1; dy <= 1; dy++) {
      const yy = y + dy;
      if (yy < 0 || yy >= h) continue;
      for (let dx = -1; dx <= 1; dx++) {
        const xx = x + dx;
        if (xx < 0 || xx >= w) continue;
        const j = yy * w + xx;
        if (DIST[j] > DIST[i] + 1) { DIST[j] = DIST[i] + 1; OWNER[j] = OWNER[i]; q[qt++] = j; }
      }
    }
  }
  for (let i = 0; i < w * h; i++) {
    const L = lum(d[i * 4], d[i * 4 + 1], d[i * 4 + 2]);
    if (L >= 60 || OWNER[i] < 0) continue;
    const o = OWNER[i];
    const t = strength * (1 - smooth(18, 60, L)) * 0.9 + 0.1;
    out.data[i * 4] = clamp(lerp(d[i * 4], d[o * 4], t), 0, 255);
    out.data[i * 4 + 1] = clamp(lerp(d[i * 4 + 1], d[o * 4 + 1], t), 0, 255);
    out.data[i * 4 + 2] = clamp(lerp(d[i * 4 + 2], d[o * 4 + 2], t), 0, 255);
  }
  return out;
}

/**
 * Main grade. `floor` is the arena backdrop the prop will sit on; the palette
 * statistics come from it so stone / wood / moss share one tone family.
 */
export function gradeSprite(rgba, palette, opts = {}) {
  const {
    desat = 0.42,
    tintStrength = 0.3,
    highlightRolloff = 0.18,
    grain = 5.0,
    soften = 0.9,
    seed = 12345,
  } = opts;

  // 1. micro blur to kill vector-crisp edges
  let out = boxBlur(rgba, 1, 1);
  out = softenContours(out, soften);

  const { width: w, height: h, data: d } = out;
  const rnd = mulberry32(seed);
  const fr = palette.mean[0], fg = palette.mean[1], fb = palette.mean[2];
  const fl = lum(fr, fg, fb);

  for (let i = 0; i < w * h; i++) {
    const a = d[i * 4 + 3];
    if (a < 6) continue;
    let r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2];
    let L = lum(r, g, b);

    // 2. desaturate towards the muted ground palette; any leftover key hue
    //    (magenta / pink fringe) is pulled fully to its own luminance
    const mb = Math.min(r, b);
    const keySpill = clamp((mb - g - 8) / 40, 0, 1);
    const k = desat + keySpill * 0.75;
    r = lerp(r, L, k); g = lerp(g, L, k); b = lerp(b, L, k);

    // 3. tint toward the floor hue, strongest in shadows, none on highlights
    const shade = 1 - smooth(60, 185, L);
    r = lerp(r, fr * (L / Math.max(fl, 1)), tintStrength * shade);
    g = lerp(g, fg * (L / Math.max(fl, 1)), tintStrength * shade);
    b = lerp(b, fb * (L / Math.max(fl, 1)), tintStrength * shade);

    // 4. roll off hot highlights (kills the glossy toy look)
    L = lum(r, g, b);
    if (L > 168) {
      const t = smooth(168, 250, L) * highlightRolloff;
      r = clamp(r * (1 - t), 0, 255);
      g = clamp(g * (1 - t), 0, 255);
      b = clamp(b * (1 - t), 0, 255);
    }

    // 5. painterly grain matched to stone tooth
    const n = (rnd() - 0.5) * 2 * grain;
    d[i * 4] = clamp(r + n, 0, 255);
    d[i * 4 + 1] = clamp(g + n, 0, 255);
    d[i * 4 + 2] = clamp(b + n * 0.8, 0, 255);
    d[i * 4 + 3] = a;
  }
  return out;
}

/** Ground palette statistics sampled from the arena backdrop. */
export function sampleFloorPalette(floorPng) {
  const { width: w, height: h, data: d } = floorPng;
  let r = 0, g = 0, b = 0, n = 0;
  const lums = [];
  for (let y = 0; y < h; y += 3) {
    for (let x = 0; x < w; x += 3) {
      const i = (y * w + x) * 4;
      r += d[i]; g += d[i + 1]; b += d[i + 2];
      lums.push(lum(d[i], d[i + 1], d[i + 2]));
      n++;
    }
  }
  lums.sort((a, b2) => a - b2);
  const pick = (p) => lums[Math.floor(p * (lums.length - 1))];
  return {
    mean: [r / n, g / n, b / n],
    p05: pick(0.05),
    p50: pick(0.5),
    p95: pick(0.95),
    std: Math.sqrt(
      lums.reduce((s, v) => s + v * v, 0) / lums.length -
      Math.pow(lums.reduce((s, v) => s + v, 0) / lums.length, 2)
    ),
  };
}

/** Moss / dirt colours sampled from the green areas of the backdrop. */
export function sampleMossPalette(floorPng) {
  const { width: w, height: h, data: d } = floorPng;
  const cols = [];
  for (let y = 0; y < h; y += 2) {
    for (let x = 0; x < w; x += 2) {
      const i = (y * w + x) * 4;
      const r = d[i], g = d[i + 1], b = d[i + 2];
      if (g > r * 1.12 && g > b * 1.02 && g > 45 && g < 165) cols.push([r, g, b]);
    }
  }
  if (!cols.length) return [[74, 84, 48], [96, 104, 60], [58, 66, 40]];
  const step = Math.max(1, Math.floor(cols.length / 24));
  const out = [];
  for (let i = 0; i < cols.length; i += step) out.push(cols[i]);
  return out.slice(0, 24);
}

/**
 * Draws a prop into the arena so it GROWS out of the stone:
 * ambient occlusion -> dirt/moss skirt -> sprite -> moss specks over the base.
 */
export function stampProp(arena, sprite, px, py, palette, moss, rnd, opts = {}) {
  const { shadow = true, mossSkirt = true, aoOpacity = 0.42 } = opts;
  const w = sprite.width, h = sprite.height;

  // ---- ground footprint of the sprite (columns with opaque pixels) ----
  const baseCol = new Int16Array(w).fill(-1);
  for (let x = 0; x < w; x++) {
    for (let y = h - 1; y >= 0; y--) {
      if (sprite.data[(y * w + x) * 4 + 3] > 90) { baseCol[x] = y; break; }
    }
  }

  // ---- 1. ambient occlusion + contact shadow ----
  if (shadow) {
    const shadowPng = newPNG(w, h);
    for (let x = 0; x < w; x++) {
      const by = baseCol[x];
      if (by < 0) continue;
      const thickness = Math.max(2, Math.round((h - by) * 0.16) + 2);
      for (let y = Math.max(0, by - thickness); y <= Math.min(h - 1, by + 1); y++) {
        const i = (y * w + x) * 4;
        shadowPng.data[i] = 10;
        shadowPng.data[i + 1] = 11;
        shadowPng.data[i + 2] = 9;
        shadowPng.data[i + 3] = 255;
      }
    }
    const soft = boxBlur(shadowPng, Math.max(2, Math.round(w * 0.055)), 2);
    const grown = resizeWidth(soft, Math.round(w * 1.08), Math.round(h * 1.03));
    composite(arena, grown, px - Math.round(w * 0.04), py - Math.round(h * 0.01), {
      alpha: aoOpacity,
    });
  }

  // ---- 2. moss / dirt skirt bleeding into the stone ----
  if (mossSkirt && moss.length) {
    const skirt = newPNG(w, h);
    for (let x = 2; x < w - 2; x++) {
      const by = baseCol[x];
      if (by < 0) continue;
      if (rnd() > 0.62) continue;
      const blobs = 1 + Math.floor(rnd() * 2);
      for (let bIdx = 0; bIdx < blobs; bIdx++) {
        const cx = x + Math.round((rnd() - 0.5) * 6);
        const cy = by + Math.round((rnd() - 0.5) * 5) - 1;
        const rad = 2 + rnd() * Math.max(3, w * 0.05);
        const col = moss[Math.floor(rnd() * moss.length)];
        const dark = 0.6 + rnd() * 0.5;
        paintBlob(skirt, cx, cy, rad, col, 0.5, dark);
      }
    }
    composite(arena, skirt, px, py, { alpha: 0.62 });
  }

  // ---- 3. the prop itself ----
  stampOpaque(arena, sprite, px, py);

  // ---- 4. a few moss specks drawn OVER the base so it looks embedded ----
  if (mossSkirt && moss.length) {
    const over = newPNG(w, h);
    for (let x = 3; x < w - 3; x++) {
      const by = baseCol[x];
      if (by < 0) continue;
      if (rnd() > 0.3) continue;
      const cy = by - Math.round(rnd() * 3);
      paintBlob(over, x, cy, 1.4 + rnd() * 2.6, moss[Math.floor(rnd() * moss.length)], 0.9, 0.85 + rnd() * 0.4);
    }
    composite(arena, over, px, py, { alpha: 0.5 });
  }
}

function paintBlob(png, cx, cy, rad, col, alpha, dark) {
  const r = Math.max(1, Math.round(rad));
  for (let y = -r; y <= r; y++) {
    for (let x = -r; x <= r; x++) {
      const d = Math.sqrt(x * x + y * y) / r;
      if (d > 1) continue;
      const px = Math.round(cx + x), py = Math.round(cy + y);
      if (px < 0 || py < 0 || px >= png.width || py >= png.height) continue;
      const i = (py * png.width + px) * 4;
      const a = (1 - d * d) * alpha;
      if (a <= 0) continue;
      const f = dark;
      const sr = col[0] * f, sg = col[1] * f, sb = col[2] * f;
      const ia = 1 - a;
      png.data[i] = sr * a + png.data[i] * ia;
      png.data[i + 1] = sg * a + png.data[i + 1] * ia;
      png.data[i + 2] = sb * a + png.data[i + 2] * ia;
      png.data[i + 3] = Math.max(png.data[i + 3], a * 255);
    }
  }
}

function resizeWidth(src, dw, dh) {
  // local bilinear resize (kept here to avoid a circular import look)
  const out = newPNG(dw, dh);
  const xr = src.width / dw, yr = src.height / dh;
  for (let y = 0; y < dh; y++) {
    const fy = clamp((y + 0.5) * yr - 0.5, 0, src.height - 1);
    const y0 = Math.floor(fy), y1 = Math.min(y0 + 1, src.height - 1), wy = fy - y0;
    for (let x = 0; x < dw; x++) {
      const fx = clamp((x + 0.5) * xr - 0.5, 0, src.width - 1);
      const x0 = Math.floor(fx), x1 = Math.min(x0 + 1, src.width - 1), wx = fx - x0;
      const i00 = (y0 * src.width + x0) * 4, i10 = (y0 * src.width + x1) * 4;
      const i01 = (y1 * src.width + x0) * 4, i11 = (y1 * src.width + x1) * 4;
      const o = (y * dw + x) * 4;
      for (let c = 0; c < 4; c++) {
        const t = src.data[i00 + c] * (1 - wx) + src.data[i10 + c] * wx;
        const b2 = src.data[i01 + c] * (1 - wx) + src.data[i11 + c] * wx;
        out.data[o + c] = t * (1 - wy) + b2 * wy;
      }
    }
  }
  return out;
}
