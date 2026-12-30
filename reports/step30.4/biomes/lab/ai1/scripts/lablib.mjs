// Low level image helpers for the LAB biome build pipeline.
import fs from "node:fs";
import pngjs from "pngjs";

const { PNG } = pngjs;
globalThis.__fs = fs;

export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;

export function mulberry32(a) {
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function loadPNG(file) {
  return PNG.sync.read(fs.readFileSync(file));
}
export function savePNG(png, file, colorType = 6) {
  fs.writeFileSync(file, PNG.sync.write(png, { colorType }));
}
export function newPNG(w, h) {
  const p = new PNG({ width: w, height: h });
  p.data = Buffer.alloc(w * h * 4, 0);
  return p;
}
export function clonePNG(png) {
  const p = newPNG(png.width, png.height);
  png.data.copy(p.data);
  return p;
}

/* ------------------------------------------------------------------ */
/* colour helpers                                                      */
/* ------------------------------------------------------------------ */
export const lum255 = (r, g, b) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

export function toPremul(png) {
  const d = png.data;
  const out = newPNG(png.width, png.height);
  for (let i = 0; i < png.width * png.height; i++) {
    const a = d[i * 4 + 3] / 255;
    out.data[i * 4] = d[i * 4] * a;
    out.data[i * 4 + 1] = d[i * 4 + 1] * a;
    out.data[i * 4 + 2] = d[i * 4 + 2] * a;
    out.data[i * 4 + 3] = d[i * 4 + 3];
  }
  return out;
}
export function toUnpremul(png) {
  const d = png.data;
  const out = newPNG(png.width, png.height);
  for (let i = 0; i < png.width * png.height; i++) {
    const a = d[i * 4 + 3];
    const f = a > 0 ? 255 / a : 0;
    out.data[i * 4] = clamp(d[i * 4] * f, 0, 255);
    out.data[i * 4 + 1] = clamp(d[i * 4 + 1] * f, 0, 255);
    out.data[i * 4 + 2] = clamp(d[i * 4 + 2] * f, 0, 255);
    out.data[i * 4 + 3] = a;
  }
  return out;
}

/* ------------------------------------------------------------------ */
/* geometry / resampling                                               */
/* ------------------------------------------------------------------ */
export function resize(src, dw, dh) {
  const { width: sw, height: sh, data: sd } = src;
  const out = newPNG(dw, dh);
  const xr = sw / dw;
  const yr = sh / dh;
  for (let y = 0; y < dh; y++) {
    const fy = clamp((y + 0.5) * yr - 0.5, 0, sh - 1);
    const y0 = Math.floor(fy);
    const y1 = Math.min(y0 + 1, sh - 1);
    const wy = fy - y0;
    for (let x = 0; x < dw; x++) {
      const fx = clamp((x + 0.5) * xr - 0.5, 0, sw - 1);
      const x0 = Math.floor(fx);
      const x1 = Math.min(x0 + 1, sw - 1);
      const wx = fx - x0;
      const i00 = (y0 * sw + x0) * 4;
      const i10 = (y0 * sw + x1) * 4;
      const i01 = (y1 * sw + x0) * 4;
      const i11 = (y1 * sw + x1) * 4;
      const o = (y * dw + x) * 4;
      for (let c = 0; c < 4; c++) {
        const t = sd[i00 + c] * (1 - wx) + sd[i10 + c] * wx;
        const b = sd[i01 + c] * (1 - wx) + sd[i11 + c] * wx;
        out.data[o + c] = t * (1 - wy) + b * wy;
      }
    }
  }
  return out;
}

export function resizePremul(src, dw, dh) {
  return toUnpremul(resize(toPremul(src), dw, dh));
}

export function crop(png, x0, y0, w, h) {
  const out = newPNG(w, h);
  const { width: sw, data: sd } = png;
  for (let y = 0; y < h; y++) {
    const sy = y0 + y;
    if (sy < 0 || sy >= png.height) continue;
    sd.copy(out.data, y * w * 4, (sy * sw + x0) * 4, (sy * sw + x0 + w) * 4);
  }
  return out;
}

/* separable box blur, radius in px (integer >=1). Keeps alpha channel. */
export function boxBlur(png, radius, passes = 2) {
  const { width: w, height: h } = png;
  let cur = new Float32Array(png.data);
  const tmp = new Float32Array(cur.length);
  for (let p = 0; p < passes; p++) {
    // horizontal
    for (let y = 0; y < h; y++) {
      const row = y * w * 4;
      for (let x = 0; x < w; x++) {
        let n = 0;
        const acc = [0, 0, 0, 0];
        for (let k = -radius; k <= radius; k++) {
          const xx = clamp(x + k, 0, w - 1);
          const i = row + xx * 4;
          acc[0] += cur[i];
          acc[1] += cur[i + 1];
          acc[2] += cur[i + 2];
          acc[3] += cur[i + 3];
          n++;
        }
        const o = row + x * 4;
        tmp[o] = acc[0] / n;
        tmp[o + 1] = acc[1] / n;
        tmp[o + 2] = acc[2] / n;
        tmp[o + 3] = acc[3] / n;
      }
    }
    // vertical
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        let n = 0;
        const acc = [0, 0, 0, 0];
        for (let k = -radius; k <= radius; k++) {
          const yy = clamp(y + k, 0, h - 1);
          const i = (yy * w + x) * 4;
          acc[0] += tmp[i];
          acc[1] += tmp[i + 1];
          acc[2] += tmp[i + 2];
          acc[3] += tmp[i + 3];
          n++;
        }
        const o = (y * w + x) * 4;
        cur[o] = acc[0] / n;
        cur[o + 1] = acc[1] / n;
        cur[o + 2] = acc[2] / n;
        cur[o + 3] = acc[3] / n;
      }
    }
  }
  const out = newPNG(w, h);
  for (let i = 0; i < cur.length; i++) out.data[i] = clamp(Math.round(cur[i]), 0, 255);
  return out;
}

