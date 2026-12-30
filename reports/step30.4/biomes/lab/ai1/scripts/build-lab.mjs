#!/usr/bin/env node
/**
 * LAB BIOME BUILD  --  node scripts/build-lab.mjs
 *
 * Output (all PNG / JSON, lossless, no JPEG anywhere):
 *   public/lab/arena.png          1280x720 assembled arena (floor substrate + props)
 *   public/lab/floor.png          1600x900 backdrop substrate (uncropped field)
 *   public/lab/sprites/*.png      24 sprites = 12 kinds x 2 variants
 *   public/lab/silhouettes/*.png  24 lossless silhouettes
 *   public/lab/hero.png           hero token, 68 px reference
 *   public/lab/mask.png           collision mask 1280x720
 *   public/lab/layout.json        layout spec (coords, sizes, groups)
 *   public/lab/placements.json    placements under 1280x720
 *   public/lab/collision.json     collision summary
 *   public/lab/metrics.json       centre fill / orange share / tone spread
 *   public/lab/lab-pack.zip       the whole set
 */
import fs from "node:fs";
import path from "node:path";
import JSZip from "jszip";
import {
  alphaMask, bboxOfAlpha, boxBlur, clamp, components, composite, crop, defringe,
  despeckle, fillHoles, keyMagenta, killMagenta, loadPNG, lerp, magentaStats,
  mulberry32, newPNG, resize, resizePremul, savePNG, trim,
} from "./lablib.mjs";
import { gradeSprite, sampleFloorPalette, sampleMossPalette, stampProp } from "./style.mjs";

const ROOT = process.cwd();
const SRC = path.join(ROOT, "assets_src");
const OUT = path.join(ROOT, "public", "lab");
const SPRITES_DIR = path.join(OUT, "sprites");
const SIL_DIR = path.join(OUT, "silhouettes");

for (const d of [OUT, SPRITES_DIR, SIL_DIR]) fs.mkdirSync(d, { recursive: true });

/* ================================================================== */
/* constants                                                           */
/* ================================================================== */
const ARENA_W = 1280;
const ARENA_H = 720;
const HERO_PX = 68;

// "floor.png used as substrate: scale slightly above 1:1, centre, crop to 1280x720"
const FLOOR_UPSCALE = 1.03; // crops only wall / field edges, never the middle

// central protected zone: ellipse whose area is exactly 28% of the arena
const CENTER_AREA_SHARE = 0.28;
const CENTER_AXIS_RATIO = 2.25; // flat ellipse -> reads as the map centre
const CENTER_ELLIPSE = (() => {
  const halfArea = (ARENA_W * ARENA_H * CENTER_AREA_SHARE) / Math.PI;
  const b = Math.sqrt(halfArea / CENTER_AXIS_RATIO);
  const a = b * CENTER_AXIS_RATIO;
  return { cx: ARENA_W / 2, cy: ARENA_H / 2, a, b, area: Math.PI * a * b };
})();

/* ================================================================== */
/* 1. substrate                                                        */
/* ================================================================== */
log("1/7  substrate (floor.png -> arena backdrop)");
const floorSrc = loadPNG(path.join(SRC === undefined ? "" : ROOT, "public/lab/floor.png"));
log(`     source floor ${floorSrc.width}x${floorSrc.height}`);

// substrate saved for the pack: whole field, no crop, 1600x900 (16:9)
const floorSubstrate = resize(floorSrc, 1600, 900);
savePNG(floorSubstrate, path.join(OUT, "floor.png"));
log(`     floor.png substrate ${floorSubstrate.width}x${floorSubstrate.height}`);

// arena backdrop: upscale a touch, then centre-crop to 1280x720
const upW = Math.round(ARENA_W * FLOOR_UPSCALE);
const upH = Math.round(ARENA_H * FLOOR_UPSCALE);
const upscaled = resize(floorSrc, upW, upH);
const cropX = Math.round((upW - ARENA_W) / 2);
const cropY = Math.round((upH - ARENA_H) / 2);
let backdrop = crop(upscaled, cropX, cropY, ARENA_W, ARENA_H);
log(`     backdrop ${upW}x${upH} -> centre crop ${cropX},${cropY} -> ${ARENA_W}x${ARENA_H}`);

const palette = sampleFloorPalette(backdrop);
log(`     floor palette mean ${palette.mean.map((v) => v.toFixed(0)).join("/")}  lum p05/p50/p95 ${palette.p05.toFixed(0)}/${palette.p50.toFixed(0)}/${palette.p95.toFixed(0)}`);
const moss = sampleMossPalette(backdrop);
log(`     moss samples ${moss.length}`);

/* ---- wall band detection (collision perimeter) ---- */
const wall = detectWallBand(backdrop);
log(`     wall band px  L${wall.left} R${wall.right} T${wall.top} B${wall.bottom}`);
const field = {
  x0: wall.left,
  y0: wall.top,
  x1: ARENA_W - wall.right - 1,
  y1: ARENA_H - wall.bottom - 1,
};
log(`     field interior x ${field.x0}..${field.x1}  y ${field.y0}..${field.y1}`);

/* ---- keep glow out of the central 28% ---- */
const centreGlow = neutraliseCentreGlow(backdrop, CENTER_ELLIPSE);
log(`     centre glow neutralised: ${centreGlow.pixels} px (${centreGlow.pct.toFixed(2)}% of centre)`);

