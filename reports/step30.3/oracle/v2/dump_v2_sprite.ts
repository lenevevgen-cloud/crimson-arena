// Оракул порта v2 (sprite64). Выгружает PARTS и эталонные сетки/пиксели из TS.
// Порт БЕЗ плаща (решение автора): части с именем EXCLUDED пропускаются при сборке.
// Запуск: /tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/oracle/v2/dump_v2_sprite.ts
import { PARTS, composeSprite, spriteToBitmap, spriteSilhouette, type Skin } from '../../reference2/sprite64.ts';

const EXCLUDED = new Set(['cape']);
const KEPT = PARTS.filter((p) => !EXCLUDED.has(p.name));

function composeKept(skin: Skin) {
  // Та же логика, что composeSprite в TS, но по KEPT (без EXCLUDED).
  const N = 64;
  const grid: string[][] = Array.from({ length: N }, () => Array(N).fill('.'));
  const part = new Int8Array(N * N).fill(-1);
  KEPT.forEach((p, pi) => {
    if (p.skin !== 'both' && p.skin !== skin) return;
    for (const [y, x, s] of p.runs) {
      for (let i = 0; i < s.length; i++) {
        if (s[i] === '.') continue;
        grid[y][x + i] = s[i];
        part[y * N + x + i] = pi;
      }
    }
  });
  return { chars: grid.map((r) => r.join('')), part };
}

const out: any = { parts: KEPT.map((p) => ({ name: p.name, skin: p.skin, runs: p.runs })), excluded: [...EXCLUDED], skins: {} };
for (const skin of ['base', 'premium'] as const) {
  const s = composeKept(skin);
  // RGBA берём из эталонного растеризатора TS на подменённом Sprite64 (без плаща)
  const bm = spriteToBitmap({ size: 64, chars: s.chars, part: s.part }, skin);
  out.skins[skin] = { chars: s.chars, part: Array.from(s.part), rgba: Array.from(bm.data) };
}
out.silhouette = Array.from(spriteSilhouette({ size: 64, chars: out.skins.base.chars, part: new Int8Array(0) }).data);
// Контроль: полный TS-спрайт (с плащом) — для отчёта о том, что именно убрано
out.full_with_cape_premium_chars = composeSprite('premium').chars;
console.log(JSON.stringify(out));
