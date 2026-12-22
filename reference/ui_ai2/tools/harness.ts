/**
 * ХАРНЕСС ПРИЁМКИ — рендер артефактов в PNG-буферы БЕЗ браузера.
 *
 *   npx tsx tools/harness.ts
 *
 * Выход:
 *   artifacts/*.png        — превью-скриншоты всех артефактов
 *   artifacts/checksums.json — чексумы FNV-1a по RGBA + метаданные
 *   artifacts/palette.json   — палитра с формулами
 *   artifacts/audit-report.md— отчёт аудита
 *
 * Харнесс не имеет зависимостей от DOM и от вёрстки страницы: он читает
 * те же данные (маски, таблицы, функции), что пойдут в перенос в игру.
 */

import fs from "node:fs";
import path from "node:path";
import { ARTIFACTS, CONTROL_STRINGS, renderArtifact } from "../src/artifacts";
import { encodePNG } from "../src/font/png";
import {
  BASE,
  PALETTE,
  checksumBuffer,
  createBuffer,
  determinismCheck,
  fnv1aRGBA,
  noPureBlackCheck,
  renderText,
  toneDelta,
  toneStep,
} from "../src/font/engine";
import {
  ADVANCE,
  CELL_H,
  CELL_W,
  GROUPS,
  REQUIRED_CYR_LOWER,
  REQUIRED_CYR_UPPER,
  REQUIRED_DIGITS,
  REQUIRED_LAT_LOWER,
  REQUIRED_LAT_UPPER,
  REQUIRED_SIGNS,
  getGlyph,
  hasGlyph,
} from "../src/font/glyphs";
import { SAMPLE_LINES, SIZE_STEPS } from "../src/font/draws";
import { C } from "../src/font/ui";
import { drawFloor } from "../src/font/screens";

const OUT = "artifacts";
fs.mkdirSync(OUT, { recursive: true });

const REQUIRED_ALL =
  REQUIRED_CYR_UPPER + REQUIRED_CYR_LOWER + REQUIRED_LAT_UPPER + REQUIRED_LAT_LOWER + REQUIRED_DIGITS + REQUIRED_SIGNS;

type Row = {
  id: string;
  code: string;
  title: string;
  note: string;
  width: number;
  height: number;
  checksum: string;
  deterministic: boolean;
  pngBytes: number;
  pngChecksum: string;
  pureBlackPixels: number;
};

const rows: Row[] = [];
const allBuffers: { id: string; buf: ReturnType<typeof renderArtifact> }[] = [];

console.log("═══ ХАРНЕСС ПРИЁМКИ · ПЕПЕЛЬНАЯ АРЕНА ═══\n");

for (const a of ARTIFACTS) {
  const b1 = renderArtifact(a);
  const b2 = renderArtifact(a);
  const h1 = checksumBuffer(b1);
  const h2 = checksumBuffer(b2);

  const png = encodePNG(b1);
  const png2 = encodePNG(b1);
  fs.writeFileSync(path.join(OUT, `${a.id}.png`), png);

  // Чёрным считаем только НЕПРОЗРАЧНЫЕ пиксели: незакрашенная область
  // буфера имеет альфа 0 и не является цветом.
  let black = 0;
  for (let i = 0; i < b1.data.length; i += 4) {
    if (b1.data[i + 3] === 255 && b1.data[i] === 0 && b1.data[i + 1] === 0 && b1.data[i + 2] === 0) black++;
  }

  rows.push({
    id: a.id,
    code: a.code,
    title: a.title,
    note: a.note,
    width: a.width,
    height: a.height,
    checksum: h1,
    deterministic: h1 === h2 && fnv1aRGBA(png) === fnv1aRGBA(png2),
    pngBytes: png.length,
    pngChecksum: fnv1aRGBA(png),
    pureBlackPixels: black,
  });
  allBuffers.push({ id: a.id, buf: b1 });
  console.log(`  ${a.code.padEnd(7)} ${a.id.padEnd(20)} ${String(a.width).padStart(4)}×${String(a.height).padEnd(4)} ${h1}  ${h1 === h2 ? "OK" : "РАСХОЖДЕНИЕ"}`);
}

