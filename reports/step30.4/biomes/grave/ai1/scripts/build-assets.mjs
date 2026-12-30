import sharp from "sharp";
import { mkdirSync } from "fs";

const OUT = "src/assets";
const SIZE = 1152;
const K = SIZE / 1280; // координаты заданы в сетке 1280
mkdirSync(`${OUT}/sprites`, { recursive: true });
mkdirSync(`${OUT}/silhouettes`, { recursive: true });

// лист, квадрант (0 ЛВ, 1 ПВ, 2 ЛН, 3 ПН), длинная сторона в px, яркость
const SPRITES = {
  cross: [1, 0, 112, 0.8],
  headstone: [1, 1, 108, 0.8],
  slab: [1, 2, 104, 0.8],
  broken: [1, 3, 104, 0.8],
  obelisk: [2, 0, 120, 0.8],
  sarcophagus: [2, 1, 120, 0.78],
  fence: [2, 2, 120, 0.86],
  lantern: [2, 3, 118, 0.9],
  skull: [3, 0, 74, 0.76],
  bones: [3, 1, 100, 0.74],
  root: [3, 2, 120, 0.82],
  bush: [3, 3, 96, 0.82],
  celtic_cross: [4, 0, 114, 1.0],
  old_headstone: [4, 1, 102, 1.0],
  fallen_slab: [4, 2, 116, 1.0],
  bent_fence: [4, 3, 120, 1.0],
};

async function cut(sheet, q) {
  const meta = await sharp(`raw/sheet${sheet}.png`).metadata();
  const w = Math.floor(meta.width / 2), h = Math.floor(meta.height / 2);
  const { data } = await sharp(`raw/sheet${sheet}.png`)
    .extract({ left: (q % 2) * w, top: Math.floor(q / 2) * h, width: w, height: h })
    .ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  let x0 = w, y0 = h, x1 = 0, y1 = 0;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      const m = Math.min(data[i], data[i + 2]) - data[i + 1]; // «пурпурность»
      const a = Math.max(0, Math.min(1, (100 - m) / 75));
      if (m > 8) { data[i] -= m; data[i + 2] -= m; } // убираем ореол
      data[i + 3] = Math.round(a * 255);
      if (a > 0.4) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    }
  return sharp(data, { raw: { width: w, height: h, channels: 4 } })
    .extract({ left: x0, top: y0, width: x1 - x0 + 1, height: y1 - y0 + 1 })
    .png().toBuffer();
}

const sprites = {};
for (const [name, [sheet, q, len, bright]] of Object.entries(SPRITES)) {
  const buf = await sharp(await cut(sheet, q))
    .resize(len, len, { fit: "inside" })
    .modulate({ brightness: bright, saturation: 0.88 })
    .sharpen({ sigma: 0.6 })
    .png().toBuffer();
  await sharp(buf).toFile(`${OUT}/sprites/${name}.png`);
  const { data, info } = await sharp(buf).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  for (let i = 0; i < data.length; i += 4) {
    data[i] = data[i + 1] = data[i + 2] = 0;
    data[i + 3] = data[i + 3] > 110 ? 255 : 0;
  }
  await sharp(data, { raw: info }).png().toFile(`${OUT}/silhouettes/${name}.png`);
  sprites[name] = { buf, w: info.width, h: info.height, sil: data };
}

const svg = (body) =>
  Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${SIZE}" height="${SIZE}">${body}</svg>`);
const glow = (id, color, op) =>
  `<radialGradient id="${id}"><stop offset="0" stop-color="${color}" stop-opacity="${op}"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient>`;

// ФОН: пол + стены, лёгкие зоны света и затемнение к углам
const floor = await sharp("raw/floor.png")
  .resize(SIZE, SIZE, { kernel: "lanczos3" })
  .modulate({ brightness: 1.03, saturation: 0.92 })
  .sharpen({ sigma: 0.7 })
  .composite([{
    input: svg(`<defs>${glow("l", "#b9ad7a", 0.1)}${glow("d", "#000000", 0.2)}${glow("g", "#4d5a24", 0.16)}
      <radialGradient id="v" cx="50%" cy="50%" r="70%"><stop offset="0.5" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.32"/></radialGradient></defs>
      <g transform="scale(${K})"><ellipse cx="520" cy="470" rx="330" ry="260" fill="url(#l)"/>
      <ellipse cx="850" cy="800" rx="260" ry="220" fill="url(#l)"/>
      <ellipse cx="330" cy="760" rx="230" ry="180" fill="url(#d)"/>
      <ellipse cx="870" cy="380" rx="220" ry="190" fill="url(#d)"/>
      <ellipse cx="300" cy="330" rx="200" ry="160" fill="url(#g)"/>
      <ellipse cx="640" cy="1040" rx="260" ry="120" fill="url(#g)"/></g>
      <rect width="100%" height="100%" fill="url(#v)"/>`),
  }])
  .removeAlpha().png().toBuffer();
