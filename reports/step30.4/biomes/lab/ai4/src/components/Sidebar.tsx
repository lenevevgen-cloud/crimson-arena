import { useMemo, useState } from "react";
import { labUrl, TYPE_SHORT, type LayoutJson, type MetricsJson, type Placement } from "../lab/data";

export type TabId = "objects" | "layout" | "metrics" | "downloads";

interface SidebarProps {
  layout: LayoutJson;
  metrics: MetricsJson | null;
  tab: TabId;
  setTab: (t: TabId) => void;
  selectedId: string | null;
  onLocate: (id: string) => void;
}

function DownloadLink({ file, name, className, children, title }: { file: string; name?: string; className?: string; children: React.ReactNode; title?: string }) {
  return (
    <a href={labUrl(file)} download={name || file.split("/").pop()} className={className} title={title}>
      {children}
    </a>
  );
}

const I = {
  grid: <path d="M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z" />,
  list: <path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />,
  gauge: <path d="M12 14l4-4 M3 12a9 9 0 1118 0 M12 14a2 2 0 100-4 2 2 0 000 4z" />,
  down: <path d="M12 3v12m0 0l-4-4m4 4l4-4 M4 21h16" />,
  cross: <path d="M12 3v18M3 12h18 M12 8a4 4 0 100 8 4 4 0 000-8z" />,
  img: <path d="M4 5h16v14H4z M8 15l3-3 3 3 2-2 4 4" />,
  sil: <path d="M12 3l7 4v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V7z" />,
  check: <path d="M20 6L9 17l-5-5" />,
  x: <path d="M18 6L6 18M6 6l12 12" />,
  zip: <path d="M21 8v13H3V8 M1 3h22v5H1z M10 12h4" />,
};

function TabIcon({ name, size = 15 }: { name: keyof typeof I; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{I[name]}</svg>
  );
}

export default function Sidebar({ layout, metrics, tab, setTab, selectedId, onLocate }: SidebarProps) {
  const tabs: { id: TabId; label: string; icon: keyof typeof I }[] = [
    { id: "objects", label: `Объекты · ${layout.sprites.length}`, icon: "grid" },
    { id: "layout", label: "Раскладка", icon: "list" },
    { id: "metrics", label: "Метрики", icon: "gauge" },
    { id: "downloads", label: "Скачать", icon: "down" },
  ];
  return (
    <aside className="card-panel flex min-w-0 flex-col p-3 sm:p-4 xl:sticky xl:top-[76px]">
      <div className="mb-3 grid grid-cols-4 gap-1 rounded-xl bg-black/30 p-1">
        {tabs.map((t) => (
          <button key={t.id} className="tab-btn" data-active={tab === t.id} onClick={() => setTab(t.id)}>
            <TabIcon name={t.icon} />
            <span className="hidden 2xl:inline">{t.label}</span>
            <span className="2xl:hidden">{t.label.split(" ")[0]}</span>
          </button>
        ))}
      </div>
      <div className="min-h-0 xl:max-h-[calc(100vh-150px)] xl:overflow-y-auto xl:pr-1.5">
        {tab === "objects" && <Gallery layout={layout} metrics={metrics} selectedId={selectedId} onLocate={onLocate} />}
        {tab === "layout" && <LayoutTab layout={layout} onLocate={onLocate} selectedId={selectedId} />}
        {tab === "metrics" && <MetricsTab metrics={metrics} />}
        {tab === "downloads" && <DownloadsTab metrics={metrics} />}
      </div>
    </aside>
  );
}

