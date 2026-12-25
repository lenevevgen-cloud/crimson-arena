import { ClassMeta, CLASSES } from './meta';
import { CAMPFIRE_ANCHOR, MENU_SLOTS, arcGroundY } from './background';

export const PALETTE_SPEC = {
  outlineAndDarkest: '#1c1f2e',
  steelBlueBase: '#4a5b8c',
  steelBlueLight: '#6b7fb0',
  orangeBase: '#e2653f',
  orangeLight: '#f2a25c',
  cyanRim: '#9fd8f0',
  premiumGold: '#d4a437',
  arenaFloor: '#141018',
  forbiddenPureBlack: '#000000',
};

const BATTLE_INTRO = `Pixel-art game character sprite, single character, full body, right-facing side view, 64x64 pixel grid, crisp 1px dark outlines, clean readable silhouette even at small size. Dark sci-fi arena style matching a top-down twin-stick shooter, floor tone #141018. Limited palette, exactly: steel-blue base #4a5b8c / #6b7fb0, warm orange accents #e2653f / #f2a25c, cool cyan rim light #9fd8f0. NO pure black (#000000) — darkest tone is #1c1f2e. Transparent background (alpha), no background elements, no text, no watermark. Character centered, feet at bottom edge, consistent light direction (top-left) and pixel density across the whole set. Shading: 3–4 tone shading per surface (base, light, shadow, rim), visible texture details — panel lines, strap points, scratches, fabric weave — at least 12 named detail elements per sprite; list them in your answer. Silhouette must be unique by CONTOUR, not by color: distinct helmet/head shape, armor plating, weapon and stance — NOT a recolor of the same body. Silhouette must stay readable at 30 px.`;

const PREMIUM_BATTLE_PARA = `Premium skin (same character, elite tier): richer 4–5 tone shading, gold #d4a437 and black #1c1f2e trims, subtle glowing details (eyes, weapon energy, shoulder pads), ornaments and cape allowed if they stay inside the 64x64 grid and keep the silhouette readable. Same character — recognizable at a glance.`;

const BATTLE_NEG = `Negative: blurry, anti-aliased edges, photorealistic, 3D render, gradient background, text, logo, watermark, cropped limbs, multiple characters, pure black pixels.`;

const PORTRAIT_INTRO = `Pixel-art character portrait for a game menu, same character as the 64x64 battle sprite described below, SAME silhouette, colors and equipment, rendered larger and more detailed: 192x192 pixel grid, 1px dark outlines, 5–6 tone shading, rich texture (armor panel lines, cloth folds, scratches), warm campfire light from below-left, cool cyan rim light from top-right. Limited palette as in the battle sprite, NO pure black. Transparent background, no scenery, no text, no watermark, feet at bottom edge.`;

const PORTRAIT_NEG = `Negative: blurry, 3D render, photorealistic, background scenery, text, watermark, different pose or silhouette than the battle sprite, pure black pixels.`;

const BG_PROMPT = `Dark pixel-art background for a game menu, 960x640, 3/4 top-down view: burnt cracked ground in dark tones (#141018 to #2a2432), subtle scatter of small stones and debris, soft vignette toward edges, faint blue-grey atmosphere, warm ambient tint near the center-bottom where a campfire will be drawn by code later. An arc-shaped empty area around the center must stay visually calm (no details) — character sprites will be placed there. No characters, no fire, no structures, no text, no watermark, no pure black. Muted, moody, readable UI backdrop.`;

function numbered(names: string[]) {
  return names.map((n, i) => `${i + 1}) ${n}`).join('; ');
}

export function detailNames(meta: ClassMeta): string[] {
  return meta.details.map((d) => d.name);
}

export function battlePrompt(meta: ClassMeta, premium: boolean): string {
  const names = numbered(detailNames(meta));
  const parts: string[] = [];
  parts.push(BATTLE_INTRO);
  parts.push(`Character: ${meta.descriptionEn}`);
  if (premium) {
    parts.push(PREMIUM_BATTLE_PARA);
    parts.push(
      `Placement of premium ornaments (strictly inside the existing silhouette, exact same pose): ${numbered(meta.premiumExtras.map((p) => p.name))}.`
    );
  }
  parts.push(`14 named detail elements to depict and list in your answer: ${names}.`);
  parts.push(`Palette note: ${meta.paletteNoteEn}`);
  parts.push(BATTLE_NEG);
  return parts.join('\n\n');
}

export function portraitPrompt(meta: ClassMeta, premium: boolean): string {
  const charLine = premium
    ? `${meta.descriptionEn} Premium skin mark: this IS the elite premium skin of this exact character — add gold accents #d4a437 and subtle glow (#9fd8f0) on eyes, weapon energy details and shoulder pads, while keeping the SAME silhouette, pose and equipment as the 64x64 battle sprite.`
    : `${meta.descriptionEn} Base skin mark: standard steel-blue and warm-orange armor (no gold trim), identical to the base 64x64 battle sprite.`;
  const parts: string[] = [];
  parts.push(PORTRAIT_INTRO);
  parts.push(`Character: ${charLine}`);
  parts.push(
    `Critical reference lock — 64x64 battle sprite to match exactly: ${meta.enName} (${meta.weaponEn}), ${meta.contourRu}. Render in the exact same right-facing side pose, same outer contour, same full-body framing and same equipment as the battle sprite. Palette of the battle sprite: ${meta.paletteNoteEn} For 5–6 tone shading combine steel base #4a5b8c, steel light #6b7fb0, shadow/crevice #1c1f2e, warm campfire bounce #e2653f, hot campfire edge #f2a25c from below-left, and cool cyan rim #9fd8f0 from top-right (add #d4a437 gold ${premium ? '— premium skin!' : 'only if premium'}).`
  );
  parts.push(`14 named detail elements preserved from the battle sprite: ${numbered(detailNames(meta))}.`);
  if (premium) {
    parts.push(`Premium gold & glow placements (inside the silhouette): ${numbered(meta.premiumExtras.map((p) => p.name))}.`);
  }
  parts.push(PORTRAIT_NEG);
  return parts.join('\n\n');
}