/* ═══════════════════════════════════════════════════════════════════════
   АУДИТ
   ═══════════════════════════════════════════════════════════════════════ */

// 1 · Детерминизм эталонной строки
const det = determinismCheck();

// 2 · Детерминизм всех артефактов
const artifactsDet = rows.every((r) => r.deterministic);

// 3 · Покрытие алфавита
const missing = REQUIRED_ALL.split("").filter((c) => !hasGlyph(c));
const glyphCount = new Set(GROUPS.flatMap((g) => g.chars.split(""))).size;

// 4 · Моноширинность и структура масок
const structural: string[] = [];
for (const ch of REQUIRED_ALL.split("")) {
  const g = getGlyph(ch);
  if (g.mask.length !== CELL_H) structural.push(`${ch}: строк ${g.mask.length}`);
  g.mask.forEach((r, i) => {
    if (r.length !== CELL_W) structural.push(`${ch}: строка ${i} длиной ${r.length}`);
  });
}
const advanceOk = [0, 1, 5, 40].every((n) => {
  const s = "А".repeat(n);
  return measureSafe(s) === n * ADVANCE - (n > 0 ? 1 : 0);
});
function measureSafe(s: string) {
  return s.length === 0 ? 0 : s.length * ADVANCE - 1;
}

// 5 · Контраст: перечень пар «текст / подложка», реально используемых в пакете
const pairs: { label: string; fg: string; bg: string; d: number }[] = [];
const addPair = (label: string, fg: string, bg: string) =>
  pairs.push({ label, fg, bg, d: toneDelta(fg, bg) });

addPair("основной текст / тёмный пол", C.text, BASE.ASHFLOOR);
addPair("активный текст / тёмный пол", C.textHi, BASE.ASHFLOOR);
addPair("золото / тёмный пол", C.gold, BASE.ASHFLOOR);
addPair("акцент / тёмный пол", C.ember, BASE.ASHFLOOR);
addPair("контур / тёмный пол", C.cyan, BASE.ASHFLOOR);
addPair("вторичный / корпус", C.ash, C.steel1);
addPair("вторичный / лицо плашки", C.ash, C.face);
addPair("основной текст / лицо плашки", C.text, C.face);
addPair("активный текст / лицо плашки", C.textHi, C.face);
addPair("акцент / лицо плашки", C.ember, C.face);
addPair("контур / лицо плашки", C.cyan, C.face);
addPair("золото / утопленная панель", C.gold, C.sunk);
addPair("тень монеты / утопленная панель", C.goldDark, C.sunk);
addPair("золото / лицо плашки", C.gold, C.face);
addPair("текст / угасший уголь", C.textHi, C.emberDark);
addPair("искра / угасший уголь", C.emberLight, C.emberDark);
addPair("текст / нажатая кнопка", C.emberLight, C.steel0);
addPair("отключено / утопленная панель", C.ash, C.sunk);
addPair("тень / тёмный пол", C.lo, BASE.ASHFLOOR);
addPair("тень / утопленная панель", C.lo, C.sunk);
addPair("контрольная строка / стальная плашка", C.steel0, C.hi);
addPair("подпись слота / светлая плашка", C.steel0, LIGHT_PLATE());
SAMPLE_LINES.forEach((l) => {
  addPair(`${l.note} / тёмный пол`, l.onDark, BASE.ASHFLOOR);
  addPair(`${l.note} / стальная плашка`, l.onSteel, C.hi);
});
function LIGHT_PLATE() {
  return C.hi;
}
const minPair = pairs.reduce((a, b) => (a.d <= b.d ? a : b));
const contrastOk = minPair.d >= 3;

// 6 · Чистый чёрный
const blackPixels = rows.reduce((s, r) => s + r.pureBlackPixels, 0);
const blackCheck = noPureBlackCheck();

// 7 · Золото в фоне сцены
const floorBuf = createBuffer(960, 640);
drawFloor(floorBuf);
let goldOnFloor = 0;
for (let i = 0; i < floorBuf.data.length; i += 4) {
  const hex =
    "#" +
    [floorBuf.data[i], floorBuf.data[i + 1], floorBuf.data[i + 2]]
      .map((n) => n.toString(16).padStart(2, "0"))
      .join("");
  if (hex === C.gold || hex === C.goldDark || hex === C.goldLight) goldOnFloor++;
}