/* ------------------------------------------------------------------ */
/* alpha utilities                                                     */
/* ------------------------------------------------------------------ */
export function alphaMask(png, threshold = 128) {
  const n = png.width * png.height;
  const m = new Uint8Array(n);
  for (let i = 0; i < n; i++) m[i] = png.data[i * 4 + 3] >= threshold ? 1 : 0;
  return m;
}

/** 8-connected components of a binary mask. Returns [{area, bbox, pixels}] */
export function components(mask, w, h, minArea = 1) {
  const seen = new Uint8Array(mask.length);
  const stack = new Int32Array(mask.length);
  const out = [];
  for (let s = 0; s < mask.length; s++) {
    if (!mask[s] || seen[s]) continue;
    let sp = 0;
    stack[sp++] = s;
    seen[s] = 1;
    let area = 0;
    let minX = w, maxX = 0, minY = h, maxY = 0;
    const px = [];
    while (sp > 0) {
      const i = stack[--sp];
      const x = i % w;
      const y = (i - x) / w;
      area++;
      px.push(i);
      if (x < minX) minX = x;
      if (x > maxX) maxX = x;
      if (y < minY) minY = y;
      if (y > maxY) maxY = y;
      for (let dy = -1; dy <= 1; dy++) {
        const yy = y + dy;
        if (yy < 0 || yy >= h) continue;
        for (let dx = -1; dx <= 1; dx++) {
          const xx = x + dx;
          if (xx < 0 || xx >= w) continue;
          const j = yy * w + xx;
          if (mask[j] && !seen[j]) {
            seen[j] = 1;
            stack[sp++] = j;
          }
        }
      }
    }
    if (area >= minArea) out.push({ area, bbox: { x0: minX, y0: minY, x1: maxX, y1: maxY }, pixels: px });
  }
  out.sort((a, b) => b.area - a.area);
  return out;
}

export function bboxOfAlpha(png, threshold = 8) {
  const { width: w, height: h, data: d } = png;
  let x0 = w, y0 = h, x1 = -1, y1 = -1;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (d[(y * w + x) * 4 + 3] > threshold) {
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
      }
    }
  }
  if (x1 < 0) return null;
  return { x0, y0, x1, y1, w: x1 - x0 + 1, h: y1 - y0 + 1 };
}

export function trim(png, pad = 0) {
  const b = bboxOfAlpha(png);
  if (!b) return null;
  const x0 = clamp(b.x0 - pad, 0, png.width - 1);
  const y0 = clamp(b.y0 - pad, 0, png.height - 1);
  const x1 = clamp(b.x1 + pad, 0, png.width - 1);
  const y1 = clamp(b.y1 + pad, 0, png.height - 1);
  return { png: crop(png, x0, y0, x1 - x0 + 1, y1 - y0 + 1), bbox: b };
}

