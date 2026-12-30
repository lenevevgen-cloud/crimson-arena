// Diagnostic: print an ASCII luminance/glow map of the generated floor source.
// Run: node scripts/analyze-floor.mjs
import { createCanvas, loadImage } from '@napi-rs/canvas';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const img = await loadImage(path.join(root, 'assets-src/floor-src.png'));
const W = img.width, H = img.height;
const cv = createCanvas(W, H);
const ctx = cv.getContext('2d');
ctx.drawImage(img, 0, 0);
const data = ctx.getImageData(0, 0, W, H).data;

const COLS = 84, ROWS = 40;
const cw = W / COLS, ch = H / ROWS;
const lumChars = ' .:-=+*#%@';

console.log(`source ${W}x${H}  cell ${cw.toFixed(1)}x${ch.toFixed(1)}  (arena scale -> 1280x720 x${(1280 / W).toFixed(4)})`);
for (let r = 0; r < ROWS; r++) {
  let line = '';
  for (let c = 0; c < COLS; c++) {
    let lum = 0, glow = 0, n = 0;
    const x0 = Math.floor(c * cw), x1 = Math.floor((c + 1) * cw);
    const y0 = Math.floor(r * ch), y1 = Math.floor((r + 1) * ch);
    for (let y = y0; y < y1; y += 2) {
      for (let x = x0; x < x1; x += 2) {
        const i = (y * W + x) * 4;
        const R = data[i], G = data[i + 1], B = data[i + 2];
        lum += 0.2126 * R + 0.7152 * G + 0.0722 * B;
        // muted emissive green: green dominates, not just olive moss
        if (G > R + 14 && G > B + 8 && G > 42) glow++;
        n++;
      }
    }
    lum /= n; glow /= n;
    if (glow > 0.06) line += 'G';
    else if (glow > 0.02) line += 'g';
    else line += lumChars[Math.min(9, Math.floor((lum / 255) * 10))];
  }
  console.log(line);
}

// Row / column mean luminance profiles (find wall band)
function rowLum(y) {
  let s = 0, n = 0;
  for (let x = 0; x < W; x += 4) { const i = (y * W + x) * 4; s += 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]; n++; }
  return s / n;
}
function colLum(x) {
  let s = 0, n = 0;
  for (let y = 0; y < H; y += 4) { const i = (y * W + x) * 4; s += 0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2]; n++; }
  return s / n;
}
console.log('\nrow luminance (y: lum) every 24px:');
for (let y = 0; y < H; y += 24) console.log(String(y).padStart(4), rowLum(y).toFixed(1), '-> arena y', Math.round(y * 720 / H));
console.log('\ncol luminance every 48px:');
for (let x = 0; x < W; x += 48) console.log(String(x).padStart(4), colLum(x).toFixed(1), '-> arena x', Math.round(x * 1280 / W));

// glow bbox via coarse cells
let minX = W, minY = H, maxX = 0, maxY = 0, cnt = 0;
for (let y = 0; y < H; y += 2) for (let x = 0; x < W; x += 2) {
  const i = (y * W + x) * 4;
  if (data[i + 1] > data[i] + 14 && data[i + 1] > data[i + 2] + 8 && data[i + 1] > 42) {
    cnt++; if (x < minX) minX = x; if (x > maxX) maxX = x; if (y < minY) minY = y; if (y > maxY) maxY = y;
  }
}
console.log('\nglow bbox source', { minX, minY, maxX, maxY }, 'count(sampled)', cnt);
console.log('glow bbox arena1280x720:', { x0: Math.round(minX * 1280 / W), y0: Math.round(minY * 720 / H), x1: Math.round(maxX * 1280 / W), y1: Math.round(maxY * 720 / H) });
