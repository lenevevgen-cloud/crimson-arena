import { CORE, type CoreName, type RGB, type Theme, type DecorObject, mixRGB, hex, luminance, THEMES, type Mix, resolveMix } from '../data/project';

export interface Raster {
  width: number;
  height: number;
  data: Uint8ClampedArray;
}

export interface ColorInfo { hex: string; rgb: RGB; mix: Mix }
export interface ColorCount extends ColorInfo { count: number }
export interface ImageAudit {
  width: number;
  height: number;
  counts: ColorCount[];
  transparent: number;
  offPalette: number;
  blackPixels: number;
  goldPixels: number;
  brightPixels: number;
  checksum: string;
  oneLine: string;
}

export function raster(width: number, height: number, color?: string): Raster {
  const image = { width, height, data: new Uint8ClampedArray(width * height * 4) };
  if (color) fill(image, color);
  return image;
}

export function pixel(image: Raster, x: number, y: number, color: string): void {
  x = Math.round(x); y = Math.round(y);
  if (x < 0 || y < 0 || x >= image.width || y >= image.height) return;
  const i = (y * image.width + x) * 4;
  const n = parseInt(color.replace('#', ''), 16);
  image.data[i] = (n >> 16) & 255;
  image.data[i + 1] = (n >> 8) & 255;
  image.data[i + 2] = n & 255;
  image.data[i + 3] = 255;
}

export function fill(image: Raster, color: string): void {
  const n = parseInt(color.replace('#', ''), 16);
  for (let i = 0; i < image.data.length; i += 4) {
    image.data[i] = (n >> 16) & 255;
    image.data[i + 1] = (n >> 8) & 255;
    image.data[i + 2] = n & 255;
    image.data[i + 3] = 255;
  }
}

export function rect(image: Raster, x: number, y: number, w: number, h: number, color: string): void {
  for (let yy = Math.max(0, Math.round(y)); yy < Math.min(image.height, Math.round(y + h)); yy++) {
    for (let xx = Math.max(0, Math.round(x)); xx < Math.min(image.width, Math.round(x + w)); xx++) pixel(image, xx, yy, color);
  }
}

export function line(image: Raster, x0: number, y0: number, x1: number, y1: number, color: string, thickness = 1): void {
  x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
  const dx = Math.abs(x1 - x0), sx = x0 < x1 ? 1 : -1;
  const dy = -Math.abs(y1 - y0), sy = y0 < y1 ? 1 : -1;
  let err = dx + dy;
  for (let steps = 0; steps < 3000; steps++) {
    rect(image, x0, y0, thickness, thickness, color);
    if (x0 === x1 && y0 === y1) break;
    const e2 = 2 * err;
    if (e2 >= dy) { err += dy; x0 += sx; }
    if (e2 <= dx) { err += dx; y0 += sy; }
  }
}

export function outline(image: Raster, x: number, y: number, w: number, h: number, color: string): void {
  line(image, x, y, x + w - 1, y, color);
  line(image, x, y + h - 1, x + w - 1, y + h - 1, color);
  line(image, x, y, x, y + h - 1, color);
  line(image, x + w - 1, y, x + w - 1, y + h - 1, color);
}

export function polygon(image: Raster, points: readonly (readonly [number, number])[], color: string): void {
  const minY = Math.floor(Math.min(...points.map(p => p[1])));
  const maxY = Math.ceil(Math.max(...points.map(p => p[1])));
  for (let y = minY; y <= maxY; y++) {
    const intersections: number[] = [];
    for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
      const a = points[i], b = points[j];
      if ((a[1] <= y && b[1] > y) || (b[1] <= y && a[1] > y)) {
        intersections.push(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]));
      }
    }
    intersections.sort((a, b) => a - b);
    for (let i = 0; i + 1 < intersections.length; i += 2) {
      rect(image, Math.ceil(intersections[i]), y, Math.floor(intersections[i + 1]) - Math.ceil(intersections[i]) + 1, 1, color);
    }
  }
}

export function ellipse(image: Raster, x: number, y: number, w: number, h: number, color: string, hollow = false): void {
  const cx = x + (w - 1) / 2, cy = y + (h - 1) / 2, rx = Math.max(1, w / 2), ry = Math.max(1, h / 2);
  for (let yy = Math.max(0, y); yy < Math.min(image.height, y + h); yy++) {
    for (let xx = Math.max(0, x); xx < Math.min(image.width, x + w); xx++) {
      const d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2;
      if ((hollow && d >= 0.62 && d <= 1) || (!hollow && d <= 1)) pixel(image, xx, yy, color);
    }
  }
}

export function blit(target: Raster, source: Raster, x: number, y: number, scale = 1, clip?: { x: number; y: number; w: number; h: number }): void {
  for (let sy = 0; sy < source.height; sy++) for (let sx = 0; sx < source.width; sx++) {
    const si = (sy * source.width + sx) * 4;
    if (source.data[si + 3] === 0) continue;
    for (let dy = 0; dy < scale; dy++) for (let dx = 0; dx < scale; dx++) {
      const tx = x + sx * scale + dx, ty = y + sy * scale + dy;
      if (clip && (tx < clip.x || ty < clip.y || tx >= clip.x + clip.w || ty >= clip.y + clip.h)) continue;
      if (tx < 0 || ty < 0 || tx >= target.width || ty >= target.height) continue;
      const ti = (ty * target.width + tx) * 4;
      target.data[ti] = source.data[si]; target.data[ti + 1] = source.data[si + 1]; target.data[ti + 2] = source.data[si + 2]; target.data[ti + 3] = 255;
    }
  }
}

export function hashString(text: string): number {
  let hash = 2166136261;
  for (let i = 0; i < text.length; i++) hash = Math.imul(hash ^ text.charCodeAt(i), 16777619);
  return hash >>> 0;
}

export function random(seed: number): () => number {
  let state = seed || 1;
  return () => {
    state ^= state << 13; state ^= state >>> 17; state ^= state << 5;
    return (state >>> 0) / 4294967296;
  };
}

const colorRegistry = new Map<string, ColorInfo>();
export const INK: Record<CoreName, string> = Object.fromEntries(Object.entries(CORE).map(([key, rgb]) => [key, hex(rgb)])) as Record<CoreName, string>;
for (const key of Object.keys(CORE) as CoreName[]) colorRegistry.set(INK[key], { hex: INK[key], rgb: CORE[key], mix: { a: key, b: key, t: 0 } });

export function blend(a: CoreName, b: CoreName, t: number): string {
  const mix: Mix = { a, b, t };
  const rgb = resolveMix(mix), value = hex(rgb);
  if (!colorRegistry.has(value)) colorRegistry.set(value, { hex: value, rgb, mix });
  return value;
}

// Each generated colour is explicitly one linear mix of TWO core colours.
// The finite, auditable set is core + every pair at integer percentages.
const allowedColors = new Set<string>();
for (let a = 0; a < 7; a++) for (let b = a; b < 7; b++) for (let n = 0; n <= 100; n++) {
  allowedColors.add(hex(mixRGB(CORE[Object.keys(CORE)[a] as CoreName], CORE[Object.keys(CORE)[b] as CoreName], n / 100)));
}

function nearestToneWithCore(target: RGB, minL: number, maxL: number, names: CoreName[]): string {
  let best: ColorInfo | undefined, score = Infinity;
  for (let a = 0; a < names.length; a++) for (let b = a; b < names.length; b++) for (let n = 0; n <= 100; n++) {
    const rgb = mixRGB(CORE[names[a]], CORE[names[b]], n / 100);
    const l = luminance(rgb);
    if (l < minL || l > maxL) continue;
    const distance = (rgb[0] - target[0]) ** 2 + (rgb[1] - target[1]) ** 2 + (rgb[2] - target[2]) ** 2;
    if (distance < score) {
      score = distance;
      best = { hex: hex(rgb), rgb, mix: { a: names[a], b: names[b], t: n / 100 } };
    }
  }
  if (!best) throw new Error('No palette mix inside luminance range');
  colorRegistry.set(best.hex, best);
  return best.hex;
}

export function nearestTone(target: RGB, minL = 0, maxL = 255): string {
  return nearestToneWithCore(target, minL, maxL, (Object.keys(CORE) as CoreName[]).filter(name => name !== 'gold'));
}

export function nearestNeutralTone(target: RGB, minL = 0, maxL = 255): string {
  return nearestToneWithCore(target, minL, maxL, ['darkest', 'steel', 'steelLight']);
}

export interface ThemePalette {
  floor: string; seam: string; floorLight: string; floorDark: string; ash: string;
  prop: string; propLight: string; propShadow: string; propAccent: string;
  obstacle: string; obstacleLight: string; obstacleShadow: string; obstacleDetail: string;
  wall: string; wallLight: string; wallShadow: string; panel: string; label: string;
}