/* ------------------------------------------------------------------ */
/* compositing                                                         */
/* ------------------------------------------------------------------ */
export function composite(dst, src, x0, y0, opts = {}) {
  const { alpha = 1, tint = null } = opts;
  const dw = dst.width;
  const dh = dst.height;
  const sw = src.width;
  const sh = src.height;
  for (let y = 0; y < sh; y++) {
    const dy = y0 + y;
    if (dy < 0 || dy >= dh) continue;
    for (let x = 0; x < sw; x++) {
      const dx = x0 + x;
      if (dx < 0 || dx >= dw) continue;
      const si = (y * sw + x) * 4;
      const sa = (src.data[si + 3] / 255) * alpha;
      if (sa <= 0.002) continue;
      const di = (dy * dw + dx) * 4;
      let sr = src.data[si];
      let sg = src.data[si + 1];
      let sb = src.data[si + 2];
      if (tint) {
        sr = clamp(sr * tint[0], 0, 255);
        sg = clamp(sg * tint[1], 0, 255);
        sb = clamp(sb * tint[2], 0, 255);
      }
      const da = dst.data[di + 3] / 255;
      const oa = sa + da * (1 - sa);
      dst.data[di] = (sr * sa + dst.data[di] * da * (1 - sa)) / oa;
      dst.data[di + 1] = (sg * sa + dst.data[di + 1] * da * (1 - sa)) / oa;
      dst.data[di + 2] = (sb * sa + dst.data[di + 2] * da * (1 - sa)) / oa;
      dst.data[di + 3] = oa * 255;
    }
  }
}

/** stamp an RGBA png straight into an opaque RGB canvas (fast path) */
export function stampOpaque(dst, src, x0, y0) {
  const dw = dst.width;
  const dh = dst.height;
  for (let y = 0; y < src.height; y++) {
    const dy = y0 + y;
    if (dy < 0 || dy >= dh) continue;
    for (let x = 0; x < src.width; x++) {
      const dx = x0 + x;
      if (dx < 0 || dx >= dw) continue;
      const si = (y * src.width + x) * 4;
      const a = src.data[si + 3] / 255;
      if (a <= 0.002) continue;
      const di = (dy * dw + dx) * 4;
      if (a >= 0.998) {
        dst.data[di] = src.data[si];
        dst.data[di + 1] = src.data[si + 1];
        dst.data[di + 2] = src.data[si + 2];
      } else {
        const ia = 1 - a;
        dst.data[di] = src.data[si] * a + dst.data[di] * ia;
        dst.data[di + 1] = src.data[si + 1] * a + dst.data[di + 1] * ia;
        dst.data[di + 2] = src.data[si + 2] * a + dst.data[di + 2] * ia;
      }
      dst.data[di + 3] = 255;
    }
  }
}

/* ------------------------------------------------------------------ */
/* keying                                                              */
/* ------------------------------------------------------------------ */
/** Remove a magenta chroma-key background, keeping soft edges. */
export function keyMagenta(png) {
  const { width: w, height: h, data: d } = png;
  const out = newPNG(w, h);
  for (let i = 0; i < w * h; i++) {
    const r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2];
    const mb = Math.min(r, b);
    let m = (mb - g - 14) / 52;
    m = clamp(m, 0, 1);
    // extra guard: really saturated magenta
    if (mb > 150 && g < mb * 0.55) m = Math.max(m, 0.92);
    const a = 1 - m;
    out.data[i * 4] = r;
    out.data[i * 4 + 1] = g;
    out.data[i * 4 + 2] = b;
    out.data[i * 4 + 3] = Math.round(a * 255);
  }
  return out;
}

const isMagenta = (r, g, b) => {
  const mb = Math.min(r, b);
  return mb - g > 12 && mb > 55;
};

/**
 * Rebuilds every magenta-contaminated pixel from the nearest clean pixel.
 * Interior holes (cage lattices, glass shards) become plausible dark interior
 * shadow instead of leftover key colour; fringes lose the pink halo.
 */
