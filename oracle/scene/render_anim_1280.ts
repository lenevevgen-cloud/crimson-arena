// Аудит анимации костра на холсте 1280×720 (шаг 30.3, пункт 4п).
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx oracle/scene/render_anim_1280.ts > reports/step30.3/anim/audit_ts.json
// Выход: JSON в stdout; сырые RGBA кадров в /tmp/ts_anim/ (для побайтной сверки с Python-портом).
// Проверки:
//  1. канон статичного кадра (FireMode static) = FNV 51c14994; модуль без t = канон побайтно;
//  2. детерминизм: два прогона каждого кадра совпадают;
//  3. периодичность: t и t + FIRE_PERIOD дают один кадр;
//  4. гейты на 0 / T/4 / T/2 / 3T/4 и на всех 32 кадрах периода;
//  5. разность кадров: изменения относительно базы (hearth) лежат внутри одной области огня;
//     вне этой области кадр совпадает с базой (декор не сдвинут, rng сцены не тронут).
import fs from 'node:fs';
import { renderMenuScene, auditMenuScene } from './ai2_1280/menuScene';
import { CANVAS } from './ai2_1280/background';
import { FIRE_PERIOD } from './ai2_1280/animatedCampfire';

function fnv1a(buf: Uint8Array | Uint8ClampedArray): string {
  let h = 0x811c9dc5;
  for (let i = 0; i < buf.length; i++) h = Math.imul(h ^ buf[i], 0x01000193) >>> 0;
  return h.toString(16).padStart(8, '0');
}

const W = CANVAS.W;
const H = CANVAS.H;
const T = FIRE_PERIOD;
const N = 32;

const canon = renderMenuScene(CANVAS, { kind: 'static' });
const canonModule = renderMenuScene(CANVAS, { kind: 'static-module' });
const none = renderMenuScene(CANVAS, { kind: 'none' });
const hearth = renderMenuScene(CANVAS, { kind: 'hearth' });
const hearthAgain = renderMenuScene(CANVAS, { kind: 'hearth' });

const checks: Record<string, unknown> = {
  canonFnv: fnv1a(canon),
  canonDeterministic: fnv1a(canon) === fnv1a(renderMenuScene(CANVAS, { kind: 'static' })),
  moduleNoTEqualsCanon: fnv1a(canonModule) === fnv1a(canon),
  noneFnv: fnv1a(none),
  hearthFnv: fnv1a(hearth),
  hearthDeterministic: fnv1a(hearth) === fnv1a(hearthAgain),
};

const tOf = (k: number) => (k * T) / N;
const frames: Uint8ClampedArray[] = [];
for (let k = 0; k < N; k++) frames.push(renderMenuScene(CANVAS, { kind: 'anim', t: tOf(k) }));

const k0again = renderMenuScene(CANVAS, { kind: 'anim', t: tOf(0) });
checks.animDeterministic = fnv1a(frames[0]) === fnv1a(k0again);
checks.periodic_t0_eq_tT = fnv1a(frames[0]) === fnv1a(renderMenuScene(CANVAS, { kind: 'anim', t: T }));
const tA = 0.3;
checks.periodic_t_eq_tPlusT = fnv1a(renderMenuScene(CANVAS, { kind: 'anim', t: tA })) === fnv1a(renderMenuScene(CANVAS, { kind: 'anim', t: tA + T }));
checks.framesDistinct = new Set(frames.map((f) => fnv1a(f))).size;

// Область огня: изменения относительно базы hearth (пламя и искры)
let x0 = W, y0 = H, x1 = -1, y1 = -1;
for (const f of frames) {
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const o = (y * W + x) * 4;
      if (f[o] !== hearth[o] || f[o + 1] !== hearth[o + 1] || f[o + 2] !== hearth[o + 2]) {
        if (x < x0) x0 = x;
        if (y < y0) y0 = y;
        if (x > x1) x1 = x;
        if (y > y1) y1 = y;
      }
    }
  }
}
const bbox = { x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 };
checks.fireBboxVsHearth = bbox;