export function themePalette(theme: Theme): ThemePalette {
  const base = resolveMix(theme.floorMix), l = luminance(base);
  const targetPlaneL = Math.min(l + 30, 117);
  const top = nearestNeutralTone([75, 87, 123], Math.max(l + 25, targetPlaneL - 2), Math.min(l + 38, 117, targetPlaneL + 2));
  const topRGB = hexToRGB(top), topL = luminance(topRGB);
  const obstacleLight = nearestNeutralTone(topRGB.map(v => v + 17) as unknown as RGB, topL + 8, Math.min(125, topL + 12));
  const obstacleShadow = nearestNeutralTone(topRGB.map(v => v - 15) as unknown as RGB, l + 10, topL - 4);
  const prop = nearestTone(base.map((v, i) => v + [17, 20, 24][i]) as unknown as RGB, l + 14, l + 23);
  return {
    floor: hex(base),
    seam: nearestTone(base.map(v => v - 14) as unknown as RGB, l - 10, l - 8),
    floorLight: nearestTone(base.map((v, i) => v + [14, 15, 18][i]) as unknown as RGB, l + 6, l + 9),
    floorDark: nearestTone(base.map(v => v - 15) as unknown as RGB, l - 9, l - 7),
    ash: nearestTone(base.map((v, i) => v + [5, 6, 9][i]) as unknown as RGB, l + 4, l + 8),
    prop,
    propLight: nearestTone(hexToRGB(prop).map(v => v + 16) as unknown as RGB, l + 20, l + 29),
    propShadow: nearestTone(hexToRGB(prop).map(v => v - 9) as unknown as RGB, l + 4, l + 15),
    propAccent: nearestTone(base.map(v => v + 6) as unknown as RGB, l + 2, l + 8),
    obstacle: top,
    obstacleLight,
    obstacleShadow,
    obstacleDetail: nearestNeutralTone(topRGB.map(v => v - 5) as unknown as RGB, l + 20, topL + 2),
    wall: blend('steel', 'darkest', 0.38),
    wallLight: blend('steelLight', 'darkest', 0.44),
    wallShadow: blend('darkest', 'steel', 0.14),
    panel: blend('darkest', 'steel', 0.12),
    label: blend('steelLight', 'steel', 0.62),
  };
}

