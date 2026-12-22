import fs from "node:fs";
import { getGlyph, hasGlyph, GLYPH_ALIASES, MISSING_MASK, GROUPS, CELL_W, CELL_H, ADVANCE, BASELINE_ROW, DESCENDER_ROW, DIACRITIC_ROW } from "../src/font/glyphs";

const glyphs: Record<string, string[]> = {};
const alias: Record<string, string> = {};
for (let cp = 0; cp <= 0x2FFF; cp++) {
  const ch = String.fromCodePoint(cp);
  if (!hasGlyph(ch)) continue;
  const g = getGlyph(ch);
  glyphs[ch] = g.mask;
  if (g.aliasOf) alias[ch] = g.aliasOf;
}
const out = {
  CELL_W, CELL_H, ADVANCE, BASELINE_ROW, DESCENDER_ROW, DIACRITIC_ROW,
  MISSING_MASK: MISSING_MASK.split("/"),
  glyphs, alias, groups: GROUPS,
};
fs.writeFileSync("/tmp/ui_oracle/out/glyphs.json", JSON.stringify(out, null, 1));
console.log("glyphs", Object.keys(glyphs).length, "alias", Object.keys(alias).length, JSON.stringify(alias));