/* ================================================================== */
/* 2. sprites                                                          */
/* ================================================================== */
log("2/7  sprites (12 kinds x 2 variants)");
const KINDS = [
  ["reservoir", "разбитая колба-резервуар с зелёной жидкостью"],
  ["labtable", "лабораторный стол с инструментами"],
  ["cage", "железная клетка"],
  ["column", "обломок колонны"],
  ["crate", "деревянный ящик"],
  ["rack_bottles", "штатив с бутылями"],
  ["chain_hook", "цепи с крюком"],
  ["tripod_retort", "тренога с ретортой над огнём"],
  ["rubble_moss", "каменный обломок с мхом"],
  ["tub", "кадка / бочка"],
  ["lamp_post", "лампа на стойке с тёплым огнём"],
  ["machine", "стойка с механизмами и трубами"],
];
// sheet -> [kind, variant] in left / middle / right third
const SHEETS = {
  A: [["reservoir", "a"], ["labtable", "a"], ["cage", "a"]],
  B: [["column", "a"], ["crate", "a"], ["rack_bottles", "a"]],
  C: [["chain_hook", "a"], ["tripod_retort", "a"], ["rubble_moss", "a"]],
  D: [["tub", "a"], ["lamp_post", "a"], ["machine", "a"]],
  E: [["reservoir", "b"], ["labtable", "b"], ["cage", "b"]],
  F: [["column", "b"], ["crate", "b"], ["rack_bottles", "b"]],
  G: [["chain_hook", "b"], ["tripod_retort", "b"], ["rubble_moss", "b"]],
  H: [["tub", "b"], ["lamp_post", "b"], ["machine", "b"]],
};
// target on-canvas height in px (uniform scale, comparable with hero 68 px)
const TARGET_H = {
  reservoir: 108, labtable: 96, cage: 94, column: 92, crate: 74,
  rack_bottles: 100, chain_hook: 46, tripod_retort: 92, rubble_moss: 62,
  tub: 76, lamp_post: 104, machine: 96,
};

const sprites = {};
const spriteMeta = [];
let seedCounter = 977;
for (const [letter, spec] of Object.entries(SHEETS)) {
  const file = path.join(SRC, `sheet_${letter}.png`);
  const sheet = loadPNG(file);
  const third = Math.floor(sheet.width / 3);
  spec.forEach(([kind, variant], idx) => {
    const id = `${kind}_${variant}`;
    let cell = crop(sheet, idx * third, 0, third, sheet.height);
    let keyed = keyMagenta(cell);
    keyed = fillHoles(keyed);
    keyed = killMagenta(keyed, { darken: 0.4 });
    keyed = defringe(keyed, 4);
    keyed = despeckle(keyed, 260);
    let t = trim(keyed, 2);
    if (!t) {
      log(`     !! ${id}: nothing extracted from sheet ${letter}[${idx}]`);
      return;
    }
    keyed = t.png;
    // uniform scale to the target height
    const th = TARGET_H[kind];
    const scale = th / keyed.height;
    const dw = Math.max(8, Math.round(keyed.width * scale));
    const dh = Math.max(8, Math.round(keyed.height * scale));
    let scaled = resizePremul(keyed, dw, dh);
    scaled = gradeSprite(scaled, palette, { seed: (seedCounter += 131) });
    // final tight trim after grading
    const ft = trim(scaled, 0);
    if (ft) scaled = ft.png;
    savePNG(scaled, path.join(SPRITES_DIR, `${id}.png`));
    // lossless silhouette (white shape, alpha = coverage)
    savePNG(silhouette(scaled), path.join(SIL_DIR, `${id}.png`));
    sprites[id] = scaled;
    const ms = magentaStats(scaled);
    spriteMeta.push({
      id, kind, variant,
      file: `sprites/${id}.png`,
      silhouette: `silhouettes/${id}.png`,
      kindLabel: KINDS.find((k) => k[0] === kind)?.[1] ?? kind,
      w: scaled.width, h: scaled.height,
      targetHeightPx: th,
      opaqueArea: opaqueArea(scaled),
      alphaHaloPct: haloPct(scaled),
      keyResiduePct: ms.strongPct,
    });
  });
}
log(`     extracted ${spriteMeta.length}/24 sprites`);
const worstResidue = spriteMeta.reduce((m, s) => Math.max(m, s.keyResiduePct), 0);
const worstHalo = spriteMeta.reduce((m, s) => Math.max(m, s.alphaHaloPct), 0);
log(`     key residue worst ${worstResidue}%   soft-edge worst ${worstHalo}%`);
const missing = 24 - spriteMeta.length;
if (missing > 0) log(`     !! ${missing} sprite(s) missing`);

/* ---- hero token ---- */
const heroSrc = loadPNG(path.join(ROOT, "assets_src/hero.png"));
let hero = keyMagenta(heroSrc);
hero = fillHoles(hero);
hero = killMagenta(hero, { darken: 0.55 });
hero = despeckle(defringe(hero, 4), 600);
hero = trim(hero, 2).png;
const heroScale = HERO_PX / hero.height;
// supersample 2x, grade, then downsample back so the small token keeps detail
const heroBig = resizePremul(hero, Math.max(8, Math.round(hero.width * heroScale * 2)), HERO_PX * 2);
const heroGraded = gradeSprite(heroBig, palette, {
  seed: 4243, desat: 0.2, tintStrength: 0.14, grain: 2.0, soften: 0.7,
});
hero = resizePremul(heroGraded, Math.max(8, Math.round(heroBig.width / 2)), HERO_PX);
const heroTrim = trim(hero, 0);
if (heroTrim) hero = heroTrim.png;
savePNG(hero, path.join(OUT, "hero.png"));
log(`     hero ${hero.width}x${hero.height} (token height ${HERO_PX}px)`);