/* ---------------- Gallery ---------------- */
function Gallery({ layout, metrics, selectedId, onLocate }: { layout: LayoutJson; metrics: MetricsJson | null; selectedId: string | null; onLocate: (id: string) => void }) {
  const [type, setType] = useState<number>(0);
  const types = useMemo(() => Array.from(new Set(layout.sprites.map((s) => s.type))).sort((a, b) => a - b), [layout]);
  const items = useMemo(() => layout.sprites.filter((s) => type === 0 || s.type === type), [layout, type]);
  const aiCount = metrics?.spriteSource?.aiCutSlots ?? layout.sprites.filter((s) => (s as { source?: string }).source === "ai-cut").length;
  const waiting = metrics?.spriteSource?.waitingSheets ?? [];

  return (
    <div className="fade-up">
      <div className="mb-3 rounded-xl border border-chem-400/25 bg-chem-600/10 p-2.5 text-[11px] leading-relaxed text-parch/85">
        <span className="font-bold text-chem-300">Источник спрайтов:</span> {aiCount}/24 слотов — AI-вырезка с листов{" "}
        <span className="font-mono2 text-chem-300">assets-src/sprites-src/s01–s09.png</span> (фон #FF00FF, ключ → эрозия 1 px → blur альфы, 0 strict-маджента).
        {waiting.length > 0 && (
          <>
            {" "}Авторские листы <span className="font-mono2 text-amber-400">{waiting.join(", ")}</span> ожидаются: виды 10–12 (кадка/лампа/механизмы) временно используют предыдущие procedural-спрайты с меткой <span className="font-bold text-amber-400">CODE</span> в контакт-листе. Положите файлы по контракту и перезапустите <span className="font-mono2">node scripts/build-lab.mjs</span>.
          </>
        )}
      </div>
      <div className="mb-3 flex gap-1.5 overflow-x-auto pb-1">
        <button className="chip shrink-0 cursor-pointer" data-active={type === 0}
          style={type === 0 ? { background: "rgba(63,174,120,0.2)", borderColor: "rgba(111,206,156,0.45)", color: "#dff5e8" } : undefined}
          onClick={() => setType(0)}>Все 12</button>
        {types.map((t) => (
          <button key={t} className="chip shrink-0 cursor-pointer"
            style={type === t ? { background: "rgba(63,174,120,0.2)", borderColor: "rgba(111,206,156,0.45)", color: "#dff5e8" } : undefined}
            onClick={() => setType(t)} title={TYPE_SHORT[t]}>
            {t}. {TYPE_SHORT[t]}
          </button>
        ))}
      </div>
      <div className="grid grid-cols-2 gap-2.5">
        {items.map((e: Placement) => {
          const active = selectedId === e.id;
          return (
            <div key={e.id} className="group flex flex-col overflow-hidden rounded-xl border bg-lab-850/80 transition-all"
              style={{ borderColor: active ? "rgba(159,230,189,0.65)" : "rgba(255,255,255,0.08)", boxShadow: active ? "0 0 0 1px rgba(159,230,189,0.4), 0 10px 26px -14px rgba(63,174,120,0.7)" : undefined }}>
              <button className="tile-checker relative flex h-[104px] items-center justify-center overflow-hidden" onClick={() => onLocate(e.id)} title="Показать на сцене">
                <img src={labUrl(e.file)} alt={e.name} loading="lazy" className="max-h-[92px] max-w-[92%] object-contain transition-transform duration-200 group-hover:scale-[1.05]" />
                <span className="absolute left-1.5 top-1.5 rounded bg-black/55 px-1.5 py-0.5 font-mono2 text-[10px] font-semibold text-chem-300">{e.id}</span>
                <span className="absolute right-1.5 top-1.5 rounded bg-black/55 px-1.5 py-0.5 text-[9.5px] font-bold uppercase tracking-wider text-parch-dim">{e.variant === "a" ? "A" : "Б"}</span>
              </button>
              <div className="flex flex-1 flex-col gap-1.5 p-2">
                <div className="text-[11px] font-semibold leading-snug text-parch/95">{e.name}</div>
                <div className="font-mono2 text-[10px] text-parch-dim">{e.w}×{e.h} px · t{e.type}</div>
                <div className="mt-auto flex items-center gap-1 pt-0.5">
                  <button onClick={() => onLocate(e.id)} className="inline-flex h-7 flex-1 items-center justify-center gap-1 rounded-md border border-chem-500/30 bg-chem-600/15 text-[10.5px] font-bold text-chem-300 transition hover:bg-chem-600/30" title="На сцене">
                    <TabIcon name="cross" size={12} /> Сцена
                  </button>
                  <DownloadLink file={e.file} name={`${e.id}-${e.slug}.png`} className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-white/10 bg-white/5 text-parch transition hover:border-chem-400/40 hover:text-chem-300" title="Скачать спрайт PNG">
                    <TabIcon name="img" size={13} />
                  </DownloadLink>
                  <DownloadLink file={e.silhouette} name={`${e.id}-${e.slug}-silhouette.png`} className="inline-flex h-7 w-7 items-center justify-center rounded-md border border-white/10 bg-white/5 text-parch transition hover:border-chem-400/40 hover:text-chem-300" title="Скачать силуэт PNG (lossless)">
                    <TabIcon name="sil" size={13} />
                  </DownloadLink>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ---------------- Layout ---------------- */
function LayoutTab({ layout, onLocate, selectedId }: { layout: LayoutJson; onLocate: (id: string) => void; selectedId: string | null }) {
  const byId = new Map(layout.sprites.map((s) => [s.id, s]));
  return (
    <div className="fade-up space-y-4">
      <div>
        <h3 className="mb-2 font-display text-lg font-semibold text-parch">Кластеры раскладки · 9 групп</h3>
        <div className="space-y-2">
          {layout.groups.map((g) => (
            <div key={g.id} className="rounded-xl border border-white/8 bg-lab-850/70 p-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="text-[12.5px] font-bold text-chem-300">{g.title}</div>
                <button onClick={() => onLocate(g.items[0])} className="btn-ghost !px-2 !py-1 text-[10.5px]">Показать</button>
              </div>
              <div className="mt-1.5 flex flex-wrap gap-1">
                {g.items.map((id) => {
                  const e = byId.get(id);
                  return (
                    <button key={id} onClick={() => onLocate(id)}
                      className="rounded-md border px-1.5 py-0.5 font-mono2 text-[10px] transition"
                      style={{
                        borderColor: selectedId === id ? "rgba(159,230,189,0.6)" : "rgba(255,255,255,0.1)",
                        background: selectedId === id ? "rgba(63,174,120,0.22)" : "rgba(255,255,255,0.04)",
                        color: selectedId === id ? "#dff5e8" : "#b9b6a2",
                      }}
                      title={e?.name}>{id}</button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </div>
      <div>
        <h3 className="mb-2 font-display text-lg font-semibold text-parch">Координаты placements.json</h3>
        <div className="overflow-hidden rounded-xl border border-white/10">
          <table className="w-full border-collapse text-[11px]">
            <thead className="bg-black/40 text-left text-[10px] uppercase tracking-wider text-parch-dim">
              <tr>
                <th className="px-2 py-1.5">ID</th><th className="px-2 py-1.5">x</th><th className="px-2 py-1.5">y</th><th className="px-2 py-1.5">w×h</th><th className="px-2 py-1.5">гр.</th>
              </tr>
            </thead>
            <tbody className="font-mono2">
              {layout.sprites.map((e) => (
                <tr key={e.id} onClick={() => onLocate(e.id)} className="cursor-pointer border-t border-white/5 transition hover:bg-chem-600/10"
                  style={{ background: selectedId === e.id ? "rgba(63,174,120,0.14)" : undefined }}>
                  <td className="px-2 py-1.5 font-bold text-chem-300">{e.id}</td>
                  <td className="px-2 py-1.5 text-parch/85">{e.x}</td>
                  <td className="px-2 py-1.5 text-parch/85">{e.y}</td>
                  <td className="px-2 py-1.5 text-parch/85">{e.w}×{e.h}</td>
                  <td className="px-2 py-1.5 text-parch-dim">{e.group}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-2 text-[11px] leading-relaxed text-parch-dim">
          Холст {layout.canvas.width}×{layout.canvas.height}; стена — коллизия по периметру ({layout.wall.band} px),
          центральные {layout.centerFree.areaPct.toFixed(1)}% ({layout.centerFree.w}×{layout.centerFree.h}) свободны.
        </p>
      </div>
    </div>
  );
}

/* ---------------- Metrics ---------------- */
function MetricsTab({ metrics }: { metrics: MetricsJson | null }) {
  if (!metrics) return <div className="py-10 text-center text-sm text-parch-dim">Метрики собираются…</div>;
  const m = metrics;
  const cards = [
    { label: "Заполнение центра 28%", value: `${m.centerFree.centerFillPct ?? 0}%`, sub: "предметы в центральной зоне", ok: (m.centerFree.centerFillPct ?? 0) === 0 },
    { label: "Оранжевый цвет", value: `${m.orange.pct}%`, sub: `${m.orange.pixels} px · лимит < ${m.orange.limitPct}%`, ok: m.orange.pass },
    { label: "Разброс тона", value: `${m.toneSpread.spread}`, sub: `p95−p05 · std ${m.toneSpread.lumaStd}`, ok: true },
    { label: "Спрайты", value: `${m.sprites.total}`, sub: `${m.sprites.types} видов × ${m.sprites.variantsPerType} варианта`, ok: m.sprites.total === 24 },
  ];
  return (
    <div className="fade-up space-y-4">
      <div className="grid grid-cols-2 gap-2.5">
        {cards.map((c) => (
          <div key={c.label} className="rounded-xl border border-white/10 bg-lab-850/70 p-3">
            <div className="text-[10.5px] font-semibold uppercase tracking-wider text-parch-dim">{c.label}</div>
            <div className="mt-1 flex items-baseline gap-1.5">
              <span className="font-mono2 text-2xl font-bold" style={{ color: c.ok ? "#9fe6bd" : "#e8a54e" }}>{c.value}</span>
            </div>
            <div className="mt-0.5 text-[10.5px] leading-snug text-parch-dim">{c.sub}</div>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-white/10 bg-lab-850/70 p-3">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-[12px] font-bold text-parch">Тональный диапазон арены</span>
          <span className="font-mono2 text-[11px] text-chem-300">mean {m.toneSpread.lumaMean}</span>
        </div>
        <div className="relative h-2.5 overflow-hidden rounded-full" style={{ background: "linear-gradient(90deg,#14120e,#3a372e 30%,#6b675a 62%,#b3ad9c)" }}>
          <div className="absolute top-1/2 h-4 w-1 -translate-y-1/2 rounded bg-chem-300" style={{ left: `${(m.toneSpread.p05 / 255) * 100}%` }} title={`p05 ${m.toneSpread.p05}`} />
          <div className="absolute top-1/2 h-4 w-1 -translate-y-1/2 rounded bg-amber-400" style={{ left: `${(m.toneSpread.p95 / 255) * 100}%` }} title={`p95 ${m.toneSpread.p95}`} />
        </div>
        <div className="mt-1.5 flex justify-between font-mono2 text-[10px] text-parch-dim"><span>p05 {m.toneSpread.p05}</span><span>p95 {m.toneSpread.p95}</span></div>
      </div>

      <div>
        <h3 className="mb-2 font-display text-lg font-semibold text-parch">Проверки после сборки</h3>
        <ul className="space-y-1.5">
          {m.checks.map((c) => (
            <li key={c.id} className="flex items-start gap-2.5 rounded-lg border border-white/8 bg-lab-850/60 px-2.5 py-2">
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full"
                style={{ background: c.pass ? "rgba(63,174,120,0.18)" : "rgba(224,90,70,0.18)", color: c.pass ? "#9fe6bd" : "#f0927f" }}>
                <TabIcon name={c.pass ? "check" : "x"} size={12} />
              </span>
              <div className="min-w-0">
                <div className="text-[12px] font-semibold leading-snug text-parch/95">{c.label}</div>
                {c.value && <div className="mt-0.5 font-mono2 text-[10.5px] text-chem-300/90">{c.value}</div>}
                {c.violations && c.violations.length > 0 && (
                  <div className="mt-0.5 font-mono2 text-[10px] text-red-300/90">{c.violations.join("; ")}</div>
                )}
              </div>
            </li>
          ))}
        </ul>
      </div>
      <p className="text-[10.5px] leading-relaxed text-parch-dim">
        Метрики пересчитываются скриптом <span className="font-mono2 text-parch/80">scripts/build-lab.mjs</span> из собранных PNG:
        доля оранжевого по HSL-порогу огня/ламп, заполнение центра по альфа-слою спрайтов, разброс тона по яркости.
      </p>
    </div>
  );
}

/* ---------------- Downloads ---------------- */
function DownloadsTab({ metrics }: { metrics: MetricsJson | null }) {
  const files: { file: string; name: string; meta: string; primary?: boolean }[] = [
    { file: "arena.png", name: "arena.png", meta: "1280×720 · собранная арена со спрайтами", primary: true },
    { file: "floor.png", name: "floor.png", meta: "1536×864 · широкий фон 16:9 · PNG" },
    { file: "arena-base.png", name: "arena-base.png", meta: "1280×720 · фон-подложка с кропом" },
    { file: "preview-arena-hero.png", name: "preview-arena-hero.png", meta: "1280×720 · превью с героем 68 px" },
    { file: "contact-sheet.png", name: "contact-sheet.png", meta: "1920×~1200 · контакт-лист 24 спрайтов на фоне floor (AI/CODE)" },
    { file: "contact-sheet-ai.png", name: "contact-sheet-ai.png", meta: "контакт-лист 18 AI-вырезок с #FF00FF (9 видов ×2)" },
    { file: "SPRITES-SOURCE.txt", name: "SPRITES-SOURCE.txt", meta: "provenance слотов, аудит мадженты, ожидающие листы s10–s12" },
    { file: "mask.png", name: "mask.png", meta: "1280×720 · маска коллизий (стены)" },
    { file: "hero.png", name: "hero.png", meta: "136×136 · токен героя (показ 68 px)" },
    { file: "layout.json", name: "layout.json", meta: "координаты, размеры, группы" },
    { file: "placements.json", name: "placements.json", meta: "размещения под 1280×720" },
    { file: "metrics.json", name: "metrics.json", meta: "метрики и результаты проверок" },
    { file: "README.txt", name: "README.txt", meta: "состав набора и пересборка" },
  ];
  return (
    <div className="fade-up space-y-3">
      <DownloadLink file="lab-kit.zip" name="lab-kit.zip"
        className="group flex items-center gap-3 rounded-2xl border border-chem-400/30 p-4 transition hover:border-chem-300/60"
        title="ZIP со всем набором">
        <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-gradient-to-b from-chem-400/30 to-chem-600/20 text-chem-300 ring-1 ring-chem-400/30">
          <TabIcon name="zip" size={22} />
        </span>
        <span className="min-w-0">
          <span className="block text-[14px] font-bold text-chem-300 group-hover:text-chem-200">lab-kit.zip — полный набор</span>
          <span className="mt-0.5 block text-[11px] leading-snug text-parch-dim">
            arena.png, floor.png, 24 спрайта и 24 силуэта (lossless PNG), mask.png, превью с героем, layout/placements/metrics JSON
          </span>
        </span>
        <TabIcon name="down" size={18} />
      </DownloadLink>

      <div className="space-y-1.5">
        {files.map((f) => (
          <DownloadLink key={f.file} file={f.file} name={f.name}
            className="flex items-center gap-3 rounded-xl border border-white/8 bg-lab-850/60 px-3 py-2.5 transition hover:border-chem-400/35 hover:bg-lab-800/80">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white/5 text-parch-dim"><TabIcon name={f.name.endsWith(".json") || f.name.endsWith(".txt") ? "list" : "img"} size={15} /></span>
            <span className="min-w-0 flex-1">
              <span className={`block truncate font-mono2 text-[12px] font-bold ${f.primary ? "text-chem-300" : "text-parch/90"}`}>{f.name}</span>
              <span className="block truncate text-[10.5px] text-parch-dim">{f.meta}</span>
            </span>
            <TabIcon name="down" size={15} />
          </DownloadLink>
        ))}
      </div>
      <p className="rounded-lg border border-white/8 bg-black/25 p-2.5 text-[10.5px] leading-relaxed text-parch-dim">
        Все кнопки отдают исходные файлы из <span className="font-mono2 text-parch/80">public/lab</span> как есть:
        арена, фон, спрайты и силуэты хранятся в PNG (image/png, без JPEG и перекодирования).
        {metrics ? ` Сборка от ${new Date(metrics.generatedAt).toLocaleString("ru-RU")}.` : ""}
      </p>
    </div>
  );
}
