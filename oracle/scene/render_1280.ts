// Оракул сцены лагеря на холсте CANVAS (1280×720) из TS-скрипта.
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx oracle/scene/render_1280.ts [control]
//   control — контроль нейтральности: холст 960×640, ox=oy=0 (ожидается FNV 1c690fb4).
import fs from 'node:fs';
import zlib from 'node:zlib';
import { renderMenuScene, auditMenuScene } from './ai2_1280/menuScene';
import { CANVAS, CANVAS_960 } from './ai2_1280/background';

function fnv1a(buf: Uint8Array): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < buf.length; i++) h = Math.imul(h ^ buf[i], 0x01000193) >>> 0;
  return h.toString(16).padStart(8, '0');
}

const crcTable = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c >>> 0;
  }
  return t;
})();

function crc32(buf: Uint8Array): number {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i++) c = crcTable[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

function chunk(type: string, data: Uint8Array): Uint8Array {
  const out = new Uint8Array(12 + data.length);
  const dv = new DataView(out.buffer);
  dv.setUint32(0, data.length);
  for (let i = 0; i < 4; i++) out[4 + i] = type.charCodeAt(i);
  out.set(data, 8);
  dv.setUint32(8 + data.length, crc32(out.subarray(4, 8 + data.length)));
  return out;
}

function writePng(path: string, w: number, h: number, rgba: Uint8ClampedArray): void {
  const raw = new Uint8Array((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) {
    raw[y * (w * 4 + 1)] = 0;
    raw.set(rgba.subarray(y * w * 4, (y + 1) * w * 4), y * (w * 4 + 1) + 1);
  }
  const ihdr = new Uint8Array(13);
  const dv = new DataView(ihdr.buffer);
  dv.setUint32(0, w);
  dv.setUint32(4, h);
  ihdr[8] = 8;
  ihdr[9] = 6;
  const parts = [
    new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', ihdr),
    chunk('IDAT', zlib.deflateSync(raw)),
    chunk('IEND', new Uint8Array(0)),
  ];
  const total = parts.reduce((s, p) => s + p.length, 0);
  const all = new Uint8Array(total);
  let o = 0;
  for (const p of parts) { all.set(p, o); o += p.length; }
  fs.writeFileSync(path, all);
}

const control = process.argv[2] === 'control';
const canvas = control ? CANVAS_960 : CANVAS;
const rgba = renderMenuScene(canvas);
const again = renderMenuScene(canvas);
const c1 = fnv1a(rgba);
if (c1 !== fnv1a(again)) throw new Error('Scene is not deterministic!');
const audit = auditMenuScene(rgba, canvas);
const out = control ? '/tmp/scene_control_960.png' : 'oracle/scene/scene_1280x720.png';
writePng(out, canvas.W, canvas.H, rgba);
fs.writeFileSync('/tmp/scene_ts_' + canvas.W + 'x' + canvas.H + '.rgba', Buffer.from(rgba));
console.log(JSON.stringify({ canvas, ...audit, checksum: c1, deterministic: true, out }, null, 2));