const inBox = (x: number, y: number) => x >= bbox.x && x < bbox.x + bbox.w && y >= bbox.y && y < bbox.y + bbox.h;

// Вне области огня кадр совпадает с базой hearth (во всех 32 кадрах)
let outsideDiffMax = 0;
for (const f of frames) {
  let outside = 0;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      if (inBox(x, y)) continue;
      const o = (y * W + x) * 4;
      if (f[o] !== hearth[o] || f[o + 1] !== hearth[o + 1] || f[o + 2] !== hearth[o + 2]) outside++;
    }
  }
  if (outside > outsideDiffMax) outsideDiffMax = outside;
}
checks.outsideFireBoxDiffMax = outsideDiffMax;

// Разность двух кадров анимации: всё изменение внутри области огня
let betweenOutside = 0;
for (const [a, b] of [[0, 8], [0, 4], [4, 12], [16, 24], [3, 27]] as const) {
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      if (inBox(x, y)) continue;
      const o = (y * W + x) * 4;
      if (frames[a][o] !== frames[b][o] || frames[a][o + 1] !== frames[b][o + 1] || frames[a][o + 2] !== frames[b][o + 2]) betweenOutside++;
    }
  }
}
checks.betweenFramesOutsideBoxDiff = betweenOutside;

// Гейты: таблица на 0 / T/4 / T/2 / 3T/4
const keyIdx = [0, N / 4, N / 2, (3 * N) / 4];
const table = keyIdx.map((k) => {
  const a = auditMenuScene(frames[k], CANVAS);
  return {
    phase: ['0', '0.25T', '0.5T', '0.75T'][keyIdx.indexOf(k)],
    t: +tOf(k).toFixed(4),
    fnv: fnv1a(frames[k]),
    pureBlackPixels: a.pureBlackPixels,
    undocumentedPixels: a.undocumentedPixels,
    goldPixels: a.goldPixels,
    quietViolations: a.quietViolations,
    fireHasFlame: a.fireHasFlame,
    uniqueColors: a.uniqueColors,
    hearthPixels: a.hearthPixels,
  };
});
checks.table = table;

// Гейты на всех кадрах периода
let allOk = true;
let worst = { pureBlack: 0, undocumented: 0, gold: 0, quiet: 0 };
for (const f of frames) {
  const a = auditMenuScene(f, CANVAS);
  worst.pureBlack = Math.max(worst.pureBlack, a.pureBlackPixels);
  worst.undocumented = Math.max(worst.undocumented, a.undocumentedPixels);
  worst.gold = Math.max(worst.gold, a.goldPixels);
  worst.quiet = Math.max(worst.quiet, a.quietViolations);
  if (a.pureBlackPixels !== 0 || a.undocumentedPixels !== 0 || a.goldPixels !== 0 || a.quietViolations !== 0 || !a.fireHasFlame) allOk = false;
}
checks.allFramesGatesOk = allOk;
checks.worstAcrossFrames = worst;

// Статичный канон — гейты
const ca = auditMenuScene(canon, CANVAS);
checks.canonGates = {
  pureBlackPixels: ca.pureBlackPixels,
  undocumentedPixels: ca.undocumentedPixels,
  goldPixels: ca.goldPixels,
  quietViolations: ca.quietViolations,
  fireHasFlame: ca.fireHasFlame,
};

// Сырые кадры для сверки Python-порта
fs.mkdirSync('/tmp/ts_anim', { recursive: true });
for (const k of keyIdx) fs.writeFileSync(`/tmp/ts_anim/anim_k${k}.rgba`, Buffer.from(frames[k]));
fs.writeFileSync('/tmp/ts_anim/hearth.rgba', Buffer.from(hearth));
fs.writeFileSync('/tmp/ts_anim/canon.rgba', Buffer.from(canon));

console.log(JSON.stringify({ canvas: { W, H, ox: CANVAS.ox, oy: CANVAS.oy }, period: T, frames: N, checks }, null, 2));