export function hexToRGB(value: string): RGB {
  const n = parseInt(value.replace('#', ''), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

const glyphs: Record<string, string> = {
  A:'01110/10001/10001/11111/10001/10001/10001', B:'11110/10001/10001/11110/10001/10001/11110',
  C:'01111/10000/10000/10000/10000/10000/01111', D:'11110/10001/10001/10001/10001/10001/11110',
  E:'11111/10000/10000/11110/10000/10000/11111', F:'11111/10000/10000/11110/10000/10000/10000',
  G:'01111/10000/10000/10111/10001/10001/01111', H:'10001/10001/10001/11111/10001/10001/10001',
  I:'11111/00100/00100/00100/00100/00100/11111', J:'00111/00010/00010/00010/10010/10010/01100',
  K:'10001/10010/10100/11000/10100/10010/10001', L:'10000/10000/10000/10000/10000/10000/11111',
  M:'10001/11011/10101/10101/10001/10001/10001', N:'10001/11001/11001/10101/10011/10011/10001',
  O:'01110/10001/10001/10001/10001/10001/01110', P:'11110/10001/10001/11110/10000/10000/10000',
  Q:'01110/10001/10001/10001/10101/10010/01101', R:'11110/10001/10001/11110/10100/10010/10001',
  S:'01111/10000/10000/01110/00001/00001/11110', T:'11111/00100/00100/00100/00100/00100/00100',
  U:'10001/10001/10001/10001/10001/10001/01110', V:'10001/10001/10001/10001/10001/01010/00100',
  W:'10001/10001/10001/10101/10101/11011/10001', X:'10001/10001/01010/00100/01010/10001/10001',
  Y:'10001/10001/01010/00100/00100/00100/00100', Z:'11111/00001/00010/00100/01000/10000/11111',
  '0':'01110/10001/10011/10101/11001/10001/01110', '1':'00100/01100/00100/00100/00100/00100/01110',
  '2':'01110/10001/00001/00010/00100/01000/11111', '3':'11110/00001/00001/01110/00001/00001/11110',
  '4':'00010/00110/01010/10010/11111/00010/00010', '5':'11111/10000/10000/11110/00001/00001/11110',
  '6':'01110/10000/10000/11110/10001/10001/01110', '7':'11111/00001/00010/00100/01000/01000/01000',
  '8':'01110/10001/10001/01110/10001/10001/01110', '9':'01110/10001/10001/01111/00001/00001/01110',
  '/':'00001/00001/00010/00100/01000/10000/10000', ':':'00000/00100/00100/00000/00100/00100/00000',
  '.':'00000/00000/00000/00000/00000/00100/00100', '-':'00000/00000/00000/11111/00000/00000/00000',
  '+':'00000/00100/00100/11111/00100/00100/00000', '×':'00000/10001/01010/00100/01010/10001/00000',
  '(':'00010/00100/01000/01000/01000/00100/00010', ')':'01000/00100/00010/00010/00010/00100/01000',
  '[':'01110/01000/01000/01000/01000/01000/01110', ']':'01110/00010/00010/00010/00010/00010/01110',
  '#':'01010/11111/01010/01010/11111/01010/00000', ' ':'00000/00000/00000/00000/00000/00000/00000',
  'А':'01110/10001/10001/11111/10001/10001/10001', 'Б':'11111/10000/10000/11110/10001/10001/11110',
  'В':'11110/10001/10001/11110/10001/10001/11110', 'Г':'11111/10000/10000/10000/10000/10000/10000',
  'Д':'00110/01010/01010/01010/10010/11111/10001', 'Е':'11111/10000/10000/11110/10000/10000/11111',
  'Ж':'10101/10101/01110/00100/01110/10101/10101', 'З':'11110/00001/00001/01110/00001/00001/11110',
  'И':'10001/10011/10011/10101/11001/11001/10001', 'Й':'01010/00100/10011/10101/11101/11011/10001',
  'К':'10001/10010/10100/11000/10100/10010/10001', 'Л':'00111/01001/01001/01001/01001/01001/10001',
  'М':'10001/11011/10101/10101/10001/10001/10001', 'Н':'10001/10001/10001/11111/10001/10001/10001',
  'О':'01110/10001/10001/10001/10001/10001/01110', 'П':'11111/10001/10001/10001/10001/10001/10001',
  'Р':'11110/10001/10001/11110/10000/10000/10000', 'С':'01111/10000/10000/10000/10000/10000/01111',
  'Т':'11111/00100/00100/00100/00100/00100/00100', 'У':'10001/10001/01010/00110/00001/00001/11110',
  'Ф':'00100/01110/10101/10101/01110/00100/00100', 'Х':'10001/10001/01010/00100/01010/10001/10001',
  'Ц':'10010/10010/10010/10010/10010/11111/00001', 'Ч':'10001/10001/10001/01111/00001/00001/00001',
  'Ш':'10101/10101/10101/10101/10101/10101/11111', 'Щ':'10101/10101/10101/10101/10101/11111/00001',
  'Ъ':'11000/01000/01000/01110/01001/01001/01110', 'Ы':'10001/10001/11101/10101/11101/10001/10001',
  'Ь':'10000/10000/10000/11110/10001/10001/11110', 'Э':'11110/00001/00001/01111/00001/00001/11110',
  'Ю':'10010/10101/10101/11101/10101/10101/10010', 'Я':'01111/10001/10001/01111/00101/01001/10001',
};

export function text(image: Raster, value: string, x: number, y: number, color: string, scale = 1): void {
  const chars = value.toLocaleUpperCase('ru-RU').replace(/Ё/g, 'Е').split('');
  chars.forEach((char, index) => {
    const glyph = glyphs[char] || glyphs[' '];
    glyph.split('/').forEach((row, yy) => row.split('').forEach((bit, xx) => {
      if (bit === '1') rect(image, x + (index * 6 + xx) * scale, y + yy * scale, scale, scale, color);
    }));
  });
}

function edgeBox(image: Raster, x: number, y: number, w: number, h: number, base: string, light: string, shadow: string, edge = INK.darkest): void {
  rect(image, x, y, w, h, edge);
  rect(image, x + 1, y + 1, w - 2, h - 2, base);
  line(image, x + 1, y + 1, x + w - 2, y + 1, light);
  line(image, x + 1, y + 1, x + 1, y + h - 2, light);
  line(image, x + 2, y + h - 2, x + w - 2, y + h - 2, shadow);
  line(image, x + w - 2, y + 2, x + w - 2, y + h - 2, shadow);
}

export function decorLuminanceFloor(theme: Theme): number { return luminance(resolveMix(theme.floorMix)); }

export function objectImage(theme: Theme, object: DecorObject, seed: number, options: { silhouette?: boolean; quiet?: boolean } = {}): Raster {
  const p = themePalette(theme), img = raster(object.w, object.h);
  const x = 1, y = 1, w = object.w - 2, h = object.h - 2;
  const base = options.silhouette ? INK.steelLight : p.prop;
  const light = options.silhouette ? INK.steelLight : p.propLight;
  const shadow = options.silhouette ? INK.steelLight : p.propShadow;
  const edge = options.silhouette ? INK.steelLight : INK.darkest;
  const decal = options.silhouette ? INK.steelLight : p.floorDark;
  const dl = options.silhouette ? INK.steelLight : p.floorLight;
  const rng = random(seed);
  const quiet = options.quiet || theme.accent === 'none';
  const orange = quiet ? p.propShadow : INK.orange;
  const orangeLight = quiet ? p.propLight : INK.orangeLight;
  const cyan = quiet ? p.propShadow : INK.cyan;
  const tone = (a: CoreName, b: CoreName, t: number) => options.silhouette ? INK.steelLight : blend(a, b, t);

  if (options.silhouette) {
    // Identical geometry, one flat fill; details do not change the outline.
    switch (object.id) {
      case 'sacks': ellipse(img, 0, 2, 14, 13, base); ellipse(img, 10, 0, 14, 15, base); break;
      case 'net': polygon(img, [[1,2],[22,0],[23,15],[19,15],[19,19],[14,17],[10,20],[6,17],[1,18]], base); break;
      case 'funnel': ellipse(img, 0, 1, 24, 18, base); break;
      case 'barrier': polygon(img, [[1,4],[25,1],[29,6],[31,14],[0,15]], base); break;
      case 'planks': polygon(img, [[0,2],[37,0],[39,19],[34,23],[0,22]], base); break;
      case 'stacks': rect(img, 1, 15, 22, 16, base); rect(img, 3, 1, 18, 23, base); break;
      case 'barrel': ellipse(img, 0, 1, 24, 14, base); break;
      case 'splinters': line(img, 1,10,11,3,base,2); line(img, 8,10,18,1,base,2); line(img, 14,11,19,7,base,2); break;
      case 'panels': edgeBox(img, 1,3,30,20,base,light,shadow,edge); break;
      case 'cablebox': rect(img, 0,2,32,8,base); rect(img, 3,0,3,12,base); rect(img, 26,0,3,12,base); break;
      case 'grate': edgeBox(img, 1,1,22,18,base,light,shadow,edge); break;
      case 'frost': polygon(img, [[0,10],[5,8],[8,2],[12,5],[17,0],[18,8],[23,10],[23,13],[0,15]], base); break;
      case 'stains': ellipse(img,0,1,32,22,base); break;
      case 'fence': rect(img,0,3,32,2,base); for (let i=1;i<32;i+=8) rect(img,i,0,2,8,base); break;
      case 'bush': line(img,11,23,11,9,base,3); line(img,11,13,3,3,base,3); line(img,11,12,20,2,base,3); line(img,9,9,15,4,base,2); break;
      case 'rubble': polygon(img,[[0,12],[5,3],[11,2],[15,10],[13,15],[1,15]],base); polygon(img,[[13,11],[19,0],[23,3],[23,15],[15,15]],base); break;
      case 'brazier': polygon(img,[[7,3],[24,3],[30,11],[26,22],[23,23],[23,31],[19,31],[19,23],[12,23],[12,31],[8,31],[8,22],[1,12]],base); break;
      case 'coalring': ellipse(img,0,0,48,48,base,true); break;
      case 'stele': polygon(img,[[4,5],[8,0],[17,0],[19,8],[18,31],[1,31],[2,14]],base); break;
      case 'crack': line(img,0,3,13,7,base,2); line(img,12,6,23,3,base,2); line(img,22,3,31,10,base,2); break;
      case 'labcables': line(img,1,3,10,3,base,2); line(img,10,3,15,12,base,2); line(img,15,12,29,12,base,2); line(img,14,4,21,4,base,2); line(img,21,4,28,1,base,2); break;
      case 'dust': polygon(img,[[1,8],[5,3],[13,1],[15,6],[25,4],[31,13],[27,21],[16,23],[9,18],[2,20]],base); break;
      case 'cooler': polygon(img,[[3,0],[24,0],[27,4],[27,20],[23,23],[0,23],[0,3]],base); break;
      case 'marker': rect(img,0,0,16,2,base); rect(img,0,0,2,8,base); rect(img,14,0,2,8,base); break;
      case 'bollard': rect(img,1,11,22,5,base); rect(img,4,0,5,13,base); rect(img,15,0,5,13,base); break;
      case 'seams': for(let i=0;i<3;i++) rect(img,0,i*4+1,32,1,base); break;
      case 'wetdeck': edgeBox(img,1,1,30,22,base,light,shadow,edge); break;
      case 'rope': ellipse(img,0,1,22,14,base,true); ellipse(img,4,4,15,9,base,true); line(img,21,10,23,15,base); break;
      case 'dune': polygon(img,[[0,19],[6,13],[12,7],[22,2],[29,4],[34,12],[39,20],[39,23],[0,23]],base); break;
      case 'trunk': line(img,10,31,13,15,base,4); line(img,13,16,8,2,base,3); line(img,12,19,20,7,base,2); break;
      case 'stones': polygon(img,[[0,13],[3,6],[8,2],[13,5],[15,13],[11,15],[0,15]],base); polygon(img,[[13,12],[19,0],[23,5],[23,15],[14,15]],base); break;
      case 'sanddrift': polygon(img,[[0,13],[7,7],[17,1],[25,4],[31,14],[31,15],[0,15]],base); break;
      case 'runes': for(let i=0;i<4;i++){const xx=(i%2)*15, yy=Math.floor(i/2)*12;line(img,xx+4,yy+1,xx+4,yy+8,base);line(img,xx,yy+3,xx+8,yy+3,base);line(img,xx+1,yy+7,xx+7,yy+1,base);} break;
      case 'blocks': edgeBox(img,0,1,21,14,base,light,shadow,edge); edgeBox(img,15,3,17,12,base,light,shadow,edge); break;
      case 'niche': polygon(img,[[2,31],[2,7],[6,1],[18,0],[22,6],[22,31]],base); break;
      case 'tomb': polygon(img,[[3,3],[28,1],[31,8],[29,18],[1,19],[0,10]],base); break;
      case 'banners': polygon(img,[[1,1],[14,1],[14,29],[10,26],[7,31],[3,26],[1,28]],base); break;
      case 'standard': line(img,1,2,23,15,base,2); polygon(img,[[4,3],[16,7],[14,15],[9,13],[6,16]],base); break;
      case 'carpet': polygon(img,[[0,2],[22,0],[21,5],[23,9],[20,15],[0,15]],base); break;
      case 'regalia': ellipse(img,0,0,64,64,base,true); break;
      default: edgeBox(img,x,y,w,h,base,light,shadow,edge);
    }
    return img;
  }

  switch (object.id) {
    case 'sacks':
      ellipse(img, 0, 3, 14, 12, edge); ellipse(img, 1, 3, 12, 10, base);
      ellipse(img, 10, 1, 13, 13, edge); ellipse(img, 11, 1, 11, 11, light);
      line(img, 4,5,10,5,light); line(img,14,3,20,3,light); line(img,16,5,19,5,shadow);
      pixel(img,6,1,shadow); pixel(img,18,0,base); line(img,5,13,11,13,shadow); break;
    case 'net':
      polygon(img,[[1,2],[22,0],[23,15],[19,15],[19,19],[14,17],[10,20],[6,17],[1,18]],edge);
      polygon(img,[[2,3],[21,1],[21,14],[18,14],[18,17],[13,15],[10,18],[6,15],[2,16]],decal);
      for(let xx=4;xx<23;xx+=5) line(img,xx,3,xx,14,dl);
      for(let yy=5;yy<17;yy+=5) line(img,2,yy,21,yy,dl);
      line(img,3,3,20,1,light); pixel(img,0,3,base); pixel(img,23,1,base); break;
    case 'funnel':
      ellipse(img,0,1,24,18,decal); ellipse(img,3,3,18,14,dl); ellipse(img,5,5,14,10,p.floorDark);
      ellipse(img,8,7,8,6,INK.darkest); line(img,2,15,8,18,p.floorLight); line(img,14,18,21,15,p.floorLight);
      pixel(img,11,11,orange); pixel(img,13,12,orange); pixel(img,12,11,orangeLight); pixel(img,10,13,orange);
      for(let i=0;i<8;i++) pixel(img,Math.floor(rng()*23),Math.floor(rng()*18),rng()>.5?p.ash:p.floorDark); break;
    case 'barrier':
      polygon(img,[[1,4],[25,1],[29,6],[31,14],[0,15]],edge);
      polygon(img,[[2,4],[24,2],[27,7],[29,13],[2,13]],base);
      line(img,3,4,23,2,light,2); line(img,3,6,3,12,shadow); line(img,6,12,27,11,shadow);
      polygon(img,[[24,2],[28,6],[23,7]],shadow); line(img,7,4,9,7,light); break;
    case 'planks':
      for(let yy=1;yy<h;yy+=8) edgeBox(img,x,yy,w,Math.min(7,h-yy),base,light,shadow);
      for(let i=0;i<5;i++){const yy=2+i*4;line(img,4,yy,14,yy,shadow);line(img,23,yy+1,35,yy+1,p.floorDark);}
      line(img,16,2,16,6,edge);line(img,27,10,27,14,edge);break;
    case 'stacks':
      edgeBox(img,1,16,22,15,base,light,shadow); edgeBox(img,3,2,18,21,base,light,shadow);
      line(img,4,10,20,10,shadow);line(img,5,4,5,20,light);line(img,18,4,18,20,shadow);
      line(img,5,13,19,13,shadow);line(img,4,25,22,25,shadow);rect(img,8,6,7,2,p.floorLight);break;
    case 'barrel':
      ellipse(img,0,1,24,14,edge);ellipse(img,1,2,22,12,base);ellipse(img,1,2,8,12,light);
      line(img,8,2,8,13,shadow);line(img,17,2,17,13,light);line(img,5,4,20,4,light);
      ellipse(img,1,3,6,10,shadow);line(img,3,6,5,6,p.floorLight);line(img,5,12,20,12,shadow);break;
    case 'splinters':
      line(img,1,10,10,2,edge,2);line(img,1,9,10,2,light);
      line(img,7,10,18,0,edge,2);line(img,8,9,17,1,base);
      line(img,13,11,19,6,shadow);pixel(img,3,3,dl);pixel(img,17,10,decal);break;
    case 'panels':
      edgeBox(img,1,3,30,20,base,light,shadow);
      for(let xx=3;xx<28;xx+=9){edgeBox(img,xx,5,7,15,shadow,light,edge);rect(img,xx+2,8,2,1,p.propAccent);}
      pixel(img,25,7,cyan);pixel(img,25,11,cyan);pixel(img,25,15,cyan);
      line(img,3,21,28,21,shadow);break;
    case 'cablebox':
      edgeBox(img,0,3,32,7,base,light,shadow);
      for(let xx=4;xx<30;xx+=5)line(img,xx,4,xx,8,shadow);
      rect(img,3,0,3,3,edge);rect(img,26,0,3,3,edge);pixel(img,29,5,quiet?shadow:INK.cyan);break;
    case 'grate':
      edgeBox(img,1,1,22,18,decal,dl,p.floorDark);
      for(let yy=4;yy<18;yy+=4){line(img,4,yy,20,yy,INK.darkest);line(img,4,yy+1,20,yy+1,p.floorLight);}
      pixel(img,3,3,light);pixel(img,20,17,shadow);break;
    case 'frost':
      for(let yy=3;yy<15;yy++)for(let xx=0;xx<24;xx++)if(rng()>(yy<8?.66:.4))pixel(img,xx,yy,rng()>.5?p.ash:p.floorLight);break;
    case 'stains':
      ellipse(img,0,1,32,22,decal);ellipse(img,4,3,23,18,dl);ellipse(img,8,6,16,11,decal);
      for(let i=0;i<22;i++)pixel(img,Math.floor(rng()*32),Math.floor(rng()*23),rng()>.5?p.floorLight:p.floorDark);break;
    case 'fence':
      line(img,0,4,31,4,shadow,2);line(img,0,3,31,3,light);
      for(let xx=1;xx<31;xx+=8){line(img,xx,0,xx,7,edge);line(img,xx+1,0,xx+1,6,base);pixel(img,xx,1,light);}break;
    case 'bush':
      line(img,11,23,11,9,edge,3);line(img,10,22,10,10,base);
      line(img,11,13,3,3,edge,3);line(img,10,12,2,2,base);
      line(img,11,12,20,2,edge,3);line(img,12,11,21,1,base);
      line(img,10,8,16,4,shadow,2);line(img,8,10,4,7,base);line(img,11,18,6,15,shadow);break;
    case 'rubble':
      polygon(img,[[0,12],[5,3],[11,2],[15,10],[13,15],[1,15]],edge);
      polygon(img,[[2,11],[6,4],[10,3],[12,10],[11,13],[2,13]],base);
      polygon(img,[[13,11],[19,0],[23,3],[23,15],[15,15]],shadow);
      line(img,16,10,19,2,light);line(img,4,5,9,4,light);line(img,3,13,11,13,shadow);break;
    case 'brazier':
      rect(img,6,22,4,9,edge);rect(img,22,22,4,9,edge);rect(img,7,22,2,7,base);rect(img,23,22,2,7,shadow);
      polygon(img,[[6,4],[25,4],[30,11],[26,23],[5,23],[1,12]],edge);
      polygon(img,[[7,5],[24,5],[28,11],[25,21],[6,21],[3,12]],base);
      polygon(img,[[7,6],[23,6],[26,11],[22,17],[9,17],[5,11]],INK.darkest);
      line(img,7,4,24,4,light);line(img,3,12,6,20,light);line(img,7,22,25,22,shadow);
      for(let i=0;i<13;i++){const xx=8+Math.floor(rng()*15),yy=8+Math.floor(rng()*8);rect(img,xx,yy,2,2,rng()>.68?orangeLight:orange);}
      line(img,11,11,17,11,orange);break;
    case 'coalring':
      for(let i=0;i<42;i++){const angle=i/42*Math.PI*2;const xx=Math.round(23+Math.cos(angle)*21),yy=Math.round(23+Math.sin(angle)*21);if(i<3||i>38)continue;rect(img,xx,yy,2,2,decal);if(i%3===0)pixel(img,xx+1,yy,orange);if(i%7===0)pixel(img,xx,yy,orangeLight);}break;
    case 'stele':
      polygon(img,[[4,5],[8,0],[17,0],[19,8],[18,31],[1,31],[2,14]],edge);
      polygon(img,[[5,6],[9,1],[16,1],[17,8],[16,29],[3,29],[4,14]],base);
      line(img,5,6,9,2,light);line(img,5,7,4,26,light);line(img,16,8,15,29,shadow);
      line(img,11,8,13,13,shadow);line(img,13,13,10,18,shadow);line(img,6,25,13,25,p.floorDark);break;
    case 'crack':
      line(img,0,3,13,7,decal);line(img,13,7,23,3,decal);line(img,23,3,31,10,decal);
      line(img,13,7,16,10,dl);line(img,5,3,12,5,dl);break;
    case 'labcables':
      line(img,1,3,10,3,shadow,2);line(img,10,3,15,12,shadow,2);line(img,15,12,29,12,shadow,2);
      line(img,1,2,9,2,light);line(img,10,3,14,11,light);line(img,16,11,28,11,light);
      line(img,14,4,21,4,shadow,2);line(img,21,4,28,1,shadow,2);
      for(const [xx,yy] of [[1,3],[15,12],[29,12]])rect(img,xx-1,yy-1,3,3,base);break;
    case 'dust':
      for(let i=0;i<95;i++){const xx=Math.floor(rng()*32),yy=Math.floor(rng()*24);if(((xx-16)/16)**2+((yy-12)/11)**2<1&&rng()>.3)pixel(img,xx,yy,rng()>.5?p.ash:p.floorLight);}break;
    case 'cooler':
      polygon(img,[[3,0],[24,0],[27,4],[27,20],[23,23],[0,23],[0,3]],edge);
      edgeBox(img,3,2,22,19,base,light,shadow);
      for(let yy=5;yy<18;yy+=4){line(img,6,yy,20,yy,shadow);line(img,6,yy+1,20,yy+1,light);}
      rect(img,1,5,2,13,shadow);rect(img,25,5,2,13,shadow);pixel(img,22,3,cyan);pixel(img,22,4,cyan);break;
    case 'marker':
      line(img,0,0,15,0,cyan);line(img,0,0,0,7,cyan);line(img,15,0,15,7,cyan);pixel(img,7,3,cyan);break;
    case 'bollard':
      edgeBox(img,1,11,22,4,base,light,shadow);
      edgeBox(img,4,1,5,12,base,light,shadow);edgeBox(img,15,1,5,12,base,light,shadow);
      rect(img,3,1,7,3,light);rect(img,14,1,7,3,light);pixel(img,17,2,cyan);break;
    case 'seams':
      for(let yy=1;yy<12;yy+=4)for(let xx=0;xx<32;xx++)if(rng()>.25)pixel(img,xx,yy,rng()>.5?p.ash:p.floorDark);break;
    case 'wetdeck':
      for(let yy=1;yy<h;yy+=7){rect(img,x,yy,w,5,p.floorDark);line(img,x,yy,x+w-1,yy,p.floorLight);line(img,5,yy+3,27,yy+3,p.seam);}break;
    case 'rope':
      ellipse(img,0,1,22,14,shadow,true);ellipse(img,1,1,20,12,light,true);
      ellipse(img,4,4,15,9,shadow,true);ellipse(img,5,4,13,7,base,true);
      line(img,20,10,23,15,base);line(img,9,3,13,3,light);line(img,2,7,3,9,light);break;
    case 'dune':
      polygon(img,[[0,19],[6,13],[12,7],[22,2],[29,4],[34,12],[39,20],[39,23],[0,23]],decal);
      line(img,3,18,14,8,dl);line(img,14,8,22,3,dl);line(img,23,4,29,6,dl);
      line(img,9,20,28,17,p.floorDark);line(img,23,21,34,20,p.floorDark);
      for(let i=0;i<14;i++)pixel(img,Math.floor(rng()*39),Math.floor(rng()*23),p.ash);break;
    case 'trunk':
      line(img,10,31,13,15,edge,4);line(img,13,16,8,2,edge,3);line(img,12,19,20,7,edge,2);
      line(img,10,29,12,15,base,2);line(img,12,15,8,3,light);line(img,13,18,20,8,base);
      line(img,5,30,17,30,shadow);line(img,8,3,5,1,base);line(img,20,8,22,4,shadow);break;
    case 'stones':
      polygon(img,[[0,13],[3,6],[8,2],[13,5],[15,13],[11,15],[0,15]],edge);
      polygon(img,[[2,12],[4,6],[8,3],[11,6],[12,12],[10,13],[2,13]],base);
      polygon(img,[[13,12],[19,0],[23,5],[23,15],[14,15]],shadow);
      line(img,4,7,8,4,light);line(img,16,8,19,2,light);break;
    case 'sanddrift':
      polygon(img,[[0,13],[7,7],[17,1],[25,4],[31,14],[31,15],[0,15]],decal);
      line(img,4,11,17,2,dl);line(img,18,3,24,6,dl);for(let i=0;i<20;i++)pixel(img,Math.floor(rng()*32),Math.floor(rng()*16),p.ash);break;
    case 'runes':
      for(let i=0;i<4;i++){const xx=(i%2)*15,yy=Math.floor(i/2)*12;line(img,xx+4,yy+1,xx+4,yy+8,dl);line(img,xx,yy+3,xx+8,yy+3,dl);line(img,xx+1,yy+7,xx+7,yy+1,dl);pixel(img,xx+5,yy+9,decal);}break;
    case 'blocks':
      edgeBox(img,0,1,21,14,base,light,shadow);edgeBox(img,15,3,17,12,base,light,shadow);
      line(img,2,3,17,3,light);line(img,19,4,29,4,light);line(img,20,10,29,10,shadow);break;
    case 'niche':
      polygon(img,[[2,31],[2,7],[6,1],[18,0],[22,6],[22,31]],edge);
      polygon(img,[[4,29],[4,8],[8,3],[17,2],[20,7],[20,29]],base);
      polygon(img,[[7,27],[7,10],[10,6],[16,5],[17,10],[17,27]],INK.darkest);
      line(img,3,8,7,2,light);line(img,3,10,3,28,light);line(img,19,7,19,28,shadow);break;
    case 'tomb':
      polygon(img,[[3,3],[28,1],[31,8],[29,18],[1,19],[0,10]],edge);
      polygon(img,[[4,4],[27,2],[29,8],[27,16],[3,17],[2,10]],base);
      line(img,4,5,26,3,light);line(img,3,12,29,10,shadow);line(img,4,13,26,11,light);
      pixel(img,16,7,p.floorLight);break;
    case 'banners':
      polygon(img,[[1,1],[14,1],[14,29],[10,26],[7,31],[3,26],[1,28]],edge);
      polygon(img,[[2,2],[13,2],[13,26],[10,23],[7,28],[4,23],[2,25]],tone('darkest','orange',.18));
      line(img,3,3,3,23,shadow);line(img,7,4,7,23,light);line(img,11,3,11,22,shadow);
      line(img,0,1,15,1,light);break;
    case 'standard':
      line(img,1,2,23,15,edge,2);line(img,1,1,23,14,light);
      polygon(img,[[4,3],[16,7],[14,15],[9,13],[6,16]],tone('darkest','orange',.2));
      line(img,6,4,8,13,shadow);line(img,8,3,15,6,light);break;
    case 'carpet':
      polygon(img,[[0,2],[22,0],[21,5],[23,9],[20,15],[0,15]],decal);
      polygon(img,[[2,3],[19,1],[18,6],[20,10],[18,13],[2,13]],p.ash);
      line(img,3,4,17,2,dl);line(img,4,11,18,10,p.floorDark);break;
    case 'regalia':
      for(let i=0;i<96;i++){const a=i/96*Math.PI*2;if(i<8||i>88)continue;const xx=Math.round(31+Math.cos(a)*29),yy=Math.round(31+Math.sin(a)*29);rect(img,xx,yy,2,1,decal);if(i%5===0)pixel(img,xx+1,yy,dl);}
      rect(img,21,35,4,2,base);rect(img,39,20,3,2,base);rect(img,38,40,3,3,shadow);pixel(img,25,19,orange);pixel(img,26,19,orangeLight);pixel(img,24,20,orange);break;
    default: edgeBox(img,x,y,w,h,base,light,shadow,edge);
  }
  return img;
}

export function makeObjectPanel(theme: Theme, object: DecorObject, silhouette = false): Raster {
  const sprite = objectImage(theme, object, (theme.seed ^ hashString(object.id)) >>> 0, { silhouette });
  const panel = raster(160, 104, INK.darkest);
  const scale = Math.max(1, Math.min(4, Math.floor(104 / sprite.width), Math.floor(72 / sprite.height)));
  blit(panel, sprite, Math.floor((160 - sprite.width * scale) / 2), Math.floor((104 - sprite.height * scale) / 2), scale);
  return panel;
}

function drawFloorBase(theme: Theme, variantIndex: number): Raster {
  const p = themePalette(theme), img = raster(128, 128, p.floor);
  const rng = random(theme.seed ^ hashString(`floor-${variantIndex}`));
  const isBoards = ['ash_depot', 'dock'].includes(theme.id);
  const isSteel = ['ash_reactor', 'lab'].includes(theme.id);
  const isSand = theme.id === 'wasteland';
  const isEarth = ['ash_yard', 'ash_lair'].includes(theme.id);

  if (isBoards) {
    const bw = theme.id === 'dock' && variantIndex === 1 ? 16 : 8;
    for (let x = 0; x < 128; x += bw) {
      line(img, x, 0, x, 127, p.seam);
      line(img, x + 1, 0, x + 1, 127, p.floorLight);
      for (let y = 0; y < 128; y += 32) {
        const sy = (y + (variantIndex === 1 ? (x / bw % 4) * 8 : 0)) % 128;
        line(img, x + 2, sy, x + bw - 1, sy, p.seam);
        for (let j = 0; j < 2; j++) {
          const yy = Math.floor(rng() * 118) + 4;
          line(img, x + 3, yy, x + bw - 2, yy + 3, p.floorDark);
        }
        pixel(img, x + 3, sy + 2, p.floorLight);
      }
    }
  } else if (isSteel || ['ash_outpost', 'crypt', 'throne'].includes(theme.id)) {
    const bw = variantIndex === 2 ? 64 : variantIndex === 1 ? 32 : 32;
    const bh = variantIndex === 1 ? 16 : 32;
    for (let yy = 0; yy < 128; yy += bh) for (let xx = 0; xx < 128; xx += bw) {
      const shift = variantIndex === 1 && !isSteel && yy % (bh * 2) ? 16 : 0;
      const x = xx + shift, y = yy;
      if (shift && xx === 0) line(img, 0, y, 0, y + bh - 1, p.seam);
      if (!shift) {
        line(img, x, y, x + bw - 1, y, p.seam);
        line(img, x, y, x, y + bh - 1, p.seam);
        line(img, x + 1, y + 1, x + bw - 2, y + 1, p.floorLight);
      }
      if (isSteel) {
        for (const [px, py] of [[x + 3, y + 3], [x + bw - 4, y + 3], [x + 3, y + bh - 4], [x + bw - 4, y + bh - 4]]) pixel(img, px, py, p.floorDark);
        if ((xx / bw + yy / bh) % 3 === 0 && theme.id === 'ash_reactor') {
          rect(img, x + 10, y + 9, 13, 10, p.floorDark);
          for (let gy = y + 10; gy < y + 19; gy += 3) line(img, x + 11, gy, x + 22, gy, p.floorLight);
        }
      } else if (rng() > 0.5) {
        line(img, x + bw - 7, y + bh - 1, x + bw - 4, y + bh - 4, p.floorDark);
        pixel(img, x + 5, y + bh - 3, p.ash);
      }
      if (theme.id === 'throne' && variantIndex === 0) {
        line(img, x + 15, y + 2, x + 15, y + bh - 2, p.floorDark);
        line(img, x + 17, y + 2, x + 17, y + bh - 2, p.floorDark);
      }
    }
  } else if (isSand) {
    for (let i = 0; i < 25; i++) {
      const x = Math.floor(rng() * 128), y = Math.floor(rng() * 128);
      for (let k = 0; k < 6 + rng() * 14; k++) {
        const xx = x + k, yy = y + Math.round(k / 7) * (variantIndex === 1 ? 1 : 0);
        if (rng() > 0.25) pixel(img, xx % 128, yy % 128, i % 3 === 0 ? p.floorLight : p.floorDark);
      }
    }
    if (variantIndex === 2) for (let y = 0; y < 128; y += 32) for (let x = 0; x < 128; x += 32) if (rng() > 0.6) rect(img, x + 3, y + 3, 26, 26, p.ash);
  } else if (isEarth) {
    for (let i = 0; i < 170; i++) {
      const x = Math.floor(rng() * 128), y = Math.floor(rng() * 128);
      pixel(img, x, y, i % 4 ? p.ash : p.floorDark);
      if (i % 15 === 0) { pixel(img, x + 1, y, p.floorDark); pixel(img, x + 1, y + 1, p.ash); }
    }
    if (variantIndex === 1) for (let i = 0; i < 4; i++) {
      let x = i * 35 + 4, y = i * 22 + 9;
      for (let k = 0; k < 25; k++) { pixel(img, x % 128, y % 128, p.floorDark); x += 1; if (k % 6 === 0) y++; }
    }
    if (variantIndex === 2) for (let y = 0; y < 128; y += 32) for (let x = 0; x < 128; x += 32) {
      if (rng() > 0.5) { line(img, x + 2, y + 2, x + 28, y + 2, p.floorLight); line(img, x + 2, y + 2, x + 2, y + 28, p.floorLight); line(img, x + 2, y + 29, x + 29, y + 29, p.seam); }
    }
  }
  for (let i = 0; i < (isSteel ? 20 : 55); i++) {
    const x = Math.floor(rng() * 128), y = Math.floor(rng() * 128);
    pixel(img, x, y, p.ash);
    if (i % 11 === 0) pixel(img, x + 1, y, p.ash);
  }
  return img;
}

export function makeTile(theme: Theme, variantIndex = 0): Raster {
  const base = drawFloorBase(theme, variantIndex);
  const large = raster(256, 256);
  blit(large, base, 0, 0, 2);
  return large;
}

function ashPatch(img: Raster, x: number, y: number, w: number, h: number, seed: number, colorA: string, colorB: string): void {
  const rng = random(seed);
  for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) {
    const d = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2;
    if (d < 0.98 && rng() > (d < 0.4 ? 0.22 : d < 0.8 ? 0.45 : 0.75)) {
      const color = rng() > 0.3 ? colorA : colorB;
      pixel(img, x + xx, y + yy, color);
      if (d < 0.55 && rng() > 0.78) { pixel(img, x + xx + 1, y + yy, color); pixel(img, x + xx, y + yy + 1, color); }
    }
  }
}

function drawWall(img: Raster, theme: Theme): void {
  const p = themePalette(theme);
  const x = 24, y = 24, w = 592, h = 312;
  outline(img, x - 2, y - 2, w + 4, h + 4, INK.darkest);
  outline(img, x, y, w, h, p.wallShadow);
  // Top wall, lower wall and side walls are chunky 1px pixel modules.
  edgeBox(img, x, y, w, 15, p.wall, p.wallLight, INK.darkest);
  edgeBox(img, x, y + h - 12, w, 12, p.wallShadow, p.wall, INK.darkest);
  edgeBox(img, x, y + 13, 12, h - 24, p.wall, p.wallLight, INK.darkest);
  edgeBox(img, x + w - 12, y + 13, 12, h - 24, p.wallShadow, p.wall, INK.darkest);
  for (let xx = x + 6; xx < x + w - 8; xx += 24) {
    line(img, xx, y + 3, xx, y + 12, p.wallShadow);
    line(img, xx + 2, y + 4, xx + 17, y + 4, p.wallLight);
    line(img, xx + 3, y + 12, xx + 19, y + 12, p.wallShadow);
    pixel(img, xx + 3, y + 7, p.wallLight); pixel(img, xx + 4, y + 7, p.wall);
    pixel(img, xx + 16, y + 9, p.wallShadow);
    if (xx % 5 < 2) { pixel(img, xx + 10, y + 5, p.wallShadow); pixel(img, xx + 11, y + 6, p.wallShadow); pixel(img, xx + 12, y + 6, p.wallShadow); }
    line(img, xx, y + h - 9, xx, y + h - 2, INK.darkest);
    pixel(img, xx + 3, y + h - 8, p.wall);
    pixel(img, xx + 16, y + h - 8, p.wall);
    line(img, xx + 4, y + h - 4, xx + 13, y + h - 4, p.wallShadow);
  }
  for (let yy = y + 18; yy < y + h - 16; yy += 23) {
    line(img, x + 2, yy, x + 10, yy, p.wallShadow);
    line(img, x + 3, yy + 2, x + 3, yy + 14, p.wallLight);
    pixel(img, x + 6, yy + 3, p.wallLight);
    pixel(img, x + 8, yy + 12, p.wallShadow);
    line(img, x + w - 10, yy, x + w - 2, yy, INK.darkest);
    line(img, x + w - 6, yy + 2, x + w - 6, yy + 13, p.wallShadow);
  }
  for (const [cx, cy] of [[x-1,y-1],[x+w-15,y-1],[x-1,y+h-15],[x+w-15,y+h-15]]) {
    edgeBox(img,cx,cy,16,16,p.wall,p.wallLight,p.wallShadow);
    rect(img,cx+4,cy+4,7,6,p.wallShadow);
    line(img,cx+4,cy+4,cx+10,cy+4,p.wallLight);
    pixel(img,cx+2,cy+2,p.label);pixel(img,cx+13,cy+13,INK.darkest);
  }
  line(img,39,40,600,40,p.floorDark);
  line(img,39,40,39,321,p.floorDark);
  line(img,40,321,600,321,p.floorDark);
  line(img,600,40,600,322,p.floorDark);
  line(img,40,42,598,42,p.floorLight);
  // Small seam-level dust marks bind the whole ten-level series together.
  const rng = random(theme.seed ^ 0xA511);
  for(let i=0;i<24;i++){const xx=44+Math.floor(rng()*548);pixel(img,xx,42,p.ash);pixel(img,xx,320,p.ash);}
}

export interface ObstaclePlacement { kind: 'crate' | 'column'; x: number; y: number }

export function obstaclePlacements(theme: Theme): ObstaclePlacement[] {
  const positions: ObstaclePlacement[] = [];
  if (theme.obstacleCounts.columns === 0) {
    positions.push(...[[72,85],[472,85],[72,236],[472,236]].map(([x,y])=>({kind:'crate' as const,x,y})));
    return positions;
  }
  const four = [[58,49],[490,49],[58,244],[490,244]];
  const six = [...four,[359,49],[359,244]];
  (theme.obstacleCounts.columns === 6 ? six : four).forEach(([x,y])=>positions.push({kind:'column',x,y}));
  if (theme.obstacleCounts.crates === 4) {
    [[62,157],[433,157],[353,49],[352,260]].forEach(([x,y])=>positions.push({kind:'crate',x,y}));
  } else if (theme.obstacleCounts.crates === 2) {
    [[68,157],[421,157]].forEach(([x,y])=>positions.push({kind:'crate',x,y}));
  }
  return positions;
}

function drawCrate(img: Raster, theme: Theme, x: number, y: number): void {
  const p = themePalette(theme);
  rect(img,x+2,y+45,46,3,INK.darkest);
  edgeBox(img,x,y,48,46,p.obstacle,p.obstacleLight,p.obstacleShadow);
  if (['ash_depot','dock','wasteland'].includes(theme.id)) {
    for(let yy=4;yy<41;yy+=8){line(img,x+3,y+yy,x+44,y+yy,p.obstacleShadow);line(img,x+3,y+yy+1,x+44,y+yy+1,p.obstacleLight);}
    line(img,x+8,y+3,x+8,y+42,p.obstacleDetail);line(img,x+39,y+3,x+39,y+42,p.obstacleShadow);
  } else {
    edgeBox(img,x+4,y+4,40,37,p.obstacleDetail,p.obstacleLight,p.obstacleShadow);
    line(img,x+5,y+6,x+40,y+39,p.obstacleShadow,2);
    line(img,x+6,y+5,x+41,y+38,p.obstacleLight);
    line(img,x+40,y+5,x+6,y+39,p.obstacleShadow,2);
    line(img,x+39,y+5,x+5,y+38,p.obstacle);
  }
  for(const [px,py] of [[4,4],[41,4],[4,39],[41,39]]){rect(img,x+px,y+py,2,2,INK.darkest);pixel(img,x+px,y+py,p.obstacleLight);}
  line(img,x+2,y+44,x+45,y+44,p.obstacleShadow);
  if(theme.id==='throne'){line(img,x+7,y+4,x+40,y+4,p.obstacleLight);line(img,x+4,y+7,x+4,y+38,p.obstacleLight);}
}

function drawColumn(img: Raster, theme: Theme, x: number, y: number): void {
  const p=themePalette(theme);
  rect(img,x+3,y+59,61,4,INK.darkest);
  polygon(img,[[x+7,y+1],[x+57,y+1],[x+63,y+7],[x+63,y+55],[x+57,y+63],[x+6,y+63],[x,y+57],[x,y+7]],INK.darkest);
  polygon(img,[[x+8,y+2],[x+56,y+2],[x+61,y+8],[x+61,y+54],[x+55,y+60],[x+7,y+60],[x+2,y+55],[x+2,y+8]],p.obstacle);
  line(img,x+8,y+3,x+55,y+3,p.obstacleLight);line(img,x+3,y+8,x+3,y+53,p.obstacleLight);
  line(img,x+8,y+58,x+55,y+58,p.obstacleShadow,2);line(img,x+58,y+8,x+58,y+54,p.obstacleShadow,2);
  edgeBox(img,x+9,y+9,46,44,p.obstacleDetail,p.obstacleLight,p.obstacleShadow);
  if(theme.id==='throne'){
    edgeBox(img,x+12,y+12,40,38,p.obstacle,p.obstacleLight,p.obstacleShadow);
    line(img,x+16,y+15,x+45,y+15,p.obstacleLight);line(img,x+15,y+16,x+15,y+44,p.obstacleLight);
    pixel(img,x+16,y+15,p.obstacleLight);pixel(img,x+46,y+45,p.obstacleShadow);
  }else if(['crypt','ash_yard','ash_lair'].includes(theme.id)){
    line(img,x+12,y+29,x+52,y+29,p.obstacleShadow);line(img,x+29,y+11,x+29,y+28,p.obstacleShadow);
    line(img,x+40,y+31,x+40,y+51,p.obstacleShadow);line(img,x+10,y+31,x+28,y+31,p.obstacleLight);
  }else{
    edgeBox(img,x+15,y+15,34,31,p.obstacle,p.obstacleLight,p.obstacleShadow);
    line(img,x+19,y+20,x+45,y+20,p.obstacleLight);
    line(img,x+45,y+21,x+45,y+42,p.obstacleShadow);
    line(img,x+20,y+43,x+44,y+43,p.obstacleShadow);
  }
  if(theme.id==='dock')for(let xx=13;xx<53;xx+=8)line(img,x+xx,y+11,x+xx,y+49,p.obstacleShadow);
  if(theme.id==='ash_reactor'||theme.id==='lab')for(const [dx,dy] of [[10,10],[51,10],[10,51],[51,51]])pixel(img,x+dx,y+dy,p.obstacleLight);
}

const decorationPositions: Record<string, [number, number][]> = {
  sacks:[[139,47],[288,45],[543,49],[63,159],[99,296]], net:[[165,50],[535,284],[59,177]], funnel:[[514,254]], barrier:[[135,294],[294,297],[568,195],[57,213]],
  planks:[[135,119],[288,44],[275,294]], stacks:[[134,45],[291,45],[137,286],[435,286]], barrel:[[540,280],[61,143]], splinters:[[179,48],[551,187],[80,292],[312,294]],
  panels:[[553,117]], cablebox:[[276,43],[64,123],[294,302]], grate:[[134,117],[552,287],[254,49]], frost:[[134,286],[277,49],[548,141]],
  stains:[[133,125],[529,142],[152,284]], fence:[[171,41],[286,41],[453,41]], bush:[[555,145],[132,117],[551,287]], rubble:[[134,291],[443,290],[255,49],[127,143]],
  brazier:[[477,155]], coalring:[[457,145]], stele:[[134,43],[553,123],[135,290]], crack:[[139,298],[279,45],[547,147],[299,294]],
  labcables:[[133,117],[282,46],[435,294],[543,145]], dust:[[134,288],[274,48],[548,144]], cooler:[[531,83]], marker:[[530,119]],
  bollard:[[363,56]], seams:[[135,294],[441,287],[283,46],[548,145]], wetdeck:[[537,279],[130,123],[275,287]], rope:[[401,57],[288,297]],
  dune:[[135,45],[287,43],[543,145]], trunk:[[546,269]], stones:[[134,292],[277,45],[547,145],[167,123]], sanddrift:[[527,293],[133,180],[277,294]],
  runes:[[539,146]], blocks:[[133,290],[453,46],[131,118]], niche:[[554,119],[131,44]], tomb:[[279,290],[545,141]],
  banners:[[128,41],[459,41]], standard:[[133,45],[545,285],[137,291]], carpet:[[132,263],[531,143],[284,288]], regalia:[[286,51]],
};

export interface DecorationPlacement { object: DecorObject; x: number; y: number; seed: number }

export function decorationPlacements(theme: Theme): DecorationPlacement[] {
  return theme.decor.flatMap(object => (decorationPositions[object.id] || [[64,64]]).map(([x,y],index)=>({
    object,x,y,seed:(theme.seed ^ hashString(object.id) + index) >>> 0,
  })));
}

function dashedCircle(img: Raster, cx: number, cy: number, radius: number, color: string): void {
  for(let yy=-radius;yy<=radius;yy++)for(let xx=-radius;xx<=radius;xx++){
    const distance=Math.sqrt(xx*xx+yy*yy);
    if(distance>=radius-.6&&distance<=radius+.6&&(Math.floor((Math.atan2(yy,xx)+Math.PI)*radius/3)%4<2))pixel(img,cx+xx,cy+yy,color);
  }
}

function zoneOutline(img: Raster, x: number, y: number, w: number, h: number, color: string): void {
  for(let xx=x;xx<x+w;xx++){if(xx%8<4){pixel(img,xx,y,color);pixel(img,xx,y+h-1,color);}}
  for(let yy=y;yy<y+h;yy++){if(yy%8<4){pixel(img,x,yy,color);pixel(img,x+w-1,yy,color);}}
}

function drawZoneGuides(img: Raster, theme: Theme): void {
  const p=themePalette(theme), guide=blend('steel','cyan',.36), dim=blend('darkest','cyan',.33);
  dashedCircle(img,240,180,120,guide);
  line(img,235,180,245,180,dim);line(img,240,175,240,185,dim);
  text(img,'C / СТАРТ R120',164,180,guide);
  type GuideZone={x:number;y:number;w:number;h:number;label:string;lx:number;ly:number};
  const zones:Record<string,[GuideZone,GuideZone]>={
    ash_outpost:[{x:48,y:45,w:114,h:265,label:'ПЕРИМЕТР',lx:53,ly:48},{x:501,y:245,w:75,h:67,label:'ПЕПЕЛЬНЫЙ СЛЕД',lx:476,ly:300}],
    ash_depot:[{x:128,y:41,w:208,h:45,label:'ГРУЗОВЫЕ КРОМКИ',lx:133,ly:92},{x:516,y:267,w:80,h:49,label:'СТАРЫЙ НАСТИЛ',lx:493,ly:255}],
    ash_reactor:[{x:536,y:103,w:54,h:65,label:'КАБЕЛЬНЫЙ КОНТУР',lx:491,ly:175},{x:126,y:284,w:422,h:27,label:'СЕРВИСНАЯ ПЛОЩАДКА',lx:325,ly:272}],
    ash_yard:[{x:164,y:40,w:378,h:23,label:'СТАРАЯ ОГРАДА',lx:173,ly:69},{x:519,y:256,w:77,h:60,label:'ВЫЖЖЕННЫЙ УГОЛ',lx:503,ly:245}],
    ash_lair:[{x:449,y:138,w:66,h:66,label:'КОЛЬЦО ЛОГОВА',lx:450,ly:126},{x:129,y:290,w:434,h:22,label:'ПЕПЕЛЬНЫЕ РАЗЛОМЫ',lx:320,ly:279}],
    lab:[{x:518,y:76,w:65,h:63,label:'СЕРВИСНАЯ ЛИНИЯ',lx:506,ly:148},{x:126,y:274,w:162,h:39,label:'ПЕПЕЛЬНЫЙ ПЕРИМЕТР',lx:130,ly:262}],
    dock:[{x:350,y:47,w:91,h:45,label:'ШВАРТОВЫЙ КРАЙ',lx:344,ly:101},{x:516,y:270,w:79,h:44,label:'ВЛАЖНЫЙ УГОЛ',lx:516,ly:258}],
    wasteland:[{x:129,y:43,w:458,h:31,label:'КРАЙ ДЮНЫ',lx:478,ly:82},{x:531,y:266,w:47,h:44,label:'СУХОЙ УГОЛ',lx:513,ly:254}],
    crypt:[{x:529,y:134,w:47,h:39,label:'РУНИЧЕСКАЯ НИША',lx:502,ly:181},{x:125,y:281,w:374,h:28,label:'КАМЕННЫЕ ОСТАТКИ',lx:306,ly:270}],
    throne:[{x:275,y:43,w:85,h:85,label:'ПЕПЕЛЬНЫЙ ТРОН',lx:268,ly:134},{x:117,y:41,w:401,h:23,label:'ЗНАМЕНА У СТЕН',lx:428,ly:70}],
  };
  zones[theme.id].forEach((zone,index)=>{
    zoneOutline(img,zone.x,zone.y,zone.w,zone.h,theme.accent==='none'?dim:guide);
    text(img,`${index===0?'A':'B'} / ${zone.label}`,zone.lx,zone.ly,p.label);
  });
}

export function makeScene(theme: Theme, showZones = true, variantIndex = 0): Raster {
  const img=raster(640,360,INK.darkest),p=themePalette(theme),rng=random(theme.seed^0x5120);
  for(let i=0;i<250;i++)pixel(img,Math.floor(rng()*640),Math.floor(rng()*360),p.panel);
  const tile=drawFloorBase(theme,variantIndex);
  for(let y=39;y<322;y+=128)for(let x=37;x<604;x+=128)blit(img,tile,x,y,1,{x:37,y:39,w:566,h:282});
  // Theme-specific floor zones, always within ±9 luminance of the base.
  ashPatch(img,48,48,94,83,theme.seed^1,p.ash,p.floorDark);
  ashPatch(img,45,262,152,53,theme.seed^2,p.ash,p.floorDark);
  ashPatch(img,475,266,122,45,theme.seed^3,p.ash,p.floorLight);
  if(theme.level===1){
    ashPatch(img,66,116,45,55,theme.seed^8,p.ash,p.floorLight);
    ashPatch(img,331,54,150,30,theme.seed^9,p.ash,p.floorDark);
    for(let i=0;i<210;i++){const t=i/209,xx=Math.round(516-t*197),yy=Math.round(285+t*21+Math.sin(i*.09)*6);if(rng()>.14){pixel(img,xx,yy,p.ash);if(i%4===0)pixel(img,xx+1,yy,p.floorDark);}}
    for(let i=0;i<90;i++){const xx=45+Math.floor(rng()*560);if(rng()>.28){pixel(img,xx,73,p.ash);if(i%3===0)pixel(img,xx+1,74,p.ash);}}
  }else if(theme.id==='wasteland'){
    for(let i=0;i<150;i++){const x=390+Math.floor(rng()*200),y=48+Math.floor(rng()*120);if(rng()>.4)line(img,x,y,x+3,y,p.floorDark);}
  }else if(theme.id==='throne'){
    ashPatch(img,275,47,84,73,theme.seed^12,p.ash,p.floorDark);
  }else if(theme.id==='lab'){
    ashPatch(img,55,283,131,30,theme.seed^16,p.ash,p.floorLight);
  }else if(theme.id==='dock'){
    for(let y=271;y<312;y+=8)line(img,482,y,593,y,p.floorDark);
  }
  const wear=random(theme.seed^0x51171);
  for(let yy=51;yy<315;yy+=32)for(let xx=50;xx<594;xx+=32){
    const dx=Math.floor(wear()*12),dy=Math.floor(wear()*11),wx=xx+dx,wy=yy+dy;
    if(['ash_reactor','lab'].includes(theme.id)){
      if(wear()>.36){pixel(img,wx,wy,p.floorDark);pixel(img,wx+1,wy,p.floorLight);line(img,wx+19,wy+13,wx+23,wy+13,p.floorDark);}
      if(wear()>.76){rect(img,wx+6,wy+15,9,3,p.floorDark);line(img,wx+7,wy+15,wx+13,wy+15,p.floorLight);}
    }else if(['ash_depot','dock'].includes(theme.id)){
      if(wear()>.32){line(img,wx,wy+4,wx,wy+11,p.floorDark);line(img,wx+2,wy+13,wx+2,wy+19,p.floorLight);}
      if(wear()>.62){pixel(img,wx+1,wy+23,p.ash);pixel(img,wx+2,wy+23,p.ash);}
    }else if(theme.id==='wasteland'){
      if(wear()>.4){line(img,wx,wy,wx+4,wy,p.floorLight);pixel(img,wx+2,wy+2,p.floorDark);}
    }else if(theme.id==='ash_yard'||theme.id==='ash_lair'){
      if(wear()>.52){line(img,wx,wy,wx+3,wy+1,p.floorDark);pixel(img,wx+3,wy+2,p.floorDark);pixel(img,wx+1,wy+4,p.ash);}
    }else{
      if(wear()>.28){line(img,wx,wy,wx+4,wy,p.floorLight);pixel(img,wx,wy+1,p.floorLight);pixel(img,wx+18,wy+16,p.seam);}
      if(wear()>.67){line(img,wx+14,wy+9,wx+12,wy+12,p.floorDark);line(img,wx+12,wy+12,wx+14,wy+15,p.floorDark);pixel(img,wx+13,wy+16,p.ash);}
    }
  }
  drawWall(img,theme);
  // Wall-mounted floor dust and small structural rivets.
  for(let xx=48;xx<600;xx+=64){pixel(img,xx,42,p.floorLight);pixel(img,xx+2,320,p.floorDark);}
  // The obstacle arrangement is schematic; counts are never changed.
  for(const obstacle of obstaclePlacements(theme)){
    if(obstacle.kind==='crate')drawCrate(img,theme,obstacle.x,obstacle.y);
    else drawColumn(img,theme,obstacle.x,obstacle.y);
  }
  for(const placement of decorationPlacements(theme)){
    // Reserved clear floor for the start and obstacle contours.
    const dx=placement.x+placement.object.w/2-240,dy=placement.y+placement.object.h/2-180;
    const inStart=Math.sqrt(dx*dx+dy*dy)<126;
    const overObstacle=obstaclePlacements(theme).some(o=>placement.x+placement.object.w+3>o.x&&placement.x-3<o.x+(o.kind==='column'?64:48)&&placement.y+placement.object.h+3>o.y&&placement.y-3<o.y+(o.kind==='column'?64:48));
    if(inStart||overObstacle)continue;
    const singleZoneAccent=['funnel','brazier','coalring','panels','cooler','marker','bollard','regalia'].includes(placement.object.id);
    const sprite=objectImage(theme,placement.object,placement.seed,{quiet:!singleZoneAccent});
    blit(img,sprite,placement.x,placement.y);
  }
  if(showZones)drawZoneGuides(img,theme);
  text(img,`${String(theme.level).padStart(2,'0')} / ${theme.id}`,27,7,p.label);
  text(img,'ЭСКИЗ / ВИД СВЕРХУ',455,7,p.label);
  text(img,'ПЕПЕЛЬНАЯ АРЕНА',27,344,p.label);
  text(img,'ДEКОР БЕЗ КОЛЛИЗИЙ',460,344,p.label);
  return img;
}

export function makeObject(theme: Theme, object: DecorObject, silhouette = false, scale = 4): Raster {
  const sprite=objectImage(theme,object,(theme.seed^hashString(object.id))>>>0,{silhouette});
  const out=raster(sprite.width*scale,sprite.height*scale);
  blit(out,sprite,0,0,scale);
  return out;
}

export function makeCatalog(): Raster {
  const img=raster(1040,1570,INK.darkest), label=blend('steelLight','cyan',.22), muted=blend('steel','steelLight',.55), panel=blend('darkest','steel',.11);
  text(img,'ПЕПЕЛЬНАЯ АРЕНА',20,17,label,2);
  text(img,'ЛИСТ ОБЪЕКТОВ / 40 / ФАЗА 1',20,40,muted);
  text(img,'КРУПНО / 1:1 / СИЛУЭТ ОДНОЙ ЗАЛИВКОЙ',546,40,muted);
  let y=65;
  for(const theme of THEMES){
    rect(img,14,y,1012,20,panel);
    text(img,`${String(theme.level).padStart(2,'0')} / ${theme.name} / ${theme.id}`,20,y+6,label);
    y+=27;
    for(let i=0;i<theme.decor.length;i++){
      const object=theme.decor[i],x=14+i*254;
      rect(img,x,y,248,137,panel);
      const sprite=objectImage(theme,object,(theme.seed^hashString(object.id))>>>0);
      const silhouette=objectImage(theme,object,0,{silhouette:true});
      const scale=Math.max(1,Math.min(3,Math.floor(91/sprite.width),Math.floor(72/sprite.height)));
      blit(img,sprite,x+10,y+12,scale);
      blit(img,sprite,x+108-Math.floor(sprite.width/2),y+23,1);
      blit(img,silhouette,x+163,y+12,scale);
      text(img,object.name,x+8,y+91,label);
      text(img,`${object.w}X${object.h} PX / ${object.role.toLocaleUpperCase('ru-RU')}`,x+8,y+107,muted);
      text(img,`SEED ${(theme.seed^hashString(object.id)).toString(16).toUpperCase()}`,x+8,y+121,muted);
    }
    y+=143;
  }
  text(img,'ВСЕ ОБЪЕКТЫ - ДЕКОР. КОНТУР 1PX. ПАЛИТРА: ЯДРО И ЕГО СМЕСИ.',20,1550,muted);
  return img;
}

export function makeSilhouettes(): Raster {
  const img=raster(1040,1470,INK.darkest),label=blend('steelLight','cyan',.25),muted=blend('steel','steelLight',.55),panel=blend('darkest','steel',.11);
  text(img,'СИЛУЭТЫ / 40 ОБЪЕКТОВ',20,16,label,2);
  text(img,'ОДНА ЗАЛИВКА #6B7FB0 / ПРОВЕРКА НА 1PX',20,41,muted);
  let y=66;
  for(const theme of THEMES){
    text(img,`${String(theme.level).padStart(2,'0')} / ${theme.id}`,18,y,muted);y+=17;
    theme.decor.forEach((object,i)=>{
      const x=14+i*254;rect(img,x,y,248,115,panel);
      const sprite=objectImage(theme,object,0,{silhouette:true});
      const scale=Math.max(1,Math.min(3,Math.floor(106/sprite.width),Math.floor(79/sprite.height)));
      blit(img,sprite,x+Math.floor((248-sprite.width*scale)/2),y+8,scale);
      blit(img,sprite,x+17,y+91,1);
      text(img,object.name,x+49,y+91,label);
    });y+=122;
  }
  return img;
}

export function auditImage(image: Raster, floorLuminance?: number): ImageAudit {
  const map=new Map<string,number>();let transparent=0,offPalette=0,blackPixels=0,goldPixels=0,brightPixels=0,hash=2166136261;
  for(let i=0;i<image.data.length;i+=4){
    hash=Math.imul(hash ^ image.data[i],16777619);hash=Math.imul(hash ^ image.data[i+1],16777619);hash=Math.imul(hash ^ image.data[i+2],16777619);hash=Math.imul(hash ^ image.data[i+3],16777619);
    if(image.data[i+3]===0){transparent++;continue;}
    const color=hex([image.data[i],image.data[i+1],image.data[i+2]]);
    map.set(color,(map.get(color)||0)+1);
    if(!allowedColors.has(color))offPalette++;
    if(color==='#000000')blackPixels++;
    if(color===INK.gold)goldPixels++;
    if(floorLuminance!==undefined&&(color===INK.orange||color===INK.orangeLight||color===INK.cyan))brightPixels++;
  }
  const counts:ColorCount[]=[...map.entries()].sort((a,b)=>b[1]-a[1]).map(([value,count])=>({ ...(colorRegistry.get(value)||{hex:value,rgb:hexToRGB(value),mix:{a:'darkest',b:'darkest',t:0}}),count }));
  return {width:image.width,height:image.height,counts,transparent,offPalette,blackPixels,goldPixels,brightPixels,checksum:(hash>>>0).toString(16).padStart(8,'0'),oneLine:counts.map(c=>`${c.hex}:${c.count}`).join(' ')};
}

export function imageToCanvas(image: Raster): HTMLCanvasElement {
  const canvas=document.createElement('canvas');canvas.width=image.width;canvas.height=image.height;
  const ctx=canvas.getContext('2d');if(!ctx)throw new Error('Canvas 2D unavailable');
  ctx.putImageData(new ImageData(new Uint8ClampedArray(image.data),image.width,image.height),0,0);
  return canvas;
}

export function pngBlob(image: Raster): Promise<Blob> {
  return new Promise((resolve,reject)=>imageToCanvas(image).toBlob(blob=>blob?resolve(blob):reject(new Error('PNG export failed')),'image/png'));
}

export function fileName(theme: Theme): string { return `${String(theme.level).padStart(2,'0')}-${theme.id}`; }
export { THEMES, CORE, allowedColors, colorRegistry, hex, luminance };