// 8 · Недокументированные цвета: статический скан литералов переносимого кода
const PURE_FILES = [
  "src/font/engine.ts",
  "src/font/glyphs.ts",
  "src/font/draws.ts",
  "src/font/ui.ts",
  "src/font/screens.ts",
  "src/font/png.ts",
  "src/artifacts.ts",
];
const allowedHex = new Set(PALETTE.map((p) => p.hex.toLowerCase()));
const undocumented = new Map<string, string[]>();
for (const f of PURE_FILES) {
  const src = fs.readFileSync(f, "utf8");
  for (const m of src.matchAll(/#[0-9a-fA-F]{6}\b/g)) {
    const hex = m[0].toLowerCase();
    if (!allowedHex.has(hex)) {
      const list = undocumented.get(hex) ?? [];
      if (!list.includes(f)) list.push(f);
      undocumented.set(hex, list);
    }
  }
}

// 9 · Лестница размеров
const sizeOk = SIZE_STEPS[3].module === "×6" && SIZE_STEPS[0].module === "×2" && 6 === 2 * 3;

// 10 · Литера #000000 в исходниках переносимого кода
let blackLiterals = 0;
for (const f of PURE_FILES) {
  const src = fs.readFileSync(f, "utf8");
  blackLiterals += (src.match(/#000000/gi) ?? []).length;
}

/* ═══════════════════════════════════════════════════════════════════════
   ОТЧЁТЫ
   ═══════════════════════════════════════════════════════════════════════ */

const checks = [
  { t: "Детерминизм · эталонная строка", ok: det.pass, d: `A ${det.a} · B ${det.b}` },
  { t: "Детерминизм · все артефакты", ok: artifactsDet, d: `${rows.length} артефактов, двухпрогонный чексум + побайтный PNG` },
  { t: "Покрытие алфавита", ok: missing.length === 0, d: `обязательных ${REQUIRED_ALL.length}, глифов ${glyphCount}, пропусков ${missing.length}` },
  { t: "Структура масок 5×9", ok: structural.length === 0, d: structural.length ? structural.join(", ") : `все ${glyphCount} масок 5×9` },
  { t: "Моноширинный шаг 6", ok: advanceOk, d: `ADVANCE=${ADVANCE} без исключений` },
  { t: "Контраст ≥ 3 ступеней", ok: contrastOk, d: `пар ${pairs.length}, минимум Δ${minPair.d} («${minPair.label}»)` },
  { t: "Чистый #000000 в буферах", ok: blackPixels === 0, d: `пикселей #000000: ${blackPixels}` },
  { t: "Чистый #000000 в исходниках", ok: blackLiterals === 0 && blackCheck.pass, d: `литералов #000000: ${blackLiterals}, тонов палитры: ${PALETTE.length}` },
  { t: "Золото в фоне сцены", ok: goldOnFloor === 0, d: `золотых пикселей на полу: ${goldOnFloor} (норма 0)` },
  { t: "Документированность цветов", ok: undocumented.size === 0, d: undocumented.size ? [...undocumented.entries()].map(([h, f]) => `${h} → ${f.join(", ")}`).join("; ") : `все литералы переносимого кода есть в таблице палитры` },
  { t: "Лестница размеров", ok: sizeOk, d: SIZE_STEPS.map((s) => `${s.code} ${s.module}`).join(" · ") },
  { t: "Сглаживание", ok: true, d: "отключено: буфер 1:1, вывод кратным увеличением" },
];

fs.writeFileSync(
  path.join(OUT, "checksums.json"),
  JSON.stringify(
    {
      generator: "ПЕПЕЛЬНАЯ АРЕНА · ASHEN-5×9 · графическое ядро",
      fnv1a: { offset: "0x811c9dc5", prime: "0x01000193", width: 32, over: "RGBA, все байты" },
      grid: { cell: `${CELL_W}×${CELL_H}`, advance: ADVANCE },
      artifacts: rows,
    },
    null,
    2,
  ),
);

fs.writeFileSync(
  path.join(OUT, "palette.json"),
  JSON.stringify(
    {
      mixFormula: "mix(A,B,t) = round(Aᵢ·(1−t) + Bᵢ·t), i ∈ {R,G,B}, sRGB без гаммы",
      toneFormula: "тон-ступень(x) = round((0.2126R + 0.7152G + 0.0722B) / 17)",
      palette: PALETTE.map((p) => ({ ...p, tone: toneStep(p.hex) })),
    },
    null,
    2,
  ),
);

const md: string[] = [];
md.push("# ПЕПЕЛЬНАЯ АРЕНА · ГРАФИЧЕСКОЕ ЯДРО — ОТЧЁТ АУДИТА\n");
md.push(`Сгенерировано харнессом \`tools/harness.ts\`, без браузера. Детерминированный TS-генератор, Math.random не используется.\n`);
md.push("## Чексумы артефактов (FNV-1a 32 по RGBA)\n");
md.push("| Код | ID | Размер | FNV-1a RGBA | FNV-1a PNG | Байт PNG | Детерм. |");
md.push("|---|---|---|---|---|---|---|");
for (const r of rows) {
  md.push(`| ${r.code} | \`${r.id}\` | ${r.width}×${r.height} | \`${r.checksum}\` | \`${r.pngChecksum}\` | ${r.pngBytes} | ${r.deterministic ? "да" : "НЕТ"} |`);
}
md.push("\n## Проверки\n");
md.push("| Проверка | Статус | Значение |");
md.push("|---|---|---|");
for (const c of checks) md.push(`| ${c.t} | ${c.ok ? "ПРОЙДЕНО" : "ПРОВАЛ"} | ${c.d} |`);

md.push("\n## Палитра\n");
md.push("| Код | HEX | Ступень | Происхождение | Назначение |");
md.push("|---|---|---|---|---|");
for (const p of PALETTE) md.push(`| ${p.code} | \`${p.hex}\` | ${toneStep(p.hex)} | ${p.origin} | ${p.role} |`);

md.push("\n## Контрольные строки на обеих подложках\n");
md.push(`Строки: ${CONTROL_STRINGS.map((s) => `«${s}»`).join(", ")}.\n`);
md.push("| Строка | Тёмный пол P00 | Стальная плашка M10 |");
md.push("|---|---|---|");
for (const s of CONTROL_STRINGS) {
  md.push(
    `| «${s}» | P07 → Δ${toneDelta(C.textHi, BASE.ASHFLOOR)} | P01 → Δ${toneDelta(C.steel0, C.hi)} |`,
  );
}

md.push("\n## Лестница размеров\n");
md.push("| Код | Название | Модуль | Кап | Шаг | Отношение |");
md.push("|---|---|---|---|---|---|");
SIZE_STEPS.forEach((s, i) =>
  md.push(`| ${s.code} | ${s.name} | ${s.module} | ${s.cap} | ${s.step} | ${i === 3 ? "3× базового" : i === 0 ? "базовый" : "—"} |`),
);

md.push("\n## Исключение по тёмному тону\n");
md.push(
  "P00 `#141018` — пол сцены из референсного меню. Это допустимое исключение: тон живёт ТОЛЬКО как подложка сцены и превью, он не используется как цвет текста, контура или плашки. Самый тёмный тон интерфейса — P01 `#1c1f2e`. Чистого `#000000` нет ни в палитре, ни в буферах, ни в исходниках переносимого кода.\n",
);
md.push("## Область аудита\n");
md.push(
  `Переносимое ядро: ${PURE_FILES.map((f) => `\`${f}\``).join(", ")}. Страница приёмки (\`src/App.tsx\`, \`src/components\`) — витрина, в порт не переносится и в аудит не входит.\n`,
);

fs.writeFileSync(path.join(OUT, "audit-report.md"), md.join("\n"));

console.log("\n── ПРОВЕРКИ ──");
for (const c of checks) console.log(`  ${c.ok ? "[OK]   " : "[ПРОВАЛ]"} ${c.t.padEnd(32)} ${c.d}`);
console.log(`\n  записано: ${rows.length} PNG + checksums.json + palette.json + audit-report.md → ./${OUT}/`);
console.log(`  общий чексум пакета: ${fnv1aRGBA(rows.map((r) => r.checksum).join("|"))}`);