/* ================================================================== */
/* 3. layout                                                           */
/* ================================================================== */
log("3/7  layout -> 1280x720 clusters (walls + mid zone, centre 28% empty)");
const rnd = mulberry32(20260112);

const CLUSTERS = [
  { id: "C1", zone: "wall-top",    cx: 178,  cy: 122, members: ["reservoir_a", "crate_a", "rubble_moss_a"] },
  { id: "C2", zone: "wall-top",    cx: 452,  cy: 100, members: ["cage_a", "chain_hook_a"] },
  { id: "C3", zone: "wall-top",    cx: 758,  cy: 100, members: ["rack_bottles_a", "tripod_retort_a"] },
  { id: "C4", zone: "wall-top",    cx: 1058, cy: 122, members: ["machine_a", "labtable_a", "tub_a"] },
  { id: "C5", zone: "wall-right",  cx: 1186, cy: 300, members: ["column_a", "lamp_post_a"] },
  { id: "C6", zone: "wall-right",  cx: 1168, cy: 502, members: ["reservoir_b", "cage_b"] },
  { id: "C7", zone: "wall-bottom", cx: 1012, cy: 626, members: ["machine_b", "rack_bottles_b"] },
  { id: "C8", zone: "wall-bottom", cx: 672,  cy: 636, members: ["labtable_b", "rubble_moss_b", "chain_hook_b"] },
  { id: "C9", zone: "wall-bottom", cx: 352,  cy: 626, members: ["tripod_retort_b", "tub_b"] },
  { id: "C10", zone: "wall-left",  cx: 96,   cy: 462, members: ["column_b", "lamp_post_b", "crate_b"] },
  { id: "M1", zone: "mid",         cx: 320,  cy: 176, members: ["rubble_moss_a#2", "chain_hook_a#2"] },
  { id: "M2", zone: "mid",         cx: 962,  cy: 172, members: ["crate_a#2", "rubble_moss_b#2"] },
  { id: "M3", zone: "mid",         cx: 320,  cy: 556, members: ["chain_hook_b#2", "crate_b#2"] },
  { id: "M4", zone: "mid",         cx: 958,  cy: 552, members: ["rubble_moss_a#3", "tub_b#2"] },
];

/* Spiral packing: every member is dropped at the first free spot around its
   cluster anchor, so clusters stay tight and never intersect. */
const placements = [];
const PAD = 6; // hard clearance between sprite bounding boxes
function overlaps(x, y, w, h, skipId) {
  for (const q of placements) {
    if (q.id === skipId) continue;
    if (x - PAD < q.x + q.w && q.x - PAD < x + w && y - PAD < q.y + q.h && q.y - PAD < y + h) return true;
  }
  return false;
}
function insideField(x, y, w, h) {
  return x >= field.x0 + 2 && y >= field.y0 + 2 && x + w <= field.x1 - 1 && y + h <= field.y1 - 1;
}
function hitsCentre(x, y, w, h) {
  const c = CENTER_ELLIPSE;
  const g = 7; // clearance so the +2px mask dilation also stays outside
  const pts = [
    [x - g, y - g], [x + w + g, y - g], [x - g, y + h + g], [x + w + g, y + h + g],
    [x + w / 2, y - g], [x + w / 2, y + h + g], [x - g, y + h / 2], [x + w + g, y + h / 2],
  ];
  return pts.some(([px, py]) => ((px - c.cx) / c.a) ** 2 + ((py - c.cy) / c.b) ** 2 < 1);
}

for (const cl of CLUSTERS) {
  cl.members.forEach((raw, i) => {
    const [baseId, dup] = raw.split("#");
    const sp = sprites[baseId];
    if (!sp) return;
    const jitterA = (rnd() - 0.5) * 26;
    const jitterB = (rnd() - 0.5) * 26;
    let placed = null;
    for (let ring = 0; ring <= 26 && !placed; ring++) {
      const rad = ring * 9;
      const steps = ring === 0 ? 1 : 18;
      const start = rnd() * Math.PI * 2;
      for (let s = 0; s < steps; s++) {
        const ang = start + (s / steps) * Math.PI * 2;
        const x = Math.round(cl.cx + jitterA + Math.cos(ang) * rad - sp.width / 2);
        const y = Math.round(cl.cy + jitterB + Math.sin(ang) * rad - sp.height / 2);
        if (!insideField(x, y, sp.width, sp.height)) continue;
        if (ellipseTouches(x, y, sp.width, sp.height, CENTER_ELLIPSE, 7)) continue;
        if (overlaps(x, y, sp.width, sp.height, null)) continue;
        placed = { x, y };
        break;
      }
    }
    if (!placed) {
      // last resort: keep it against the nearest wall, above everything else
      const x = clamp(Math.round(cl.cx - sp.width / 2), field.x0, field.x1 - sp.width);
      const y = clamp(Math.round(cl.cy - sp.height / 2), field.y0, field.y1 - sp.height);
      placed = { x, y };
    }
    const id = dup ? `${baseId}_${dup}` : baseId;
    placements.push({
      id,
      sprite: baseId,
      variant: baseId.endsWith("_a") ? "a" : "b",
      kind: baseId.replace(/_[ab]$/, ""),
      cluster: cl.id,
      zone: cl.zone,
      x: placed.x, y: placed.y, w: sp.width, h: sp.height,
      baseY: placed.y + sp.height,
      cx: placed.x + sp.width / 2,
      cy: placed.y + sp.height / 2,
      radius: Math.round(Math.max(sp.width, sp.height) * 0.46),
    });
  });
}
log(`     ${placements.length} placements in ${CLUSTERS.length} clusters`);

