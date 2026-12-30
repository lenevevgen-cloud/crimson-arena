import { useEffect, useMemo, useRef, useState } from "react";
import {
  ARENA_H, ARENA_W, assetUrl, useAssetUrl, useCollisionMask, useDownloader,
  useJson, type LayoutJson, type MetricsJson, type Placement,
} from "./labData";

const HERO_PX = 68;

/* ------------------------------------------------------------------ */
/* small ui atoms                                                      */
/* ------------------------------------------------------------------ */
function Panel({
  title, children, right,
}: { title: string; children: React.ReactNode; right?: React.ReactNode }) {
  return (
    <section className="rounded-lg border border-stone-700/70 bg-stone-900/60 backdrop-blur">
      <header className="flex items-center justify-between gap-3 border-b border-stone-700/60 px-4 py-2.5">
        <h2 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-stone-300">
          {title}
        </h2>
        {right}
      </header>
      <div className="p-4">{children}</div>
    </section>
  );
}

function Stat({
  label, value, unit, pass, hint,
}: { label: string; value: string | number; unit?: string; pass?: boolean; hint?: string }) {
  const tone =
    pass === undefined
      ? "text-stone-100"
      : pass
        ? "text-emerald-300"
        : "text-red-300";
  return (
    <div className="rounded-md border border-stone-700/60 bg-stone-950/50 px-3 py-2.5">
      <div className="text-[10px] uppercase tracking-wider text-stone-400">{label}</div>
      <div className={`mt-1 font-mono text-lg leading-none ${tone}`}>
        {value}
        {unit && <span className="ml-0.5 text-xs text-stone-400">{unit}</span>}
      </div>
      {hint && <div className="mt-1.5 text-[10px] leading-tight text-stone-500">{hint}</div>}
    </div>
  );
}