export function killMagenta(png, { darken = 0.42, soft = 0.55 } = {}) {
  const { width: w, height: h, data: d } = png;
  const bad = new Uint8Array(w * h);
  const solid = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) {
    const r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2], a = d[i * 4 + 3];
    if (a < 10) continue;
    if (isMagenta(r, g, b)) bad[i] = 1; else solid[i] = 1;
  }
  const out = clonePNG(png);
  // BFS from clean pixels
  const owner = new Int32Array(w * h).fill(-1);
  const dist = new Int32Array(w * h).fill(1e9);
  const queue = new Int32Array(w * h);
  let qh = 0, qt = 0;
  for (let i = 0; i < w * h; i++) if (solid[i]) { owner[i] = i; dist[i] = 0; queue[qt++] = i; }
  while (qh < qt) {
    const i = queue[qh++];
    const x = i % w, y = (i - x) / w;
    if (dist[i] > 40) continue;
    for (let dy = -1; dy <= 1; dy++) {
      const yy = y + dy;
      if (yy < 0 || yy >= h) continue;
      for (let dx = -1; dx <= 1; dx++) {
        const xx = x + dx;
        if (xx < 0 || xx >= w) continue;
        const j = yy * w + xx;
        if (dist[j] > dist[i] + 1) { dist[j] = dist[i] + 1; owner[j] = owner[i]; queue[qt++] = j; }
      }
    }
  }
  // smooth interior map: average of nearby clean colours, so holes get a
  // plausible dark tone instead of a single flat black
  for (let i = 0; i < w * h; i++) {
    const a = d[i * 4 + 3];
    if (a < 10) continue;
    const o = owner[i];
    if (bad[i]) {
      if (o < 0) { out.data[i * 4 + 3] = 0; continue; }
      // blend between the nearest clean colour and its own shadow tone
      const near = [d[o * 4], d[o * 4 + 1], d[o * 4 + 2]];
      const nearL = lum255(near[0], near[1], near[2]);
      const deep = clamp(nearL * darken, 0, 255);
      // interior holes stay readable: never a flat black void
      const t = clamp(1 - dist[i] / 14, 0.18, 1);
      const target = clamp(lerp(deep * 1.35 + 12, nearL, t * 0.85), 10, 120);
      const f = target / Math.max(1, nearL);
      out.data[i * 4] = clamp(near[0] * f, 0, 255);
      out.data[i * 4 + 1] = clamp(near[1] * f, 0, 255);
      out.data[i * 4 + 2] = clamp(near[2] * f, 0, 255);
    } else if (a > 8 && a < 252) {
      // partial edge coverage: pull the colour away from the key hue
      const r2 = d[i * 4], g2 = d[i * 4 + 1], b2 = d[i * 4 + 2];
      const mb = Math.min(r2, b2);
      const spill = clamp((mb - g2 - 10) / 46, 0, 1) * soft;
      if (spill > 0) {
        const L = lum255(r2, g2, b2);
        out.data[i * 4] = clamp(lerp(r2, L, spill), 0, 255);
        out.data[i * 4 + 1] = clamp(lerp(g2, L, spill * 0.6), 0, 255);
        out.data[i * 4 + 2] = clamp(lerp(b2, L, spill), 0, 255);
      }
    }
  }
  return out;
}

export function magentaStats(png) {
  const { width: w, height: h, data: d } = png;
  let strong = 0, weak = 0, opaque = 0;
  for (let i = 0; i < w * h; i++) {
    const a = d[i * 4 + 3];
    if (a < 20) continue;
    opaque++;
    const r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2];
    const mb = Math.min(r, b);
    if (mb - g > 12 && mb > 55) strong++;
    else if (mb - g > 5 && mb > 45) weak++;
  }
  return {
    strongPx: strong,
    weakPx: weak,
    strongPct: +(100 * strong / Math.max(1, opaque)).toFixed(3),
    weakPct: +(100 * weak / Math.max(1, opaque)).toFixed(3),
  };
}

