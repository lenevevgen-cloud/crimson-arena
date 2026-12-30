// test-cut.mjs — validate magenta key + pair split on one sheet; QA composite over floor.
// node scripts/test-cut.mjs [assets-src/sprites-src/s01.png]
import { loadImage } from '@napi-rs/canvas';
import fs from 'node:fs';
import { keyMagenta, splitPair } from './lib/cutout.mjs';
import { makeCanvas } from './lib/kit.mjs';

const file = process.argv[2] || 'assets-src/sprites-src/s01.png';
const img = await loadImage(file);
console.log('src', img.width + 'x' + img.height);
const { c, ctx } = makeCanvas(img.width, img.height);
ctx.drawImage(img, 0, 0);
const px = (x, y) => { const d = ctx.getImageData(x, y, 1, 1).data; return [d[0], d[1], d[2], d[3]]; };
console.log('corners TL TR BL BR:', px(2, 2), px(img.width - 3, 2), px(2, img.height - 3), px(img.width - 3, img.height - 3));
console.log('top-mid:', px(img.width >> 1, 6), ' center-gap:', px(img.width >> 1, img.height >> 1));

const keyed = keyMagenta(c);
console.log('key stats:', JSON.stringify(keyed.stats));
const [a, b, splitX] = splitPair(keyed.canvas);
console.log('splitX', splitX, '| cut A', a.width + 'x' + a.height, '| cut B', b.width + 'x' + b.height);

const floor = await loadImage('public/lab/floor.png');
const W = 1280, H = 720;
const out = makeCanvas(W, H);
const o = out.ctx;
const sc = Math.max(W / floor.width, H / floor.height);
const dw = floor.width * sc, dh = floor.height * sc;
o.drawImage(floor, (W - dw) / 2, (H - dh) / 2, dw, dh);
o.fillStyle = 'rgba(6,8,6,0.32)'; o.fillRect(0, 0, W, H);
for (const [cut, cx] of [[a, 330], [b, 950]]) {
  const box = 430;
  const s = Math.min(box / cut.width, box / cut.height);
  const w2 = cut.width * s, h2 = cut.height * s;
  o.drawImage(cut, cx - w2 / 2, 372 - h2 / 2, w2, h2);
}
fs.writeFileSync('tmp-proto/cut-test.png', await out.c.encode('png'));
fs.writeFileSync('tmp-proto/cut-a.png', await a.encode('png'));
fs.writeFileSync('tmp-proto/cut-b.png', await b.encode('png'));
console.log('wrote tmp-proto/cut-test.png, cut-a.png, cut-b.png');