function Badge({ ok, children }: { ok: boolean; children: React.ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${
        ok ? "bg-emerald-500/15 text-emerald-300" : "bg-red-500/15 text-red-300"
      }`}
    >
      {ok ? "\u2713" : "\u2715"} {children}
    </span>
  );
}

function DownloadBtn({
  path, label, onDownload, busy, primary,
}: { path: string; label: string; onDownload: (p: string) => void; busy: boolean; primary?: boolean }) {
  return (
    <button
      onClick={() => onDownload(path)}
      disabled={busy}
      className={`group flex w-full items-center justify-between gap-2 rounded-md border px-3 py-2 text-left text-xs transition ${
        primary
          ? "border-emerald-600/60 bg-emerald-600/15 text-emerald-200 hover:bg-emerald-600/25"
          : "border-stone-700 bg-stone-800/60 text-stone-300 hover:border-stone-500 hover:bg-stone-800"
      } ${busy ? "opacity-50" : ""}`}
    >
      <span className="font-mono">{label}</span>
      <span className="text-[10px] uppercase tracking-wider opacity-70">
        {busy ? "\u2026" : "PNG"}
      </span>
    </button>
  );
}

/* ------------------------------------------------------------------ */
/* arena viewer with draggable 68px hero                               */
/* ------------------------------------------------------------------ */
function ArenaViewer({
  layout, showLabels, showZones, maskOverlay, collide,
}: {
  layout: LayoutJson | null;
  showLabels: boolean;
  showZones: boolean;
  maskOverlay: boolean;
  collide: boolean;
}) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const [box, setBox] = useState({ w: 0, h: 0 });
  const [hero, setHero] = useState({ x: 640, y: 380 });
  const [dragging, setDragging] = useState(false);
  const [blockedFlag, setBlockedFlag] = useState(false);
  const mask = useCollisionMask(maskOverlay || collide);

  const arenaUrl = useAssetUrl("arena.png");
  const maskUrl = useAssetUrl(maskOverlay ? "mask.png" : null);

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => {
      setBox({ w: el.clientWidth, h: el.clientHeight });
    });
    ro.observe(el);
    setBox({ w: el.clientWidth, h: el.clientHeight });
    return () => ro.disconnect();
  }, []);

  const scale = useMemo(() => {
    if (!box.w || !box.h) return 1;
    return Math.min(box.w / ARENA_W, box.h / ARENA_H);
  }, [box]);

  useEffect(() => {
    if (!collide || !mask.ready) {
      setBlockedFlag(false);
      return;
    }
    setBlockedFlag(mask.test(hero.x, hero.y, HERO_PX * 0.34));
  }, [hero, collide, mask.ready, mask]);

  const onMove = (e: React.PointerEvent) => {
    if (!dragging) return;
    const el = wrapRef.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    const x = (e.clientX - r.left) / scale;
    const y = (e.clientY - r.top) / scale;
    setHero({
      x: Math.max(0, Math.min(ARENA_W, x)),
      y: Math.max(0, Math.min(ARENA_H, y)),
    });
  };

  const placements: Placement[] = layout
    ? (layout as unknown as { placements?: Placement[] }).placements ?? []
    : [];

  return (
    <div
      ref={wrapRef}
      className="relative flex h-full w-full items-center justify-center overflow-hidden"
      onPointerMove={onMove}
      onPointerUp={() => setDragging(false)}
      onPointerLeave={() => setDragging(false)}
    >
      <div
        className="relative shadow-[0_0_60px_rgba(0,0,0,0.8)]"
        style={{ width: ARENA_W * scale, height: ARENA_H * scale }}
      >
        {arenaUrl && (
          <img
            src={arenaUrl}
            alt="arena 1280x720"
            draggable={false}
            className="absolute inset-0 h-full w-full select-none [image-rendering:auto]"
          />
        )}
        {maskUrl && (
          <img
            src={maskUrl}
            alt="collision mask"
            className="pointer-events-none absolute inset-0 h-full w-full opacity-45 mix-blend-screen"
          />
        )}

        {/* centre 28% protected zone */}
        {showZones && layout && (
          <svg
            className="pointer-events-none absolute inset-0"
            viewBox="0 0 1280 720"
            width={ARENA_W * scale}
            height={ARENA_H * scale}
          >
            <ellipse
              cx={layout.centerZone.cx}
              cy={layout.centerZone.cy}
              rx={layout.centerZone.a}
              ry={layout.centerZone.b}
              fill="rgba(127,178,163,0.10)"
              stroke="rgba(127,178,163,0.65)"
              strokeWidth="1.5"
              strokeDasharray="7 6"
            />
            <rect
              x={layout.fieldInterior.x0}
              y={layout.fieldInterior.y0}
              width={layout.fieldInterior.x1 - layout.fieldInterior.x0}
              height={layout.fieldInterior.y1 - layout.fieldInterior.y0}
              fill="none"
              stroke="rgba(201,162,39,0.4)"
              strokeWidth="1"
            />
          </svg>
        )}

        {/* placement frames */}
        {showLabels &&
          placements.map((p) => (
            <div
              key={p.id}
              className="pointer-events-none absolute"
              style={{
                left: p.x * scale,
                top: p.y * scale,
                width: p.w * scale,
                height: p.h * scale,
                outline: `${Math.max(1, scale * 1.2)}px solid rgba(226,232,240,0.35)`,
                background: "rgba(226,232,240,0.06)",
              }}
            >
              <span
                className="absolute left-0 top-0 whitespace-nowrap bg-stone-950/85 px-1 text-stone-200"
                style={{ fontSize: Math.max(7, 9 * scale) }}
              >
                {p.id} {p.w}\u00d7{p.h}
              </span>
            </div>
          ))}

        {/* hero token, 68 px */}
        <div
          onPointerDown={(e) => {
            e.preventDefault();
            (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
            setDragging(true);
          }}
          className="absolute cursor-grab active:cursor-grabbing"
          style={{
            left: hero.x * scale,
            top: hero.y * scale,
            width: HERO_PX * scale,
            height: HERO_PX * scale,
            transform: "translate(-50%,-50%)",
            touchAction: "none",
          }}
        >
          <div
            className="relative h-full w-full"
            style={{ filter: blockedFlag && collide ? "drop-shadow(0 0 6px rgba(248,113,113,0.9))" : undefined }}
          >
            <HeroToken blocked={collide && blockedFlag} />
          </div>
          <div
            className="pointer-events-none absolute left-1/2 -translate-x-1/2 whitespace-nowrap rounded bg-stone-950/85 px-1 text-[9px] text-stone-200"
            style={{ top: `calc(100% + ${2 * scale}px)` }}
          >
            hero 68px
          </div>
        </div>

        {/* ruler */}
        <div className="pointer-events-none absolute left-0 top-0 flex items-center gap-1 bg-stone-950/80 px-2 py-1 font-mono text-[10px] text-stone-300">
          1280 \u00d7 720 &nbsp;\u00b7&nbsp; zoom {(scale * 100).toFixed(0)}%
        </div>
      </div>
    </div>
  );
}

function HeroToken({ blocked }: { blocked: boolean }) {
  return (
    <svg viewBox="0 0 68 68" className="h-full w-full">
      <defs>
        <radialGradient id="hg" cx="35%" cy="28%" r="80%">
          <stop offset="0%" stopColor="#8b8f7a" />
          <stop offset="55%" stopColor="#5d6152" />
          <stop offset="100%" stopColor="#32362c" />
        </radialGradient>
        <radialGradient id="hgGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="rgba(126,196,166,0.85)" />
          <stop offset="100%" stopColor="rgba(126,196,166,0)" />
        </radialGradient>
      </defs>
      <ellipse cx="34" cy="60" rx="20" ry="6" fill="rgba(0,0,0,0.45)" />
      {blocked && <circle cx="34" cy="34" r="32" fill="url(#hgGlow)" />}
      <path
        d="M34 6c10 0 17 7 17 16 0 6-2 10-4 14l3 22c-5 3-11 4-16 4s-11-1-16-4l3-22c-2-4-4-8-4-14 0-9 7-16 17-16z"
        fill="url(#hg)"
        stroke={blocked ? "#f87171" : "#20241d"}
        strokeWidth="1.6"
      />
      <path d="M24 22c3-4 8-6 12-6" stroke="#a8ad96" strokeWidth="1.4" fill="none" opacity="0.8" />
      <circle cx="34" cy="30" r="4.5" fill="#1d211b" />
      <circle cx="34" cy="30" r="2.6" fill="#7ec4a6" opacity="0.9" />
      <path d="M20 52h28" stroke="#20241d" strokeWidth="1.2" opacity="0.6" />
    </svg>
  );
}

/* ------------------------------------------------------------------ */
/* app                                                                 */
/* ------------------------------------------------------------------ */
export default function App() {
  const layout = useJson<LayoutJson & { placements: Placement[] }>("layout.json");
  const metrics = useJson<MetricsJson>("metrics.json");
  const { download, busy } = useDownloader();
  const [showLabels, setShowLabels] = useState(false);
  const [showZones, setShowZones] = useState(true);
  const [maskOverlay, setMaskOverlay] = useState(false);
  const [collide, setCollide] = useState(true);
  const [tab, setTab] = useState<"metrics" | "layout" | "sprites">("metrics");

  const spriteFiles = layout.data?.sprites ?? [];
  const kinds = layout.data?.kinds ?? [];

  const toneBars = useMemo(() => {
    const bins = metrics.data?.toneSpread.bins32 ?? [];
    const max = Math.max(1, ...bins);
    return bins.map((v) => v / max);
  }, [metrics.data]);

  return (
    <div className="min-h-screen bg-[#0d0d0f] text-stone-200">
      {/* header */}
      <header className="sticky top-0 z-20 border-b border-stone-800 bg-[#0d0d0f]/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1700px] flex-wrap items-center gap-x-5 gap-y-2 px-5 py-3">
          <div className="flex items-baseline gap-3">
            <h1 className="text-sm font-semibold uppercase tracking-[0.22em] text-stone-100">
              Lab Biome
            </h1>
            <span className="font-mono text-xs text-stone-500">1280\u00d7720 \u00b7 16:9 \u00b7 PNG</span>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            {metrics.data && (
              <>
                <Badge ok={metrics.data.checks.arenaIsExactly1280x720}>arena 1280\u00d7720</Badge>
                <Badge ok={metrics.data.checks.spriteCount === metrics.data.checks.expectedSprites}>
                  sprites {metrics.data.checks.spriteCount}/24
                </Badge>
                <Badge ok={metrics.data.checks.bboxIntersections === 0}>
                  overlaps {metrics.data.checks.bboxIntersections}
                </Badge>
                <Badge ok={metrics.data.centerFill.fillPct === 0}>
                  centre {metrics.data.centerFill.fillPct}%
                </Badge>
                <Badge ok={metrics.data.orangeShare.pass}>
                  orange {metrics.data.orangeShare.pct}%
                </Badge>
              </>
            )}
          </div>
          <div className="ml-auto flex items-center gap-2">
            <span className="font-mono text-[10px] text-stone-500">
              node scripts/build-lab.mjs
            </span>
            <button
              onClick={() => download("lab-pack.zip", "lab-pack.zip")}
              disabled={busy === "lab-pack.zip"}
              className="rounded-md border border-emerald-600/60 bg-emerald-600/15 px-3 py-1.5 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-600/25 disabled:opacity-50"
            >
              {busy === "lab-pack.zip" ? "packing\u2026" : "Download lab-pack.zip"}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto grid max-w-[1700px] grid-cols-1 gap-5 px-5 py-5 lg:grid-cols-[minmax(0,1fr)_380px]">
        {/* ---------------- viewer ---------------- */}
        <div className="flex flex-col gap-3">
          <div className="h-[min(72vh,660px)] rounded-lg border border-stone-700/70 bg-black/60 p-2">
            <ArenaViewer
              layout={layout.data}
              showLabels={showLabels}
              showZones={showZones}
              maskOverlay={maskOverlay}
              collide={collide}
            />
          </div>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-lg border border-stone-700/70 bg-stone-900/60 px-4 py-3 text-xs">
            <span className="text-stone-400">Drag the 68\u00a0px hero token across the arena.</span>
            <Toggle on={collide} set={setCollide} label="collision" />
            <Toggle on={showZones} set={setShowZones} label="centre 28% / field" />
            <Toggle on={maskOverlay} set={setMaskOverlay} label="mask overlay" />
            <Toggle on={showLabels} set={setShowLabels} label="placement frames" />
          </div>

          {/* hero scale reference strip: real file sizes, rendered at 1:1 */}
          <div className="rounded-lg border border-stone-700/70 bg-stone-900/60 p-3">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-[11px] uppercase tracking-[0.16em] text-stone-300">
                Scale check \u00b7 hero {HERO_PX}\u00a0px vs props at 1:1
              </span>
              <span className="font-mono text-[10px] text-stone-500">
                {layout.data ? `${layout.data.clusters.reduce((s, c) => s + c.members.length, 0)} placements` : ""}
              </span>
            </div>
            <div className="flex flex-wrap items-end gap-2">
              <div className="flex flex-col items-center gap-1 rounded border border-emerald-700/50 bg-emerald-900/20 px-2 py-1.5">
                <img src={assetUrl("hero.png")} alt="hero" className="h-[68px] object-contain" />
                <span className="font-mono text-[9px] text-emerald-300">hero 68</span>
              </div>
              {["reservoir_a", "labtable_a", "cage_a", "column_a", "rack_bottles_a", "machine_a", "lamp_post_a", "tripod_retort_a", "tub_a", "crate_a", "rubble_moss_a", "chain_hook_a"].map(
                (id) => {
                  const meta = spriteFiles.find((s) => s.id === id);
                  if (!meta) return null;
                  return (
                    <div key={id} className="flex flex-col items-center gap-1 rounded border border-stone-700/50 bg-stone-950/40 px-2 py-1.5">
                      <img
                        src={assetUrl(`sprites/${id}.png`)}
                        alt={id}
                        style={{ height: meta.h, width: meta.w }}
                        className="object-contain"
                      />
                      <span className="font-mono text-[9px] text-stone-400">{meta.h}</span>
                    </div>
                  );
                }
              )}
            </div>
          </div>
        </div>

        {/* ---------------- side rail ---------------- */}
        <div className="flex flex-col gap-4">
          <Panel title="Artifacts" right={<span className="font-mono text-[10px] text-stone-500">lossless</span>}>
            <div className="grid grid-cols-2 gap-2">
              <DownloadBtn path="arena.png" label="arena.png" onDownload={download} busy={busy === "arena.png"} primary />
              <DownloadBtn path="floor.png" label="floor.png" onDownload={download} busy={busy === "floor.png"} />
              <DownloadBtn path="mask.png" label="mask.png" onDownload={download} busy={busy === "mask.png"} />
              <DownloadBtn path="hero.png" label="hero.png" onDownload={download} busy={busy === "hero.png"} />
              <DownloadBtn path="layout.json" label="layout.json" onDownload={download} busy={busy === "layout.json"} />
              <DownloadBtn path="placements.json" label="placements.json" onDownload={download} busy={busy === "placements.json"} />
            </div>
            <div className="mt-2">
              <DownloadBtn path="lab-pack.zip" label="lab-pack.zip \u2014 full set" onDownload={download} busy={busy === "lab-pack.zip"} />
            </div>
          </Panel>

          <Panel
            title="Metrics"
            right={
              <div className="flex gap-1">
                {(["metrics", "layout", "sprites"] as const).map((t) => (
                  <button
                    key={t}
                    onClick={() => setTab(t)}
                    className={`rounded px-2 py-0.5 text-[10px] uppercase tracking-wider transition ${
                      tab === t ? "bg-stone-700 text-stone-100" : "text-stone-500 hover:text-stone-300"
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>
            }
          >
            {tab === "metrics" && metrics.data && (
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-2">
                  <Stat label="centre fill" value={metrics.data.centerFill.fillPct} unit="%" pass={metrics.data.centerFill.fillPct === 0} hint={`${metrics.data.centerFill.blockedPxInZone} px in ${metrics.data.centerFill.zoneAreaSharePct}% zone`} />
                  <Stat label="centre glow" value={metrics.data.centerFill.glowPctInZone} unit="%" pass={metrics.data.centerFill.glowPctInZone < 0.05} hint="muted olive, none in centre" />
                  <Stat label="orange" value={metrics.data.orangeShare.pct} unit="%" pass={metrics.data.orangeShare.pass} hint={`budget < ${metrics.data.orangeShare.budgetPct}%`} />
                  <Stat label="alpha overlaps" value={metrics.data.checks.alphaIntersections} pass={metrics.data.checks.alphaIntersections === 0} hint="sprites never intersect" />
                </div>
                <div>
                  <div className="mb-1.5 flex items-center justify-between text-[10px] uppercase tracking-wider text-stone-400">
                    <span>tone spread</span>
                    <span className="font-mono normal-case text-stone-500">
                      std {metrics.data.toneSpread.stdLum} \u00b7 p05 {metrics.data.toneSpread.p05} \u2192 p95 {metrics.data.toneSpread.p95}
                    </span>
                  </div>
                  <div className="flex h-14 items-end gap-[2px] rounded border border-stone-700/60 bg-stone-950/60 px-1 py-1">
                    {toneBars.map((v, i) => (
                      <div
                        key={i}
                        className="flex-1 rounded-sm"
                        style={{
                          height: `${Math.max(3, v * 100)}%`,
                          background: `hsl(${40 - i * 1.2} 12% ${18 + v * 40}%)`,
                        }}
                      />
                    ))}
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <Stat label="collisions" value={metrics.data.collision.blockedPct} unit="%" hint="walls + prop footprints" />
                  <Stat label="green / moss" value={metrics.data.greenShare.pct} unit="%" hint="muted olive, no neon" />
                  <Stat label="hero" value={`${metrics.data.scale.heroPx}px`} hint="68 px reference token" />
                  <Stat label="sprite range" value={`${metrics.data.scale.minRatio}\u2013${metrics.data.scale.maxRatio}\u00d7`} hint="relative to hero height" />
                </div>
              </div>
            )}

            {tab === "layout" && layout.data && (
              <div className="space-y-3 text-xs">
                <dl className="space-y-1.5">
                  <Row k="canvas" v={`${layout.data.canvas.width}\u00d7${layout.data.canvas.height} ${layout.data.canvas.aspect}`} />
                  <Row k="substrate" v={`floor.png ${layout.data.substrate.substrateSize.join("\u00d7")} \u00b7 upscale ${layout.data.substrate.upscale}\u00d7`} />
                  <Row k="crop" v={`edge-only ${layout.data.substrate.crop.x},${layout.data.substrate.crop.y}`} />
                  <Row k="wall band" v={`L${layout.data.wallBandPx.left} R${layout.data.wallBandPx.right} T${layout.data.wallBandPx.top} B${layout.data.wallBandPx.bottom}`} />
                  <Row k="field" v={`x ${layout.data.fieldInterior.x0}\u2013${layout.data.fieldInterior.x1} \u00b7 y ${layout.data.fieldInterior.y0}\u2013${layout.data.fieldInterior.y1}`} />
                  <Row k="centre zone" v={`ellipse ${layout.data.centerZone.a}\u00d7${layout.data.centerZone.b} = ${layout.data.centerZone.areaShareOfArena * 100}%`} />
                  <Row k="placements" v={String(layout.data.clusters.reduce((s, c) => s + c.members.length, 0))} />
                  <Row k="clusters" v={String(layout.data.clusters.length)} />
                  <Row k="violations" v={String(layout.data.violations.length)} />
                </dl>
                <div className="space-y-1">
                  {layout.data.clusters.map((c) => (
                    <div key={c.id} className="flex items-center justify-between rounded border border-stone-700/50 bg-stone-950/40 px-2 py-1">
                      <span className="font-mono text-[11px] text-stone-300">{c.id}</span>
                      <span className="text-[10px] uppercase tracking-wider text-stone-500">{c.zone}</span>
                      <span className="font-mono text-[10px] text-stone-500">{c.cx},{c.cy}</span>
                      <span className="text-[10px] text-stone-400">{c.members.length}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {tab === "sprites" && (
              <div className="space-y-3">
                {kinds.map((k) => (
                  <div key={k.kind}>
                    <div className="mb-1 text-[11px] text-stone-300">{k.label}</div>
                    <div className="flex gap-2">
                      {k.variants.map((v) => (
                        <div key={v.id} className="flex-1 rounded border border-stone-700/60 bg-stone-950/50 p-1.5">
                          <img
                            src={assetUrl(`sprites/${v.id}.png`)}
                            alt={v.id}
                            className="mx-auto h-14 object-contain"
                            style={{
                              backgroundImage:
                                "repeating-conic-gradient(#2a2a2e 0% 25%, #1d1d21 0% 50%)",
                              backgroundSize: "12px 12px",
                            }}
                          />
                          <div className="mt-1 truncate text-center font-mono text-[9px] text-stone-500">
                            {v.w}\u00d7{v.h}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
                <div className="rounded border border-stone-700/60 bg-stone-950/40 p-2 text-[10px] text-stone-500">
                  worst key residue{" "}
                  <span className="font-mono text-stone-300">
                    {Math.max(0, ...spriteFiles.map((s) => s.keyResiduePct))}%
                  </span>{" "}
                  \u00b7 worst soft edge{" "}
                  <span className="font-mono text-stone-300">
                    {Math.max(0, ...spriteFiles.map((s) => s.alphaHaloPct))}%
                  </span>
                </div>
              </div>
            )}
          </Panel>

          <Panel
            title="Storage"
            right={<span className="font-mono text-[10px] text-stone-500">no JPEG</span>}
          >
            <div className="flex gap-3">
              <img
                src={assetUrl("hero.png")}
                alt="hero 68px"
                className="h-[68px] w-[68px] shrink-0 rounded border border-stone-700/60 object-contain"
                style={{
                  backgroundImage: "repeating-conic-gradient(#2a2a2e 0% 25%, #1d1d21 0% 50%)",
                  backgroundSize: "12px 12px",
                }}
              />
              <ul className="space-y-1 text-[11px] leading-snug text-stone-400">
                <li>\u2022 hero {HERO_PX}\u00a0px \u2014 every prop is scaled against it</li>
                <li>\u2022 arena, floor, sprites, silhouettes \u2014 PNG only</li>
                <li>\u2022 downloads emit the stored bytes unchanged</li>
                <li>\u2022 mask.png \u2014 white = blocked, 1280\u00d7720</li>
                <li>\u2022 <span className="font-mono text-stone-300">node scripts/build-lab.mjs</span></li>
              </ul>
            </div>
          </Panel>
        </div>
      </main>
    </div>
  );
}

function Toggle({
  on, set, label,
}: { on: boolean; set: (v: boolean) => void; label: string }) {
  return (
    <label className="flex cursor-pointer select-none items-center gap-2">
      <span
        onClick={() => set(!on)}
        className={`relative inline-block h-4 w-7 rounded-full transition ${on ? "bg-emerald-600/70" : "bg-stone-700"}`}
      >
        <span
          className={`absolute top-0.5 h-3 w-3 rounded-full bg-stone-100 transition-all ${on ? "left-3.5" : "left-0.5"}`}
        />
      </span>
      <span className="text-stone-400">{label}</span>
    </label>
  );
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <div className="flex items-start justify-between gap-3 border-b border-stone-800 pb-1">
      <dt className="text-stone-500">{k}</dt>
      <dd className="text-right font-mono text-[11px] text-stone-200">{v}</dd>
    </div>
  );
}
