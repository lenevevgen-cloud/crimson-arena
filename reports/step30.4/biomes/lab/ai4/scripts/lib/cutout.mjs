// cutout.mjs — magenta chroma-key ingestion for AI sprite sheets.
// Contract (author brief): assets-src/sprites-src/s01..s12.png, each a sheet with
// two variants of one prop side-by-side on a solid #FF00FF field.
// Cutout recipe: color key -> binary mask -> erode mask by 1 px -> soft alpha edge (3×3 box blur).
import { makeCanvas } from './kit.mjs';

// Soft magenta-ness 0 (subject) .. 1 (pure chroma backdrop).
export function magentaAmount(r, g, b) {
  const key = Math.min(r, b) - g - 28;
  return Math.max(0, Math.min(1, key / 92));
}

// Strict leftover chroma (used for the final zero-magenta audit).
export function isStrictMagenta(r, g, b) {
  return r > 214 && b > 214 && g < 52 && r - g > 168 && b - g > 168;
}

// Key a full sheet canvas -> same-size canvas with clean alpha (RGB preserved from source).
export function keyMagenta(source) {
  const W = source.width, H = source.height;
  const srcCtx = source.getContext('2d');
  const src = srcCtx.getImageData(0, 0, W, H).data;
  const { c: out, ctx: octx } = makeCanvas(W, H);
  const img = octx.createImageData(W, H);
  const dst = img.data;

  const soft = new Float32Array(W * H); // 0 subject .. 1 bg
  for (let p = 0, i = 0; p < W * H; p++, i += 4) {
    soft[p] = magentaAmount(src[i], src[i + 1], src[i + 2]);
  }
  // binary subject mask
  const subject = new Uint8Array(W * H);
  for (let p = 0; p < W * H; p++) subject[p] = soft[p] < 0.5 ? 1 : 0;

  // erode subject by 1 px (8-neighbour) -> kills chroma rim / halos
  const eroded = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const p = y * W + x;
      if (!subject[p]) continue;
      let keep = 1;
      for (let dy = -1; dy <= 1 && keep; dy++) {
        const yy = y + dy;
        if (yy < 0 || yy >= H) { keep = 0; break; }
        for (let dx = -1; dx <= 1; dx++) {
          if (dx === 0 && dy === 0) continue;
          const xx = x + dx;
          if (xx < 0 || xx >= W || !subject[yy * W + xx]) { keep = 0; break; }
        }
      }
      eroded[p] = keep;
    }
  }

  // feather alpha with a 3×3 box blur of the eroded mask (soft ~1 px edge)
  const alpha = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      let sum = 0, n = 0;
      for (let dy = -1; dy <= 1; dy++) {
        const yy = y + dy;
        if (yy < 0 || yy >= H) continue;
        for (let dx = -1; dx <= 1; dx++) {
          const xx = x + dx;
          if (xx < 0 || xx >= W) continue;
          sum += eroded[yy * W + xx] * 255; n++;
        }
      }
      alpha[y * W + x] = Math.round(sum / Math.max(1, n));
    }
  }

  let strictMagentaInCut = 0;
  let castNeutralized = 0;
  for (let p = 0, i = 0; p < W * H; p++, i += 4) {
    let a = alpha[p];
    let R = src[i], G = src[i + 1], B = src[i + 2];
    if (isStrictMagenta(R, G, B)) {
      // pure chroma field / strongest spill -> fully removed
      if (a > 24) strictMagentaInCut++;
      a = 0;
    } else if (a > 0) {
      // The generator refracted the chroma light into glass/shards/spill as
      // pink-magenta casts. The brief guarantees the prop itself has no magenta,
      // so neutralize every surviving magenta cast toward the muted green-glass
      // palette while preserving luminance and texture.
      const cast = Math.min(R - G, B - G);
      if (cast > 15 && R > 70 && B > 60) {
        const L = 0.2126 * R + 0.7152 * G + 0.0722 * B;
        const tR = Math.max(0, Math.min(255, L * 0.82 - 6));
        const tG = Math.max(0, Math.min(255, L * 1.03 + 8));
        const tB = Math.max(0, Math.min(255, L * 0.93 + 3));
        R = Math.round(R * 0.12 + tR * 0.88);
        G = Math.round(G * 0.12 + tG * 0.88);
        B = Math.round(B * 0.12 + tB * 0.88);
        castNeutralized++;
      }
    }
    if (a === 0) { R = 0; G = 0; B = 0; } // no chroma RGB hidden in transparent texels
    dst[i] = R; dst[i + 1] = G; dst[i + 2] = B; dst[i + 3] = a;
  }
  octx.putImageData(img, 0, 0);

  let subjectPixels = 0;
  for (let p = 0; p < W * H; p++) if (alpha[p] > 24) subjectPixels++;
  return { canvas: out, stats: { W, H, subjectPixels, strictMagentaInCut, castNeutralized } };
}