await sharp(floor).toFile(`${OUT}/floor.png`);

// РАССТАНОВКА: [спрайт, x центра, y основания], группы по 2–4
const LAYOUT = [
  // северо-запад
  ["headstone", 315, 330], ["cross", 402, 322], ["bush", 262, 372], ["old_headstone", 368, 406],
  // север
  ["fence", 585, 250], ["lantern", 680, 265],
  // северо-восток, средняя зона
  ["obelisk", 885, 370], ["celtic_cross", 960, 415], ["broken", 868, 455],
  // восток
  ["root", 1015, 660], ["skull", 955, 705], ["bush", 1040, 738],
  // юго-восток, средняя зона
  ["sarcophagus", 890, 920], ["lantern", 985, 915], ["fallen_slab", 835, 995],
  // юг
  ["broken", 540, 1050], ["bones", 640, 1065],
  // юго-запад, средняя зона
  ["cross", 315, 870], ["old_headstone", 415, 895], ["slab", 345, 950], ["skull", 432, 975],
  // запад
  ["bent_fence", 260, 605], ["celtic_cross", 240, 705], ["root", 335, 695],
];

const items = LAYOUT.map(([n, x, y]) => [n, Math.round(x * K), Math.round(y * K)]).sort((a, b) => a[2] - b[2]);
const under = [];
const patches = items.map(([n, x, y]) => {
  const s = sprites[n];
  return `<ellipse cx="${x}" cy="${y - s.h * 0.15}" rx="${s.w * 0.8}" ry="${s.h * 0.45}" fill="url(#soil)"/>`;
}).join("");
const lamps = items.filter((i) => i[0] === "lantern")
  .map(([, x, y]) => `<circle cx="${x}" cy="${y - 45}" r="80" fill="url(#warm)"/>`).join("");
under.push({ input: svg(`<defs>${glow("soil", "#0c0d06", 0.42)}</defs>${patches}`) });

// бурьян у оснований — часть пола, а не отдельные предметы
const tuft = async (w, flop) => sharp(sprites.bush.buf).resize(w, Math.round(w * 0.55), { fit: "fill" })
  .flop(flop).modulate({ brightness: 0.95 }).linear([1, 1, 1, 0.85], [0, 0, 0, 0]).png().toBuffer();
for (const [i, [n, x, y]] of items.entries()) {
  if (n === "bush" || n === "skull") continue;
  const s = sprites[n];
  for (const [dx, dy, w] of [[-0.4, -8, 46], [0.42, -3, 36]]) {
    if ((i + (dx > 0 ? 1 : 0)) % 3 === 0) continue;
    under.push({ input: await tuft(w, i % 2 === 0), left: Math.round(x + s.w * dx - w / 2), top: Math.round(y + dy - w * 0.35) });
  }
}

// мягкая контактная тень (слой движка, в самих спрайтах теней нет)
for (const [n, x, y] of items) {
  const s = sprites[n];
  const sh = Math.round(s.h * 0.6), pad = 16;
  const shadow = await sharp(s.sil, { raw: { width: s.w, height: s.h, channels: 4 } })
    .resize(s.w, sh, { fit: "fill" })
    .extend({ top: pad, bottom: pad, left: pad, right: pad, background: { r: 0, g: 0, b: 0, alpha: 0 } })
    .blur(5).linear([1, 1, 1, 0.55], [0, 0, 0, 0]).png().toBuffer();
  under.push({ input: shadow, left: Math.round(x - s.w / 2 - pad + 9), top: Math.round(y - sh - pad + 5) });
}

await sharp(floor)
  .composite([
    ...under,
    ...items.map(([n, x, y]) => ({
      input: sprites[n].buf,
      left: Math.round(x - sprites[n].w / 2),
      top: Math.round(y - sprites[n].h),
    })),
    { input: svg(`<defs>${glow("warm", "#e08a35", 0.2)}</defs>${lamps}`), blend: "screen" },
  ])
  .removeAlpha().png().toFile(`${OUT}/arena.png`);

console.log(items.length, "предметов;", Object.entries(sprites).map(([n, s]) => `${n} ${s.w}x${s.h}`).join(", "));