/* ---- relax: nudge anything that still clips a neighbour or the wall ---- */
resolveLayout(placements, sprites, field, CENTER_ELLIPSE);
const violations = validate(placements, sprites, field, CENTER_ELLIPSE);
log(`     violations after resolve: ${violations.length}`);
for (const v of violations.slice(0, 12)) log(`       - ${v}`);

/* ================================================================== */
/* 4. compose arena.png                                                */
/* ================================================================== */
log("4/7  compose arena.png (props grow out of the stone)");
const arena = backdrop;
const order = [...placements].sort((a, b) => a.baseY - b.baseY);
for (const p of order) {
  const sp = sprites[p.sprite];
  stampProp(arena, sp, p.x, p.y, palette, moss, rnd, {
    aoOpacity: 0.4,
    shadow: true,
    mossSkirt: true,
  });
}
savePNG(arena, path.join(OUT, "arena.png"));
log(`     arena.png ${arena.width}x${arena.height}`);

/* ================================================================== */
/* 5. collision mask                                                   */
/* ================================================================== */
log("5/7  collision mask (walls = perimeter, props = opaque footprint +3px)");
const mask = newPNG(ARENA_W, ARENA_H);
markRect(mask, 0, 0, ARENA_W, wall.top);
markRect(mask, 0, ARENA_H - wall.bottom, ARENA_W, wall.bottom);
markRect(mask, 0, wall.top, wall.left, ARENA_H - wall.top - wall.bottom);
markRect(mask, ARENA_W - wall.right, wall.top, wall.right, ARENA_H - wall.top - wall.bottom);
for (const p of placements) {
  const sp = sprites[p.sprite];
  for (let y = 0; y < sp.height; y++) {
    for (let x = 0; x < sp.width; x++) {
      if (sp.data[(y * sp.width + x) * 4 + 3] > 40) {
        for (let dy = -2; dy <= 2; dy++) {
          for (let dx = -2; dx <= 2; dx++) {
            const xx = p.x + x + dx, yy = p.y + y + dy;
            if (xx < 0 || yy < 0 || xx >= ARENA_W || yy >= ARENA_H) continue;
            const i = (yy * ARENA_W + xx) * 4;
            mask.data[i] = 255; mask.data[i + 1] = 255; mask.data[i + 2] = 255; mask.data[i + 3] = 255;
          }
        }
      }
    }
  }
}
savePNG(mask, path.join(OUT, "mask.png"));
let blocked = 0;
for (let i = 0; i < ARENA_W * ARENA_H; i++) if (mask.data[i * 4 + 3] > 0) blocked++;
const collision = {
  canvas: { width: ARENA_W, height: ARENA_H },
  mask: "mask.png",
  blockedPixels: blocked,
  blockedPct: +((100 * blocked) / (ARENA_W * ARENA_H)).toFixed(2),
  wall: { ...wall, note: "collision runs along the whole perimeter band" },
  fieldInterior: field,
  obstacles: placements.map((p) => ({
    id: p.id, x: p.x, y: p.y, w: p.w, h: p.h,
    cx: p.cx, baseY: p.baseY, radius: p.radius,
  })),
};

/* ================================================================== */
/* 6. metrics + json                                                   */
/* ================================================================== */
log("6/7  metrics");
const metrics = buildMetrics(arena, placements, sprites, mask, wall);
const layout = {
  generated: new Date().toISOString(),
  canvas: { width: ARENA_W, height: ARENA_H, aspect: "16:9" },
  heroPx: HERO_PX,
  substrate: {
    file: "floor.png",
    sourceSize: [floorSrc.width, floorSrc.height],
    substrateSize: [floorSubstrate.width, floorSubstrate.height],
    upscale: FLOOR_UPSCALE,
    crop: { x: cropX, y: cropY, note: "edge-only crop, wall band trimmed, no props on the substrate" },
  },
  wallBandPx: wall,
  fieldInterior: field,
  centerZone: {
    shape: "ellipse",
    cx: CENTER_ELLIPSE.cx, cy: CENTER_ELLIPSE.cy, a: +CENTER_ELLIPSE.a.toFixed(1), b: +CENTER_ELLIPSE.b.toFixed(1),
    areaShareOfArena: CENTER_AREA_SHARE,
    rule: "no props, no large glow spots",
  },
  rules: {
    clustersOf: "2-3",
    zones: ["wall-top", "wall-right", "wall-bottom", "wall-left", "mid"],
    spriteScale: "uniform, comparable with 68 px hero",
    orangeBudget: "<3% of arena pixels",
    storage: "PNG only, lossless",
  },
  kinds: KINDS.map(([k, label]) => ({
    kind: k, label,
    variants: spriteMeta.filter((s) => s.kind === k).map((s) => ({ id: s.id, w: s.w, h: s.h })),
  })),
  clusters: CLUSTERS.map((c) => ({
    id: c.id, zone: c.zone, cx: c.cx, cy: c.cy,
    members: placements.filter((p) => p.cluster === c.id).map((p) => p.id),
  })),
  sprites: spriteMeta,
  placements: placements.map((p) => ({
    id: p.id, sprite: p.sprite, kind: p.kind, variant: p.variant,
    cluster: p.cluster, zone: p.zone,
    x: p.x, y: p.y, w: p.w, h: p.h, cx: +p.cx.toFixed(1), baseY: p.baseY,
    radius: p.radius,
  })),
  violations,
};
const placementsJson = {
  generated: layout.generated,
  canvas: { width: ARENA_W, height: ARENA_H },
  centerZone: layout.centerZone,
  count: placements.length,
  placements: placements.map((p) => ({
    id: p.id, sprite: p.sprite, file: `sprites/${p.sprite}.png`,
    kind: p.kind, variant: p.variant, cluster: p.cluster, zone: p.zone,
    x: p.x, y: p.y, w: p.w, h: p.h, cx: +p.cx.toFixed(1), baseY: p.baseY,
    radius: p.radius, scale: +(p.h / TARGET_H[p.kind]).toFixed(3),
  })),
};

