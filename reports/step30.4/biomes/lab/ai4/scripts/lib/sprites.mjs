// sprites.mjs — registry of the 24 lab sprites (12 types × 2 variants),
// high-resolution renderer, silhouette generator and hero token.
import { makeCanvas, SS, mulberry32, clamp } from './kit.mjs';
import {
  p01, p02, p03, p04, p05, p06, p07, p08, p09, p10, p11, p12,
} from './objects1.mjs';
import {
  p13, p14, p15, p16, p17, p18, p19, p20, p21, p22, p23, p24, heroPaint,
} from './objects2.mjs';

// id, type number, variant, file slug, Russian name, placed box (w,h), seed, painter
export const SPRITE_DEFS = [
  { id: 's01', type: 1, variant: 'a', slug: 'reservoir-broken-a', name: 'Разбитая колба-резервуар (рухнувший)', w: 158, h: 128, seed: 1101, paint: p01 },
  { id: 's02', type: 1, variant: 'b', slug: 'reservoir-broken-b', name: 'Треснувший резервуар на стойке', w: 120, h: 146, seed: 1102, paint: p02 },
  { id: 's03', type: 2, variant: 'a', slug: 'lab-table-a', name: 'Лабораторный стол с инструментами', w: 164, h: 112, seed: 2201, paint: p03 },
  { id: 's04', type: 2, variant: 'b', slug: 'lab-table-b', name: 'Повреждённый алхимический верстак', w: 142, h: 96, seed: 2202, paint: p04 },
  { id: 's05', type: 3, variant: 'a', slug: 'iron-cage-a', name: 'Железная клеть (квадратная)', w: 118, h: 118, seed: 3301, paint: p05 },
  { id: 's06', type: 3, variant: 'b', slug: 'iron-cage-b', name: 'Обрушенная круглая клеть с цепью', w: 138, h: 94, seed: 3302, paint: p06 },
  { id: 's07', type: 4, variant: 'a', slug: 'column-fragment-a', name: 'Обломок колонны (упавшая)', w: 168, h: 86, seed: 4401, paint: p07 },
  { id: 's08', type: 4, variant: 'b', slug: 'column-fragment-b', name: 'Стоящий обломок колонны', w: 104, h: 98, seed: 4402, paint: p08 },
  { id: 's09', type: 5, variant: 'a', slug: 'wooden-crate-a', name: 'Деревянный ящик (кованый)', w: 88, h: 82, seed: 5501, paint: p09 },
  { id: 's10', type: 5, variant: 'b', slug: 'wooden-crate-b', name: 'Разбитый ящик с бутылями', w: 96, h: 88, seed: 5502, paint: p10 },
  { id: 's11', type: 6, variant: 'a', slug: 'bottle-rack-a', name: 'Штатив с бутылями (стоячий)', w: 86, h: 100, seed: 6601, paint: p11 },
  { id: 's12', type: 6, variant: 'b', slug: 'bottle-rack-b', name: 'Опрокинутый стеллаж с бутылями', w: 132, h: 92, seed: 6602, paint: p12 },
  { id: 's13', type: 7, variant: 'a', slug: 'chains-hook-a', name: 'Груда цепей с крюком', w: 92, h: 88, seed: 7701, paint: p13 },
  { id: 's14', type: 7, variant: 'b', slug: 'chains-hook-b', name: 'Цепь с якорем и оковами', w: 92, h: 96, seed: 7702, paint: p14 },
  { id: 's15', type: 8, variant: 'a', slug: 'tripod-retort-fire-a', name: 'Тренога с ретортой над огнём', w: 100, h: 118, seed: 8801, paint: p15 },
  { id: 's16', type: 8, variant: 'b', slug: 'tripod-retort-fire-b', name: 'Погнутая тренога с дымящей ретортой', w: 120, h: 98, seed: 8802, paint: p16 },
  { id: 's17', type: 9, variant: 'a', slug: 'moss-stone-a', name: 'Каменный обломок со мхом', w: 84, h: 68, seed: 9901, paint: p17 },
  { id: 's18', type: 9, variant: 'b', slug: 'moss-stone-b', name: 'Груда камней с мхом и корнями', w: 64, h: 64, seed: 9902, paint: p18 },
  { id: 's19', type: 10, variant: 'a', slug: 'barrel-tub-a', name: 'Дубовая бочка с обручами', w: 66, h: 86, seed: 10101, paint: p19 },
  { id: 's20', type: 10, variant: 'b', slug: 'barrel-tub-b', name: 'Кадка с светящейся жижей', w: 102, h: 92, seed: 10202, paint: p20 },
  { id: 's21', type: 11, variant: 'a', slug: 'stand-lamp-a', name: 'Лампа на стойке с тёплым огнём', w: 60, h: 92, seed: 11101, paint: p21 },
  { id: 's22', type: 11, variant: 'b', slug: 'stand-lamp-b', name: 'Кованый фонарь на стойке', w: 74, h: 98, seed: 11202, paint: p22 },
  { id: 's23', type: 12, variant: 'a', slug: 'mechanism-stand-a', name: 'Стойка с механизмами и трубами', w: 124, h: 102, seed: 12101, paint: p23 },
  { id: 's24', type: 12, variant: 'b', slug: 'mechanism-stand-b', name: 'Настенный узел труб и вентилей', w: 138, h: 100, seed: 12202, paint: p24 },
];

