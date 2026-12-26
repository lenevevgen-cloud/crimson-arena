// W2.10-E: рендер 4 классов ИИ3 из КОПИИ ai3_arsenal_body (тело без оружия при W210E_WEAPON=0; с оружием — проверка совпадения с базой ИИ3).
// Entry-point вне src/art/: код ИИ3 не меняется, файл только импортирует renderCharacter.
// Запуск из корня репозитория:
//   /tmp/tsxtool/node_modules/.bin/tsx reports/step30.3/w2_10/render_export.ts reports/step30.3/w2_10e/base_body
import { writeFileSync, mkdirSync } from 'fs';
import { join } from 'path';
import { deflateSync } from 'zlib';
import { renderCharacter, CLASS_IDS } from '../ai3_arsenal_body/src/art/characters';

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();

function crc32(buf: Buffer): number {
  let c = 0xffffffff;
  for (const b of buf) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function chunk(type: string, data: Buffer): Buffer {
  const len = Buffer.alloc(4);
  len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]);
  const crc = Buffer.alloc(4);
  crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}

function encodePng(w: number, h: number, rgba: Uint8ClampedArray): Buffer {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) {
    raw[y * (w * 4 + 1)] = 0; // фильтр None
    for (let x = 0; x < w * 4; x++) raw[y * (w * 4 + 1) + 1 + x] = rgba[y * w * 4 + x];
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0);
  ihdr.writeUInt32BE(h, 4);
  ihdr[8] = 8; // глубина 8 бит
  ihdr[9] = 6; // RGBA
  ihdr[10] = 0;
  ihdr[11] = 0;
  ihdr[12] = 0;
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk('IHDR', ihdr),
    chunk('IDAT', deflateSync(raw)),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}

const outDir = process.argv[2] ?? 'reports/step30.3/w2_10e/base_body';
mkdirSync(outDir, { recursive: true });
for (const cid of CLASS_IDS) {
  const g = renderCharacter(cid, { premium: false, portrait: false, weapon: process.env.W210E_WEAPON !== '0' });
  if (g.W !== 64 || g.H !== 64) throw new Error(`${cid}: размер ${g.W}×${g.H}, ожидалось 64×64`);
  const rgba = g.toRGBA();
  writeFileSync(join(outDir, `${cid}.png`), encodePng(g.W, g.H, rgba));
  console.log(`${cid}: ${g.W}×${g.H} -> ${join(outDir, cid + '.png')}`);
}
