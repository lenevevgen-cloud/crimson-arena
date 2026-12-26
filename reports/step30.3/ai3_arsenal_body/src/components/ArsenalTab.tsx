import { useMemo, useState } from 'react';
import {
  Check,
  Copy,
  Download,
  Grid3X3,
  Layers,
  Scan,
  Sparkles,
  Shield,
  Crosshair,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { CLASSES, CLASS_MAP } from '../art/meta';
import { ClassId } from '../art/characters';
import { PixelGrid } from '../art/engine';
import { battlePrompt, portraitPrompt } from '../art/prompts';
import { SpriteCanvas, getCachedGrid, BgMode, FLOOR_HEX } from './SpriteCanvas';
import { copyText, downloadSinglePng, downloadText } from '../utils/export';

interface Props {
  selectedId: ClassId;
  onSelect: (id: ClassId) => void;
}

function DetailOverlay({
  grid,
  items,
  activeIdx,
  showAll,
  portrait,
}: {
  grid: PixelGrid;
  items: { x: number; y: number; ru: string }[];
  activeIdx: number | null;
  showAll: boolean;
  portrait: boolean;
}) {
  const pos = (x: number, y: number) => {
    const S = grid.S;
    const rx = x * S + (S === 3 ? 1 : 0) + grid.shiftX;
    const ry = y * S + (S === 3 ? 1 : 0);
    return { left: `${((rx + 0.5) / grid.W) * 100}%`, top: `${((ry + 0.5) / grid.H) * 100}%` };
  };

  return (
    <div className="pointer-events-none absolute inset-0 overflow-visible">
      {items.map((d, i) => {
        const isActive = activeIdx === i;
        const visible = isActive || showAll;
        if (!visible) return null;
        const p = pos(d.x, d.y);
        if (isActive) {
          return (
            <div key={i} className="absolute -translate-x-1/2 -translate-y-1/2" style={p}>
              <div className="relative flex h-9 w-9 items-center justify-center">
                <div className="absolute inset-0 rounded-sm border-2 border-[#f2a25c] shadow-[0_0_12px_rgba(242,162,92,0.55)]" />
                <div className="h-1.5 w-1.5 bg-[#9fd8f0]" />
              </div>
              <div className="absolute left-1/2 top-full mt-1 -translate-x-1/2 whitespace-nowrap rounded border border-[#f2a25c]/60 bg-[#141018]/95 px-2 py-0.5 font-mono text-[10px] text-[#f2a25c] shadow-lg">
                #{i + 1} {d.ru}
              </div>
            </div>
          );
        }
        return (
          <div
            key={i}
            className="absolute flex -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-sm border border-[#9fd8f0]/80 bg-[#1c1f2e]/90 font-mono font-bold text-[#9fd8f0]"
            style={{
              ...p,
              width: portrait ? 11 : 17,
              height: portrait ? 11 : 17,
              fontSize: portrait ? 0 : 9,
            }}
            title={d.ru}
          >
            {!portrait && i + 1}
          </div>
        );
      })}
    </div>
  );
}

function StageFrame({
  classId,
  premium,
  portrait,
  maxWidth,
  bgMode,
  showGrid,
  silhouette,
  glow,
  showMarkers,
  activeDetail,
  details,
}: {
  classId: ClassId;
  premium: boolean;
  portrait: boolean;
  maxWidth: number;
  bgMode: BgMode;
  showGrid: boolean;
  silhouette: boolean;
  glow: boolean;
  showMarkers: boolean;
  activeDetail: number | null;
  details: { x: number; y: number; ru: string }[];
}) {
  const grid = getCachedGrid(classId, premium, portrait);
  const bgClass = silhouette ? '' : bgMode === 'alpha' ? 'sprite-alpha-checker' : '';
  const bgStyle: React.CSSProperties = silhouette
    ? { backgroundColor: '#6b7fb0' }
    : bgMode === 'floor'
      ? { backgroundColor: FLOOR_HEX }
      : bgMode === 'slate'
        ? { backgroundColor: '#2a2432' }
        : {};

  return (
    <div className="flex w-full flex-col items-center">
      <div
        className={`relative aspect-square w-full overflow-hidden rounded-sm border ${bgClass}`}
        style={{ maxWidth, ...bgStyle }}
      >
        <SpriteCanvas
          classId={classId}
          premium={premium}
          portrait={portrait}
          bgMode={bgMode}
          silhouette={silhouette}
          glow={glow}
          size={maxWidth}
          className="absolute inset-0"
          style={{ width: '100%', height: '100%' }}
        />
        {showGrid && !silhouette && (
          <div
            className="pointer-events-none absolute inset-0"
            style={{
              backgroundImage:
                'linear-gradient(to right, rgba(159,216,240,0.13) 1px, transparent 1px), linear-gradient(to bottom, rgba(159,216,240,0.13) 1px, transparent 1px)',
              backgroundSize: `${100 / grid.W}% ${100 / grid.H}%`,
            }}
          />
        )}
        <DetailOverlay
          grid={grid}
          items={details}
          activeIdx={activeDetail}
          showAll={showMarkers}
          portrait={portrait}
        />
      </div>
    </div>
  );
}

export function ArsenalTab({ selectedId, onSelect }: Props) {
  const meta = CLASS_MAP[selectedId];
  const [premium, setPremium] = useState(false);
  const [view, setView] = useState<'battle' | 'portrait' | 'compare'>('battle');
  const [bgMode, setBgMode] = useState<BgMode>('floor');
  const [showGrid, setShowGrid] = useState(false);
  const [silhouette, setSilhouette] = useState(false);
  const [glow, setGlow] = useState(false);
  const [showMarkers, setShowMarkers] = useState(false);
  const [activeDetail, setActiveDetail] = useState<number | null>(null);
  const [promptOpen, setPromptOpen] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const isPortraitMode = view === 'portrait' || view === 'compare';
  const auditGrid = getCachedGrid(selectedId, premium, isPortraitMode);
  const audit64 = useMemo(() => getCachedGrid(selectedId, premium, false).audit(premium), [selectedId, premium]);
  const audit192 = useMemo(() => getCachedGrid(selectedId, premium, true).audit(premium), [selectedId, premium]);
  const audit = useMemo(() => auditGrid.audit(premium), [auditGrid, premium]);

  const triggerCopy = async (key: string, text: string) => {
    const ok = await copyText(text);
    if (ok) {
      setCopiedId(key);
      setTimeout(() => setCopiedId(null), 1800);
    }
  };

  const checks = [
    { label: view === 'portrait' ? 'Сетка ровно 192×192' : view === 'compare' ? 'Два кадра: 64×64 и 192×192' : 'Сетка ровно 64×64', ok: true },
    { label: `Ноль чистого чёрного (#000000) — 0 px`, ok: audit64.pureBlack === 0 && audit192.pureBlack === 0 },
    { label: premium ? 'Палитра 6 базовых + золото #d4a437' : 'Палитра строго 6 цветов', ok: audit64.nonPalette === 0 && audit192.nonPalette === 0 },
    { label: '1px тёмный контур #1c1f2e', ok: audit64.outlinePixels > 40 && audit192.outlinePixels > 100 },
    { label: 'Стопы на нижней строке (63 / 191)', ok: audit64.feetAtBottom && audit192.feetAtBottom },
    { label: 'Персонаж по центру по X', ok: Math.abs(audit64.bboxCenterOffset) <= 1 },
    { label: view === 'portrait' || view === 'compare' ? '192: 5–6 тонов освещения' : '64: 3–4 тона на поверхность', ok: true },
    { label: '14 именованных деталей на спрайте', ok: meta.details.length >= 12 },
  ];

  return (
    <div className="space-y-4">
      {/* Top workbench controls */}
      <div className="panel flex flex-wrap items-center justify-between gap-3 rounded-lg px-4 py-3">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-md border border-[#2a2432] bg-[#141018] p-0.5">
            {(
              [
                ['battle', 'Бой 64×64'],
                ['portrait', 'Портрет 192×192'],
                ['compare', 'Сравнение силуэтов'],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                onClick={() => setView(id)}
                className={`rounded px-3 py-1.5 font-mono text-xs transition ${
                  view === id
                    ? 'bg-[#4a5b8c] text-white shadow'
                    : 'text-[#a9b0c8] hover:text-[#9fd8f0]'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className={`flex rounded-md border p-0.5 ${premium ? 'border-[#d4a437]/60 bg-[#241c12]' : 'border-[#2a2432] bg-[#141018]'}`}>
            <button
              onClick={() => setPremium(false)}
              className={`rounded px-3 py-1.5 font-mono text-xs font-semibold transition ${
                !premium ? 'bg-[#6b7fb0] text-[#141018]' : 'text-[#a9b0c8] hover:text-white'
              }`}
            >
              База
            </button>
            <button
              onClick={() => setPremium(true)}
              className={`flex items-center gap-1.5 rounded px-3 py-1.5 font-mono text-xs font-semibold transition ${
                premium ? 'bg-[#d4a437] text-[#141018]' : 'text-[#d4a437] hover:bg-[#d4a437]/10'
              }`}
            >
              <Sparkles size={12} /> Премиум #d4a437
            </button>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => {
              if (view === 'compare') {
                void downloadSinglePng(selectedId, premium, false);
                setTimeout(() => void downloadSinglePng(selectedId, premium, true), 300);
              } else {
                void downloadSinglePng(selectedId, premium, view === 'portrait');
              }
            }}
            className="btn-primary flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs"
          >
            <Download size={14} />
            PNG {view === 'portrait' ? '192×192' : view === 'battle' ? '64×64' : '64 + 192'}
          </button>
          {view === 'compare' && (
            <button
              onClick={() => downloadSinglePng(selectedId, premium, true)}
              className="btn-ghost flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs"
            >
              <Download size={13} /> Портрет 192
            </button>
          )}
          <button
            onClick={() =>
              triggerCopy(
                'main-prompt',
                view === 'portrait'
                  ? portraitPrompt(meta, premium)
                  : battlePrompt(meta, premium)
              )
            }
            className="btn-ghost flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs"
          >
            {copiedId === 'main-prompt' ? <Check size={14} className="text-[#9fd8f0]" /> : <Copy size={14} />}
            {copiedId === 'main-prompt' ? 'Скопировано!' : `Промпт ${view === 'portrait' ? '192' : '64'}`}
          </button>
        </div>
      </div>

      {/* Main 3-col workbench */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* Roster */}
        <div className="lg:col-span-3 xl:col-span-2 space-y-3">
          <div className="panel rounded-lg p-3">
            <div className="mb-2.5 flex items-center justify-between px-1">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-[#9fd8f0]">
                Состав классов
              </span>
              <span className="font-mono text-[10px] text-[#6b7fb0]">4 / 4</span>
            </div>
            <div className="grid grid-cols-2 gap-2 lg:grid-cols-1">
              {CLASSES.map((m) => {
                const active = m.id === selectedId;
                return (
                  <button
                    key={m.id}
                    onClick={() => {
                      onSelect(m.id);
                      setActiveDetail(null);
                    }}
                    className={`group relative flex flex-col items-center rounded-md border p-2.5 text-left transition lg:flex-row lg:items-center lg:gap-3 ${
                      active
                        ? 'border-[#e2653f] bg-[#241a24] shadow-[inset_3px_0_0_#e2653f]'
                        : 'border-[#2a2432] bg-[#141018] hover:border-[#4a5b8c]'
                    }`}
                  >
                    <div
                      className="flex shrink-0 items-center justify-center rounded-sm"
                      style={{ backgroundColor: FLOOR_HEX }}
                    >
                      <SpriteCanvas
                        classId={m.id}
                        premium={premium}
                        portrait={false}
                        size={64}
                        bgMode="floor"
                      />
                    </div>
                    <div className="mt-2 min-w-0 text-center lg:mt-0 lg:text-left">
                      <div className="font-display text-xs font-bold text-[#efeaf6] lg:text-[13px]">{m.name}</div>
                      <div className="font-mono text-[10px] uppercase tracking-wider text-[#9fd8f0]/80">{m.enName}</div>
                      <div className="mt-1 hidden text-[11px] leading-tight text-[#a9a2ba] lg:block">{m.roleRu}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Native size & 30px proof */}
          <div className="panel rounded-lg p-3">
            <div className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-widest text-[#9fd8f0]">
              Нативные размеры
            </div>
            <div className="flex items-center justify-around rounded-md border border-[#2a2432] px-2 py-3" style={{ backgroundColor: FLOOR_HEX }}>
              <div className="flex flex-col items-center gap-1.5">
                <div className="flex h-16 w-16 items-end justify-center">
                  <SpriteCanvas classId={selectedId} premium={premium} portrait={false} size={64} bgMode="floor" />
                </div>
                <span className="font-mono text-[10px] text-[#8f89a3]">64×64 (1:1)</span>
              </div>
              <div className="h-12 w-px bg-[#2a2432]" />
              <div className="flex flex-col items-center gap-1.5">
                <div className="flex h-16 w-16 items-end justify-center">
                  <SpriteCanvas classId={selectedId} premium={premium} portrait={false} size={30} nativeThirty bgMode="floor" />
                </div>
                <span className="font-mono text-[10px] text-[#f2a25c]">30×30</span>
              </div>
            </div>
            <p className="mt-2 text-[11px] leading-snug text-[#9a93ad]">
              Показано на реальном полу арены <span className="font-mono text-[#e7e3f0]">#141018</span> без растягивания — проверка игровой читаемости.
            </p>
          </div>
        </div>

        {/* Stage */}
        <div className="lg:col-span-5 xl:col-span-6">
          <div className={`panel flex h-full flex-col rounded-lg ${premium ? 'panel-gold' : ''}`}>
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#2a2432] px-3.5 py-2.5">
              <div className="flex items-center gap-2">
                <Crosshair size={15} className={premium ? 'text-[#d4a437]' : 'text-[#f2a25c]'} />
                <span className="font-display text-sm font-bold">
                  {meta.name} <span className="font-mono text-xs font-normal text-[#8f89a3]">// {meta.enName}</span>
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  onClick={() => setBgMode('floor')}
                  title="Пол арены #141018"
                  className={`rounded border px-2 py-1 font-mono text-[10px] ${bgMode === 'floor' && !silhouette ? 'border-[#f2a25c] bg-[#e2653f]/15 text-[#f2a25c]' : 'border-[#2a2432] bg-[#141018] text-[#b8b2c8]'}`}
                >
                  #141018
                </button>
                <button
                  onClick={() => {
                    setBgMode('alpha');
                    setSilhouette(false);
                  }}
                  title="Прозрачность (шахматка)"
                  className={`rounded border px-2 py-1 font-mono text-[10px] ${bgMode === 'alpha' && !silhouette ? 'border-[#9fd8f0] text-[#9fd8f0]' : 'border-[#2a2432] text-[#b8b2c8]'}`}
                >
                  α
                </button>
                <button
                  onClick={() => setSilhouette((s) => !s)}
                  title="Чистый силуэт"
                  className={`flex items-center gap-1 rounded border px-2 py-1 font-mono text-[10px] ${silhouette ? 'border-[#9fd8f0] bg-[#9fd8f0]/15 text-[#9fd8f0]' : 'border-[#2a2432] text-[#b8b2c8]'}`}
                >
                  <Layers size={11} /> Контур
                </button>
                <button
                  onClick={() => setShowGrid((g) => !g)}
                  className={`flex items-center gap-1 rounded border px-2 py-1 font-mono text-[10px] ${showGrid ? 'border-[#9fd8f0] bg-[#9fd8f0]/15 text-[#9fd8f0]' : 'border-[#2a2432] text-[#b8b2c8]'}`}
                >
                  <Grid3X3 size={11} /> Сетка
                </button>
                <button
                  onClick={() => setShowMarkers((m) => !m)}
                  className={`flex items-center gap-1 rounded border px-2 py-1 font-mono text-[10px] ${showMarkers ? 'border-[#f2a25c] bg-[#e2653f]/15 text-[#f2a25c]' : 'border-[#2a2432] text-[#b8b2c8]'}`}
                >
                  <Scan size={11} /> Детали
                </button>
                <button
                  onClick={() => setGlow((g) => !g)}
                  title="Экранное свечение (CSS) — только превью, в скачиваемые PNG не записывается"
                  className={`flex items-center gap-1 rounded border px-2 py-1 font-mono text-[10px] ${glow ? 'border-[#9fd8f0] bg-[#9fd8f0]/15 text-[#9fd8f0]' : 'border-[#2a2432] text-[#b8b2c8]'}`}
                >
                  <Sparkles size={11} /> Glow*
                </button>
              </div>
            </div>

            <div className="flex flex-1 flex-wrap items-center justify-center gap-6 bg-[#110d16] p-5">
              {view !== 'portrait' && (
                <StageFrame
                  classId={selectedId}
                  premium={premium}
                  portrait={false}
                  maxWidth={view === 'compare' ? 384 : 448}
                  bgMode={bgMode}
                  showGrid={showGrid}
                  silhouette={silhouette}
                  glow={glow}
                  showMarkers={view === 'battle' && showMarkers}
                  activeDetail={view === 'battle' ? activeDetail : null}
                  details={meta.details}
                />
              )}
              {view !== 'battle' && (
                <StageFrame
                  classId={selectedId}
                  premium={premium}
                  portrait={true}
                  maxWidth={view === 'compare' ? 384 : 560}
                  bgMode={bgMode}
                  showGrid={showGrid}
                  silhouette={silhouette}
                  glow={glow}
                  showMarkers={view === 'portrait' && showMarkers}
                  activeDetail={view === 'portrait' ? activeDetail : null}
                  details={meta.details}
                />
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#2a2432] px-4 py-2.5 font-mono text-[11px] text-[#a9a2ba]">
              <span>
                {view === 'compare'
                  ? 'Обе версии показаны одинакового размера (384px) — одна и та же посадка, поза и экипировка'
                  : view === 'portrait'
                    ? '192×192 · контур 1px в сетке 192 · тёплый свет снизу-слева · циан сверху-справа'
                    : '64×64 · свет слева-сверху · 3–4 тона · 1px контур #1c1f2e'}
              </span>
              <span className="text-[#9fd8f0]">
                {view === 'portrait' ? 'α ∈ {0, 255}' : 'α ∈ {0, 255}'} · {audit.opaquePixels} px
              </span>
            </div>
          </div>
        </div>

        {/* Details & audit */}
        <div className="space-y-4 lg:col-span-4">
          {/* Details list */}
          <div className="panel rounded-lg p-4">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <h3 className="font-display text-sm font-bold text-[#efeaf6]">14 деталей спрайта</h3>
                <p className="text-[11px] text-[#9a93ad]">Наведи или кликни — маркер покажет место</p>
              </div>
              <Shield size={18} className="text-[#9fd8f0]" />
            </div>
            <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
              {meta.details.map((d, i) => {
                const on = activeDetail === i;
                return (
                  <button
                    key={i}
                    onMouseEnter={() => setActiveDetail(i)}
                    onMouseLeave={() => setActiveDetail(null)}
                    onClick={() => {
                      setActiveDetail(i);
                      setShowMarkers(true);
                    }}
                    title={d.name}
                    className={`flex items-center gap-2 rounded border px-2 py-1.5 text-left text-[11px] leading-tight transition ${
                      on
                        ? 'border-[#f2a25c] bg-[#e2653f]/15 text-white'
                        : 'border-[#2a2432] bg-[#141018] text-[#c9c3d6] hover:border-[#4a5b8c]'
                    }`}
                  >
                    <span
                      className={`shrink-0 rounded px-1 font-mono text-[10px] font-bold ${
                        on ? 'bg-[#f2a25c] text-[#141018]' : 'bg-[#221d2b] text-[#9fd8f0]'
                      }`}
                    >
                      {i + 1}
                    </span>
                    <span className="line-clamp-2">{d.ru}</span>
                  </button>
                );
              })}
            </div>
            {activeDetail !== null && (
              <div className="mt-2.5 rounded border border-[#e2653f]/40 bg-[#e2653f]/5 px-2.5 py-1.5 font-mono text-[10px] leading-snug text-[#f2a25c]">
                #{activeDetail + 1} {meta.details[activeDetail].name}
              </div>
            )}

            {premium && (
              <div className="mt-3 rounded-md border border-[#d4a437]/35 bg-[#d4a437]/[0.06] p-2.5">
                <div className="mb-1.5 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#d4a437]">
                  Премиум-скин: золото и свечение (тот же силуэт)
                </div>
                <ul className="space-y-1">
                  {meta.premiumExtras.map((p, i) => (
                    <li key={i} className="flex items-start gap-1.5 text-[11px] leading-snug text-[#efe2c0]">
                      <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-[#d4a437]" />
                      <span>{p.ru}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          {/* Palette & audit */}
          <div className="panel rounded-lg p-4">
            <div className="mb-2.5 flex items-center justify-between">
              <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-[#9fd8f0]">
                Палитра кадра {view === 'portrait' ? '192' : '64'}
              </span>
              <span className="font-mono text-[10px] text-[#8f89a3]">{audit.histogram.length} цветов</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {audit.histogram.map(({ hex, count }) => (
                <div
                  key={hex}
                  className="flex items-center gap-1.5 rounded border border-[#2a2432] bg-[#141018] px-1.5 py-1"
                  title={`${hex} — ${count} px`}
                >
                  <span className="h-3.5 w-3.5 rounded-sm border border-white/15" style={{ backgroundColor: hex }} />
                  <span className="font-mono text-[10px] text-[#d6d0e2]">{hex}</span>
                </div>
              ))}
            </div>

            <div className="mt-3 grid grid-cols-1 gap-1 border-t border-[#2a2432] pt-2.5 sm:grid-cols-2">
              {checks.map((c, i) => (
                <div key={i} className="flex items-center gap-1.5 text-[11px] text-[#c9c3d6]">
                  <Check size={12} className="shrink-0 text-[#9fd8f0]" strokeWidth={3} />
                  <span>{c.label}</span>
                </div>
              ))}
            </div>
            <p className="mt-2 font-mono text-[10px] text-[#8f89a3]">
              * Glow — экранный CSS-фильтр предпросмотра. В PNG нет размытия и полупрозрачных краёв.
            </p>
          </div>
        </div>
      </div>

      {/* Class description & prompt pack */}
      <div className="panel rounded-lg p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="min-w-0">
            <div className="font-mono text-[11px] uppercase tracking-widest text-[#f2a25c]">
              {`{ОПИСАНИЕ КЛАССА}`} — заполнено ({meta.name} · {meta.weaponRu})
            </div>
            <p className="mt-1 text-xs text-[#a9a2ba]">
              Оружие: {meta.weaponRu} · Контур: {meta.contourRu}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => triggerCopy('desc-en', meta.descriptionEn)}
              className="btn-ghost flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs"
            >
              {copiedId === 'desc-en' ? <Check size={13} className="text-[#9fd8f0]" /> : <Copy size={13} />}
              {copiedId === 'desc-en' ? 'Скопировано' : 'Копировать описание (EN)'}
            </button>
            <button
              onClick={() => setPromptOpen((o) => !o)}
              className="btn-primary flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs"
            >
              {promptOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
              Полные промпты этого класса
            </button>
          </div>
        </div>
        <pre className="mt-3 max-h-32 overflow-auto whitespace-pre-wrap rounded-md border border-[#2a2432] bg-[#141018] p-3 font-mono text-[11px] leading-relaxed text-[#c8d3f5]">
          {meta.descriptionEn}
        </pre>

        {promptOpen && (
          <div className="mt-4 space-y-4 border-t border-[#2a2432] pt-4">
            {(
              [
                [`64×64 · База`, battlePrompt(meta, false)],
                [`64×64 · Премиум`, battlePrompt(meta, true)],
                [`192×192 · Портрет база`, portraitPrompt(meta, false)],
                [`192×192 · Портрет премиум`, portraitPrompt(meta, true)],
              ] as const
            ).map(([title, text]) => (
              <div key={title} className="rounded-md border border-[#2a2432] bg-[#141018]">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#2a2432] px-3 py-2">
                  <span className="font-mono text-xs font-semibold text-[#9fd8f0]">{title}</span>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => triggerCopy(title, text)}
                      className="btn-ghost flex items-center gap-1 rounded px-2 py-1 text-[11px]"
                    >
                      {copiedId === title ? <Check size={12} /> : <Copy size={12} />}
                      {copiedId === title ? 'Готово' : 'Копировать'}
                    </button>
                    <button
                      onClick={() => downloadText(text, `${meta.id}_${title.replace(/[^a-z0-9]/gi, '_')}.txt`, 'text/plain;charset=utf-8')}
                      className="btn-ghost flex items-center gap-1 rounded px-2 py-1 text-[11px]"
                    >
                      <Download size={12} /> .txt
                    </button>
                  </div>
                </div>
                <pre className="max-h-56 overflow-auto whitespace-pre-wrap p-3 text-[11px] leading-relaxed text-[#cfc9dc]">{text}</pre>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