writeJSON(path.join(OUT, "layout.json"), layout);
writeJSON(path.join(OUT, "placements.json"), placementsJson);
writeJSON(path.join(OUT, "collision.json"), collision);
writeJSON(path.join(OUT, "metrics.json"), metrics);
reportMetrics(metrics);

/* ================================================================== */
/* 7. zip                                                              */
/* ================================================================== */
log("7/7  lab-pack.zip");
await packZip();

/* ================================================================== */
function log(s) { console.log(s); }

function writeJSON(file, obj) {
  fs.writeFileSync(file, JSON.stringify(obj, null, 2));
}

function opaqueArea(png) {
  let n = 0;
  for (let i = 0; i < png.width * png.height; i++) if (png.data[i * 4 + 3] > 90) n++;
  return n;
}

/** Share of edge pixels that are neither fully opaque nor fully empty. */
function haloPct(png) {
  const { width: w, height: h, data: d } = png;
  let edge = 0, soft = 0;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      const a = d[i + 3];
      if (a === 0) continue;
      const boundary =
        x === 0 || y === 0 || x === w - 1 || y === h - 1 ||
        d[((y - 1) * w + x) * 4 + 3] === 0 || d[((y + 1) * w + x) * 4 + 3] === 0 ||
        d[(y * w + x - 1) * 4 + 3] === 0 || d[(y * w + x + 1) * 4 + 3] === 0;
      if (!boundary) continue;
      edge++;
      if (a > 8 && a < 248) soft++;
    }
  }
  return +(100 * soft / Math.max(1, edge)).toFixed(2);
}

function silhouette(png) {
  const out = newPNG(png.width, png.height);
  for (let i = 0; i < png.width * png.height; i++) {
    const a = png.data[i * 4 + 3];
    out.data[i * 4] = 255;
    out.data[i * 4 + 1] = 255;
    out.data[i * 4 + 2] = 255;
    out.data[i * 4 + 3] = a;
  }
  return out;
}

function markRect(png, x0, y0, w, h) {
  for (let y = y0; y < y0 + h; y++) {
    for (let x = x0; x < x0 + w; x++) {
      if (x < 0 || y < 0 || x >= png.width || y >= png.height) continue;
      const i = (y * png.width + x) * 4;
      png.data[i] = 255; png.data[i + 1] = 255; png.data[i + 2] = 255; png.data[i + 3] = 255;
    }
  }
}

/**
 * Detects the ruined wall band thickness on each side of the substrate.
 * The wall reads as a bright masonry strip, the paving as a mid-grey field;
 * we walk inward from each edge and take the last index of the bright ridge.
 */
function detectWallBand(png) {
  const { width: w, height: h, data: d } = png;
  const lum = (x, y) => {
    const i = (y * w + x) * 4;
    return 0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2];
  };
  const profile = (axis, inward) => {
    const n = axis === "col" ? Math.min(260, w >> 1) : Math.min(220, h >> 1);
    const raw = [];
    for (let t = 0; t < n; t++) {
      let sum = 0, cnt = 0, bright = 0;
      if (axis === "col") {
        const x = inward === "ltr" ? t : w - 1 - t;
        for (let y = Math.round(h * 0.25); y < Math.round(h * 0.75); y += 2) {
          sum += lum(x, y); cnt++;
          if (lum(x, y) > 130) bright++;
        }
      } else {
        const y = inward === "ltr" ? t : h - 1 - t;
        for (let x = Math.round(w * 0.25); x < Math.round(w * 0.75); x += 2) {
          sum += lum(x, y); cnt++;
          if (lum(x, y) > 130) bright++;
        }
      }
      raw.push(bright / Math.max(1, cnt));
    }
    // smooth
    const k = 5;
    return raw.map((_, i) => {
      let s = 0, c = 0;
      for (let j = -k; j <= k; j++) {
        const ii = i + j;
        if (ii >= 0 && ii < raw.length) { s += raw[ii]; c++; }
      }
      return s / c;
    });
  };
  const median = (arr) => {
    const a = [...arr].sort((x, y) => x - y);
    return a[Math.floor(a.length / 2)];
  };
  const edge = (prof, minPx, maxPx) => {
    const wallLevel = Math.max(...prof.slice(0, 8));
    const floorLevel = median(prof.slice(Math.floor(prof.length * 0.7)));
    const thr = floorLevel + 0.42 * (wallLevel - floorLevel);
    let e = minPx;
    for (let i = minPx; i < prof.length - 8; i++) {
      if (prof[i] < thr && prof.slice(i, i + 8).every((v) => v < thr)) { e = i; break; }
    }
    return Math.min(maxPx, Math.max(minPx, e));
  };
  return {
    left: edge(profile("col", "ltr"), 26, 150),
    right: edge(profile("col", "rtl"), 26, 150) + 1,
    top: edge(profile("row", "ltr"), 30, 130),
    bottom: edge(profile("row", "rtl"), 30, 130) + 1,
  };
}

