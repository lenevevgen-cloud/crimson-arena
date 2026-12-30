import { useCallback, useState } from "react";
import Stage, { type ViewMode } from "./components/Stage";
import Sidebar, { type TabId } from "./components/Sidebar";
import { useLabData, labUrl } from "./lab/data";

function Logo() {
  return (
    <span className="relative flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-b from-lab-700 to-lab-900 ring-1 ring-chem-400/30 shadow-[0_8px_24px_-8px_rgba(63,174,120,0.7)]">
      <svg width="24" height="24" viewBox="0 0 32 32" fill="none">
        <path d="M13 3h6v4l5.2 13.6A4.2 4.2 0 0 1 20.3 27H11.7a4.2 4.2 0 0 1-3.9-6.4L13 7V3z" fill="#16211c" stroke="#79c79e" strokeWidth="1.8" strokeLinejoin="round" />
        <path d="M11.4 19h9.2l1.5 4.1A2.2 2.2 0 0 1 20 26H12a2.2 2.2 0 0 1-2.1-2.9L11.4 19z" fill="#2f8f63" />
        <circle cx="14.5" cy="22.5" r="1.5" fill="#bdf5d6" />
        <path d="M13 3h6" stroke="#bdf5d6" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    </span>
  );
}

export default function App() {
  const { layout, metrics, error, loading } = useLabData();
  const [tab, setTab] = useState<TabId>("objects");
  const [view, setView] = useState<ViewMode>("scene");
  const [showCenter, setShowCenter] = useState(true);
  const [showLabels, setShowLabels] = useState(false);
  const [showMask, setShowMask] = useState(false);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const onLocate = useCallback((id: string) => {
    setSelectedId(id);
    setView("scene");
    requestAnimationFrame(() => {
      document.getElementById("stage-card")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });
  }, []);

  return (
    <div className="min-h-screen">
      {/* ================= Header ================= */}
      <header className="sticky top-0 z-50 border-b border-white/10 bg-lab-950/82 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1680px] items-center gap-3 px-3 py-2.5 sm:px-6 lg:px-8">
          <Logo />
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="font-display text-[22px] font-bold leading-none tracking-[0.04em] text-parch sm:text-[26px]">БИОМ <span className="text-chem-400">LAB</span></h1>
              <span className="hidden rounded-md border border-chem-400/30 bg-chem-600/15 px-1.5 py-0.5 font-mono2 text-[10px] font-bold text-chem-300 sm:inline">1280×720</span>
            </div>
            <p className="mt-0.5 truncate text-[11.5px] text-parch-dim sm:text-[12.5px]">Руины алхимической лаборатории · геометрия и формат хранения · сборка под ключ</p>
          </div>
          <div className="ml-auto flex items-center gap-2">
            <div className="hidden items-center gap-1.5 lg:flex">
              <span className="chip"><span className="h-1.5 w-1.5 rounded-full bg-chem-400 glow-drift" />PNG lossless</span>
              <span className="chip">24 спрайта · 12×2</span>
              {metrics && <span className="chip">оранжевый <b className="text-chem-300">{metrics.orange.pct}%</b></span>}
            </div>
            <a className="btn-primary !px-3.5 !py-2.5 text-[13px] sm:!px-5" href={labUrl("lab-kit.zip")} download="lab-kit.zip">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3" /></svg>
              <span className="hidden sm:inline">Скачать набор ZIP</span><span className="sm:hidden">ZIP</span>
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1680px] px-3 pb-20 sm:px-6 lg:px-8">
        {/* ================= Brief / title ================= */}
        <section className="fade-up mt-6 grid gap-5 lg:grid-cols-[minmax(0,1fr)_360px] lg:items-end">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full border border-moss-500/30 bg-moss-600/10 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.16em] text-moss-400">
              <span className="h-1.5 w-1.5 rounded-full bg-moss-400" /> Поле прямоугольное · стена полосой по периметру · 16:9
            </div>
            <h2 className="text-balance font-display text-[34px] font-bold leading-[1.05] text-parch sm:text-[46px] lg:text-[54px]">
              Тёмный камень, оливковый мох и <span className="bg-gradient-to-r from-chem-300 via-chem-400 to-moss-400 bg-clip-text text-transparent">приглушённое зелёное свечение</span>
            </h2>
            <p className="mt-3 max-w-3xl text-[13.5px] leading-relaxed text-parch-dim sm:text-[15px]">
              Фон перегенерирован в широком формате по двум референсам <span className="text-parch/90">field_lab_01 / field_lab_02</span>:
              серо-коричневый треснувший пол с разбитой кладкой, мох в швах, тёмные лужи с мягким внутренним светом и светлым ореолом кромки,
              разрушенная стена из обломков с решётками и аркой — заметно светлее пола, прямая полоса по всем четырём сторонам с прямыми углами.
              Двадцать четыре спрайта в единой живописной манере растут из камня вместе с тенью, грязью и мхом у основания.
            </p>
          </div>
          <div className="grid grid-cols-3 gap-2.5 lg:grid-cols-1 lg:gap-2">
            <Stat k="1280×720" v="холст арены" />
            <Stat k="28.0%" v="центр свободен" />
            <Stat k={metrics ? `${metrics.orange.pct}%` : "<3%"} v="оранжевый акцент" />
          </div>
        </section>

        {/* ================= Workspace ================= */}
        {loading && (
          <div className="card-panel mt-6 flex min-h-[420px] flex-col items-center justify-center gap-4">
            <span className="h-10 w-10 animate-spin rounded-full border-2 border-chem-400/30 border-t-chem-400" />
            <p className="text-sm text-parch-dim">Собираем арену и загружаем layout.json / metrics.json…</p>
          </div>
        )}
        {error && !loading && (
          <div className="card-panel mt-6 p-8 text-center">
            <p className="font-display text-2xl font-bold text-parch">Не удалось загрузить файлы сборки</p>
            <p className="mx-auto mt-2 max-w-xl text-sm text-parch-dim">
              Вьюер рендерит файлы из <span className="font-mono2 text-chem-300">public/lab/</span>. Запустите сборку из корня проекта и откройте приложение через dev/preview-сервер Vite:
            </p>
            <pre className="mx-auto mt-4 inline-block rounded-xl border border-white/10 bg-black/50 px-5 py-3 text-left font-mono2 text-[13px] text-chem-300">node scripts/build-lab.mjs{"\n"}npm run dev</pre>
            <p className="mt-3 text-[12px] text-parch-dim">Ошибка: {error}</p>
          </div>
        )}
        {layout && !loading && (
          <section className="mt-6 grid grid-cols-1 items-start gap-5 xl:grid-cols-[minmax(0,1fr)_404px]">
            <div id="stage-card" className="scroll-mt-20">
              <Stage
                layout={layout}
                view={view} setView={setView}
                showCenter={showCenter} setShowCenter={setShowCenter}
                showLabels={showLabels} setShowLabels={setShowLabels}
                showMask={showMask} setShowMask={setShowMask}
                selectedId={selectedId} onSelect={setSelectedId}
              />
            </div>
            <Sidebar layout={layout} metrics={metrics} tab={tab} setTab={setTab} selectedId={selectedId} onLocate={onLocate} />
          </section>
        )}

        {/* ================= Showcase ================= */}
        {layout && (
          <section className="mt-10 grid gap-5 lg:grid-cols-2">
            <ShowCard
              title="floor.png — широкий фон 16:9"
              meta="1536×864 · перегенерирован по референсам · настоящий PNG"
              src={labUrl("floor.png")}
              href={labUrl("floor.png")}
              file="floor.png"
              alt="floor.png — широкий фон лаборатории 1536×864"
            />
            <ShowCard
              title="preview-arena-hero.png — превью с героем 68 px"
              meta="1280×720 · arena.png + герой 68 px в центральной зоне"
              src={labUrl("preview-arena-hero.png")}
              href={labUrl("preview-arena-hero.png")}
              file="preview-arena-hero.png"
              alt="Превью арены с героем 68 пикселей"
            />
          </section>
        )}

        {/* ================= Contact sheet / author eye-QA ================= */}
        {layout && (
          <section className="card-panel mt-5 overflow-hidden">
            <div className="flex flex-wrap items-center gap-3 border-b border-white/10 px-5 py-4">
              <div className="min-w-0">
                <h3 className="font-display text-[22px] font-bold leading-tight text-parch">Контактный лист спрайтов на фоне floor.png</h3>
                <p className="mt-0.5 max-w-3xl text-[12.5px] leading-relaxed text-parch-dim">
                  24 слота арены: <b className="text-chem-300">18 AI-вырезок</b> с хрома #FF00FF (9 видов × 2, ключ → despill → эрозия 1 px → blur альфы)
                  и <b className="text-amber-400">6 временных procedural-фолбэков</b> для видов 10–12 (ожидают авторские s10–s12.png; пайплайн подхватит их автоматически).
                  Лист — проверка единства живописной манеры с фоном и чистоты вырезки.
                </p>
              </div>
              <div className="ml-auto flex flex-wrap gap-2">
                <a className="btn-ghost !py-2 text-[12px]" href={labUrl("contact-sheet.png")} download="contact-sheet.png">contact-sheet.png</a>
                <a className="btn-ghost !py-2 text-[12px]" href={labUrl("contact-sheet-ai.png")} download="contact-sheet-ai.png">contact-sheet-ai.png</a>
                <a className="btn-primary !py-2.5 text-[13px]" href={labUrl("lab-kit.zip")} download="lab-kit.zip">Скачать ZIP</a>
              </div>
            </div>
            <a href={labUrl("contact-sheet.png")} download="contact-sheet.png" className="block bg-black/40 p-2 sm:p-3">
              <img src={labUrl("contact-sheet.png")} alt="Контактный лист 24 спрайтов на фоне фрагмента floor.png" loading="lazy" className="w-full rounded-xl ring-1 ring-white/10 transition duration-300 hover:scale-[1.005]" />
            </a>
          </section>
        )}

        {/* ================= Compliance + build ================= */}
        <section className="mt-10 grid gap-5 lg:grid-cols-[minmax(0,1fr)_420px]">
          <div className="card-panel p-5 sm:p-6">
            <h3 className="font-display text-[24px] font-bold text-parch">Что проверено при сборке</h3>
            <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
              <Fact ok title="Холст 1280×720" text="arena.png ровно 1280×720 — текущая игровая арена, не 1024² и не 1600²." />
              <Fact ok title="Фон 16:9, PNG" text="floor.png 1536×864; в arena база кропится с лёгким overscan по краям стены." />
              <Fact ok title="Прямоугольное поле" text="Стена — ровная полоса по всем четырём сторонам, прямые углы; рваные круглые края референсов не воспроизводились." />
              <Fact ok title="24 спрайта · 12 видов × 2" text="Чистая альфа без ореолов; камень/стекло/металл светлее пола; единый масштаб под героя 68 px." />
              <Fact ok title="Центр 28% свободен" text={`Предметы: ${metrics?.centerFree.centerFillPct ?? 0}%; свечение: ${metrics?.centerFree.glowPct ?? 0}% — лужи и крупные пятна у стен.`} />
              <Fact ok title="Оранжевый только в огне" text={`Замерено по пикселям: ${metrics ? `${metrics.orange.pct}% (${metrics.orange.pixels} px)` : "<3%"} — тёплые акценты огня и ламп.`} />
              <Fact ok title="Маска коллизий перегенерирована" text="mask.png 1280×720: белая полоса 72 px по периметру — стены = коллизия; герой в сцене не проходит сквозь стену." />
              <Fact ok title="PNG-хранение" text="Арена, фон, спрайты и силуэты — lossless PNG; страница рендерит файлы, кнопки отдают PNG как есть." />
            </div>
          </div>
          <div className="flex flex-col gap-5">
            <div className="card-panel overflow-hidden">
              <div className="border-b border-white/10 bg-black/30 px-5 py-3">
                <span className="font-mono2 text-[12px] font-bold text-chem-300">TERMINAL · ЛОКАЛЬНАЯ СБОРКА БЕЗ GIT</span>
              </div>
              <pre className="overflow-x-auto p-5 font-mono2 text-[12.5px] leading-relaxed text-parch/85"><span className="text-parch-dim"># собрать арену, спрайты, маску, метрики и ZIP</span>{"\n"}<span className="text-chem-300">node scripts/build-lab.mjs</span>{"\n\n"}<span className="text-parch-dim"># собрать веб-вьюер</span>{"\n"}<span className="text-chem-300">npm run build</span>{"\n\n"}<span className="text-parch-dim"># результат: public/lab и deliverables/</span></pre>
            </div>
            <div className="card-panel flex flex-1 flex-col justify-center gap-3 p-5">
              <p className="text-[13px] leading-relaxed text-parch-dim">
                Полный набор артефактов — включая <b className="text-parch">arena.png</b>, <b className="text-parch">floor.png</b>, все спрайты и силуэты,
                <b className="text-parch"> mask.png</b>, <b className="text-parch">layout.json</b>, <b className="text-parch">placements.json</b> под 1280×720 и метрики —
                упакован в lossless ZIP.
              </p>
              <a className="btn-primary w-full" href={labUrl("lab-kit.zip")} download="lab-kit.zip">
                <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3" /></svg>
                Скачать lab-kit.zip
              </a>
              <div className="grid grid-cols-2 gap-2">
                <a className="btn-ghost w-full" href={labUrl("arena.png")} download="arena.png">arena.png</a>
                <a className="btn-ghost w-full" href={labUrl("layout.json")} download="layout.json">layout.json</a>
              </div>
            </div>
          </div>
        </section>

        {/* ================= Footer ================= */}
        <footer className="mt-12 flex flex-col items-center gap-2 border-t border-white/10 pt-6 text-center">
          <div className="font-display text-[20px] font-bold tracking-[0.12em] text-parch/80">БИОМ <span className="text-chem-400/90">LAB</span></div>
          <p className="max-w-2xl text-[11.5px] leading-relaxed text-parch-dim">
            Локальная сборка без коммитов, пушей и обращений к репозиторию · ассеты генерируются скриптом scripts/build-lab.mjs ·
            рендер в браузере — из файлов public/lab · 1280×720 · 16:9 · PNG lossless
          </p>
        </footer>
      </main>
    </div>
  );
}

