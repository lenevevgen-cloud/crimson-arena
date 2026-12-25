import JSZip from 'jszip';
import type { PixelGrid } from '../art/engine';
import { renderCharacter, CLASS_IDS } from '../art/characters';
import { generateMenuBackground, MENU_BG_W, MENU_BG_H, MENU_SLOTS, CAMPFIRE_ANCHOR } from '../art/background';
import { allPromptsMarkdown, buildManifest } from '../art/prompts';
import { ClassId } from '../art/characters';

const gridCanvasCache = new WeakMap<PixelGrid, HTMLCanvasElement>();

export function gridToCanvas(g: PixelGrid): HTMLCanvasElement {
  const cached = gridCanvasCache.get(g);
  if (cached) return cached;
  const c = document.createElement('canvas');
  c.width = g.W;
  c.height = g.H;
  const ctx = c.getContext('2d')!;
  ctx.imageSmoothingEnabled = false;
  const img = ctx.createImageData(g.W, g.H);
  img.data.set(g.toRGBA());
  ctx.putImageData(img, 0, 0);
  gridCanvasCache.set(g, c);
  return c;
}

let bgCanvasCache: HTMLCanvasElement | null = null;
export function getBackgroundCanvas(): HTMLCanvasElement {
  if (bgCanvasCache) return bgCanvasCache;
  const c = document.createElement('canvas');
  c.width = MENU_BG_W;
  c.height = MENU_BG_H;
  const ctx = c.getContext('2d')!;
  const img = ctx.createImageData(MENU_BG_W, MENU_BG_H);
  img.data.set(generateMenuBackground());
  ctx.putImageData(img, 0, 0);
  bgCanvasCache = c;
  return c;
}

export function canvasToPngBlob(canvas: HTMLCanvasElement): Promise<Blob> {
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (blob) resolve(blob);
      else reject(new Error('Не удалось создать PNG blob'));
    }, 'image/png');
  });
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.rel = 'noopener';
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

export function downloadText(text: string, filename: string, mime = 'text/markdown;charset=utf-8') {
  downloadBlob(new Blob([text], { type: mime }), filename);
}

export async function copyText(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    // fallback below
  }
  try {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    ta.style.left = '-9999px';
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(ta);
    return ok;
  } catch {
    return false;
  }
}

export async function downloadSinglePng(classId: ClassId, premium: boolean, portrait: boolean) {
  const g = renderCharacter(classId, { premium, portrait });
  const blob = await canvasToPngBlob(gridToCanvas(g));
  const size = portrait ? '192x192' : '64x64';
  const kind = portrait ? 'portrait' : 'battle';
  downloadBlob(blob, `${kind}_${classId}_${premium ? 'premium' : 'base'}_${size}.png`);
}

export async function downloadBackgroundPng() {
  const blob = await canvasToPngBlob(getBackgroundCanvas());
  downloadBlob(blob, 'menu_background_960x640.png');
}

export async function buildFullZip(onProgress: (pct: number, stage: string) => void): Promise<void> {
  const zip = new JSZip();
  const audits: unknown[] = [];

  for (const id of CLASS_IDS) {
    for (const premium of [false, true]) {
      const b = renderCharacter(id, { premium, portrait: false });
      const p = renderCharacter(id, { premium, portrait: true });
      audits.push({ id, premium, battle: b.audit(premium), portrait: p.audit(premium) });

      const bb = await canvasToPngBlob(gridToCanvas(b));
      zip.file(`battle_64x64/${id}_${premium ? 'premium' : 'base'}_64x64.png`, bb);

      const pb = await canvasToPngBlob(gridToCanvas(p));
      zip.file(`portraits_192x192/${id}_${premium ? 'premium' : 'base'}_192x192.png`, pb);
    }
    onProgress(10 + (CLASS_IDS.indexOf(id) + 1) * 16, `Экспорт PNG: ${id}`);
  }

  const bgBlob = await canvasToPngBlob(getBackgroundCanvas());
  zip.file('background/menu_background_960x640.png', bgBlob);

  zip.file('prompts/prompts_all_filled.md', allPromptsMarkdown());
  zip.file('manifest.json', JSON.stringify(buildManifest(audits), null, 2));

  const slotLines = MENU_SLOTS.map((s, i) => `  - Slot ${i + 1}: feet at x=${s.x}, y=${s.y}`).join('\n');
  const readme = [
    '# ASHFALL ARENA — Pixel Art Pack',
    '',
    '## Contents',
    '- `battle_64x64/` — 8 PNGs (4 classes x base/premium), 64x64, transparent alpha, 1px #1c1f2e outlines, exact 6-color palette (premium adds #d4a437).',
    '- `portraits_192x192/` — 8 PNGs (4 classes x base/premium), 192x192, transparent alpha, 1px #1c1f2e outlines, 5–6 tone campfire/cyan-rim lighting, same pose/silhouette as battle sprites.',
    '- `background/menu_background_960x640.png` — pure 960x640 background (NO characters, NO fire, NO text, NO #000000 pixels).',
    '- `prompts/prompts_all_filled.md` — all prompts with filled class descriptions and named detail lists.',
    '- `manifest.json` — palette, specs, detail coordinates, calm arc formula and suggested placement slots.',
    '',
    '## Placement in game menu code (960x640 background)',
    `Campfire anchor (draw fire in code): (${CAMPFIRE_ANCHOR.x}, ${CAMPFIRE_ANCHOR.y}).`,
    'Character feet slots along calm arc:',
    slotLines,
    '',
    'Floor tone for sprite previews & arena: #141018. Never use #000000.',
  ].join('\n');
  zip.file('README.md', readme);

  const blob = await zip.generateAsync(
    { type: 'blob', compression: 'DEFLATE', compressionOptions: { level: 6 } },
    (meta) => onProgress(80 + meta.percent * 0.2, 'Упаковка ZIP-архива')
  );
  onProgress(100, 'Готово');
  downloadBlob(blob, 'ashfall_arena_pixel_art_pack.zip');
}