export function backgroundPrompt(): string {
  return BG_PROMPT;
}

export function allPromptsMarkdown(): string {
  const lines: string[] = [];
  lines.push('# ASHFALL ARENA — Pixel-Art Asset Prompt Pack');
  lines.push('');
  lines.push(
    'Floor tone `#141018` · Outlines & darkest tone `#1c1f2e` (never `#000000`) · Palette: `#4a5b8c`, `#6b7fb0`, `#e2653f`, `#f2a25c`, `#9fd8f0` (+ `#d4a437` gold on premium skins only).'
  );
  lines.push('');
  lines.push('## Classes overview (placeholder {ОПИСАНИЕ КЛАССА} filled from scratch — repo had no predefined classes)');
  for (const m of CLASSES) {
    lines.push(`- **${m.name} / ${m.enName}** (\`${m.id}\`, ${m.roleEn}) — ${m.weaponRu}; contour: ${m.contourRu}.`);
  }
  lines.push('');
  for (const m of CLASSES) {
    lines.push('---');
    lines.push('');
    lines.push(`# ${m.name} — ${m.enName} (${m.code}, ${m.roleEn})`);
    lines.push('');
    lines.push('## 14 named detail elements (base battle sprite, present in premium & portraits too)');
    m.details.forEach((d, i) => lines.push(`${i + 1}. **${d.name}** — ${d.ru}`));
    lines.push('');
    lines.push('### Premium additions (gold #d4a437 + glow)');
    m.premiumExtras.forEach((p, i) => lines.push(`${i + 1}. ${p.name}`));
    lines.push('');
    lines.push(`## ${m.enName} — Battle Sprite 64x64 (Base)`);
    lines.push('```');
    lines.push(battlePrompt(m, false));
    lines.push('```');
    lines.push('');
    lines.push(`## ${m.enName} — Battle Sprite 64x64 (Premium)`);
    lines.push('```');
    lines.push(battlePrompt(m, true));
    lines.push('```');
    lines.push('');
    lines.push(`## ${m.enName} — Menu Portrait 192x192 (Base)`);
    lines.push('```');
    lines.push(portraitPrompt(m, false));
    lines.push('```');
    lines.push('');
    lines.push(`## ${m.enName} — Menu Portrait 192x192 (Premium)`);
    lines.push('```');
    lines.push(portraitPrompt(m, true));
    lines.push('```');
    lines.push('');
  }
  lines.push('---');
  lines.push('');
  lines.push('## Menu Background 960x640');
  lines.push('```');
  lines.push(backgroundPrompt());
  lines.push('```');
  lines.push('');
  lines.push('## Suggested placement in code (960x640 background coordinates)');
  lines.push(`- Campfire anchor (draw campfire in code): x=${CAMPFIRE_ANCHOR.x}, y=${CAMPFIRE_ANCHOR.y}`);
  lines.push(
    `- Calm arc ground line: x = 480 + 280*u, y = arcGroundY(u) = 340 - 48*(1 - u*u) for u in [-1, 1]. Calm area extends from (groundY - 76) to (groundY + 13).`
  );
  MENU_SLOTS.forEach((s, i) => lines.push(`- Slot ${i + 1} (feet position): x=${s.x}, y=${s.y}`));
  return lines.join('\n');
}

export function buildManifest(audits?: unknown) {
  return {
    title: 'Ashfall Arena — Sprite & Menu Asset Manifest',
    floorTone: PALETTE_SPEC.arenaFloor,
    palette: PALETTE_SPEC,
    specs: {
      battle: { size: [64, 64], outlines: '1px #1c1f2e', shading: '3–4 tones per surface', light: 'top-left + cool cyan rim', background: 'transparent alpha (0 or 255)' },
      premium: { size: [64, 64], additions: ['gold #d4a437 trims', 'glow #9fd8f0', 'black #1c1f2e trims'], silhouette: 'identical to base battle sprite' },
      portrait: { size: [192, 192], outlines: '1px #1c1f2e', shading: '5–6 tones', light: 'warm campfire below-left + cool cyan rim top-right', silhouette: 'same pose and outer contour as battle sprite' },
      background: { size: [960, 640], view: '3/4 top-down', tones: '#141018 to #2a2432', pureBlackPixels: 0, containsFire: false, containsCharacters: false },
    },
    layout: {
      campfireAnchor: CAMPFIRE_ANCHOR,
      characterFeetSlots: MENU_SLOTS,
      calmArcFormula: 'u = (x - 480) / 280; groundY(u) = 340 - 48 * (1 - u*u); calm zone for u in [-1.12, 1.12] is y in [groundY - 76, groundY + 13]',
      slotArcPoints: Array.from({ length: 25 }, (_, i) => {
        const u = -1 + (i / 24) * 2;
        return { x: Math.round(480 + 280 * u), y: Math.round(arcGroundY(u)) };
      }),
    },
    classes: CLASSES.map((m) => ({
      id: m.id,
      code: m.code,
      name: m.name,
      enName: m.enName,
      role: m.roleEn,
      weapon: m.weaponEn,
      description: m.descriptionEn,
      detailCount: m.details.length,
      details: m.details.map((d, i) => ({ n: i + 1, name: d.name, ru: d.ru, designPoint64: [d.x, d.y] })),
      premiumExtras: m.premiumExtras.map((p) => p.name),
    })),
    audits,
  };
}