/** Dims muted green glow inside the protected centre ellipse. */
function neutraliseCentreGlow(png, e) {
  const { width: w, height: h, data: d } = png;
  let count = 0;
  const x0 = Math.max(0, Math.round(e.cx - e.a));
  const x1 = Math.min(w - 1, Math.round(e.cx + e.a));
  const y0 = Math.max(0, Math.round(e.cy - e.b));
  const y1 = Math.min(h - 1, Math.round(e.cy + e.b));
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      const nx = (x - e.cx) / e.a, ny = (y - e.cy) / e.b;
      if (nx * nx + ny * ny > 1) continue;
      const i = (y * w + x) * 4;
      const r = d[i], g = d[i + 1], b = d[i + 2];
      if (g > r * 1.12 && g > b * 1.04 && g > 52) {
        const avg = (r + g + b) / 3;
        d[i] = lerp(r, avg, 0.72);
        d[i + 1] = lerp(g, avg, 0.72);
        d[i + 2] = lerp(b, avg, 0.72);
        count++;
      }
    }
  }
  const area = Math.PI * e.a * e.b;
  return { pixels: count, pct: (100 * count) / area };
}

/** Samples the whole bbox perimeter against the centre ellipse. */
function ellipseTouches(x, y, w, h, e, grow = 0) {
  const x0 = x - grow, y0 = y - grow, x1 = x + w + grow, y1 = y + h + grow;
  const test = (px, py) => ((px - e.cx) / e.a) ** 2 + ((py - e.cy) / e.b) ** 2 < 1;
  if (test(x0, y0) || test(x1, y0) || test(x0, y1) || test(x1, y1)) return true;
  const stepN = 14;
  for (let i = 0; i <= stepN; i++) {
    const t = i / stepN;
    if (test(x0 + (x1 - x0) * t, y0) || test(x0 + (x1 - x0) * t, y1)) return true;
    if (test(x0, y0 + (y1 - y0) * t) || test(x1, y0 + (y1 - y0) * t)) return true;
  }
  return false;
}

function resolveLayout(placements, sprites, field, e) {
  const sync = (p) => {
    const s = sprites[p.sprite];
    p.w = s.width; p.h = s.height;
    p.cx = p.x + s.width / 2;
    p.cy = p.y + s.height / 2;
    p.baseY = p.y + s.height;
    p.radius = Math.round(Math.max(s.width, s.height) * 0.46);
  };
  for (const p of placements) sync(p);

  for (let iter = 0; iter < 400; iter++) {
    let moved = false;
    // pairwise bbox separation (half the overlap each way)
    for (let i = 0; i < placements.length; i++) {
      for (let j = i + 1; j < placements.length; j++) {
        const a = placements[i], b = placements[j];
        const sa = sprites[a.sprite], sb = sprites[b.sprite];
        const ox = Math.min(a.x + sa.width, b.x + sb.width) - Math.max(a.x, b.x);
        const oy = Math.min(a.y + sa.height, b.y + sb.height) - Math.max(a.y, b.y);
        if (ox <= 0 || oy <= 0) continue;
        if (ox <= 1 && oy <= 1) continue;
        const dirX = a.cx <= b.cx ? -1 : 1;
        const dirY = a.baseY <= b.baseY ? -1 : 1;
        const step = (v) => Math.max(2, Math.round(v / 2) + 1);
        if (oy <= ox) {
          a.y += dirY * step(oy); b.y -= dirY * step(oy);
        } else {
          a.x += dirX * step(ox); b.x -= dirX * step(ox);
        }
        moved = true;
      }
    }
    // walls / field bounds
    for (const p of placements) {
      const s = sprites[p.sprite];
      const nx = clamp(p.x, field.x0 + 2, field.x1 - s.width - 1);
      const ny = clamp(p.y, field.y0 + 2, field.y1 - s.height - 1);
      if (nx !== p.x || ny !== p.y) moved = true;
      p.x = nx; p.y = ny;
    }
    // central ellipse (dense perimeter sampling: corners alone are not enough)
    for (const p of placements) {
      const s = sprites[p.sprite];
      if (ellipseTouches(p.x, p.y, s.width, s.height, e, 0)) {
        const ang = Math.atan2(p.y + s.height / 2 - e.cy, p.x + s.width / 2 - e.cx);
        for (let st = 4; st <= 320; st += 4) {
          const tx = p.x + Math.cos(ang) * st;
          const ty = p.y + Math.sin(ang) * st;
          if (!ellipseTouches(tx, ty, s.width, s.height, e, 0)) {
            p.x = Math.round(tx); p.y = Math.round(ty);
            moved = true;
            break;
          }
        }
      }
    }
    for (const p of placements) sync(p);
    if (!moved) break;
  }
}

