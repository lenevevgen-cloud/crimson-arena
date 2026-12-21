// Оракул фона v1 (960×640). Пишет сырой RGBA в файл (аргумент 1) и метаданные JSON в stdout.
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/oracle/v1/dump_v1_background.ts /tmp/oracle_v1_bg.bin
import { writeFileSync } from 'fs';
import { generateMenuBackground, MENU_BG_W, MENU_BG_H, MENU_SLOTS, CAMPFIRE_ANCHOR, arcGroundY } from '../../reference/background.ts';
const out = process.argv[2];
const rgba = generateMenuBackground();
writeFileSync(out, Buffer.from(rgba.buffer, rgba.byteOffset, rgba.byteLength));
console.log(JSON.stringify({ w: MENU_BG_W, h: MENU_BG_H, bytes: rgba.length, slots: MENU_SLOTS, campfire: CAMPFIRE_ANCHOR,
  arc: [-1, -0.5, 0, 0.5, 1].map((u) => arcGroundY(u)) }));
