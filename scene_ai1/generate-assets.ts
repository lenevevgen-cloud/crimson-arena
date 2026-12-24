import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { PNG } from 'pngjs';
import { projectAssets } from '../src/art/assets';
import { auditImage, colorRegistry } from '../src/art/engine';
import { buildDocument, runProjectAudit } from '../src/art/document';

const root = join(process.cwd(), 'public', 'assets');
const assets = projectAssets();
const audit = runProjectAudit();
let violations = 0;
let determinismErrors = 0;

for (const asset of assets) {
  const image = asset.make();
  const checks = auditImage(image);
  const png = PNG.sync.write({ width: image.width, height: image.height, data: Buffer.from(image.data) } as PNG, { colorType: 6, inputColorType: 6, bitDepth: 8, deflateLevel: 9 });
  const file = join(root, asset.path);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, png);
  writeFileSync(file.replace(/\.png$/, '.colors.txt'), checks.oneLine);
  const count = checks.counts.reduce((sum, color) => sum + color.count, 0);
  if (checks.offPalette || checks.blackPixels || checks.goldPixels || count + checks.transparent !== image.width * image.height) violations++;
  const repeated = asset.make();
  if (!image.data.every((value, index) => value === repeated.data[index])) determinismErrors++;
}

writeFileSync(join(root, 'Пепельная_арена_документ_фазы_1.md'), buildDocument(audit));
writeFileSync(join(root, 'color-audit.json'), JSON.stringify(audit, null, 2));
writeFileSync(join(root, 'manifest.json'), JSON.stringify({ project: 'Пепельная арена', phase: 1, assets: audit, colors: [...colorRegistry.values()] }, null, 2));
writeFileSync(join(root, 'README.md'), '# Пепельная арена · Фаза 1\n\n10 сцен, 30 тайлов, 40 объектов, 42 PNG. Контрольные списки .colors.txt находятся рядом с каждым PNG. Документ содержит все формулы, правила и однострочные счётчики цветов.\n\nПиксели: ядро и линейные смеси, округление half-to-even. Непрозрачного #000000 и gold в игровом арте нет. Все элементы детерминированы. Персонажей, оружия и новых коллизий нет.\n\nКоординаты в сценах условные: реальные карты не предоставлены. Шесть точных игровых баз вне ядра и трактовка золотой окантовки требуют решения автора. Полные арт-модули — фаза 2, только после отдельного ок автора.\n');

console.log(`Generated ${assets.length} PNGs, ${assets.length} one-line color checklists, Markdown, JSON audit and manifest.`);
console.log(`Palette violations: ${violations}; determinism errors: ${determinismErrors}.`);
console.log(audit.map(item => `${item.path}: ${item.width}x${item.height}, ${item.colors} colors, checksum ${item.checksum}`).join('\n'));
if (violations || determinismErrors) process.exitCode = 1;