// Tight alpha bounding box.
export function alphaBBox(canvas, threshold = 24) {
  const W = canvas.width, H = canvas.height;
  const d = canvas.getContext('2d').getImageData(0, 0, W, H).data;
  let x0 = W, y0 = H, x1 = -1, y1 = -1;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    if (d[(y * W + x) * 4 + 3] > threshold) {
      if (x < x0) x0 = x; if (x > x1) x1 = x;
      if (y < y0) y0 = y; if (y > y1) y1 = y;
    }
  }
  if (x1 < 0) return null;
  return { x0, y0, x1: x1 + 1, y1: y1 + 1 };
}

// Crop a canvas to its alpha bbox plus transparent padding.
export function autocrop(canvas, pad = 8) {
  const bb = alphaBBox(canvas);
  if (!bb) return canvas;
  const x = Math.max(0, bb.x0 - pad), y = Math.max(0, bb.y0 - pad);
  const w = Math.min(canvas.width - x, bb.x1 - bb.x0 + pad * 2);
  const h = Math.min(canvas.height - y, bb.y1 - bb.y0 + pad * 2);
  const { c, ctx } = makeCanvas(w, h);
  ctx.drawImage(canvas, x, y, w, h, 0, 0, w, h);
  return c;
}

// Split a keyed two-variant sheet into left/right standalone cutouts.
// Finds the widest empty (alpha) vertical run in the central band as separator.
export function splitPair(keyedCanvas) {
  const W = keyedCanvas.width, H = keyedCanvas.height;
  const d = keyedCanvas.getContext('2d').getImageData(0, 0, W, H).data;
  const colCount = new Int32Array(W);
  for (let x = 0; x < W; x++) {
    let n = 0;
    for (let y = 0; y < H; y++) if (d[(y * W + x) * 4 + 3] > 24) n++;
    colCount[x] = n;
  }
  const lo = Math.round(W * 0.28), hi = Math.round(W * 0.72);
  let best = null;
  let runStart = -1;
  const consider = (s, e) => {
    const width = e - s;
    const center = (s + e) / 2;
    const centerBias = 1 - Math.abs(center - W / 2) / (W * 0.22);
    const score = width * (0.6 + Math.max(0, centerBias));
    if (!best || score > best.score) best = { s, e, x: Math.round(center), score };
  };
  for (let x = lo; x <= hi; x++) {
    const empty = x < hi && colCount[x] < H * 0.012;
    if (empty && runStart < 0) runStart = x;
    if ((!empty || x === hi) && runStart >= 0) { consider(runStart, x); runStart = -1; }
  }
  const splitX = best ? best.x : Math.round(W / 2);

  const left = makeCanvas(splitX, H);
  left.ctx.drawImage(keyedCanvas, 0, 0, splitX, H, 0, 0, splitX, H);
  const rightW = W - splitX;
  const right = makeCanvas(rightW, H);
  right.ctx.drawImage(keyedCanvas, splitX, 0, rightW, H, 0, 0, rightW, H);
  return [autocrop(left.c, 10), autocrop(right.c, 10), splitX];
}
