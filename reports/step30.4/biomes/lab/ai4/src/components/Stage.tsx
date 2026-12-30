import { useEffect, useMemo, useRef, useState } from "react";
import { labUrl, type LayoutJson } from "../lab/data";

export type ViewMode = "scene" | "arena" | "base" | "mask" | "preview";

interface StageProps {
  layout: LayoutJson;
  view: ViewMode;
  setView: (v: ViewMode) => void;
  showCenter: boolean;
  setShowCenter: (b: boolean) => void;
  showLabels: boolean;
  setShowLabels: (b: boolean) => void;
  showMask: boolean;
  setShowMask: (b: boolean) => void;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}

const VIEWS: { id: ViewMode; label: string; icon: string }[] = [
  { id: "scene", label: "Сцена", icon: "M4 5h16v14H4z M4 9h16 M9 9v10" },
  { id: "arena", label: "arena.png", icon: "M4 5h16v14H4z M8 15l3-3 3 3 2-2 4 4" },
  { id: "base", label: "Фон floor", icon: "M3 17l5-5 4 4 3-3 6 6H3z M3 5h18v14H3z" },
  { id: "mask", label: "Маска", icon: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" },
  { id: "preview", label: "Превью с героем", icon: "M12 12a4 4 0 100-8 4 4 0 000 8z M4 21c1.5-4 5-6 8-6s6.5 2 8 6" },
];

export default function Stage(props: StageProps) {
  const { layout, view, setView, showCenter, setShowCenter, showLabels, setShowLabels, showMask, setShowMask, selectedId, onSelect } = props;
  const W = layout.canvas.width || 1280;
  const H = layout.canvas.height || 720;
  const C = layout.centerFree;
  const HERO = layout.hero;

  const wrapRef = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(0.7);
  const scaleRef = useRef(scale);
  scaleRef.current = scale;

  const [hero, setHero] = useState({ x: HERO.x, y: HERO.y });
  const heroRef = useRef(hero);
  heroRef.current = hero;
  const drag = useRef<{ px: number; py: number; hx: number; hy: number } | null>(null);
  const maskData = useRef<Uint8ClampedArray | null>(null);

  // responsive uniform scale of the fixed 1280×720 coordinate space
  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      const w = el.clientWidth;
      if (w > 0) setScale(Math.min(1.4, w / W));
    });
    ro.observe(el);
    setScale(Math.min(1.4, el.clientWidth / W));
    return () => ro.disconnect();
  }, [W]);

  // load collision mask for hero wall collision
  useEffect(() => {
    let alive = true;
    const img = new Image();
    img.src = labUrl(layout.wall.mask || "mask.png");
    img.onload = () => {
      if (!alive) return;
      const cv = document.createElement("canvas");
      cv.width = W; cv.height = H;
      const ctx = cv.getContext("2d");
      if (!ctx) return;
      ctx.drawImage(img, 0, 0, W, H);
      maskData.current = ctx.getImageData(0, 0, W, H).data;
    };
    return () => { alive = false; };
  }, [layout.wall.mask, W, H]);

  const blocked = (x: number, y: number) => {
    const d = maskData.current;
    if (!d) return false;
    const feet = [
      [x + 34, y + 65], [x + 18, y + 60], [x + 50, y + 60], [x + 34, y + 40],
    ];
    return feet.some(([fx, fy]) => {
      const ix = Math.max(0, Math.min(W - 1, Math.round(fx)));
      const iy = Math.max(0, Math.min(H - 1, Math.round(fy)));
      return d[(iy * W + ix) * 4] > 120;
    });
  };

  const onHeroDown = (e: React.PointerEvent<HTMLImageElement>) => {
    e.preventDefault();
    e.stopPropagation();
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    drag.current = { px: e.clientX, py: e.clientY, hx: heroRef.current.x, hy: heroRef.current.y };
  };
  const onHeroMove = (e: React.PointerEvent<HTMLImageElement>) => {
    const d = drag.current;
    if (!d) return;
    const s = scaleRef.current || 1;
    const nx = Math.max(0, Math.min(W - HERO.size, d.hx + (e.clientX - d.px) / s));
    const ny = Math.max(0, Math.min(H - HERO.size, d.hy + (e.clientY - d.py) / s));
    setHero((p) => {
      let x = p.x, y = p.y;
      if (!blocked(nx, p.y)) x = nx;
      if (!blocked(x, ny)) y = ny;
      return { x, y };
    });
  };
  const onHeroUp = (e: React.PointerEvent<HTMLImageElement>) => {
    drag.current = null;
    try { (e.currentTarget as HTMLElement).releasePointerCapture(e.pointerId); } catch { /* noop */ }
  };

  // group label anchor = centroid of member placements
  const groupAnchors = useMemo(() => {
    const byId = new Map(layout.sprites.map((s) => [s.id, s]));
    return layout.groups.map((g) => {
      const members = g.items.map((id) => byId.get(id)).filter(Boolean) as LayoutJson["sprites"];
      const cx = members.reduce((a, m) => a + m.x + m.w / 2, 0) / Math.max(1, members.length);
      const cy = members.reduce((a, m) => a + m.y + m.h / 2, 0) / Math.max(1, members.length);
      return { id: g.id, title: g.title, cx, cy };
    });
  }, [layout]);

  const toggles: { key: string; label: string; active: boolean; onClick: () => void }[] = [
    { key: "center", label: "Центр 28%", active: showCenter, onClick: () => setShowCenter(!showCenter) },
    { key: "labels", label: "Группы", active: showLabels, onClick: () => setShowLabels(!showLabels) },
    { key: "mask", label: "Коллизии", active: showMask, onClick: () => setShowMask(!showMask) },
  ];

  return (
    <div className="card-panel overflow-hidden">
      {/* toolbar */}
      <div className="flex flex-wrap items-center gap-2 border-b border-white/10 px-3 py-2.5 sm:px-4">
        <div className="flex flex-wrap items-center gap-1 rounded-xl bg-black/30 p-1">
          {VIEWS.map((v) => (
            <button key={v.id} className="seg-btn" data-active={view === v.id} onClick={() => setView(v.id)} title={v.label}>
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={v.icon} /></svg>
              <span className="hidden md:inline">{v.label}</span>
            </button>
          ))}
        </div>
        <div className="ml-auto flex flex-wrap items-center gap-1.5">
          {toggles.map((t) => (
            <button key={t.key} className="seg-btn border" data-active={t.active} onClick={t.onClick}
              style={{ borderColor: t.active ? "rgba(111,206,156,0.35)" : "rgba(255,255,255,0.09)" }}>
              <span className="h-1.5 w-1.5 rounded-full" style={{ background: t.active ? "#6fce9c" : "#6b6f63" }} />
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* stage */}
      <div className="bg-black/55 p-2 sm:p-3">
        <div ref={wrapRef} className="relative w-full overflow-hidden rounded-xl ring-1 ring-white/10" style={{ height: Math.round(H * scale) }}>
          <div className="absolute left-0 top-0 select-none" style={{ width: W, height: H, transform: `scale(${scale})`, transformOrigin: "0 0" }}>
            {/* base layers by view */}
            {view === "scene" && (
              <>
                <img src={labUrl("arena-base.png")} alt="Фон лаборатории 1280×720" width={W} height={H} draggable={false} className="absolute inset-0 h-full w-full" />
                {showMask && (
                  <img src={labUrl(layout.wall.mask || "mask.png")} alt="" width={W} height={H} draggable={false}
                    className="absolute inset-0 h-full w-full mix-blend-screen" style={{ opacity: 0.62 }} />
                )}
                {/* sprites from placements.json */}
                {layout.sprites.map((e) => (
                  <img key={e.id} src={labUrl(e.file)} alt={e.name} title={`${e.id} · ${e.name} · ${e.w}×${e.h}`} draggable={false}
                    onClick={(ev) => { ev.stopPropagation(); onSelect(selectedId === e.id ? null : e.id); }}
                    className="absolute z-10 cursor-pointer transition-[filter] duration-150 hover:z-20"
                    style={{
                      left: e.x, top: e.y, width: e.w, height: e.h,
                      filter: selectedId === e.id
                        ? "drop-shadow(0 0 7px rgba(159,230,189,0.95)) brightness(1.14)"
                        : "drop-shadow(0 1px 1.5px rgba(0,0,0,0.35))",
                    }} />
                ))}
                {/* selected pulse box */}
                {selectedId && (() => {
                  const e = layout.sprites.find((s) => s.id === selectedId);
                  if (!e) return null;
                  return <div className="pulse-ring pointer-events-none absolute z-30" style={{ left: e.x - 5, top: e.y - 5, width: e.w + 10, height: e.h + 10, border: "2px solid rgba(159,230,189,0.85)" }} />;
                })()}
                {/* center 28% free zone */}
                {showCenter && (
                  <div className="pointer-events-none absolute z-30" style={{ left: C.x, top: C.y, width: C.w, height: C.h, border: "1.6px dashed rgba(159,230,189,0.55)", background: "linear-gradient(180deg, rgba(63,174,120,0.05), rgba(63,174,120,0.015))" }}>
                    <span className="absolute left-2.5 top-2.5 whitespace-nowrap rounded-md border border-chem-400/30 bg-lab-950/85 px-2 py-1 font-mono2 text-[11px] font-semibold tracking-wide text-chem-300 shadow-lg">
                      ЦЕНТР · {C.areaPct.toFixed(1)}% ПЛОЩАДИ · СВОБОДНО
                    </span>
                  </div>
                )}
                {/* group labels */}
                {showLabels && groupAnchors.map((g) => (
                  <div key={g.id} className="pointer-events-none absolute z-30 -translate-x-1/2 -translate-y-1/2 whitespace-nowrap rounded-full border border-white/15 bg-lab-950/80 px-2.5 py-1 text-[10.5px] font-semibold uppercase tracking-[0.08em] text-parch/90 shadow-lg backdrop-blur-sm"
                    style={{ left: g.cx, top: Math.max(20, g.cy - 8) }}>
                    {g.title}
                  </div>
                ))}
                {/* draggable hero 68 px */}
                <img src={labUrl("hero.png")} alt="Перетаскиваемый герой 68 px" width={HERO.size} height={HERO.size} draggable={false}
                  onPointerDown={onHeroDown} onPointerMove={onHeroMove} onPointerUp={onHeroUp} onPointerCancel={onHeroUp}
                  className="absolute z-40 cursor-grab touch-none active:cursor-grabbing"
                  style={{ left: hero.x, top: hero.y, width: HERO.size, height: HERO.size, filter: "drop-shadow(0 6px 6px rgba(0,0,0,0.6))" }} />
              </>
            )}
            {view === "arena" && (
              <img src={labUrl("arena.png")} alt="Собранная arena.png 1280×720" width={W} height={H} draggable={false} className="absolute inset-0 h-full w-full" />
            )}
            {view === "base" && (
              <img src={labUrl("arena-base.png")} alt="arena-base.png — фон под ложку 1280×720" width={W} height={H} draggable={false} className="absolute inset-0 h-full w-full" />
            )}
            {view === "mask" && (
              <>
                <img src={labUrl("arena-base.png")} alt="" width={W} height={H} draggable={false} className="absolute inset-0 h-full w-full" />
                <img src={labUrl("mask.png")} alt="Маска коллизий: белое — стены" width={W} height={H} draggable={false} className="absolute inset-0 h-full w-full mix-blend-screen" style={{ opacity: 0.85 }} />
                <div className="pointer-events-none absolute left-4 top-4 z-30 rounded-lg border border-white/15 bg-lab-950/85 px-3 py-2 text-xs text-parch">
                  <span className="font-semibold text-white">mask.png</span> · белый периметр ({layout.wall.band} px) — коллизия стен
                </div>
              </>
            )}
            {view === "preview" && (
              <img src={labUrl("preview-arena-hero.png")} alt="Превью арены с героем 68 px" width={W} height={H} draggable={false} className="absolute inset-0 h-full w-full" />
            )}
          </div>
        </div>
      </div>

      {/* hero / hint bar */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-white/10 px-3 py-2.5 sm:px-4">
        <div className="inline-flex items-center gap-2 text-xs text-parch-dim">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#6fce9c" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round"><path d="M5 9l-3 3 3 3 M9 5l3-3 3 3 M15 19l-3 3-3-3 M19 9l3 3-3 3 M2 12h20 M12 2v20" /></svg>
          <span>Перетаскивайте героя — <b className="text-parch">68 px</b> в координатах арены; предметы сопоставимы с ним по масштабу.</span>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <span className="rounded-md border border-white/10 bg-black/30 px-2 py-1 font-mono2 text-[11px] text-chem-300">
            hero.x {Math.round(hero.x)} · y {Math.round(hero.y)}
          </span>
          <button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => setHero({ x: HERO.x, y: HERO.y })}>
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M3 12a9 9 0 109-9 9.7 9.7 0 00-6.7 2.8L3 8" /><path d="M3 3v5h5" /></svg>
            На исходную
          </button>
        </div>
      </div>
    </div>
  );
}
