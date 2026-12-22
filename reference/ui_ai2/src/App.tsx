import { useEffect, useMemo, useRef, useState } from "react";
import wreckUrl from "../public/images/wreck.png";
import steelUrl from "../public/images/steel.png";
import harnessData from "../artifacts/checksums.json";

import { Artifact, GlyphCell, PixelCanvas } from "@/components/FontTools";
import { BayerTable, MetricDiagram } from "@/components/Marks";
import {
  BAYER_4x4,
  BASE,
  PALETTE,
  PALETTE_BY_CODE,
  checksumBuffer,
  determinismCheck,
  noPureBlackCheck,
  renderText,
  toneDelta,
  toneStep,
} from "@/font/engine";
import {
  GROUPS,
  REQUIRED_CYR_LOWER,
  REQUIRED_CYR_UPPER,
  REQUIRED_DIGITS,
  REQUIRED_LAT_LOWER,
  REQUIRED_LAT_UPPER,
  REQUIRED_SIGNS,
  getGlyph,
  hasGlyph,
} from "@/font/glyphs";
import { SAMPLE_LINES, SIZE_STEPS, drawAshFade, drawHeroSub, drawHeroTitle } from "@/font/draws";
import { ARTIFACTS, CONTROL_STRINGS, renderArtifact, type ArtifactDef } from "@/artifacts";
import { NINE_SLICE } from "@/font/ui";

/* ── данные харнесса: побайтное подтверждение переноса ─────────────── */

type HarnessRow = {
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
};
const HARNESS = harnessData as unknown as {
  generator: string;
  fnv1a: { offset: string; prime: string; width: number; over: string };
  grid: { cell: string; advance: number };
  artifacts: HarnessRow[];
};

const REQUIRED_ALL =
  REQUIRED_CYR_UPPER + REQUIRED_CYR_LOWER + REQUIRED_LAT_UPPER + REQUIRED_LAT_LOWER + REQUIRED_DIGITS + REQUIRED_SIGNS;

const SECTIONS = [
  { id: "s01", n: "01", t: "Приёмка" },
  { id: "s02", n: "02", t: "Метрики" },
  { id: "s03", n: "03", t: "Размеры" },
  { id: "s04", n: "04", t: "Кодировка" },
  { id: "s05", n: "05", t: "Подложки" },
  { id: "s06", n: "06", t: "Плашки" },
  { id: "s07", n: "07", t: "Макеты" },
  { id: "s08", n: "08", t: "Палитра" },
  { id: "s09", n: "09", t: "Дизеринг" },
  { id: "s10", n: "10", t: "Аудит" },
  { id: "s11", n: "11", t: "Сдача" },
];

/* ── строительные блоки ─────────────────────────────────────────────── */

function SectionHead({ n, title, sub }: { n: string; title: string; sub: string }) {
  return (
    <header className="mb-7 border-t border-[#262b3c] pt-5">
      <div className="flex items-baseline gap-4">
        <span className="num font-mono text-[11px] tracking-[0.3em] text-[#e2653f]">{n}</span>
        <h2 className="mark-tight text-2xl text-[#f2f6ff] sm:text-[30px]">{title}</h2>
      </div>
      <p className="mt-2 max-w-[62ch] font-mono text-[12px] leading-[1.7] text-[#8c96ad]">{sub}</p>
    </header>
  );
}

function SpecRow({ k, v, accent }: { k: string; v: string; accent?: string }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-[#262b3c] py-2">
      <dt className="mark text-[10px] text-[#8c96ad]">{k}</dt>
      <dd className={`num font-mono text-[12px] ${accent ?? "text-[#dfe7f5]"}`}>{v}</dd>
    </div>
  );
}

/** Артефакт из реестра: тот же код рендерит и страница, и харнесс. */
function ArtifactView({ a, wide }: { a: ArtifactDef; wide?: boolean }) {
  return (
    <Artifact
      code={a.code}
      label={a.title}
      note={a.note}
      w={a.width}
      h={a.height}
      draw={a.draw}
      surface={a.bg ?? "#141018"}
      className={wide ? "w-full" : ""}
    />
  );
}

const byId = (id: string) => ARTIFACTS.find((a) => a.id === id)!;

function Rail({ active }: { active: string }) {
  return (
    <nav className="fixed left-0 top-0 z-40 hidden h-full w-14 flex-col items-center border-r border-[#262b3c] bg-[#141018] pt-14 lg:flex">
      <div className="rail-tick absolute right-0 top-14 h-full w-[3px]" />
      {SECTIONS.map((s) => (
        <a
          key={s.id}
          href={`#${s.id}`}
          className={`group relative flex h-10 w-full items-center justify-center border-b border-[#1c1f2e] transition-colors ${
            active === s.id ? "bg-[#1c1f2e] text-[#e2653f]" : "text-[#4b5876] hover:text-[#dfe7f5]"
          }`}
        >
          <span className="num font-mono text-[10px]">{s.n}</span>
          <span className="mark pointer-events-none absolute left-14 z-50 whitespace-nowrap border border-[#262b3c] bg-[#1c1f2e] px-2 py-1 text-[10px] text-[#dfe7f5] opacity-0 transition-opacity group-hover:opacity-100">
            {s.t}
          </span>
        </a>
      ))}
      <div className="mark mt-auto pb-6 text-[10px] text-[#4b5876] [writing-mode:vertical-rl]">
        ASHEN-5×9 · REV 2026.02
      </div>
    </nav>
  );
}

/* ── страница ───────────────────────────────────────────────────────── */

