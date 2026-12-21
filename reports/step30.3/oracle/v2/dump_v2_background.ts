// Оракул фона v2 (960×640, seed по умолчанию 11). Пишет сырой RGBA в файл (аргумент 1).
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/oracle/v2/dump_v2_background.ts /tmp/oracle_v2_bg.bin [seed]
import { writeFileSync } from 'fs';
import { renderBackground, FIRE_POS } from '../../reference2/background.ts';
const out = process.argv[2];
const seed = process.argv[3] ? Number(process.argv[3]) : 11;
const bm = renderBackground(seed);
writeFileSync(out, Buffer.from(bm.data.buffer, bm.data.byteOffset, bm.data.byteLength));
console.log(JSON.stringify({ w: bm.w, h: bm.h, bytes: bm.data.length, seed, fire: FIRE_POS }));
