// Оракул для побайтной сверки порта сцены ИИ2 (reference/scene_ai2).
// Пишет: <out>.rgba — сырой RGBA-буфер 960x640; <out>.json — палитра, LIT_CHAIN, FNV-1a.
// Запуск из корня репозитория:
//   /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/scene_port/dump_scene_raw.ts /tmp/oracle_scene
import fs from 'node:fs';
import { renderMenuScene } from '../../../reference/scene_ai2/menuScene';
import { SCENE_HEX, LIT_CHAIN, SCENE_PALETTE } from '../../../reference/scene_ai2/palette';

function fnv1a(buf: Uint8Array): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < buf.length; i++) h = Math.imul(h ^ buf[i], 0x01000193) >>> 0;
  return h.toString(16).padStart(8, '0');
}

const out = process.argv[2] || '/tmp/oracle_scene';
const rgba = renderMenuScene();
fs.writeFileSync(out + '.rgba', Buffer.from(rgba.buffer, rgba.byteOffset, rgba.byteLength));
const meta = {
  checksum: fnv1a(rgba),
  keys: SCENE_PALETTE.map((e) => e.key),
  hex: SCENE_HEX,
  litChain: LIT_CHAIN.map((c) => c.map((v) => (v === undefined ? null : v))),
};
fs.writeFileSync(out + '.json', JSON.stringify(meta));
console.log(JSON.stringify({ checksum: meta.checksum, bytes: rgba.length }));