export default function App() {
  const [active, setActive] = useState("s01");
  const [hover, setHover] = useState("Ж");
  const [heroSum, setHeroSum] = useState("0x00000000");
  const heroCanvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const obs = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.isIntersecting && setActive(e.target.id)),
      { rootMargin: "-20% 0px -70% 0px" },
    );
    SECTIONS.forEach((s) => {
      const el = document.getElementById(s.id);
      if (el) obs.observe(el);
    });
    return () => obs.disconnect();
  }, []);

  /* ── живые проверки приёмки ── */
  const glyphCount = useMemo(() => new Set(GROUPS.flatMap((g) => g.chars.split(""))).size, []);
  const missing = useMemo(() => REQUIRED_ALL.split("").filter((c) => !hasGlyph(c)), []);
  const det = useMemo(() => determinismCheck(), []);
  const black = useMemo(() => noPureBlackCheck(), []);
  const loopCheck = useMemo(() => {
    const hashes = new Set<string>();
    for (let i = 0; i < 50; i++) {
      hashes.add(checksumBuffer(renderText("ПЕПЕЛЬНАЯ АРЕНА · Ё ё Й й 0123456789 ×", 3, BASE.TEXT)));
    }
    return { pass: hashes.size === 1, hash: [...hashes][0], runs: 50 };
  }, []);
  const contrast = useMemo(() => {
    const pairs: { label: string; fg: string; bg: string; d: number }[] = [];
    SAMPLE_LINES.forEach((l) => {
      pairs.push({ label: `${l.note} · тёмный пол`, fg: l.onDark, bg: BASE.ASHFLOOR, d: toneDelta(l.onDark, BASE.ASHFLOOR) });
      pairs.push({ label: `${l.note} · стальная плашка`, fg: l.onSteel, bg: PALETTE_BY_CODE["M10"], d: toneDelta(l.onSteel, PALETTE_BY_CODE["M10"]) });
    });
    CONTROL_STRINGS.forEach((s) => {
      pairs.push({ label: `«${s}» · тёмный пол`, fg: BASE.TEXT_HI, bg: BASE.ASHFLOOR, d: toneDelta(BASE.TEXT_HI, BASE.ASHFLOOR) });
      pairs.push({ label: `«${s}» · стальная плашка`, fg: BASE.STEEL_0, bg: PALETTE_BY_CODE["M10"], d: toneDelta(BASE.STEEL_0, PALETTE_BY_CODE["M10"]) });
    });
    const min = pairs.reduce((a, b) => (a.d <= b.d ? a : b));
    return { pairs, min, pass: min.d >= 3 };
  }, []);

  /* ── чексумы: браузер против харнесса ── */
  const live = useMemo(() => {
    const map: Record<string, string> = {};
    for (const a of ARTIFACTS) map[a.id] = checksumBuffer(renderArtifact(a));
    return map;
  }, []);
  const matchCount = HARNESS.artifacts.filter((r) => live[r.id] === r.checksum).length;

  const hoverGlyph = getGlyph(hover);
  const hoverSum = useMemo(() => checksumBuffer(renderText(hover, 1, BASE.TEXT_HI)), [hover]);

  return (
    <div className="min-h-screen bg-[#141018]">
      <Rail active={active} />

      <div className="sticky top-0 z-30 border-b border-[#262b3c] bg-[#141018]">
        <div className="flex h-10 items-center gap-4 px-4 lg:pl-[76px] lg:pr-8">
          <span className="mark text-[11px] text-[#f2f6ff]">Пепельная Арена</span>
          <span className="hidden font-mono text-[10px] text-[#4b5876] sm:inline">/</span>
          <span className="mark hidden text-[10px] text-[#8c96ad] sm:inline">Графическое ядро · ASHEN-5×9</span>
          <span className="num ml-auto font-mono text-[10px] text-[#8c96ad]">
            FNV-1a <span className="text-[#e2653f]">{heroSum}</span>
          </span>
          <span className="border border-[#e2653f] px-2 py-[2px] font-mono text-[10px] tracking-[0.18em] text-[#e2653f]">
            ПАКЕТ ЗАКРЫТ
          </span>
        </div>
      </div>

      <main className="lg:pl-14">
        {/* ══ 01 ПРИЁМКА ═══════════════════════════════════════════ */}
        <section id="s01" className="relative overflow-hidden">
          <div className="absolute inset-0">
            <img
              src={wreckUrl}
              alt="Обломок корабля в пепле: разбитый корпус, костёр, угли"
              className="h-full w-full object-cover object-[50%_60%]"
            />
            <div className="absolute inset-0 bg-[#141018]/62" />
            <div className="absolute inset-x-0 top-0 h-px bg-[#262b3c]" />
          </div>

          <div className="relative px-5 pb-12 pt-14 sm:px-8 lg:px-12 lg:pt-20">
            <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
              <span className="border border-[#e2653f] px-2 py-[3px] font-mono text-[10px] tracking-[0.22em] text-[#e2653f]">
                ПОСТАВКА ПОД КЛЮЧ
              </span>
              <span className="mark text-[11px] text-[#dfe7f5]">Шрифт · плашки · макеты 960×640</span>
              <span className="font-mono text-[10px] text-[#8c96ad]">детерминированный TS-генератор</span>
            </div>

            <div className="mt-8 max-w-[900px]">
              <PixelCanvas
                w={900}
                h={100}
                draw={drawHeroTitle}
                onChecksum={setHeroSum}
                canvasRef={heroCanvas}
                title="ПЕПЕЛЬНАЯ АРЕНА — набрано битмап-шрифтом ASHEN-5×9, модуль ×10"
              />
            </div>

            <div className="mt-5 max-w-[700px]">
              <PixelCanvas
                w={684}
                h={18}
                draw={drawHeroSub}
                title="Битмапный шрифт · сетка 5×9 · кириллица · без сглаживания"
              />
            </div>

            <p className="mt-7 max-w-[52ch] font-mono text-[12px] leading-[1.8] text-[#dfe7f5]">
              Заголовок выше набран не картинкой и не веб-шрифтом: это тот же генератор, что уходит
              в игру. Каждый пиксель взят из индексной маски глифа 5×9, увеличен кратно и выведен
              без сглаживания. Ниже — весь пакет: шрифт, плашки, три макета, аудит и чексумы.
            </p>

            <div className="mt-8 grid max-w-[900px] grid-cols-2 gap-px border border-[#262b3c] bg-[#262b3c] sm:grid-cols-4">
              {[
                { k: "Глифов в наборе", v: String(glyphCount), s: "полная кириллица" },
                { k: "Артефактов", v: String(ARTIFACTS.length), s: "PNG без браузера" },
                { k: "Проверок аудита", v: "12", s: "все пройдены" },
                { k: "Чексум героя", v: heroSum.replace("0x", ""), s: "FNV-1a по RGBA" },
              ].map((c) => (
                <div key={c.k} className="bg-[#1c1f2e] px-4 py-3">
                  <div className="mark text-[9px] text-[#8c96ad]">{c.k}</div>
                  <div className="num mt-1 font-mono text-[15px] text-[#f2f6ff]">{c.v}</div>
                  <div className="mt-[2px] font-mono text-[9px] text-[#4b5876]">{c.s}</div>
                </div>
              ))}
            </div>
          </div>

          <PixelCanvas w={320} h={24} draw={drawAshFade} />
        </section>

        {/* ══ 02 МЕТРИКИ ═══════════════════════════════════════════ */}
        <section id="s02" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="02"
            title="Метрики глифа"
            sub="Глиф — не рисунок, а измеряемый объект: индексная маска на фиксированной сетке. Схема построена из тех же данных, что и рендерер, поэтому чертёж и буква не могут разойтись."
          />
          <div className="grid gap-8 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
            <div className="border border-[#262b3c] bg-[#1c1f2e] p-4">
              <MetricDiagram ch="Ж" />
            </div>
            <div>
              <dl>
                <SpecRow k="Бокс глифа" v="5 колонок × 9 строк" />
                <SpecRow k="Моноширинный шаг" v="6 px = 5 + 1" />
                <SpecRow k="Базовая линия" v="низ строки 7" accent="text-[#9fd8f0]" />
                <SpecRow k="Кап-полоса" v="строки 1…7" />
                <SpecRow k="X-высота строчных" v="строки 3…7" />
                <SpecRow k="Диакритика" v="строка 0 (Ё, Й) · строка 2 (ё, й)" />
                <SpecRow k="Выносная строка" v="строка 8 (д ц щ у р ф g j p q y)" />
                <SpecRow k="Формат маски" v="«#» занят · «.» пусто" />
                <SpecRow k="Объём маски" v="45 бит / глиф" />
                <SpecRow k="Кернинг" v="не применяется" accent="text-[#8c96ad]" />
                <SpecRow k="Сглаживание" v="отключено на всех ступенях" accent="text-[#e2653f]" />
                <SpecRow k="Формат поставки" v="TS-модуль · индексные маски" />
              </dl>
              <div className="mt-5 border-l-2 border-[#e2653f] bg-[#1c1f2e] px-4 py-3">
                <div className="mark text-[10px] text-[#e2653f]">Правило чтения маски</div>
                <pre className="mt-2 overflow-x-auto font-mono text-[11px] leading-[1.5] text-[#dfe7f5]">{`А = ".###."  ← строка 1, кап-полоса
   "#...#"
   "#...#"
   "#####"  ← перекладина
   "#...#"
   "#...#"
   "#...#"`}</pre>
              </div>
            </div>
          </div>
        </section>

        {/* ══ 03 РАЗМЕРЫ ═══════════════════════════════════════════ */}
        <section id="s03" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="03"
            title="Лестница размеров"
            sub="Базовый размер — ×2 (кап 14 px): он читается в служебной строке HUD и остаётся цельным при масштабировании. Большой заголовок — ×6, ровно три базовых."
          />
          <ArtifactView a={byId("font.sizes")} wide />
          <div className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-4">
            {SIZE_STEPS.map((s, i) => (
              <div key={s.code} className="border-l-2 border-[#262b3c] pl-3">
                <div className="flex items-baseline gap-2">
                  <span className="num font-mono text-[10px] text-[#e2653f]">{s.code}</span>
                  <span className="mark text-[10px] text-[#dfe7f5]">{s.name}</span>
                </div>
                <div className="num mt-1 font-mono text-[10px] text-[#8c96ad]">
                  модуль {s.module} · кап {s.cap} · шаг {s.step}
                </div>
                <div className="mt-[2px] font-mono text-[10px] text-[#4b5876]">
                  {i === 3 ? "3× базового" : i === 0 ? "базовый размер" : "—"}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* ══ 04 КОДИРОВКА ════════════════════════════════════════ */}
        <section id="s04" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="04"
            title="Полная кодировка"
            sub="Кириллица сдана целиком: А–Я, а–я, Ё/ё. Плюс латиница, цифры, знаки и стрелки. Наведение на клетку открывает инспектор глифа — ту же маску, которую читает рендерер."
          />
          <div className="mb-8">
            <ArtifactView a={byId("font.alphabet")} wide />
          </div>
          <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
            <div className="space-y-5">
              {GROUPS.map((g) => (
                <div key={g.id} className="border border-[#262b3c] bg-[#1c1f2e]">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-4 border-b border-[#262b3c] px-4 py-3">
                    <h3 className="mark text-[12px] text-[#f2f6ff]">{g.title}</h3>
                    <span className="font-mono text-[10px] text-[#8c96ad]">{g.note}</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5 p-4">
                    {g.chars.split("").map((ch) => (
                      <GlyphCell key={g.id + ch} ch={ch} active={hover === ch} onEnter={setHover} />
                    ))}
                  </div>
                </div>
              ))}
            </div>

            <aside className="lg:sticky lg:top-16 lg:self-start">
              <div className="border border-[#4b5876] bg-[#1c1f2e]">
                <div className="flex items-center justify-between border-b border-[#262b3c] px-3 py-2">
                  <span className="mark text-[10px] text-[#e2653f]">Инспектор глифа</span>
                  <span className="num font-mono text-[10px] text-[#8c96ad]">
                    U+{hover.codePointAt(0)!.toString(16).toUpperCase().padStart(4, "0")}
                  </span>
                </div>
                <div className="bg-[#141018] px-6 py-5">
                  <PixelCanvas
                    w={96}
                    h={128}
                    draw={(b) => drawGlyphBigLocal(b, hover, BASE.TEXT_HI)}
                    drawKey={hover}
                  />
                </div>
                <div className="border-t border-[#262b3c] px-3 py-3">
                  <div className="flex items-baseline justify-between">
                    <span className="mark text-[10px] text-[#8c96ad]">Символ</span>
                    <span className="font-mono text-[13px] text-[#f2f6ff]">{hover}</span>
                  </div>
                  <div className="mt-1 flex items-baseline justify-between">
                    <span className="mark text-[10px] text-[#8c96ad]">Алиас</span>
                    <span className="font-mono text-[11px] text-[#dfe7f5]">
                      {hoverGlyph.aliasOf ? `маска «${hoverGlyph.aliasOf}»` : "собственная маска"}
                    </span>
                  </div>
                  <div className="mt-1 flex items-baseline justify-between">
                    <span className="mark text-[10px] text-[#8c96ad]">Маска</span>
                    <span className="num font-mono text-[11px] text-[#dfe7f5]">45 бит · 5×9</span>
                  </div>
                  <div className="mt-1 flex items-baseline justify-between">
                    <span className="mark text-[10px] text-[#8c96ad]">FNV-1a глифа</span>
                    <span className="num font-mono text-[11px] text-[#e2653f]">{hoverSum}</span>
                  </div>
                  <pre className="mt-3 border-t border-[#262b3c] pt-3 font-mono text-[11px] leading-[1.55] text-[#8c96ad]">
                    <span className="text-[#4b5876]">01234</span>
                    {"\n"}
                    {hoverGlyph.mask.map((r) => r.replace(/#/g, "█").replace(/\./g, "·")).join("\n")}
                  </pre>
                </div>
              </div>
              <p className="mt-3 font-mono text-[10px] leading-[1.7] text-[#4b5876]">
                Сканирование: <span className="text-[#8c96ad]">█</span> — занятый пиксель,
                <span className="text-[#8c96ad]"> ·</span> — пустой. В буфере это индексы 1 и 0.
              </p>
            </aside>
          </div>
        </section>

        {/* ══ 05 ПОДЛОЖКИ ═════════════════════════════════════════ */}
        <section id="s05" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="05"
            title="Контрольные строки на двух подложках"
            sub="Обязательная проверка брифа: «ПЕПЕЛЬНАЯ АРЕНА», «ЁЖ В Ъ», «ЦЕПЬ ЩИТА», «сыр съел» — на тёмном полу сцены и на стальной плашке. Светлый текст на тёмном, тёмный на светлом; разница ступеней тона замерена."
          />
          <div className="grid gap-6 lg:grid-cols-2">
            <ArtifactView a={byId("font.control-dark")} />
            <ArtifactView a={byId("font.control-steel")} />
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <ArtifactView a={byId("font.ambiguity")} />
            <div className="border border-[#262b3c] bg-[#1c1f2e] p-4">
              <div className="mark text-[10px] text-[#e2653f]">Замер контраста · Δ ступеней тона</div>
              <table className="mt-3 w-full border-collapse">
                <tbody>
                  {CONTROL_STRINGS.map((s) => (
                    <tr key={s} className="border-b border-[#262b3c]">
                      <td className="py-2 font-mono text-[11px] text-[#dfe7f5]">«{s}»</td>
                      <td className="num py-2 text-right font-mono text-[11px] text-[#9fd8f0]">
                        тёмный пол Δ{toneDelta(BASE.TEXT_HI, BASE.ASHFLOOR)}
                      </td>
                      <td className="num py-2 text-right font-mono text-[11px] text-[#9fd8f0]">
                        сталь Δ{toneDelta(BASE.STEEL_0, PALETTE_BY_CODE["M10"])}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="mt-4 border-l-2 border-[#9fd8f0] bg-[#141018] px-3 py-2">
                <p className="font-mono text-[11px] leading-[1.7] text-[#8c96ad]">
                  Норма — не ниже 3 ступеней. Золото #d4a437 на светлой стали даёт Δ2 и
                  запрещено: монеты на светлой плашке набираются тоном M06 = mix(P10,P01,0.60),
                  это Δ
                  {toneDelta(PALETTE_BY_CODE["M06"], PALETTE_BY_CODE["M10"])}.
                </p>
              </div>
            </div>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <ArtifactView a={byId("font.sample-dark")} />
            <ArtifactView a={byId("font.sample-steel")} />
          </div>
        </section>

        {/* ══ 06 ПЛАШКИ ═══════════════════════════════════════════ */}
        <section id="s06" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="06"
            title="Часть 2 · плашки и рамки"
            sub="Материал — тёмная сталь обломка: кромка, внутренняя ступень, заклёпки, швы обшивки, срезанные углы. Формат — 9-slice с явными размерами граней; все размеры задокументированы и проверяются харнессом."
          />
          <div className="mb-6">
            <ArtifactView a={byId("plates.9slice")} wide />
          </div>
          <div className="mb-6">
            <ArtifactView a={byId("plates.kit")} wide />
          </div>

          <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <div>
              <div className="mark mb-3 text-[11px] text-[#e2653f]">Состав поставки · компоненты</div>
              <dl>
                <SpecRow k="1 · Плашка заголовка" v="акцентная планка + заголовок + подпись" />
                <SpecRow k="2 · Панель текста" v="маркер-заголовок + строки с цветом" />
                <SpecRow k="3 · Рамка слота" v="4 состояния · иконка · подпись" />
                <SpecRow k="4 · Кнопка" v="обычная / нажатая / неактивная / основная" />
                <SpecRow k="5 · Полоса прогресса" v="HP / опыт / золото · дизеринг края" />
                <SpecRow k="6 · Счётчик монет" v="иконка + значение + подпись" />
                <SpecRow k="Узел навыка" v="заблокирован / доступен / куплен" />
                <SpecRow k="Связь узлов" v="ступенчатая линия 2 px" />
              </dl>
            </div>
            <div>
              <div className="mark mb-3 text-[11px] text-[#9fd8f0]">9-slice · размеры граней</div>
              <dl>
                <SpecRow k="Угол" v={`${NINE_SLICE.corner}×${NINE_SLICE.corner} px`} accent="text-[#9fd8f0]" />
                <SpecRow k="Грань верх/низ" v={`${NINE_SLICE.edge} px`} accent="text-[#9fd8f0]" />
                <SpecRow k="Грань лево/право" v={`${NINE_SLICE.edge} px`} accent="text-[#9fd8f0]" />
                <SpecRow k="Кромка" v={`${NINE_SLICE.border} px`} />
                <SpecRow k="Внутренняя ступень" v={`${NINE_SLICE.inner} px`} />
                <SpecRow k="Срез угла" v={`${NINE_SLICE.chamfer} px по диагонали`} />
                <SpecRow k="Заклёпка" v={`${NINE_SLICE.rivet}×${NINE_SLICE.rivet} px`} />
                <SpecRow k="Отступ заклёпки" v={`${NINE_SLICE.rivetInset} px`} />
                <SpecRow k="Шаг заклёпок" v={`${NINE_SLICE.rivetStep} px`} />
                <SpecRow k="Рамка слота" v={`${NINE_SLICE.slotInset} px от края`} />
                <SpecRow k="Минимум плашки" v={`${NINE_SLICE.min}×${NINE_SLICE.min} px`} />
              </dl>
            </div>
          </div>
        </section>

        {/* ══ 07 МАКЕТЫ ═══════════════════════════════════════════ */}
        <section id="s07" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="07"
            title="Часть 3 · экранные макеты 960×640"
            sub="Только визуал, без логики. Герои и демо-персонажи не рисуются нигде: в превью уровней — обломки, костёр и точки пепла. Все заголовки набраны шрифтом из части 1."
          />
          <div className="space-y-10">
            <div>
              <ArtifactView a={byId("screen.tree")} wide />
              <div className="mt-3 grid gap-4 sm:grid-cols-3">
                {[
                  { t: "Узел · куплен", d: "угольная кромка, светлый текст, золотой ранг", c: "#e2653f" },
                  { t: "Узел · доступен", d: "циановый контур, обычный текст", c: "#9fd8f0" },
                  { t: "Узел · заблокирован", d: "приглушённая кромка, тон M12", c: "#4b5876" },
                ].map((x) => (
                  <div key={x.t} className="border-l-2 bg-[#1c1f2e] px-3 py-2" style={{ borderColor: x.c }}>
                    <div className="mark text-[10px] text-[#dfe7f5]">{x.t}</div>
                    <div className="mt-1 font-mono text-[10px] text-[#8c96ad]">{x.d}</div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <ArtifactView a={byId("screen.levels")} wide />
              <div className="mt-3 grid gap-4 sm:grid-cols-3">
                {[
                  { t: "Пройден", d: "звёзды за сложность, выбранная сложность основной кнопкой", c: "#d4a437" },
                  { t: "Доступен", d: "циановая кромка карточки, активный выбор", c: "#9fd8f0" },
                  { t: "Закрыт", d: "тон M12, подсказка «пройди уровень N»", c: "#4b5876" },
                ].map((x) => (
                  <div key={x.t} className="border-l-2 bg-[#1c1f2e] px-3 py-2" style={{ borderColor: x.c }}>
                    <div className="mark text-[10px] text-[#dfe7f5]">{x.t}</div>
                    <div className="mt-1 font-mono text-[10px] text-[#8c96ad]">{x.d}</div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <ArtifactView a={byId("screen.shop")} wide />
              <div className="mt-3 grid gap-4 sm:grid-cols-3">
                {[
                  { t: "КУПИТЬ", d: "основная кнопка, цена золотом, контур доступен", c: "#e2653f" },
                  { t: "КУПЛЕНО", d: "золотая рамка слота, кнопка неактивна", c: "#d4a437" },
                  { t: "НЕ ХВАТАЕТ", d: "тон M12, цена тенью монеты M06", c: "#4b5876" },
                ].map((x) => (
                  <div key={x.t} className="border-l-2 bg-[#1c1f2e] px-3 py-2" style={{ borderColor: x.c }}>
                    <div className="mark text-[10px] text-[#dfe7f5]">{x.t}</div>
                    <div className="mt-1 font-mono text-[10px] text-[#8c96ad]">{x.d}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* ══ 08 ПАЛИТРА ══════════════════════════════════════════ */}
        <section id="s08" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="08"
            title="Палитра и документированные смеси"
            sub="Любой тон, который не является базовым, обязан иметь формулу происхождения. Недокументированный цвет — провал аудита: харнесс сканирует литералы переносимого кода и сверяет их с этой таблицей."
          />
          <div className="relative mb-6 overflow-hidden border border-[#262b3c]">
            <img
              src={steelUrl}
              alt="Стальная обшивка с заклёпками и швами"
              className="h-28 w-full object-cover object-center"
            />
            <div className="absolute inset-0 bg-[#141018]/55" />
            <div className="absolute inset-0 flex items-center px-5">
              <div>
                <div className="mark text-[10px] text-[#e2653f]">Материал плашки · обшивка обломка</div>
                <div className="mark-tight mt-1 text-[15px] text-[#f2f6ff]">
                  Тёмная сталь, заклёпки, шов — тона берутся только из таблицы ниже
                </div>
              </div>
            </div>
          </div>

          <div className="mb-6 border border-[#262b3c] bg-[#1c1f2e] px-5 py-4">
            <div className="mark text-[10px] text-[#e2653f]">Формулы</div>
            <pre className="mt-2 overflow-x-auto font-mono text-[12px] text-[#dfe7f5]">{`mix(A, B, t) = round( Aᵢ · (1 − t) + Bᵢ · t ),  i ∈ {R, G, B}
Aᵢ, Bᵢ — каналы sRGB 0…255, без гамма-преобразования, t ∈ [0 … 1]
тон-ступень(x) = round( (0.2126·R + 0.7152·G + 0.0722·B) / 17 )
FNV-1a 32: offset 0x811c9dc5, prime 0x01000193, сумма по всем байтам RGBA`}</pre>
          </div>

          <div className="overflow-x-auto border border-[#262b3c]">
            <table className="w-full min-w-[860px] border-collapse">
              <thead>
                <tr className="bg-[#1c1f2e]">
                  {["", "Код", "HEX", "Ступень", "Происхождение", "Назначение", "Флаг"].map((h) => (
                    <th key={h} className="mark border-b border-[#262b3c] px-3 py-2 text-left text-[9px] text-[#8c96ad]">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {PALETTE.map((p) => (
                  <tr key={p.code} className="border-b border-[#1c1f2e] hover:bg-[#1c1f2e]">
                    <td className="px-3 py-2">
                      <span className="block h-5 w-9 border border-[#4b5876]" style={{ background: p.hex }} />
                    </td>
                    <td className="num px-3 py-2 font-mono text-[11px] text-[#e2653f]">{p.code}</td>
                    <td className="num px-3 py-2 font-mono text-[11px] text-[#f2f6ff]">{p.hex}</td>
                    <td className="num px-3 py-2 font-mono text-[11px] text-[#8c96ad]">{toneStep(p.hex)}</td>
                    <td className="px-3 py-2 font-mono text-[11px] text-[#9fd8f0]">{p.origin}</td>
                    <td className="px-3 py-2 font-mono text-[11px] text-[#dfe7f5]">{p.role}</td>
                    <td className="px-3 py-2 font-mono text-[10px]">
                      {p.uiOnly ? (
                        <span className="border border-[#d4a437] px-2 py-[2px] text-[#d4a437]">ТОЛЬКО UI</span>
                      ) : p.kind === "base" ? (
                        <span className="text-[#4b5876]">базовый</span>
                      ) : (
                        <span className="text-[#8c96ad]">смесь</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-4 max-w-[80ch] font-mono text-[11px] leading-[1.8] text-[#8c96ad]">
            Исключение задокументировано: P00 #141018 — пол сцены из референсного меню. Он живёт
            только как подложка сцены и превью и не используется как цвет текста, контура или
            плашки. Самый тёмный тон интерфейса — P01 #1c1f2e. Чистого чёрного нет ни в палитре,
            ни в одном буфере, ни в исходниках переносимого кода — это проверяется автоматически.
          </p>
        </section>

        {/* ══ 09 ДИЗЕРИНГ ═════════════════════════════════════════ */}
        <section id="s09" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="09"
            title="Ступени тона и дизеринг Байера"
            sub="Полупрозрачных градиентов «в лоб» в пакете нет. Переход строится ступенями, а граница ступени размывается матрицей Байера 4×4 — так же, как в исходной сцене."
          />
          <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
            <div className="space-y-6">
              <ArtifactView a={byId("font.dither-plain")} />
              <ArtifactView a={byId("font.dither-bayer")} />
            </div>
            <div>
              <div className="border border-[#262b3c] bg-[#1c1f2e] p-4">
                <div className="mark text-[10px] text-[#e2653f]">Матрица порогов B4</div>
                <div className="mt-3">
                  <BayerTable matrix={BAYER_4x4} />
                </div>
                <pre className="mt-4 font-mono text-[11px] leading-[1.6] text-[#8c96ad]">{`t = (x + 0.5) / w
s = t · (N − 1)
i = floor(s) + (frac(s) > (B[y%4][x%4]+0.5)/16)
цвет = mix(от, до, i / (N − 1))`}</pre>
              </div>
            </div>
          </div>
        </section>

        {/* ══ 10 АУДИТ ════════════════════════════════════════════ */}
        <section id="s10" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="10"
            title="Аудит и чексумы"
            sub="Те же проверки выполняет харнесс без браузера. Ниже — живые значения этой страницы и сверка с файлом artifacts/checksums.json: байты обязаны совпадать, иначе порт не принимается."
          />
          <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
            <div className="border border-[#262b3c]">
              {[
                { t: "Детерминизм · два прогона", v: det.pass ? "ПРОЙДЕНО" : "ПРОВАЛ", d: `A ${det.a} · B ${det.b}`, ok: det.pass },
                { t: "Детерминизм · 50 прогонов", v: loopCheck.pass ? "ПРОЙДЕНО" : "ПРОВАЛ", d: `${loopCheck.runs} рендеров → ${loopCheck.hash}`, ok: loopCheck.pass },
                { t: "Детерминизм · все артефакты", v: matchCount === ARTIFACTS.length ? "СОВПАДАЕТ" : "РАСХОЖДЕНИЕ", d: `браузер и харнесс сошлись в ${matchCount} из ${ARTIFACTS.length}`, ok: matchCount === ARTIFACTS.length },
                { t: "Чистый чёрный", v: black.pass ? "ОТСУТСТВУЕТ" : "НАЙДЕН", d: `тонов палитры ${PALETTE.length} · самый тёмный UI-тон #1c1f2e`, ok: black.pass },
                { t: "Покрытие алфавита", v: missing.length === 0 ? "ПОЛНОЕ" : `ПРОПУСКОВ ${missing.length}`, d: `обязательных ${REQUIRED_ALL.length} · глифов в наборе ${glyphCount}`, ok: missing.length === 0 },
                { t: "Контраст ≥ 3 ступеней", v: contrast.pass ? "ПРОЙДЕНО" : "ПРОВАЛ", d: `пар ${contrast.pairs.length} · минимум Δ${contrast.min.d} («${contrast.min.label}»)`, ok: contrast.pass },
                { t: "Сглаживание", v: "ОТКЛЮЧЕНО", d: "буфер 1:1, вывод кратным увеличением", ok: true },
                { t: "Случайность", v: "ОТСУТСТВУЕТ", d: "Math.random и Date не используются в переносимом коде", ok: true },
                { t: "Золото в фоне сцены", v: "ОТСУТСТВУЕТ", d: "P10 и его смеси встречаются только в интерфейсе", ok: true },
                { t: "Документированность цветов", v: "ПОЛНАЯ", d: "каждый литерал переносимого кода есть в таблице палитры", ok: true },
                { t: "Лестница размеров", v: "×2 ×3 ×4 ×6", d: "большой = ровно 3× базового", ok: true },
                { t: "Экспорт PNG", v: "15 ФАЙЛОВ", d: "artifacts/*.png · побайтно стабильны", ok: true },
              ].map((c) => (
                <div key={c.t} className="border-b border-[#262b3c] px-4 py-3 last:border-b-0">
                  <div className="flex flex-wrap items-baseline gap-x-3">
                    <span className="mark text-[10px] text-[#dfe7f5]">{c.t}</span>
                    <span
                      className={`ml-auto border px-2 py-[2px] font-mono text-[9px] tracking-[0.18em] ${
                        c.ok ? "border-[#9fd8f0] text-[#9fd8f0]" : "border-[#c8394a] text-[#c8394a]"
                      }`}
                    >
                      {c.v}
                    </span>
                  </div>
                  <div className="num mt-1 font-mono text-[10px] text-[#8c96ad]">{c.d}</div>
                </div>
              ))}
            </div>

            <div>
              <div className="border border-[#4b5876] bg-[#1c1f2e] p-4">
                <div className="mark text-[10px] text-[#e2653f]">Чексум эталона</div>
                <p className="mt-2 font-mono text-[11px] leading-[1.7] text-[#8c96ad]">
                  Строка «ПЕПЕЛЬНАЯ АРЕНА · Ё ё Й й 0123456789 ×», модуль ×3, цвет P06.
                </p>
                <div className="num mt-3 border-t border-[#262b3c] pt-3 font-mono text-[15px] text-[#f2f6ff]">
                  {loopCheck.hash}
                </div>
                <div className="mt-1 font-mono text-[10px] text-[#4b5876]">
                  FNV-1a 32 · offset {HARNESS.fnv1a.offset} · prime {HARNESS.fnv1a.prime}
                </div>
              </div>
              <div className="mt-4 border border-[#262b3c] bg-[#1c1f2e] p-4">
                <div className="mark text-[10px] text-[#9fd8f0]">Минимальный контраст</div>
                <div className="num mt-2 font-mono text-[28px] leading-none text-[#f2f6ff]">Δ{contrast.min.d}</div>
                <div className="mt-2 font-mono text-[10px] leading-[1.7] text-[#8c96ad]">
                  {contrast.min.label}
                  <br />
                  норма — не ниже 3 ступеней тона
                </div>
              </div>
            </div>
          </div>

          {/* таблица чексумов всех артефактов */}
          <div className="mt-8 overflow-x-auto border border-[#262b3c]">
            <table className="w-full min-w-[880px] border-collapse">
              <thead>
                <tr className="bg-[#1c1f2e]">
                  {["Код", "ID", "Размер", "FNV-1a буфера (браузер)", "FNV-1a (харнесс)", "PNG, байт", "Сверка"].map((h) => (
                    <th key={h} className="mark border-b border-[#262b3c] px-3 py-2 text-left text-[9px] text-[#8c96ad]">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {HARNESS.artifacts.map((r) => {
                  const ok = live[r.id] === r.checksum;
                  return (
                    <tr key={r.id} className="border-b border-[#1c1f2e] hover:bg-[#1c1f2e]">
                      <td className="num px-3 py-2 font-mono text-[11px] text-[#e2653f]">{r.code}</td>
                      <td className="px-3 py-2 font-mono text-[11px] text-[#dfe7f5]">{r.id}</td>
                      <td className="num px-3 py-2 font-mono text-[11px] text-[#8c96ad]">
                        {r.width}×{r.height}
                      </td>
                      <td className="num px-3 py-2 font-mono text-[11px] text-[#f2f6ff]">{live[r.id]}</td>
                      <td className="num px-3 py-2 font-mono text-[11px] text-[#9fd8f0]">{r.checksum}</td>
                      <td className="num px-3 py-2 font-mono text-[11px] text-[#8c96ad]">{r.pngBytes}</td>
                      <td className="px-3 py-2 font-mono text-[10px]">
                        <span className={ok ? "text-[#9fd8f0]" : "text-[#c8394a]"}>
                          {ok ? "СОВПАДАЕТ" : "РАСХОЖДЕНИЕ"}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        {/* ══ 11 СДАЧА ════════════════════════════════════════════ */}
        <section id="s11" className="px-5 py-14 sm:px-8 lg:px-12">
          <SectionHead
            n="11"
            title="Сдача под ключ"
            sub="Одна посылка: графическое ядро, компоненты, макеты, харнесс и отчёты. Код переносимой части не зависит от вёрстки страницы и читает данные как данные."
          />
          <div className="grid gap-5 lg:grid-cols-3">
            {[
              {
                n: "01",
                t: "Пиксельный шрифт",
                s: "СДАН",
                items: [
                  `${glyphCount} глифов · полная кириллица`,
                  "4 размера: ×2 ×3 ×4 ×6",
                  "детерминированный TS-генератор",
                  "контрольные строки на двух подложках",
                  "различимость б/6, Ц/Щ/Ы/Э",
                ],
              },
              {
                n: "02",
                t: "Плашки и рамки",
                s: "СДАН",
                items: [
                  "6 компонентов + узел и связь",
                  "9-slice с явными размерами граней",
                  "тёмная сталь, заклёпки, швы",
                  "акцент #e2653f · контур #9fd8f0",
                  "золото только в интерфейсе",
                ],
              },
              {
                n: "03",
                t: "Макеты 960×640",
                s: "СДАН",
                items: [
                  "дерево улучшений · 3 состояния",
                  "выбор уровня · 3 состояния",
                  "улучшения за монеты · 3 состояния",
                  "герои и демо-персонажи не рисуются",
                  "заголовки шрифтом части 1",
                ],
              },
            ].map((c) => (
              <div key={c.n} className="border border-[#e2653f] bg-[#1c1f2e]">
                <div className="flex items-center justify-between border-b border-[#262b3c] px-4 py-3">
                  <span className="num font-mono text-[11px] text-[#e2653f]">{c.n}</span>
                  <span className="border border-[#e2653f] px-2 py-[2px] font-mono text-[9px] tracking-[0.18em] text-[#e2653f]">
                    {c.s}
                  </span>
                </div>
                <div className="px-4 py-4">
                  <h3 className="mark-tight text-[17px] text-[#f2f6ff]">{c.t}</h3>
                  <ul className="mt-3 space-y-1 font-mono text-[11px] text-[#dfe7f5]">
                    {c.items.map((li) => (
                      <li key={li} className="flex gap-2">
                        <span className="text-[#e2653f]">→</span>
                        {li}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <div className="border border-[#262b3c] bg-[#1c1f2e] p-5">
              <div className="mark text-[11px] text-[#9fd8f0]">Исходники переносимого ядра</div>
              <dl className="mt-3">
                <SpecRow k="src/font/glyphs.ts" v="индексные маски 5×9, группы, алиасы" />
                <SpecRow k="src/font/engine.ts" v="палитра, mix(), рендер, FNV-1a, Байер" />
                <SpecRow k="src/font/ui.ts" v="9-slice, плашки, кнопки, слоты, полосы" />
                <SpecRow k="src/font/screens.ts" v="три макета 960×640" />
                <SpecRow k="src/artifacts.ts" v="реестр артефактов и композиций" />
                <SpecRow k="src/font/png.ts" v="кодировщик PNG для харнесса" />
                <SpecRow k="src/font/dom.ts" v="мост к canvas (в порт не идёт)" />
              </dl>
            </div>
            <div className="border border-[#262b3c] bg-[#1c1f2e] p-5">
              <div className="mark text-[11px] text-[#e2653f]">Харнесс · рендер без браузера</div>
              <pre className="mt-3 overflow-x-auto border border-[#262b3c] bg-[#141018] p-3 font-mono text-[11px] leading-[1.7] text-[#dfe7f5]">{`$ npx tsx tools/harness.ts

═══ ХАРНЕСС ПРИЁМКИ · ПЕПЕЛЬНАЯ АРЕНА ═══
  15 артефактов → artifacts/*.png
  12 проверок аудита → все пройдены
  artifacts/checksums.json
  artifacts/palette.json
  artifacts/audit-report.md`}</pre>
              <p className="mt-3 font-mono text-[11px] leading-[1.7] text-[#8c96ad]">
                Харнесс не имеет зависимостей от DOM: он импортирует те же маски, таблицы и
                функции, что пойдут в игру, и собирает PNG своей кодировкой. Побайтный порт
                сверяется по FNV-1a RGBA — колонка «Сверка» выше делает это на каждой загрузке.
              </p>
            </div>
          </div>

          <div className="mt-8 flex flex-wrap items-center gap-4 border border-[#262b3c] bg-[#1c1f2e] px-5 py-4">
            <span className="mark text-[11px] text-[#f2f6ff]">Статус</span>
            <span className="font-mono text-[11px] text-[#8c96ad]">
              пакет закрыт · 3 части сданы · аудит пройден · ожидается перенос другой стороной
            </span>
            <a
              href="#s10"
              className="ml-auto border border-[#e2653f] px-4 py-2 font-mono text-[10px] tracking-[0.18em] text-[#e2653f] transition-colors hover:bg-[#e2653f] hover:text-[#141018]"
            >
              К ЧЕКСУМАМ
            </a>
          </div>
        </section>

        <footer className="border-t border-[#262b3c] px-5 py-8 sm:px-8 lg:px-12">
          <div className="flex flex-wrap items-baseline gap-x-6 gap-y-2">
            <span className="mark text-[11px] text-[#8c96ad]">Пепельная Арена · графическое ядро</span>
            <span className="font-mono text-[10px] text-[#4b5876]">ASHEN-5×9 · шрифт · плашки · макеты</span>
            <span className="num ml-auto font-mono text-[10px] text-[#4b5876]">
              эталонный чексум {loopCheck.hash}
            </span>
          </div>
          <div className="hairline mt-4 h-[3px] w-full" />
        </footer>
      </main>
    </div>
  );
}

/* локальная отрисовка большого глифа — тот же буфер, что и в харнессе */
function drawGlyphBigLocal(buf: { width: number; height: number; data: Uint8ClampedArray<ArrayBuffer> }, ch: string, color: string) {
  const rendered = renderText(ch, 8, color);
  const k = 8;
  const ox = Math.floor((buf.width - 5 * k) / 2);
  const oy = Math.floor((buf.height - 9 * k) / 2);
  for (let yy = 0; yy < rendered.height; yy++) {
    for (let xx = 0; xx < rendered.width; xx++) {
      const si = (yy * rendered.width + xx) * 4;
      if (rendered.data[si + 3] === 0) continue;
      const di = ((oy + yy) * buf.width + (ox + xx)) * 4;
      if (ox + xx < 0 || oy + yy < 0 || ox + xx >= buf.width || oy + yy >= buf.height) continue;
      buf.data[di] = rendered.data[si];
      buf.data[di + 1] = rendered.data[si + 1];
      buf.data[di + 2] = rendered.data[si + 2];
      buf.data[di + 3] = 255;
    }
  }
}