export const TYPE_NAMES = {
  1: 'Разбитая колба-резервуар',
  2: 'Лабораторный стол',
  3: 'Железная клеть',
  4: 'Обломок колонны',
  5: 'Деревянный ящик',
  6: 'Штатив с бутылями',
  7: 'Цепи с крюком',
  8: 'Тренога с ретортой',
  9: 'Каменный обломок со мхом',
  10: 'Кадка/бочка',
  11: 'Лампа на стойке',
  12: 'Стойка с механизмами',
};

// Render one definition to its final w×h canvas (supersampled then downscaled).
export function renderSprite(def) {
  const big = makeCanvas(def.w * SS, def.h * SS);
  const ctx = big.ctx;
  ctx.scale(SS, SS);
  const rng = mulberry32(def.seed);
  def.paint(ctx, def.w, def.h, rng);
  const out = makeCanvas(def.w, def.h);
  out.ctx.imageSmoothingEnabled = true;
  out.ctx.imageSmoothingQuality = 'high';
  out.ctx.drawImage(big.c, 0, 0, def.w, def.h);
  // Painterly finish: alpha-weighted grain + gentle contrast so all 24 pieces
  // share the textured stone/rust manner instead of a clean vector finish.
  const img = out.ctx.getImageData(0, 0, def.w, def.h);
  const d = img.data;
  const rng2 = mulberry32((def.seed ^ 0x9e3779b9) >>> 0);
  for (let i = 0; i < d.length; i += 4) {
    const a = d[i + 3];
    if (a === 0) continue;
    const n = (rng2() - 0.5) * 13 * (a / 255);
    d[i] = clamp((d[i] - 128) * 1.05 + 128 + n);
    d[i + 1] = clamp((d[i + 1] - 128) * 1.05 + 128 + n);
    d[i + 2] = clamp((d[i + 2] - 128) * 1.05 + 128 + n);
  }
  out.ctx.putImageData(img, 0, 0);
  return out.c;
}

// Pure-black silhouette from the alpha channel (lossless PNG).
export function renderSilhouette(spriteCanvas) {
  const { w, h } = { w: spriteCanvas.width, h: spriteCanvas.height };
  const out = makeCanvas(w, h);
  const ctx = out.ctx;
  ctx.drawImage(spriteCanvas, 0, 0);
  ctx.globalCompositeOperation = 'source-in';
  ctx.fillStyle = '#000000';
  ctx.fillRect(0, 0, w, h);
  ctx.globalCompositeOperation = 'source-over';
  return out.c;
}

// Hero token at 2× resolution (136×136); displayed at 68 px.
export function renderHero(scale = 2) {
  const S = 68 * scale;
  const big = makeCanvas(S, S);
  const ctx = big.ctx;
  ctx.scale(scale, scale);
  heroPaint(ctx, 68, 68, mulberry32(424242));
  return big.c;
}