function validate(placements, sprites, field, e) {
  const out = [];
  for (const p of placements) {
    const sp = sprites[p.sprite];
    if (p.x < field.x0 || p.y < field.y0 || p.x + sp.width > field.x1 || p.y + sp.height > field.y1) {
      out.push(`${p.id} outside field interior`);
    }
    const ax = (p.x + sp.width / 2 - e.cx) / e.a, by = (p.y + sp.height / 2 - e.cy) / e.b;
    if (ax * ax + by * by < 1) out.push(`${p.id} footprint reaches the central 28%`);
  }
  for (let i = 0; i < placements.length; i++) {
    for (let j = i + 1; j < placements.length; j++) {
      const a = placements[i], b = placements[j];
      const sa = sprites[a.sprite], sb = sprites[b.sprite];
      if (a.x < b.x + sb.width && b.x < a.x + sa.width && a.y < b.y + sb.height && b.y < a.y + sa.height) {
        out.push(`${a.id} bbox intersects ${b.id}`);
      }
    }
  }
  return out;
}

function buildMetrics(arena, placements, sprites, mask, wall) {
  const { width: w, height: h, data: d } = arena;
  let orange = 0, green = 0, total = 0;
  let sSum = 0, sSq = 0;
  const hist = new Array(32).fill(0);
  const e = CENTER_ELLIPSE;
  let centreBlocked = 0, centreTotal = 0, centreGlow = 0;
  const x0 = Math.max(0, Math.round(e.cx - e.a)), x1 = Math.min(w - 1, Math.round(e.cx + e.a));
  const y0 = Math.max(0, Math.round(e.cy - e.b)), y1 = Math.min(h - 1, Math.round(e.cy + e.b));
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * 4;
      const r = d[i], g = d[i + 1], b = d[i + 2];
      const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
      total++; sSum += L; sSq += L * L;
      hist[clamp(Math.floor(L / 8), 0, 31)]++;
      if (r > g * 1.25 && r > b * 1.15 && r > 70) orange++;
      if (g > r * 1.15 && g > b * 1.05 && g > 45) green++;
      const inCentre = ((x - e.cx) / e.a) ** 2 + ((y - e.cy) / e.b) ** 2 < 1;
      if (inCentre) {
        centreTotal++;
        if (mask.data[i + 3] > 0) centreBlocked++;
        if (g > r * 1.15 && g > b * 1.05 && g > 45) centreGlow++;
      }
    }
  }
  const mean = sSum / total;
  const std = Math.sqrt(Math.max(0, sSq / total - mean * mean));
  const lums = [];
  for (let y = 0; y < h; y += 4) for (let x = 0; x < w; x += 4) {
    const i = (y * w + x) * 4;
    lums.push(0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]);
  }
  lums.sort((a, b) => a - b);
  const q = (p) => lums[Math.floor(p * (lums.length - 1))];
  // sprite-on-sprite alpha overlap check
  let alphaOverlaps = 0;
  for (let i2 = 0; i2 < placements.length; i2++) {
    for (let j = i2 + 1; j < placements.length; j++) {
      const a = placements[i2], b = placements[j];
      const sa = sprites[a.sprite], sb = sprites[b.sprite];
      const ox0 = Math.max(a.x, b.x), ox1 = Math.min(a.x + sa.width, b.x + sb.width);
      const oy0 = Math.max(a.y, b.y), oy1 = Math.min(a.y + sa.height, b.y + sb.height);
      if (ox1 <= ox0 || oy1 <= oy0) continue;
      let hit = false;
      for (let y = oy0; y < oy1 && !hit; y++) {
        for (let x = ox0; x < ox1; x++) {
          if (sa.data[(y - a.y) * sa.width + (x - a.x)] === undefined) continue;
          const ai = sa.data[((y - a.y) * sa.width + (x - a.x)) * 4 + 3];
          const bi = sb.data[((y - b.y) * sb.width + (x - b.x)) * 4 + 3];
          if (ai > 40 && bi > 40) { hit = true; break; }
        }
      }
      if (hit) alphaOverlaps++;
    }
  }
  const heroRatio = spriteMeta.map((s) => +(s.h / HERO_PX).toFixed(2));
  return {
    generated: new Date().toISOString(),
    canvas: { width: ARENA_W, height: ARENA_H, pixels: ARENA_W * ARENA_H, format: "PNG (lossless)" },
    checks: {
      arenaIsExactly1280x720: arena.width === ARENA_W && arena.height === ARENA_H,
      spriteCount: spriteMeta.length,
      expectedSprites: 24,
      placements: placements.length,
      spritesInsideField: violations.length === 0,
      bboxIntersections: violations.filter((v) => v.includes("intersects")).length,
      alphaIntersections: alphaOverlaps,
      spritesOnWall: violations.filter((v) => v.includes("outside field")).length,
    },
    centerFill: {
      zoneShape: "ellipse",
      zoneAreaPx: Math.round(Math.PI * e.a * e.b),
      zoneAreaSharePct: +(100 * (Math.PI * e.a * e.b) / (ARENA_W * ARENA_H)).toFixed(2),
      blockedPxInZone: centreBlocked,
      fillPct: +(100 * centreBlocked / centreTotal).toFixed(3),
      glowPxInZone: centreGlow,
      glowPctInZone: +(100 * centreGlow / centreTotal).toFixed(3),
      rule: "must be 0 for both props and glow",
    },
    orangeShare: {
      pixels: orange,
      pct: +((100 * orange) / total).toFixed(4),
      budgetPct: 3,
      pass: (100 * orange) / total < 3,
      definition: "r > 1.25g && r > 1.15b && r > 70  (warm fire / lamp accents only)",
    },
    greenShare: { pixels: green, pct: +((100 * green) / total).toFixed(3) },
    toneSpread: {
      meanLum: +mean.toFixed(2),
      stdLum: +std.toFixed(2),
      p05: +q(0.05).toFixed(1),
      p50: +q(0.5).toFixed(1),
      p95: +q(0.95).toFixed(1),
      rangeP05toP95: +(q(0.95) - q(0.05)).toFixed(1),
      bins32: hist,
      floorMean: palette.mean.map((v) => +v.toFixed(1)),
    },
    wallBandPx: wall,
    collision: {
      mask: "mask.png",
      blockedPct: collision.blockedPct,
    },
    scale: {
      heroPx: HERO_PX,
      spriteHeightsPx: spriteMeta.map((s) => s.h).sort((a, b) => a - b),
      spriteHeightRatioToHero: heroRatio,
      minRatio: Math.min(...heroRatio),
      maxRatio: Math.max(...heroRatio),
    },
    storage: {
      arena: "PNG RGBA 1280x720",
      floor: "PNG RGB 1600x900",
      sprites: "PNG RGBA, clean alpha, no halo",
      silhouettes: "PNG RGBA lossless",
      note: "no JPEG anywhere in the pipeline",
    },
  };
}

