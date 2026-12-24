import { useEffect, useMemo, useRef } from 'react';
import { Pix } from '../art/engine';
import { ARENA, drawScene } from '../art/scene';
import { ART, type Theme } from '../data/themes';

type Props = { theme: Theme };

const px = (v: number, total: number) => `${(v / total) * 100}%`;

function Marker({ n, x, y, tone = 'cyan', label }: { n: number | string; x: number; y: number; tone?: 'cyan' | 'orange' | 'steel'; label?: string }) {
  const color = tone === 'orange' ? '#e2653f' : tone === 'steel' ? '#6b7fb0' : '#9fd8f0';
  return (
    <span
      className="pointer-events-none absolute -translate-x-1/2 -translate-y-1/2 whitespace-nowrap border bg-[#1c1f2e]/85 px-1 font-mono text-[10px] leading-[14px] tabular-nums"
      style={{ left: px(x, ARENA.w), top: px(y, ARENA.h), borderColor: color, color }}
    >
      {n}
      {label ? <b className="ml-1 font-normal text-[#8f9cc4]">{label}</b> : null}
    </span>
  );
}

export default function ScenePlate({ theme }: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const P = ART[theme.level];

  const pix = useMemo(() => {
    const p = new Pix(ARENA.w, ARENA.h);
    drawScene(p, theme.scene, P, theme.variants[0].cfg);
    return p;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [theme.level]);

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    ctx.putImageData(pix.imageData(), 0, 0);
  }, [pix]);

  const oC = theme.scene.obstacles.filter((o) => o.k === 'C').length;
  const oK = theme.scene.obstacles.filter((o) => o.k === 'K').length;

  return (
    <div className="border border-[#2a3050] bg-[#171a27]">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#2a3050] px-3 py-2">
        <span className="micro text-[#9fd8f0]">ПЛ-3 · ЭСКИЗ СЦЕНЫ · УР. {theme.level}</span>
        <span className="font-mono text-[11px] tabular-nums text-[#5f6b93]">
          {ARENA.w}×{ARENA.h} px · вид сверху · декор без коллизий
        </span>
      </div>

      <div className="relative bg-[#12141d] p-2 sm:p-3">
        <div className="relative mx-auto" style={{ maxWidth: 896 }}>
          <canvas
            ref={ref}
            width={ARENA.w}
            height={ARENA.h}
            className="pixelated block w-full"
            style={{ aspectRatio: `${ARENA.w} / ${ARENA.h}` }}
          />
          <div className="absolute inset-0">
            {theme.scene.zones.map((z, i) => (
              <Marker key={z.name} n={i + 1} x={z.x + 8} y={z.y + 8} label={z.name} />
            ))}
            {theme.scene.bright && (
              <Marker n="9" x={theme.scene.bright.x + 8} y={theme.scene.bright.y + 8} tone="orange" label="ЯРКАЯ" />
            )}
            <Marker n="●" x={theme.scene.start[0] + 34} y={theme.scene.start[1] - 14} label="СТАРТ · R=120" />
          </div>
        </div>
      </div>

      <div className="grid gap-x-6 gap-y-2 border-t border-[#2a3050] px-3 py-3 sm:grid-cols-2">
        <div>
          <p className="micro mb-1 text-[#6b7fb0]">зоны и препятствия</p>
          <ul className="space-y-0.5 font-mono text-[11px] leading-5 text-[#8f9cc4]">
            {theme.scene.zones.map((z, i) => (
              <li key={z.name}>
                <span className="text-[#9fd8f0]">{i + 1}</span> {z.name} — {z.w}×{z.h} @ {z.x},{z.y}
              </li>
            ))}
            <li>
              колонн <b className="text-[#c9d2e8]">{oC}</b> × 64×64 · ящиков <b className="text-[#c9d2e8]">{oK}</b> × 48×48 — габариты фиксированы
            </li>
            <li>
              яркая зона:{' '}
              {theme.scene.bright ? <b className="text-[#e2653f]">{theme.scene.bright.name}</b> : <b className="text-[#5f6b93]">нет</b>}
            </li>
          </ul>
        </div>
        <div>
          <p className="micro mb-1 text-[#6b7fb0]">декор на сцене</p>
          <ul className="space-y-0.5 font-mono text-[11px] leading-5 text-[#8f9cc4]">
            {theme.scene.decor.map((d, i) => (
              <li key={`${d.id}-${i}`}>
                <span className="text-[#6b7fb0]">{String(i + 1).padStart(2, '0')}</span> {d.id} @ {d.x},{d.y}
              </li>
            ))}
          </ul>
          <p className="mt-2 border-l border-[#4a5b8c] pl-2 text-[12px] leading-5 text-[#8f9cc4]">{theme.sceneNote}</p>
        </div>
      </div>

      <div className="flex items-center justify-between gap-2 border-t border-[#2a3050] px-3 py-2">
        <span className="font-mono text-[11px] text-[#5f6b93]">
          {pix.audit().length} тонов в кадре · база <span className="text-[#8f9cc4]">{P.base}</span>
        </span>
        <button
          className="micro border border-[#2a3050] px-1.5 py-0.5 text-[#8f9cc4] transition-colors hover:border-[#e2653f] hover:text-[#e2653f]"
          onClick={() => {
            const c = ref.current;
            if (!c) return;
            const a = document.createElement('a');
            a.download = `scene-l${theme.level}-${theme.id}.png`;
            a.href = c.toDataURL('image/png');
            a.click();
          }}
        >
          png ↓
        </button>
      </div>
    </div>
  );
}
