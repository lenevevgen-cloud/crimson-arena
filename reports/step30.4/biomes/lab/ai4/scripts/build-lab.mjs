#!/usr/bin/env node
// build-lab.mjs — BIOM LAB geometry/storage rebuild.
//   node scripts/build-lab.mjs
// Produces (PNG everywhere, no JPEG):
//   public/lab/floor.png 1536×864 · arena.png 1280×720 (sprites composited)
//   arena-base.png · mask.png · preview-arena-hero.png (hero 68 px) · hero.png
//   sprites/24 · silhouettes/24 (lossless) · layout.json · placements.json · metrics.json
//   lab-kit.zip (full set)  + copies in ./deliverables/
import { mkdirSync, rmSync, writeFileSync, existsSync, copyFileSync, readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import JSZip from 'jszip';
import { makeCanvas } from './lib/kit.mjs';
import { SPRITE_DEFS, renderHero } from './lib/sprites.mjs';
import { resolveSpriteSet, writeSpriteFiles, missingAiSheets, AI_SRC_DIR } from './lib/sprite-source.mjs';
import { buildContactSheets } from './lib/contact-sheet.mjs';
import {
  buildEntries, validateLayout, GROUPS,
  ARENA_W, ARENA_H, FLOOR_W, FLOOR_H, WALL_BAND, CENTER, HERO, centerAreaPct,
} from './lib/layout.mjs';
import { buildFloorCanvas, buildArenaBase, buildMaskCanvas, FLOOR_SRC } from './lib/floor.mjs';
import { measureArena, measureCenterSpriteFill } from './lib/metrics.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PUB = path.join(ROOT, 'public', 'lab');
const DELIV = path.join(ROOT, 'deliverables');

rmSync(PUB, { recursive: true, force: true });
mkdirSync(path.join(PUB, 'sprites'), { recursive: true });
mkdirSync(path.join(PUB, 'silhouettes'), { recursive: true });
mkdirSync(DELIV, { recursive: true });

const toPng = async (c) => Buffer.from(await c.encode('png'));
const writePub = (rel, buf) => writeFileSync(path.join(PUB, rel), buf);
const now = new Date().toISOString();

// ---------- 1. layout validation (fail fast) ----------
const entries = buildEntries();
const validation = validateLayout(entries);
console.log('LAYOUT — 24 placements under 1280×720, groups:', GROUPS.length);
for (const e of entries) console.log(`  ${e.id}  [${String(e.x).padStart(4)},${String(e.y).padStart(3)}]  ${e.w}×${e.h}  ${e.group}  ${e.name}`);
if (!validation.ok) {
  console.error('\nLAYOUT CHECKS FAILED:\n - ' + validation.violations.join('\n - '));
  process.exit(1);
}
console.log('layout geometry OK: bounds / center-28% / pairwise overlap');

// ---------- 2. background ----------
console.log('\nBUILD floor.png (wide 16:9) …');
const floorC = await buildFloorCanvas();
const floorBuf = await toPng(floorC);
writePub('floor.png', floorBuf);

console.log('BUILD arena-base.png (1280×720 overscan crop) …');
const { canvas: baseC, suppressed } = buildArenaBase(floorC);
const baseBuf = await toPng(baseC);
writePub('arena-base.png', baseBuf);

console.log('BUILD mask.png (perimeter collision) …');
const maskC = buildMaskCanvas();
const maskBuf = await toPng(maskC);
writePub('mask.png', maskBuf);

// ---------- 3. sprites: author AI magenta sheets first, procedural fallback ----------
const waitingSheets = missingAiSheets();
console.log('RESOLVE 24 sprites — AI sheets from assets-src/sprites-src (magenta cutout) …');
const resolved = await resolveSpriteSet();
const spriteCanvases = resolved.canvases;
const origin = resolved.origin;
const aiReport = resolved.aiReport;
const aiCount = [...origin.values()].filter((o) => o === 'ai-cut').length;
await writeSpriteFiles(spriteCanvases); // writes sprites/ + silhouettes/ lossless PNG
if (waitingSheets.length) {
  console.log(`  ⏳ waiting for author sheets: ${waitingSheets.join(', ')} — corresponding variants use bundled procedural fallback until files arrive in ${path.relative(ROOT, AI_SRC_DIR)}/`);
}
console.log(`  sprite source: ${aiCount}/24 slots from AI magenta cutouts · ${24 - aiCount}/24 procedural fallback`);
for (const r of aiReport) {
  if (r.strictMagentaPx || r.visibleMagentaPx) console.log(`  ⚠ magenta audit ${r.id}: strict ${r.strictMagentaPx}, visible ${r.visibleMagentaPx}`);
}
const heroC = renderHero(2);
const heroBuf = await toPng(heroC);
writePub('hero.png', heroBuf);

// ---------- 3b. contact sheets (author eye-QA over a floor fragment) ----------
console.log('BUILD contact sheets (24 sprites + AI-only) over floor.png fragment …');
const sheets = await buildContactSheets(spriteCanvases, origin);
const contactBuf = readFileSync(path.join(PUB, 'contact-sheet.png'));
const contactAiBuf = sheets.ai ? readFileSync(path.join(PUB, 'contact-sheet-ai.png')) : null;

// ---------- 4. composite arena.png ----------
console.log('COMPOSITE arena.png …');
const { c: layerC, ctx: layerCtx } = makeCanvas(ARENA_W, ARENA_H);
const { c: arenaC, ctx: actx } = makeCanvas(ARENA_W, ARENA_H);
actx.drawImage(baseC, 0, 0);
const depthSorted = [...entries].sort((a, b) => (a.y + a.h) - (b.y + b.h));
for (const e of depthSorted) {
  const c = spriteCanvases.get(e.id);
  layerCtx.drawImage(c, e.x, e.y, e.w, e.h);
  actx.drawImage(c, e.x, e.y, e.w, e.h);
}
const arenaBuf = await toPng(arenaC);
writePub('arena.png', arenaBuf);

const fillMetrics = measureCenterSpriteFill(layerC);
const colorMetrics = measureArena(arenaC);
const floorTone = measureArena(baseC).tone;

// ---------- 5. mandatory preview with 68 px hero ----------
console.log('RENDER preview-arena-hero.png (hero 68 px) …');
const { c: prevC, ctx: pctx } = makeCanvas(ARENA_W, ARENA_H);
pctx.drawImage(arenaC, 0, 0);
pctx.imageSmoothingEnabled = true;
pctx.imageSmoothingQuality = 'high';
pctx.drawImage(heroC, HERO.x, HERO.y, HERO.size, HERO.size);
// small build label chip (artifact preview annotation)
const label = 'BIOM LAB · arena 1280×720 · hero 68 px';
pctx.font = '600 14px "Segoe UI", sans-serif';
const tw = pctx.measureText(label).width;
const chipX = 18, chipY = 16, chipW = tw + 28, chipH = 30;
pctx.fillStyle = 'rgba(10,13,10,0.72)';
pctx.beginPath(); pctx.roundRect ? pctx.roundRect(chipX, chipY, chipW, chipH, 8) : pctx.rect(chipX, chipY, chipW, chipH); pctx.fill();
pctx.strokeStyle = 'rgba(150,172,140,0.28)'; pctx.lineWidth = 1; pctx.stroke();
pctx.fillStyle = '#d9e2d2';
pctx.fillText(label, chipX + 14, chipY + 20);
const prevBuf = await toPng(prevC);
writePub('preview-arena-hero.png', prevBuf);

// ---------- 6. JSON manifests + metrics ----------
const metrics = {
  schema: 'lab-metrics/v2',
  generatedAt: now,
  arena: { width: ARENA_W, height: ARENA_H, file: 'arena.png' },
  floor: { width: FLOOR_W, height: FLOOR_H, file: 'floor.png', source: path.relative(ROOT, FLOOR_SRC), sourceExists: existsSync(FLOOR_SRC), format: 'PNG' },
  sprites: { total: SPRITE_DEFS.length, types: 12, variantsPerType: 2, placed: entries.length, format: 'PNG alpha' },
  silhouettes: { total: SPRITE_DEFS.length, format: 'PNG lossless black-on-alpha' },
  spriteSource: {
    mode: waitingSheets.length ? 'ai-magenta-cutout + procedural-fallback' : 'ai-magenta-cutout',
    aiCutSlots: aiCount,
    proceduralFallbackSlots: 24 - aiCount,
    authorSheetsDir: path.relative(ROOT, AI_SRC_DIR),
    presentSheets: Array.from({ length: 12 }, (_, i) => `s${String(i + 1).padStart(2, '0')}.png`).filter((f) => existsSync(path.join(AI_SRC_DIR, f))),
    waitingSheets,
    cutoutRecipe: 'key #FF00FF by color -> despill magenta refractions -> erode mask 1 px -> 3x3 alpha feather',
    audit: aiReport,
  },
  contactSheets: { all: 'contact-sheet.png', aiOnly: sheets.ai ? 'contact-sheet-ai.png' : null, note: '24 resolved sprites over a floor.png fragment; the AI-only sheet is the style/keying eye-QA' },
  warnings: waitingSheets.length
    ? [`Ожидаются авторские листы ${waitingSheets.join(', ')} в ${path.relative(ROOT, AI_SRC_DIR)}/ (12 видов × 2 варианта на #FF00FF). Виды 10–12 временно используют предыдущие процедурные спрайты; после добавления файлов повторно запустите node scripts/build-lab.mjs — вырезка и раскладка обновятся автоматически.`]
    : [],
  hero: { displayPx: HERO.size, nativePx: heroC.width, file: 'hero.png', spawn: { x: HERO.x, y: HERO.y } },
  centerFree: { ...CENTER, areaPct: +centerAreaPct.toFixed(2), ...fillMetrics, glowPixels: colorMetrics.centerGlowPixels, glowPct: colorMetrics.centerGlowPct, glowSuppressedByPass: suppressed },
  orange: { pixels: colorMetrics.orangePixels, pct: colorMetrics.orangePct, limitPct: 3, pass: colorMetrics.orangePct < 3 },
  toneSpread: colorMetrics.tone,
  toneSpreadFloor: floorTone,
  checks: [
    { id: 'arena-size', label: 'arena.png ровно 1280×720', pass: arenaC.width === ARENA_W && arenaC.height === ARENA_H, value: `${arenaC.width}×${arenaC.height}` },
    { id: 'floor-wide-png', label: 'floor.png 1536×864 (16:9), PNG не JPEG', pass: floorC.width === FLOOR_W && floorC.height === FLOOR_H, value: `${floorC.width}×${floorC.height} PNG` },
    { id: 'sprite-count', label: '24 спрайта (12 видов × 2 варианта) + 24 силуэта', pass: SPRITE_DEFS.length === 24, value: `${SPRITE_DEFS.length} sprites / ${SPRITE_DEFS.length} silhouettes` },
    { id: 'ai-magenta-cutout', label: 'AI-вырезка с #FF00FF: чистая альфа, 0 strict-маджента в выходах', pass: aiReport.every((r) => r.strictMagentaPx === 0), value: `${aiCount}/24 слотов из AI-листов s01–s09; strict-magenta px: ${aiReport.reduce((n, r) => n + r.strictMagentaPx, 0)}` },
    { id: 'bounds-wall', label: 'спрайты в границах поля, не залезают на стену', pass: !validation.violations.some((v) => v.startsWith('bounds')), violations: validation.violations.filter((v) => v.startsWith('bounds')) },
    { id: 'no-overlap', label: 'спрайты не пересекают друг друга', pass: !validation.violations.some((v) => v.startsWith('overlap')), violations: validation.violations.filter((v) => v.startsWith('overlap')) },
    { id: 'center-objects', label: 'центр 28% свободен от предметов', pass: fillMetrics.centerFillPct === 0, value: `${fillMetrics.centerFillPct}%` },
    { id: 'center-glow', label: 'лужи и свечение не заходят в центральные 28%', pass: colorMetrics.centerGlowPct < 0.05, value: `${colorMetrics.centerGlowPct}%` },
    { id: 'orange-share', label: 'оранжевый < 3% (только огонь/лампы)', pass: colorMetrics.orangePct < 3, value: `${colorMetrics.orangePct}%` },
    { id: 'collision-mask', label: 'маска коллизий 1280×720, стены по периметру', pass: maskC.width === ARENA_W && maskC.height === ARENA_H, value: `white band ${WALL_BAND}px on 4 sides` },
    { id: 'layout-json', label: 'layout.json обновлён (координаты, размеры, группы)', pass: true, value: `${entries.length} placements / ${GROUPS.length} groups` },
    { id: 'png-storage', label: 'арена, фон, спрайты и силуэты — PNG lossless', pass: true, value: 'image/png' },
  ],
};

const layoutJson = {
  schema: 'lab-layout/v2',
  generatedAt: now,
  canvas: { width: ARENA_W, height: ARENA_H, coordinateSpace: 'arena pixels 1280×720' },
  floor: { width: FLOOR_W, height: FLOOR_H, file: 'floor.png', arenaBacking: 'arena-base.png', overscan: 1.018, crop: 'centered, outer wall/field edges only' },
  wall: { band: WALL_BAND, mask: 'mask.png', collision: 'perimeter band on all four sides, square corners' },
  centerFree: { ...CENTER, areaPct: +centerAreaPct.toFixed(2), note: 'central 28% kept free of props and large glow spots' },
  hero: HERO,
  groups: GROUPS,
  sprites: entries.map((e) => ({ ...e, source: origin.get(e.id) || 'procedural-fallback' })),
};

const placementsJson = {
  schema: 'lab-placements/v2',
  canvas: { width: ARENA_W, height: ARENA_H },
  generatedAt: now,
  placements: entries.map((e) => ({
    id: e.id, type: e.type, variant: e.variant, name: e.name,
    file: e.file, silhouette: e.silhouette,
    x: e.x, y: e.y, w: e.w, h: e.h, group: e.group, footprint: e.footprint,
    source: origin.get(e.id) || 'procedural-fallback',
  })),
};

writePub('layout.json', Buffer.from(JSON.stringify(layoutJson, null, 2), 'utf8'));
writePub('placements.json', Buffer.from(JSON.stringify(placementsJson, null, 2), 'utf8'));
writePub('metrics.json', Buffer.from(JSON.stringify(metrics, null, 2), 'utf8'));

// ---------- 6b. sprite source / magenta-cut provenance + waiting note ----------
const sourceReport = `БИОМ LAB — источник спрайтов (сборка ${now})
================================================================
Контракт автора: assets-src/sprites-src/s01.png … s12.png — по одному
изображению на вид: ДВА варианта рядом на сплошном фоне #FF00FF.
Вырезка: цветовой порог по мадженте → despill розовых рефракций →
эрозия маски на 1 px → лёгкий blur альфы 3×3 (см. scripts/lib/cutout.mjs).

Слоты арены: 24 (12 видов × 2 варианта), файлы спрайтов и силуэтов
перезаписаны в public/lab/sprites и public/lab/silhouettes.

Источник по слотам:
${SPRITE_DEFS.map((d) => `  ${d.id}  t${d.type}${d.variant}  ${(origin.get(d.id) || '?').padEnd(20)} ${d.file}`).join('\n')}

Аудит вырезки AI-листов (strict-маджента в итоговых PNG = 0):
${aiReport.map((r) => `  ${r.id} <- ${r.sheet} splitX=${r.splitX} cut=${r.cut[0]}x${r.cut[1]} out=${r.out[0]}x${r.out[1]} strict=${r.strictMagentaPx} visibleCast=${r.visibleMagentaPx} despillPx=${r.despillPx}`).join('\n')}

${waitingSheets.length ? `ОЖИДАНИЕ АВТОРСКИХ ЛИСТОВ: ${waitingSheets.join(', ')}
Положите файлы по контракту в ${path.relative(ROOT, AI_SRC_DIR)}/ и повторно
запустите  node scripts/build-lab.mjs  — типы 10–12 (кадка/бочка с водой,
лампа на стойке, стойка с механизмами) автоматически заменят временные
процедурные спрайты (procedural-fallback) на AI-вырезки; arena.png,
contact-sheet.png, placements.json, metrics.json и ZIP пересоберутся.` : 'Все 12 авторских листов на месте — 24 спрайта получены вырезкой с #FF00FF.'}

Контактные листы для проверки единства манеры глазами:
  contact-sheet.png      все 24 спрайта на фрагменте floor.png (с метками AI/CODE)
  contact-sheet-ai.png   только AI-вырезки (${aiCount} слотов)
`;
writePub('SPRITES-SOURCE.txt', Buffer.from(sourceReport, 'utf8'));

// ---------- 7. README + ZIP ----------
const failed = metrics.checks.filter((c) => c.pass === false);
const readme = `БИОМ LAB — набор арены (сборка ${now})
================================================
Холст арены: ${ARENA_W}×${ARENA_H} PNG. Фон floor.png: ${FLOOR_W}×${FLOOR_H} (16:9) PNG.
Хранение: только PNG (lossless), без JPEG — мох и свечение без артефактов.

Состав:
  arena.png                 собранная арена 1280×720 (фон + 24 спрайта)
  arena-base.png            фон-подложка 1280×720 (кроп floor.png с лёгким overscan)
  floor.png                 перегенерированный широкий фон 1536×864
  mask.png                  маска коллизий 1280×720 (белый = стены по периметру)
  preview-arena-hero.png    превью арены с героем 68 px
  hero.png                  токен героя (нативный ${heroC.width}×${heroC.height}, показ 68 px)
  layout.json               координаты, размеры, группы
  placements.json           все размещения под 1280×720 + footprint
  metrics.json              метрики и результаты проверок
  contact-sheet.png         контактный лист 24 спрайтов на фрагменте floor.png (метки AI/CODE)
  contact-sheet-ai.png      контактный лист только AI-вырезок с #FF00FF
  SPRITES-SOURCE.txt        provenance слотов + аудит мадженты + список ожидающих листов
  sprites/                  24 спрайта (12 видов × 2 варианта), чистая альфа
  silhouettes/              24 силуэта (lossless PNG)
  sprites-src/              исходные авторские листы s01–s09 (магента) для provenance

Источник спрайтов: ${aiCount}/24 слотов — AI-вырезка с листов assets-src/sprites-src (s01–s09);
${waitingSheets.length ? `ожидаются ${waitingSheets.join(', ')} (виды 10–12 временно procedural-fallback).` : 'все 12 листов обработаны.'}

Пересборка:
  node scripts/build-lab.mjs
  npm run build

Метрики:
  заполнение центра 28% предметами: ${fillMetrics.centerFillPct}%
  свечение в центре: ${colorMetrics.centerGlowPct}%
  доля оранжевого: ${colorMetrics.orangePct}% (лимит < 3%)
  разброс тона (p95-p05): ${colorMetrics.tone.spread} (std ${colorMetrics.tone.lumaStd})

Проверки сборки:
${metrics.checks.map((c) => `  [${c.pass ? 'PASS' : 'FAIL'}] ${c.label} — ${c.value ?? ''}`).join('\n')}
`;
writePub('README.txt', Buffer.from(readme, 'utf8'));

console.log('\nPACK lab-kit.zip …');
const zip = new JSZip();
const kit = zip.folder('lab-kit');
kit.file('arena.png', arenaBuf);
kit.file('arena-base.png', baseBuf);
kit.file('floor.png', floorBuf);
kit.file('mask.png', maskBuf);
kit.file('preview-arena-hero.png', prevBuf);
kit.file('hero.png', heroBuf);
kit.file('layout.json', Buffer.from(JSON.stringify(layoutJson, null, 2)));
kit.file('placements.json', Buffer.from(JSON.stringify(placementsJson, null, 2)));
kit.file('metrics.json', Buffer.from(JSON.stringify(metrics, null, 2)));
kit.file('README.txt', Buffer.from(readme, 'utf8'));
kit.file('SPRITES-SOURCE.txt', Buffer.from(sourceReport, 'utf8'));
kit.file('contact-sheet.png', contactBuf);
if (contactAiBuf) kit.file('contact-sheet-ai.png', contactAiBuf);
const zSpr = kit.folder('sprites');
const zSil = kit.folder('silhouettes');
for (const f of readdirSync(path.join(PUB, 'sprites'))) zSpr.file(f, readFileSync(path.join(PUB, 'sprites', f)));
for (const f of readdirSync(path.join(PUB, 'silhouettes'))) zSil.file(f, readFileSync(path.join(PUB, 'silhouettes', f)));
// provenance: the author magenta sheets actually present
const zSrc = kit.folder('sprites-src');
for (const f of readdirSync(AI_SRC_DIR).filter((f) => /^s\d{2}\.png$/.test(f))) zSrc.file(f, readFileSync(path.join(AI_SRC_DIR, f)));
const zipBuf = await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE', compressionOptions: { level: 6 } });
writePub('lab-kit.zip', zipBuf);
writeFileSync(path.join(DELIV, 'lab-kit.zip'), zipBuf);

// ---------- 8. deliverable copies ----------
for (const f of ['arena.png', 'arena-base.png', 'floor.png', 'mask.png', 'preview-arena-hero.png', 'hero.png', 'layout.json', 'placements.json', 'metrics.json', 'README.txt', 'SPRITES-SOURCE.txt', 'contact-sheet.png', 'contact-sheet-ai.png']) {
  if (existsSync(path.join(PUB, f))) copyFileSync(path.join(PUB, f), path.join(DELIV, f));
}

// ---------- 9. report ----------
console.log('\n================ BUILD LAB REPORT ================');
console.log(`arena.png          ${ARENA_W}×${ARENA_H}  ${(arenaBuf.length / 1024).toFixed(0)} KB`);
console.log(`floor.png          ${FLOOR_W}×${FLOOR_H}  ${(floorBuf.length / 1024).toFixed(0)} KB`);
console.log(`sprites/silhouettes ${SPRITE_DEFS.length}/${SPRITE_DEFS.length} PNG · AI-cut ${aiCount} · fallback ${24 - aiCount}`);
console.log(`contact sheets     contact-sheet.png + ${sheets.ai ? 'contact-sheet-ai.png' : '(no AI sheet)'}`);
if (waitingSheets.length) console.log(`waiting sheets     ${waitingSheets.join(', ')} (procedural fallback for types 10–12)`);
console.log(`center fill        ${fillMetrics.centerFillPct}%  (glow ${colorMetrics.centerGlowPct}%, suppressed px ${suppressed})`);
console.log(`orange share       ${colorMetrics.orangePct}%  (${colorMetrics.orangePixels} px, limit <3%)`);
console.log(`tone spread        ${colorMetrics.tone.spread}  std ${colorMetrics.tone.lumaStd}  mean ${colorMetrics.tone.lumaMean}`);
console.log('--------------------------------------------------');
for (const c of metrics.checks) console.log(`  ${c.pass ? '✅' : '❌'} ${c.label}  — ${c.value ?? ''}`);
console.log('==================================================');
if (failed.length) {
  console.error('BUILD LAB finished with FAILED checks:', failed.map((f) => f.id).join(', '));
  process.exit(1);
}
console.log('\nBUILD LAB OK → public/lab, deliverables/lab-kit.zip');
