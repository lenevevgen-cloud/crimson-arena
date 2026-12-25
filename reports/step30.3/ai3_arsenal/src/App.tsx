import { useState } from 'react';
import { Crosshair, Grid2X2, Map, FileCode2, Package, Download, Info } from 'lucide-react';
import { ClassId } from './art/characters';
import { ArsenalTab } from './components/ArsenalTab';
import { SpriteCanvas } from './components/SpriteCanvas';
import { CLASS_IDS } from './art/characters';
import { SilhouetteTab } from './components/SilhouetteTab';
import { BackgroundTab } from './components/BackgroundTab';
import { PromptsTab } from './components/PromptsTab';
import { allPromptsMarkdown } from './art/prompts';
import { buildFullZip, downloadText } from './utils/export';

type TabId = 'arsenal' | 'silhouettes' | 'background' | 'prompts';

export default function App() {
  const [tab, setTab] = useState<TabId>('arsenal');
  const [selectedId, setSelectedId] = useState<ClassId>('vanguard');
  const [zipBusy, setZipBusy] = useState(false);
  const [zipPct, setZipPct] = useState(0);
  const [zipStage, setZipStage] = useState('');
  const [toast, setToast] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 4500);
  };

  const handleDownloadZip = async () => {
    if (zipBusy) return;
    setZipBusy(true);
    setZipPct(0);
    try {
      await buildFullZip((pct, stage) => {
        setZipPct(pct);
        setZipStage(stage);
      });
      showToast('Готово! Архив ashfall_arena_pixel_art_pack.zip скачан.');
    } catch (e) {
      console.error(e);
      showToast('Не удалось собрать ZIP в этом окружении — скачайте PNG по отдельности.');
    } finally {
      setZipBusy(false);
    }
  };

  const tabs: { id: TabId; label: string; icon: React.ReactNode; badge?: string }[] = [
    { id: 'arsenal', label: 'Арсенал спрайтов', icon: <Crosshair size={15} />, badge: '64 · 192' },
    { id: 'silhouettes', label: 'Силуэты 30px', icon: <Grid2X2 size={15} /> },
    { id: 'background', label: 'Фон меню 960×640', icon: <Map size={15} />, badge: '3/4' },
    { id: 'prompts', label: 'Промпты и ZIP', icon: <FileCode2 size={15} />, badge: '17 промптов' },
  ];

  return (
    <div className="arena-bg-glow min-h-screen">
      {/* Sticky header */}
      <header className="sticky top-0 z-40 border-b border-[#2a2432] bg-[#141018]/92 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1560px] flex-wrap items-center justify-between gap-3 px-4 py-3 lg:px-6">
          <div className="flex items-center gap-3">
            <svg width="38" height="38" viewBox="0 0 16 16" className="pixelated rounded bg-[#1c1f2e] p-1" shapeRendering="crispEdges">
              <rect x="3" y="1" width="10" height="2" fill="#6b7fb0" />
              <rect x="2" y="3" width="12" height="4" fill="#4a5b8c" />
              <rect x="4" y="4" width="8" height="2" fill="#9fd8f0" />
              <rect x="3" y="7" width="10" height="5" fill="#4a5b8c" />
              <rect x="5" y="8" width="6" height="2" fill="#e2653f" />
              <rect x="5" y="12" width="6" height="2" fill="#f2a25c" />
            </svg>
            <div>
              <div className="font-display text-base font-extrabold tracking-tight text-[#f4effa] sm:text-lg">
                ПЕПЕЛЬНАЯ АРЕНА
              </div>
              <div className="font-mono text-[10px] uppercase tracking-widest text-[#9fd8f0]">
                Sprite &amp; Menu Asset Foundry // Twin-Stick Sci-Fi
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="hidden items-center gap-3 rounded-md border border-[#2a2432] bg-[#1c1f2e]/70 px-3 py-1.5 font-mono text-[10px] text-[#c8d3f5] xl:flex">
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-[#9fd8f0]" /> α ∈ {'{0,255}'}
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-[#f2a25c]" /> 0 px #000000
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-[#d4a437]" /> контур 1px #1c1f2e
              </span>
            </div>
            <button
              onClick={() => downloadText(allPromptsMarkdown(), 'prompts_all_filled.md')}
              className="btn-ghost flex items-center gap-1.5 rounded-md px-3 py-2 text-xs font-semibold"
            >
              <Download size={14} /> Промпты .md
            </button>
            <button
              onClick={handleDownloadZip}
              disabled={zipBusy}
              className="btn-primary flex items-center gap-2 rounded-md px-4 py-2 text-xs sm:text-sm"
            >
              <Package size={16} />
              {zipBusy ? `${Math.round(zipPct)}%` : 'Скачать весь пак ZIP'}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1560px] space-y-5 px-4 pb-16 pt-5 lg:px-6">
        {/* Compact hero */}
        <section className="panel relative overflow-hidden rounded-lg px-5 py-4">
          <div className="pointer-events-none absolute inset-y-0 right-0 hidden w-1/3 items-center justify-end pr-6 lg:flex">
            <div className="flex items-end gap-3 rounded-md border border-[#2a2432] bg-[#141018] px-4 py-2 shadow-lg">
              {CLASS_IDS.map((id, i) => (
                <SpriteCanvas key={id} classId={id} premium={i === 3} size={i === 3 ? 52 : 46} bgMode="floor" />
              ))}
            </div>
          </div>

          <div className="relative max-w-4xl">
            <div className="flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-widest">
              <span className="rounded bg-[#e2653f]/15 px-2 py-0.5 text-[#f2a25c]">Пол арены #141018</span>
              <span className="rounded bg-[#9fd8f0]/10 px-2 py-0.5 text-[#9fd8f0]">64×64 бой · 64×64 премиум</span>
              <span className="rounded bg-[#6b7fb0]/15 px-2 py-0.5 text-[#b8c7f0]">192×192 портреты</span>
              <span className="rounded bg-[#2a2432] px-2 py-0.5 text-[#d6d0e2]">960×640 фон меню</span>
            </div>
            <h1 className="mt-2 font-display text-xl font-bold leading-tight text-[#f4effa] sm:text-2xl">
              Пиксель-арт спрайты классов, премиум-скины, портреты и фон меню — готовые к игре
            </h1>
            <p className="mt-1.5 flex items-start gap-2 text-xs leading-relaxed text-[#a9a2ba] sm:text-sm">
              <Info size={15} className="mt-0.5 shrink-0 text-[#9fd8f0]" />
              <span>
                В репозитории не было готовых игровых классов, поэтому плейсхолдер{' '}
                <code className="rounded bg-[#141018] px-1 font-mono text-[11px] text-[#f2a25c]">{'{ОПИСАНИЕ КЛАССА}'}</code>{' '}
                заполнен для 4 новых классов: <strong className="text-[#e7e3f0]">Авангард</strong>,{' '}
                <strong className="text-[#e7e3f0]">Следопыт</strong>,{' '}
                <strong className="text-[#e7e3f0]">Цербер</strong> и <strong className="text-[#e7e3f0]">Спектр</strong>.
              </span>
            </p>
          </div>
        </section>

        {/* Navigation tabs */}
        <nav className="flex flex-wrap gap-2 border-b border-[#2a2432] pb-2">
          {tabs.map((t) => {
            const active = tab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`flex items-center gap-2 rounded-md border px-3.5 py-2 text-xs font-semibold transition sm:text-sm ${
                  active
                    ? 'border-[#e2653f] bg-[#e2653f]/15 text-[#f2a25c] shadow-[inset_0_-2px_0_#e2653f]'
                    : 'border-[#2a2432] bg-[#16111d] text-[#b8b2c8] hover:border-[#4a5b8c] hover:text-white'
                }`}
              >
                {t.icon}
                <span>{t.label}</span>
                {t.badge && (
                  <span className="hidden rounded bg-[#141018] px-1.5 py-0.5 font-mono text-[10px] text-[#9fd8f0] md:inline">
                    {t.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Active tab */}
        <div>
          {tab === 'arsenal' && <ArsenalTab selectedId={selectedId} onSelect={setSelectedId} />}
          {tab === 'silhouettes' && <SilhouetteTab />}
          {tab === 'background' && <BackgroundTab />}
          {tab === 'prompts' && (
            <PromptsTab onDownloadZip={handleDownloadZip} zipBusy={zipBusy} zipPct={zipPct} zipStage={zipStage} />
          )}
        </div>

        {/* Footer */}
        <footer className="mt-10 flex flex-wrap items-center justify-between gap-4 border-t border-[#2a2432] pt-5 font-mono text-[11px] text-[#8f89a3]">
          <div className="flex flex-wrap items-center gap-2">
            <span>Палитра:</span>
            {[
              ['#1c1f2e', 'контур/тень'],
              ['#4a5b8c', 'база'],
              ['#6b7fb0', 'свет'],
              ['#e2653f', 'оранж.'],
              ['#f2a25c', 'блик'],
              ['#9fd8f0', 'рим/визор'],
              ['#d4a437', 'премиум'],
            ].map(([hex, label]) => (
              <span key={hex} className="flex items-center gap-1 rounded bg-[#141018] px-1.5 py-0.5" title={`${hex} — ${label}`}>
                <span className="h-3 w-3 rounded-xs border border-white/15" style={{ backgroundColor: hex }} />
                <span className="text-[10px] text-[#cfc9dc]">{hex}</span>
              </span>
            ))}
          </div>
          <div>Детерминированный попиксельный рендер · никаких #000000 · прозрачность только 0 или 255</div>
        </footer>
      </main>

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 max-w-sm rounded-lg border border-[#9fd8f0]/50 bg-[#141018] px-4 py-3 text-sm text-[#e7e3f0] shadow-[0_10px_40px_rgba(0,0,0,0.5)]">
          {toast}
        </div>
      )}
    </div>
  );
}
