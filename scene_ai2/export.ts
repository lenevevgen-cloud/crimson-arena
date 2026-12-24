import { zipSync, strToU8 } from 'fflate';
import { THEMES, PROJECT } from '../data/project';
import { projectAssets } from '../art/assets';
import { auditImage, pngBlob, type Raster, colorRegistry } from '../art/engine';
import { buildDocument, runProjectAudit, type AuditedAsset } from '../art/document';

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10000);
}

export async function downloadPNG(image: Raster, filename: string, includeChecklist = true): Promise<void> {
  saveBlob(await pngBlob(image), filename.endsWith('.png') ? filename : `${filename}.png`);
  if (includeChecklist) saveBlob(new Blob([auditImage(image).oneLine], { type: 'text/plain;charset=utf-8' }), filename.replace(/\.png$/, '') + '.colors.txt');
}

export function downloadDocument(audit?: AuditedAsset[]): void {
  saveBlob(new Blob(['\uFEFF' + buildDocument(audit)], { type: 'text/markdown;charset=utf-8' }), 'Пепельная_арена_документ_фазы_1.md');
}

export function downloadAuditCSV(audit = runProjectAudit()): void {
  const csv = 'file,width,height,colors,off_palette,opaque_black,gold_pixels,checksum,rgba_deterministic,hex_pixel_counts\n' + audit.map(a => `${a.path},${a.width},${a.height},${a.colors},${a.offPalette},${a.blackPixels},${a.goldPixels},${a.checksum},${a.deterministic},"${a.oneLine}"`).join('\n');
  saveBlob(new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8' }), 'Пепельная_арена_цветовой_аудит.csv');
}

export function downloadManifest(audit = runProjectAudit()): void {
  const provenance = [...colorRegistry.values()].filter(c => audit.some(a => a.oneLine.includes(c.hex))).map(c => ({ hex: c.hex, rgb: c.rgb, formula: `mix(${c.mix.a}, ${c.mix.b}, ${c.mix.t.toFixed(2)})` }));
  const manifest = {
    project: PROJECT.title, phase: 1, version: PROJECT.version,
    generated: new Date().toISOString(), seedFormula: PROJECT.seedFormula,
    authorApproval: 'Local browser review only; no game code modified',
    files: audit, paletteProvenance: provenance,
    actualGameBases: THEMES.map(t => ({ level: t.level, theme: t.id, actualHex: t.baseHex, actualDescription: t.baseDescription, artHex: t.floorMix, artIsStrictCoreMix: true })),
    pendingPureColors: ['#1c1e23', '#606c7c', '#322a24', '#967c54', '#383640', '#682228'],
  };
  saveBlob(new Blob([JSON.stringify(manifest, null, 2)], { type: 'application/json;charset=utf-8' }), 'Пепельная_арена_манифест.json');
}

export async function downloadProjectBundle(onProgress?: (percent: number, message: string) => void, approvedLevels: number[] = []): Promise<void> {
  const assets = projectAssets(), files: Record<string, Uint8Array> = {};
  const audit: AuditedAsset[] = [];
  for (let i = 0; i < assets.length; i++) {
    const asset = assets[i];
    onProgress?.(Math.round(i / assets.length * 80), `Рендер: ${asset.label}`);
    const image = asset.make(), repeated = asset.make(), a = auditImage(image), b = auditImage(repeated);
    const png = new Uint8Array(await (await pngBlob(image)).arrayBuffer());
    files[asset.path] = png;
    files[asset.path.replace(/\.png$/, '.colors.txt')] = strToU8(a.oneLine);
    audit.push({ path: asset.path, label: asset.label, seed: asset.themeId ? `0x${THEMES.find(t => t.id === asset.themeId)!.seed.toString(16).toUpperCase()}` : '0xA51000 / 10 фиксированных сидов', checksum: a.checksum, deterministic: a.checksum === b.checksum && image.data.every((v, j) => v === repeated.data[j]), offPalette: a.offPalette, blackPixels: a.blackPixels, goldPixels: a.goldPixels, oneLine: a.oneLine, width: a.width, height: a.height, colors: a.counts.length });
    if (i % 3 === 0) await new Promise(resolve => setTimeout(resolve, 0));
  }
  onProgress?.(85, 'Документ и цветовой аудит');
  files['Пепельная_арена_документ_фазы_1.md'] = strToU8('\uFEFF' + buildDocument(audit));
  files['color-audit.csv'] = strToU8('\uFEFF' + 'file,width,height,colors,off_palette,opaque_black,gold_pixels,checksum,rgba_deterministic,hex_pixel_counts\n' + audit.map(a => `${a.path},${a.width},${a.height},${a.colors},${a.offPalette},${a.blackPixels},${a.goldPixels},${a.checksum},${a.deterministic},"${a.oneLine}"`).join('\n'));
  files['README.md'] = strToU8('# Пепельная арена · Фаза 1\n\n10 сцен, 30 напольных тайлов, 40 объектов. Все PNG построены из ядра и его линейных смесей. 42 контрольных списка .colors.txt лежат рядом с PNG. Документ содержит авторские решения, каталог и однострочные счётчики.\n\nЭто эскизы, не полноценные арт-модули и не изменение игры. Персонажей, оружия, новых коллизий нет. Координаты в сценах условные: реальные карты не предоставлены. Шесть точных игровых баз и трактовка золотой окантовки требуют решения автора.\n\nФаза 2 — только после отдельного ок автора.\n');
  files['author-review.json'] = strToU8(JSON.stringify({ reviewScope: 'local_author_review_only', phase2Started: false, scenes: THEMES.map(t => ({ theme: t.id, sceneApproval: approvedLevels.includes(t.level) ? 'locally_approved_by_author' : 'awaiting_author' })) }, null, 2));
  files['manifest.json'] = strToU8(JSON.stringify({ project: PROJECT, assets: audit, palette: [...colorRegistry.values()].filter(c => audit.some(a => a.oneLine.includes(c.hex))) }, null, 2));
  onProgress?.(94, 'Сжатие материалов в ZIP');
  await new Promise(resolve => setTimeout(resolve, 20));
  const zipped = zipSync(files, { level: 6 });
  saveBlob(new Blob([new Uint8Array(zipped)], { type: 'application/zip' }), 'Пепельная_арена_материалы_фазы_1.zip');
  onProgress?.(100, 'Материалы готовы');
}
