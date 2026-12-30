// Ход 33, шлюз спрайтов lab/ai4: пересборка 24 слотов по маджента-пайплайну в ОТДЕЛЬНУЮ папку.
// Не пишет в public/ набора и не трогает игру. Запуск из корня репозитория:
//   node reports/step33/gate_ai4/cut_gate.mjs
import { writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const AI4 = path.resolve(HERE, '..', '..', 'step30.4', 'biomes', 'lab', 'ai4');
const SS = await import(pathToFileURL(path.join(AI4, 'scripts', 'lib', 'sprite-source.mjs')).href);
const SP = await import(pathToFileURL(path.join(AI4, 'scripts', 'lib', 'sprites.mjs')).href);

const OUT = path.join(HERE, 'cut');
mkdirSync(OUT, { recursive: true });
const { canvases, origin, aiReport, missing } = await SS.resolveSpriteSet();
const manifest = [];
for (const def of SP.SPRITE_DEFS) {
  const c = canvases.get(def.id);
  const file = `${def.id}-${def.slug}.png`;
  writeFileSync(path.join(OUT, file), Buffer.from(await c.encode('png')));
  manifest.push({ id: def.id, type: def.type, variant: def.variant, slug: def.slug, name: def.name,
    file, w: def.w, h: def.h, origin: origin.get(def.id) });
}
writeFileSync(path.join(HERE, 'manifest.json'), JSON.stringify({ missingAiSheets: missing, slots: manifest, aiReport }, null, 1));
console.log(`slots: ${manifest.length}; ai-cut: ${manifest.filter((m) => m.origin === 'ai-cut').length}; ` +
  `procedural-fallback: ${manifest.filter((m) => m.origin !== 'ai-cut').length}; missing sheets: ${missing.join(',') || 'нет'}`);
