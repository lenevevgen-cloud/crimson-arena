// sprite-source.mjs — resolve the 24 placed sprite canvases from the AUTHOR AI sheets.
//
// Input contract (author brief): assets-src/sprites-src/s01.png … s12.png,
// each sheet = one prop type with TWO variants side-by-side on solid #FF00FF.
// For every present sheet we magenta-key + despill + 1 px erode + alpha-feather
// (see cutout.mjs), split the pair and normalize the two cuts into the current
// LAYOUT slot boxes (ids s01…s24). If a sheet is missing (e.g. generation quota),
// the corresponding pair falls back to the bundled procedural painter so the
// arena / build stay complete and green; dropping the author file in and
// re-running `node scripts/build-lab.mjs` swaps it in automatically.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadImage } from '@napi-rs/canvas';
import { SPRITE_DEFS, renderSprite, renderSilhouette } from './sprites.mjs';
import { makeCanvas } from './kit.mjs';
import { keyMagenta, splitPair } from './cutout.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
export const AI_SRC_DIR = path.join(ROOT, 'assets-src', 'sprites-src');
export const sheetFile = (k) => path.join(AI_SRC_DIR, `s${String(k).padStart(2, '0')}.png`);
export const aiSheetExists = (k) => fs.existsSync(sheetFile(k));
export const missingAiSheets = () =>
  Array.from({ length: 12 }, (_, i) => i + 1).filter((k) => !aiSheetExists(k)).map((k) => path.basename(sheetFile(k)));

// Contain-fit a cutout into its layout slot box (keeps the validated geometry).
function fitContain(src, w, h, padRatio = 0.045) {
  const pad = Math.max(2, Math.round(Math.min(w, h) * padRatio));
  const bw = w - pad * 2, bh = h - pad * 2;
  const s = Math.min(bw / src.width, bh / src.height);
  const dw = Math.max(1, Math.round(src.width * s));
  const dh = Math.max(1, Math.round(src.height * s));
  const { c, ctx } = makeCanvas(w, h);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(src, Math.round((w - dw) / 2), Math.round((h - dh) / 2), dw, dh);
  return c;
}

// Resolve all 24 sprite canvases + provenance + per-cut magenta audit.
export async function resolveSpriteSet() {
  const canvases = new Map();
  const origin = new Map();
  const aiReport = [];
  const missing = missingAiSheets();

  for (let k = 1; k <= 12; k++) {
    const defA = SPRITE_DEFS[(k - 1) * 2];
    const defB = SPRITE_DEFS[(k - 1) * 2 + 1];
    if (aiSheetExists(k)) {
      const img = await loadImage(sheetFile(k));
      const sheet = makeCanvas(img.width, img.height);
      sheet.ctx.drawImage(img, 0, 0);
      const keyed = keyMagenta(sheet.c);
      const [cutA, cutB, splitX] = splitPair(keyed.canvas);
      const pairs = [[defA, cutA], [defB, cutB]];
      for (const [def, cut] of pairs) {
        const out = fitContain(cut, def.w, def.h);
        canvases.set(def.id, out);
        origin.set(def.id, 'ai-cut');
        const dd = out.getContext('2d').getImageData(0, 0, def.w, def.h).data;
        let strict = 0;
        let visibleMagenta = 0;
        for (let i = 0; i < dd.length; i += 4) {
          if (dd[i + 3] > 24) {
            const R = dd[i], G = dd[i + 1], B = dd[i + 2];
            if (R > 205 && B > 205 && G < 72) strict++;
            if (R > 150 && B > 140 && G < 112 && R - G > 55 && B - G > 45) visibleMagenta++;
          }
        }
        aiReport.push({
          id: def.id, type: def.type, variant: def.variant,
          sheet: path.basename(sheetFile(k)), splitX,
          cut: [cut.width, cut.height], out: [def.w, def.h],
          strictMagentaPx: strict, visibleMagentaPx: visibleMagenta,
          despillPx: keyed.stats.castNeutralized || 0,
        });
      }
    } else {
      // Waiting for the author sheet — keep the prior procedural painter so the
      // assembled arena / viewer / ZIP stay complete and `build-lab` stays green.
      for (const def of [defA, defB]) {
        canvases.set(def.id, renderSprite(def));
        origin.set(def.id, 'procedural-fallback');
      }
    }
  }
  return { canvases, origin, aiReport, missing };
}

// Write sprite + lossless silhouette PNGs for the resolved set into public/lab.
export async function writeSpriteFiles(canvases) {
  const written = [];
  for (const def of SPRITE_DEFS) {
    const c = canvases.get(def.id);
    if (!c) continue;
    const sp = path.join(ROOT, 'public', 'lab', 'sprites', `${def.id}-${def.slug}.png`);
    const si = path.join(ROOT, 'public', 'lab', 'silhouettes', `${def.id}-${def.slug}.png`);
    fs.mkdirSync(path.dirname(sp), { recursive: true });
    fs.mkdirSync(path.dirname(si), { recursive: true });
    await fs.promises.writeFile(sp, Buffer.from(await c.encode('png')));
    const sil = renderSilhouette(c);
    await fs.promises.writeFile(si, Buffer.from(await sil.encode('png')));
    written.push(def.id);
  }
  return written;
}