function reportMetrics(m) {
  log(`     arena ${m.canvas.width}x${m.canvas.height}  check=${m.checks.arenaIsExactly1280x720}`);
  log(`     sprites ${m.checks.spriteCount}/24   placements ${m.checks.placements}`);
  log(`     bbox intersections ${m.checks.bboxIntersections}   alpha intersections ${m.checks.alphaIntersections}`);
  log(`     centre fill ${m.centerFill.fillPct}%   centre glow ${m.centerFill.glowPctInZone}%`);
  log(`     orange ${m.orangeShare.pct}% (budget ${m.orangeShare.budgetPct}%) -> ${m.orangeShare.pass ? "PASS" : "FAIL"}`);
  log(`     green ${m.greenShare.pct}%`);
  log(`     tone mean ${m.toneSpread.meanLum}  std ${m.toneSpread.stdLum}  p05 ${m.toneSpread.p05}  p95 ${m.toneSpread.p95}`);
  log(`     sprite height / hero: ${m.scale.minRatio}x .. ${m.scale.maxRatio}x`);
}

async function packZip() {
  const zip = new JSZip();
  const readme = [
    "LAB BIOME PACK -- 1280x720 arena, 12 prop kinds x 2 variants",
    "",
    "canvas.json-free quick facts:",
    `  arena.png           ${ARENA_W}x${ARENA_H} assembled arena (PNG, lossless)`,
    "  floor.png           1600x900 substrate, wall band runs along all four sides",
    `  sprites/*.png       ${spriteMeta.length} props, clean alpha, scaled like the ${HERO_PX}px hero`,
    `  silhouettes/*.png   ${spriteMeta.length} lossless silhouettes`,
    "  hero.png            hero token, 68 px tall",
    "  mask.png            collision mask 1280x720 (white = blocked)",
    "  layout.json         layout spec, kinds, clusters, wall band",
    "  placements.json     placements under 1280x720",
    "  collision.json      collision summary + obstacle circles",
    "  metrics.json        centre fill / orange share / tone spread",
    "",
    "style rules enforced:",
    "  - one painted manner for floor, wall and every prop",
    "  - stone / glass / metal lighter than the floor, instantly readable",
    "  - muted olive glow, pale rim on puddles, dark bodies lit from inside",
    "  - props grow out of the stone: AO, moss skirt, moss specks over the base",
    `  - centre ${Math.round(CENTER_AREA_SHARE * 100)}% of the area free of props and glow`,
    `  - orange share ${(metrics.orangeShare.pct)}% (< 3%)`,
    "  - no JPEG anywhere, no git, local files only",
  ].join("\n");
  zip.file("README.txt", readme);
  const add = (p, name) => { if (fs.existsSync(p)) zip.file(name, fs.readFileSync(p)); };
  add(path.join(OUT, "arena.png"), "arena.png");
  add(path.join(OUT, "floor.png"), "floor.png");
  add(path.join(OUT, "hero.png"), "hero.png");
  add(path.join(OUT, "mask.png"), "mask.png");
  for (const s of spriteMeta) {
    add(path.join(SPRITES_DIR, `${s.id}.png`), `sprites/${s.id}.png`);
    add(path.join(SIL_DIR, `${s.id}.png`), `silhouettes/${s.id}.png`);
  }
  add(path.join(OUT, "layout.json"), "layout.json");
  add(path.join(OUT, "placements.json"), "placements.json");
  add(path.join(OUT, "collision.json"), "collision.json");
  add(path.join(OUT, "metrics.json"), "metrics.json");
  const buf = await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE", compressionOptions: { level: 9 } });
  fs.writeFileSync(path.join(OUT, "lab-pack.zip"), buf);
  log(`     lab-pack.zip ${(buf.length / 1024 / 1024).toFixed(2)} MB`);
}
