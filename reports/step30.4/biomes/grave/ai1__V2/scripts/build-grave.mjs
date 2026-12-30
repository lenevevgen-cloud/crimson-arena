import sharp from "sharp";
import { mkdirSync, readFileSync, writeFileSync } from "fs";
import assert from "assert/strict";
import JSZip from "jszip";

const OUT = "src/assets";
const W = 1280, H = 720;
const FIELD = { x0: 108, y0: 108, x1: 1176, y1: 612 }; // внутренняя грань стен
const fw = FIELD.x1 - FIELD.x0, fh = FIELD.y1 - FIELD.y0;
const k = Math.sqrt(0.28); // центральный прямоугольник = 28% площади поля
const CENTER = {
  x0: Math.round(FIELD.x0 + fw * (1 - k) / 2), y0: Math.round(FIELD.y0 + fh * (1 - k) / 2),
  x1: Math.round(FIELD.x1 - fw * (1 - k) / 2), y1: Math.round(FIELD.y1 - fh * (1 - k) / 2),
};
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
  broken_b: [5, 0, 104, 0.8],
  obelisk_b: [5, 1, 112, 0.82],
  sarcophagus_b: [5, 2, 118, 0.8],
  lantern_b: [5, 3, 116, 0.9],
  skull_b: [6, 0, 82, 0.76],
  bones_b: [6, 1, 100, 0.76],
  root_b: [6, 2, 110, 0.82],
  bush_b: [6, 3, 88, 0.82],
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
  Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">${body}</svg>`);
const glow = (id, color, op) =>
  `<radialGradient id="${id}"><stop offset="0" stop-color="${color}" stop-opacity="${op}"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient>`;
const png = { compressionLevel: 9 };

// ФОН: масштаб чуть больше 1:1, центрированный кроп до 1280×720
const bw = 1300, bh = 732;
const scaled = await sharp("raw/floor_wide2.png").resize(bw, bh, { fit: "cover", kernel: "lanczos3" }).png().toBuffer();
const floor = await sharp(scaled)
  .extract({ left: (bw - W) / 2, top: (bh - H) / 2, width: W, height: H })
  .modulate({ brightness: 0.9, saturation: 0.86 })
  .composite([{ input: svg(`<defs><radialGradient id="v" cx="50%" cy="50%" r="70%"><stop offset="0.55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.3"/></radialGradient></defs><rect width="100%" height="100%" fill="url(#v)"/>`) }])
  .removeAlpha().png(png).toBuffer();
writeFileSync(`${OUT}/floor.png`, floor);

// ГРУППЫ: якорь задан в прежней сетке (поле x 190..1110, y 150..1090) и переносится пропорционально
const GROUPS = [
  ["nw", 300, 320, ["headstone", "cross", "bush"]],
  ["n", 650, 190, ["fence", "lantern"]],
  ["ne", 960, 340, ["obelisk", "celtic_cross", "broken"]],
  ["e", 1070, 700, ["root", "skull", "bush_b"]],
  ["se", 930, 990, ["sarcophagus", "fallen_slab", "lantern_b"]],
  ["s", 590, 1070, ["broken_b", "bones"]],
  ["sw", 320, 950, ["old_headstone", "slab", "skull_b"]],
  ["w", 230, 650, ["bent_fence", "root_b", "sarcophagus_b"]],
  ["nnw", 470, 190, ["obelisk_b", "bones_b"]],
];
const map = (x, y) => [FIELD.x0 + ((x - 190) / 920) * fw, FIELD.y0 + ((y - 150) / 940) * fh];
const hit = (a, b, gap = 0) =>
  a.x < b.x + b.w + gap && b.x < a.x + a.w + gap && a.y < b.y + b.h + gap && b.y < a.y + a.h + gap;
const centerBox = { x: CENTER.x0, y: CENTER.y0, w: CENTER.x1 - CENTER.x0, h: CENTER.y1 - CENTER.y0 };

// расстановка: крупные группы первыми; каждый предмет — в ближайшее к якорю свободное место.
// Зазор внутри группы 3 px, между группами — GAP (подбирается максимальный возможный).
function place(GAP, trial) {
  let seed = trial * 7919 + 17; // детерминированный генератор: сборка повторяема
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const out = [];
  let cost = 0;
  const order = [...GROUPS].map((g) => [g, trial ? rnd() * 2 + g[3].length : g[3].length]).sort((a, b) => b[1] - a[1]).map((g) => g[0]);
  for (const [group, gx, gy, ids] of order) {
    let [ax, ay] = map(gx, gy);
    if (trial) { ax += (rnd() - 0.5) * 160; ay += (rnd() - 0.5) * 120; }
    for (const id of [...ids].sort((a, b) => sprites[b].w * sprites[b].h - sprites[a].w * sprites[a].h)) {
      const { w, h } = sprites[id];
      let best, bestD = Infinity;
      for (let y = FIELD.y0; y + h <= FIELD.y1; y += 4)
        for (let x = FIELD.x0; x + w <= FIELD.x1; x += 4) {
          const mates = out.filter((o) => o.group === group);
          let d = (x + w / 2 - ax) ** 2 + ((y + h / 2 - ay) * 1.3) ** 2;
          for (const m of mates) d += 3 * ((x + w / 2 - m.x - m.w / 2) ** 2 + (y + h / 2 - m.y - m.h / 2) ** 2);
          if (d >= bestD) continue;
          const box = { x, y, w, h };
          if (hit(box, centerBox) || out.some((o) => hit(box, o, o.group === group ? 3 : GAP))) continue;
          best = box; bestD = d;
        }
      if (!best || (best.x + w / 2 - ax) ** 2 + (best.y + h / 2 - ay) ** 2 > 260 ** 2) return null;
      cost += (best.x + w / 2 - ax) ** 2 + (best.y + h / 2 - ay) ** 2;
      out.push({ id, group, ...best });
    }
  }
  // компактность: расстояния между предметами одной группы важнее близости к якорю
  for (const [i, a] of out.entries())
    for (const b of out.slice(i + 1))
      if (a.group === b.group)
        cost += 4 * ((a.x + a.w / 2 - b.x - b.w / 2) ** 2 + (a.y + a.h / 2 - b.y - b.h / 2) ** 2);
  return { out, cost };
}
let best = null, gap = 0;
for (const g of [44, 36, 30, 24]) {
  for (let t = 0; t < 1500; t++) {
    const res = place(g, t);
    if (res && (!best || res.cost < best.cost)) best = res;
  }
  if (best) { gap = g; break; }
}
assert(best, "предметы не помещаются без пересечений");
const items = best.out;
items.sort((a, b) => a.y + a.h - (b.y + b.h));