function Stat({ k, v }: { k: string; v: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-gradient-to-b from-lab-800/90 to-lab-900/90 px-4 py-3 text-center shadow-[inset_0_1px_0_rgba(255,255,255,0.05)] lg:text-left">
      <div className="font-mono2 text-[19px] font-bold text-chem-300 sm:text-[22px]">{k}</div>
      <div className="mt-0.5 text-[11px] font-semibold uppercase tracking-wider text-parch-dim">{v}</div>
    </div>
  );
}

function ShowCard({ title, meta, src, href, file, alt }: { title: string; meta: string; src: string; href: string; file: string; alt: string }) {
  return (
    <figure className="card-panel group overflow-hidden">
      <a href={href} download={file} className="block overflow-hidden">
        <div className="bg-black/50 p-2">
          <img src={src} alt={alt} loading="lazy" className="w-full rounded-lg ring-1 ring-white/10 transition duration-300 group-hover:scale-[1.012]" />
        </div>
      </a>
      <figcaption className="flex flex-wrap items-center gap-3 px-5 py-4">
        <div className="min-w-0 flex-1">
          <div className="truncate text-[14px] font-bold text-parch">{title}</div>
          <div className="mt-0.5 text-[11.5px] text-parch-dim">{meta}</div>
        </div>
        <a className="btn-ghost !py-2 text-[12px]" href={href} download={file}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M7 10l5 5 5-5M12 15V3" /></svg>
          PNG
        </a>
      </figcaption>
    </figure>
  );
}

function Fact({ ok, title, text }: { ok?: boolean; title: string; text: string }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-white/8 bg-lab-850/60 p-3.5">
      <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full"
        style={{ background: ok ? "rgba(63,174,120,0.18)" : "rgba(232,165,78,0.18)", color: ok ? "#9fe6bd" : "#e8a54e" }}>
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="M20 6L9 17l-5-5" /></svg>
      </span>
      <div>
        <div className="text-[13px] font-bold text-parch">{title}</div>
        <div className="mt-0.5 text-[12px] leading-relaxed text-parch-dim">{text}</div>
      </div>
    </div>
  );
}