/** Fill interior holes so glass / lattice reads solid (no magenta bleed). */
export function fillHoles(png) {
  const { width: w, height: h, data: d } = png;
  const solid = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) solid[i] = d[i * 4 + 3] >= 40 ? 1 : 0;
  // flood the transparent background from the border
  const outside = new Uint8Array(w * h);
  const stack = [];
  for (let x = 0; x < w; x++) {
    if (!solid[x]) { outside[x] = 1; stack.push(x); }
    const b = (h - 1) * w + x;
    if (!solid[b]) { outside[b] = 1; stack.push(b); }
  }
  for (let y = 0; y < h; y++) {
    const l = y * w;
    if (!solid[l]) { outside[l] = 1; stack.push(l); }
    const r = y * w + w - 1;
    if (!solid[r]) { outside[r] = 1; stack.push(r); }
  }
  while (stack.length) {
    const i = stack.pop();
    const x = i % w;
    const y = (i - x) / w;
    for (let dy = -1; dy <= 1; dy++) {
      const yy = y + dy;
      if (yy < 0 || yy >= h) continue;
      for (let dx = -1; dx <= 1; dx++) {
        const xx = x + dx;
        if (xx < 0 || xx >= w) continue;
        const j = yy * w + xx;
        if (!outside[j] && !solid[j]) { outside[j] = 1; stack.push(j); }
      }
    }
  }
  const out = clonePNG(png);
  for (let i = 0; i < w * h; i++) {
    if (!solid[i] && !outside[i]) {
      out.data[i * 4 + 3] = 255;
    }
  }
  return out;
}

/** Replace fringe colours with the nearest fully opaque pixel colour. */
export function defringe(png, radius = 3) {
  const { width: w, height: h, data: d } = png;
  const out = clonePNG(png);
  const solid = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) solid[i] = d[i * 4 + 3] >= 250 ? 1 : 0;
  const fringe = [];
  for (let i = 0; i < w * h; i++) {
    const a = d[i * 4 + 3];
    if (a > 4 && a < 250 && !solid[i]) fringe.push(i);
  }
  // multi-source BFS from solid pixels
  const owner = new Int32Array(w * h).fill(-1);
  const dist = new Int32Array(w * h).fill(1e9);
  const queue = new Int32Array(w * h);
  let qh = 0, qt = 0;
  for (let i = 0; i < w * h; i++) {
    if (solid[i]) { owner[i] = i; dist[i] = 0; queue[qt++] = i; }
  }
  while (qh < qt) {
    const i = queue[qh++];
    const x = i % w;
    const y = (i - x) / w;
    if (dist[i] >= radius) continue;
    for (let dy = -1; dy <= 1; dy++) {
      const yy = y + dy;
      if (yy < 0 || yy >= h) continue;
      for (let dx = -1; dx <= 1; dx++) {
        const xx = x + dx;
        if (xx < 0 || xx >= w) continue;
        const j = yy * w + xx;
        if (dist[j] > dist[i] + 1) {
          dist[j] = dist[i] + 1;
          owner[j] = owner[i];
          queue[qt++] = j;
        }
      }
    }
  }
  for (const i of fringe) {
    const o = owner[i];
    if (o < 0) continue;
    out.data[i * 4] = d[o * 4];
    out.data[i * 4 + 1] = d[o * 4 + 1];
    out.data[i * 4 + 2] = d[o * 4 + 2];
  }
  return out;
}

/** Drop tiny floating specks so sprites have a clean, single silhouette. */
export function despeckle(png, minArea = 220) {
  const { width: w, height: h, data: d } = png;
  const mask = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) mask[i] = d[i * 4 + 3] >= 60 ? 1 : 0;
  const comps = components(mask, w, h, 1);
  const keep = new Uint8Array(w * h);
  for (const c of comps) if (c.area >= minArea) for (const p of c.pixels) keep[p] = 1;
  const out = clonePNG(png);
  for (let i = 0; i < w * h; i++) {
    if (!keep[i]) {
      out.data[i * 4 + 3] = 0;
    } else if (d[i * 4 + 3] < 255) {
      // grow semi transparent edge pixels that touch a solid neighbour
      const x = i % w, y = (i - x) / w;
      let near = false;
      for (let dy = -1; dy <= 1 && !near; dy++) {
        for (let dx = -1; dx <= 1; dx++) {
          const xx = clamp(x + dx, 0, w - 1), yy = clamp(y + dy, 0, h - 1);
          if (keep[yy * w + xx] && d[(yy * w + xx) * 4 + 3] >= 250) { near = true; break; }
        }
      }
      if (!near) out.data[i * 4 + 3] = Math.min(255, d[i * 4 + 3] * 2);
    }
  }
  return out;
}