// ПРОВЕРКИ
assert.equal(items.length, 24);
for (const [i, a] of items.entries()) {
  assert(a.x >= FIELD.x0 && a.y >= FIELD.y0 && a.x + a.w <= FIELD.x1 && a.y + a.h <= FIELD.y1, `${a.id} на стене`);
  assert(!hit(a, centerBox), `${a.id} в центре`);
  for (const b of items.slice(i + 1)) assert(!hit(a, b), `${a.id} пересекает ${b.id}`);
}

const under = [{ input: svg(`<defs>${glow("soil", "#0c0d06", 0.36)}</defs>` + items.map((o) =>
  `<ellipse cx="${o.x + o.w / 2}" cy="${o.y + o.h * 0.85}" rx="${o.w * 0.75}" ry="${o.h * 0.4}" fill="url(#soil)"/>`).join("")) }];
for (const o of items) {
  const s = sprites[o.id];
  const sh = Math.round(o.h * 0.55), pad = 16;
  const shadow = await sharp(s.sil, { raw: { width: o.w, height: o.h, channels: 4 } })
    .resize(o.w, sh, { fit: "fill" })
    .extend({ top: pad, bottom: pad, left: pad, right: pad, background: { r: 0, g: 0, b: 0, alpha: 0 } })
    .blur(5).linear([1, 1, 1, 0.55], [0, 0, 0, 0]).png().toBuffer();
  under.push({ input: shadow, left: o.x - pad + 8, top: o.y + o.h - sh - pad + 4 });
}
const lamps = items.filter((o) => o.id.startsWith("lantern"))
  .map((o) => `<circle cx="${o.x + o.w / 2}" cy="${o.y + o.h * 0.4}" r="75" fill="url(#warm)"/>`).join("");
const arena = await sharp(floor)
  .composite([
    ...under,
    ...items.map((o) => ({ input: sprites[o.id].buf, left: o.x, top: o.y })),
    { input: svg(`<defs>${glow("warm", "#e08a35", 0.18)}</defs>${lamps}`), blend: "screen" },
  ])
  .removeAlpha().png(png).toBuffer();
writeFileSync(`${OUT}/arena.png`, arena);

// МАСКА: белое — коллизия (стены по периметру), чёрное — проходимо
const mask = await sharp(svg(`<rect width="${W}" height="${H}" fill="#fff"/><rect x="${FIELD.x0}" y="${FIELD.y0}" width="${fw}" height="${fh}" fill="#000" shape-rendering="crispEdges"/>`))
  .removeAlpha().toColourspace("b-w").png(png).toBuffer();
writeFileSync(`${OUT}/collision.png`, mask);

const layout = JSON.stringify({
  canvas: { w: W, h: H }, field: FIELD, centerFree: CENTER, heroPx: 68,
  coordinates: "x, y — левый верхний угол спрайта, px",
  groups: GROUPS.map(([id, , , ids]) => ({ id, items: ids })),
  items,
}, null, 2);
writeFileSync(`${OUT}/layout.json`, layout);

for (const f of ["arena", "floor", "collision"]) {
  const m = await sharp(`${OUT}/${f}.png`).metadata();
  assert.deepEqual([m.width, m.height, m.format], [W, H, "png"]);
}

// доля оранжевого: насыщенные яркие пиксели с оттенком 15–40°
const px = await sharp(arena).raw().toBuffer();
let orange = 0;
for (let i = 0; i < px.length; i += 3) {
  const [r, g, b] = [px[i], px[i + 1], px[i + 2]];
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  if (max === r && max > 140 && (max - min) / max > 0.6) {
    const hue = (60 * (g - b)) / (max - min);
    if (hue >= 15 && hue <= 40) orange++;
  }
}

const zip = new JSZip();
zip.file("arena.png", arena);
zip.file("floor_walls.png", floor);
zip.file("collision.png", mask);
zip.file("layout.json", layout);
for (const id of Object.keys(sprites))
  for (const dir of ["sprites", "silhouettes"]) zip.file(`${dir}/${id}.png`, readFileSync(`${OUT}/${dir}/${id}.png`));
writeFileSync("grave_biome.zip", await zip.generateAsync({ type: "nodebuffer" }));

console.log("OK: 24 предмета, зазор между группами", gap, "px; центр", CENTER, "; оранжевый", ((orange / (W * H)) * 100).toFixed(2), "%");
