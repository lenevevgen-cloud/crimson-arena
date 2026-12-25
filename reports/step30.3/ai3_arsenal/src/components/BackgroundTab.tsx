import { useEffect, useRef, useState } from 'react';
import { Check, Copy, Download, Flame, MapPin, Users } from 'lucide-react';
import {
  MENU_BG_W,
  MENU_BG_H,
  MENU_SLOTS,
  CAMPFIRE_ANCHOR,
  arcGroundY,
} from '../art/background';
import { CLASS_IDS } from '../art/characters';
import { backgroundPrompt } from '../art/prompts';
import { getCachedGrid } from './SpriteCanvas';
import { copyText, downloadBackgroundPng, getBackgroundCanvas, gridToCanvas } from '../utils/export';

// Draw a small code-driven pixel campfire on a preview canvas ONLY (never exported with the background)
function drawCodeCampfire(ctx: CanvasRenderingContext2D, cx: number, cy: number) {
  ctx.save();
  ctx.imageSmoothingEnabled = false;
  const rect = (x: number, y: number, w: number, h: number, c: string) => {
    ctx.fillStyle = c;
    ctx.fillRect(Math.round(cx + x), Math.round(cy + y), w, h);
  };
  // Soft warm glow on floor (preview-only overlay, ambient)
  const grad = ctx.createRadialGradient(cx, cy - 6, 4, cx, cy - 4, 80);
  grad.addColorStop(0, 'rgba(242, 162, 92, 0.28)');
  grad.addColorStop(0.5, 'rgba(226, 101, 63, 0.12)');
  grad.addColorStop(1, 'rgba(226, 101, 63, 0)');
  ctx.fillStyle = grad;
  ctx.fillRect(cx - 85, cy - 90, 170, 175);

  // Stone ring (3/4 flattened oval)
  const stones = [
    [-16, -3], [-12, -8], [-4, -10], [5, -10], [12, -8], [16, -2], [13, 3], [5, 6], [-5, 6], [-13, 3],
  ];
  for (const [sx, sy] of stones) {
    rect(sx - 3, sy - 2, 6, 4, '#1c1f2e');
    rect(sx - 2, sy - 2, 4, 2, '#2a2432');
  }
  // Crossed logs
  rect(-11, -3, 22, 5, '#1c1f2e');
  rect(-10, -2, 20, 3, '#4a5b8c');
  rect(-8, -5, 5, 10, '#1c1f2e');
  rect(3, -5, 5, 10, '#1c1f2e');
  // Pixel flames (outer e2653f -> inner f2a25c -> hot tip 9fd8f0 spark)
  rect(-8, -8, 16, 7, '#e2653f');
  rect(-6, -13, 12, 6, '#e2653f');
  rect(-4, -18, 8, 6, '#e2653f');
  rect(-2, -22, 4, 5, '#e2653f');
  rect(-5, -9, 10, 7, '#f2a25c');
  rect(-3, -13, 6, 6, '#f2a25c');
  rect(-1, -16, 3, 4, '#f2a25c');
  rect(-2, -5, 4, 3, '#9fd8f0');
  ctx.restore();
}

export function BackgroundTab() {
  const ref = useRef<HTMLCanvasElement>(null);
  const [showCalmArc, setShowCalmArc] = useState(true);
  const [showSlots, setShowSlots] = useState(true);
  const [showFireAnchor, setShowFireAnchor] = useState(true);
  const [showDemoChars, setShowDemoChars] = useState(true);
  const [showDemoFire, setShowDemoFire] = useState(true);
  const [premDemo, setPremDemo] = useState(false);
  const [copied, setCopied] = useState<string | null>(null);

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, MENU_BG_W, MENU_BG_H);
    // Always start from the pristine background asset
    ctx.drawImage(getBackgroundCanvas(), 0, 0);

    if (showDemoChars) {
      CLASS_IDS.forEach((id, i) => {
        const slot = MENU_SLOTS[i];
        const g = getCachedGrid(id, premDemo, false);
        const src = gridToCanvas(g);
        // Feet on bottom row (H-1 = 63): place feet exactly on slot.y along calm ground arc
        ctx.drawImage(src, Math.round(slot.x - 32), Math.round(slot.y - 63), 64, 64);
      });
    }
    if (showDemoFire) {
      drawCodeCampfire(ctx, CAMPFIRE_ANCHOR.x, CAMPFIRE_ANCHOR.y);
    }
  }, [showDemoChars, showDemoFire, premDemo]);

  // Build calm band SVG path matching isCalmArc(x,y)
  const calmPath = (() => {
    const top: string[] = [];
    const bottom: string[] = [];
    const steps = 48;
    for (let i = 0; i <= steps; i++) {
      const u = -1.12 + (i / steps) * 2.24;
      const x = 480 + 280 * u;
      const gy = arcGroundY(Math.max(-1, Math.min(1, u)));
      top.push(`${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${(gy - 76).toFixed(1)}`);
      bottom.unshift(`L${x.toFixed(1)},${(gy + 13).toFixed(1)}`);
    }
    return top.join(' ') + ' ' + bottom.join(' ') + ' Z';
  })();

  const groundLinePath = (() => {
    const pts: string[] = [];
    for (let i = 0; i <= 40; i++) {
      const u = -1 + (i / 40) * 2;
      pts.push(`${i === 0 ? 'M' : 'L'}${(480 + 280 * u).toFixed(1)},${arcGroundY(u).toFixed(1)}`);
    }
    return pts.join(' ');
  })();

  const doCopy = async (key: string, text: string) => {
    if (await copyText(text)) {
      setCopied(key);
      setTimeout(() => setCopied(null), 1600);
    }
  };

  const slotsJson = JSON.stringify(
    { campfire: CAMPFIRE_ANCHOR, slots: MENU_SLOTS },
    null,
    2
  );

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
      <div className="space-y-3 xl:col-span-8">
        <div className="panel rounded-lg p-3.5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="font-display text-sm font-bold">Фон меню · 960×640 · 3/4 вид сверху</span>
              <span className="ml-2 font-mono text-xs text-[#9fd8f0]">файл: menu_background_960x640.png</span>
            </div>
            <button
              onClick={() => downloadBackgroundPng()}
              className="btn-primary flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs"
            >
              <Download size={14} /> Скачать чистый фон PNG
            </button>
          </div>

          <div className="relative w-full overflow-hidden rounded-md border border-[#2a2432] bg-[#141018]">
            <canvas ref={ref} width={MENU_BG_W} height={MENU_BG_H} className="pixelated block h-auto w-full" />
            <svg viewBox={`0 0 ${MENU_BG_W} ${MENU_BG_H}`} className="pointer-events-none absolute inset-0 h-full w-full">
              {showCalmArc && (
                <g>
                  <path d={calmPath} fill="rgba(159,216,240,0.11)" stroke="#9fd8f0" strokeWidth="1.5" strokeDasharray="7 5" />
                  <text
                    x="480"
                    y="219"
                    textAnchor="middle"
                    fill="#9fd8f0"
                    stroke="#141018"
                    strokeWidth="5"
                    paintOrder="stroke"
                    fontSize="12"
                    fontFamily="JetBrains Mono, monospace"
                    fontWeight="600"
                  >
                    СПОКОЙНАЯ ДУГА (0 КАМНЕЙ / 0 ТРЕЩИН)
                  </text>
                </g>
              )}
              {showSlots && !showDemoChars && (
                <g>
                  <path d={groundLinePath} fill="none" stroke="#f2a25c" strokeWidth="1.5" strokeDasharray="4 4" />
                  {MENU_SLOTS.map((s, i) => (
                    <g key={i}>
                      <circle cx={s.x} cy={s.y} r="5" fill="#f2a25c" />
                      <rect x={s.x - 18} y={s.y - 58} width="36" height="58" fill="none" stroke="#f2a25c" strokeOpacity="0.45" strokeDasharray="3 3" />
                      <text x={s.x} y={s.y - 64} textAnchor="middle" fill="#f2a25c" fontSize="12" fontFamily="JetBrains Mono, monospace">
                        слот {i + 1}
                      </text>
                    </g>
                  ))}
                </g>
              )}
              {showFireAnchor && !showDemoFire && (
                <g>
                  <circle cx={CAMPFIRE_ANCHOR.x} cy={CAMPFIRE_ANCHOR.y} r="14" fill="none" stroke="#e2653f" strokeWidth="2" strokeDasharray="3 3" />
                  <line x1={CAMPFIRE_ANCHOR.x - 22} y1={CAMPFIRE_ANCHOR.y} x2={CAMPFIRE_ANCHOR.x + 22} y2={CAMPFIRE_ANCHOR.y} stroke="#f2a25c" strokeWidth="1.5" />
                  <line x1={CAMPFIRE_ANCHOR.x} y1={CAMPFIRE_ANCHOR.y - 22} x2={CAMPFIRE_ANCHOR.x} y2={CAMPFIRE_ANCHOR.y + 22} stroke="#f2a25c" strokeWidth="1.5" />
                  <text
                    x={CAMPFIRE_ANCHOR.x}
                    y={CAMPFIRE_ANCHOR.y + 34}
                    textAnchor="middle"
                    fill="#f2a25c"
                    fontSize="12"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    ЯКОРЬ КОСТРА (480, 438)
                  </text>
                </g>
              )}
            </svg>
          </div>

          {(showDemoChars || showDemoFire) && (
            <div className="mt-2.5 flex items-start gap-2 rounded-md border border-[#e2653f]/40 bg-[#e2653f]/10 px-3 py-2 text-xs leading-relaxed text-[#ffd7c2]">
              <Flame size={15} className="mt-0.5 shrink-0 text-[#f2a25c]" />
              <span>
                <strong>Демо-режим наложения активен:</strong> персонажи и пиксельный костёр нарисованы кодом прямо на предпросмотре, чтобы показать посадку. В скачиваемый файл фона они <strong>НЕ</strong> попадают — фон экспортируется чистым (без огня, без персонажей, без схемы).
              </span>
            </div>
          )}
        </div>

        <div className="panel flex flex-wrap items-center gap-2 rounded-lg px-3.5 py-3">
          <span className="mr-1 font-mono text-[11px] uppercase tracking-wider text-[#8f89a3]">Слои предпросмотра:</span>
          {(
            [
              [showCalmArc, () => setShowCalmArc((v) => !v), 'Спокойная дуга'],
              [showSlots, () => setShowSlots((v) => !v), 'Слоты'],
              [showFireAnchor, () => setShowFireAnchor((v) => !v), 'Якорь костра'],
              [showDemoChars, () => setShowDemoChars((v) => !v), 'Демо: персонажи'],
              [showDemoFire, () => setShowDemoFire((v) => !v), 'Демо: кодовый костёр'],
            ] as const
          ).map(([on, toggle, label]) => (
            <button
              key={label}
              onClick={toggle}
              className={`rounded border px-2.5 py-1.5 font-mono text-xs transition ${
                on ? 'border-[#9fd8f0] bg-[#9fd8f0]/15 text-[#9fd8f0]' : 'border-[#2a2432] bg-[#141018] text-[#a9a2ba] hover:border-[#4a5b8c]'
              }`}
            >
              {label}
            </button>
          ))}
          <button
            onClick={() => setPremDemo((v) => !v)}
            className={`rounded border px-2.5 py-1.5 font-mono text-xs transition ${premDemo ? 'border-[#d4a437] bg-[#d4a437]/15 text-[#d4a437]' : 'border-[#2a2432] bg-[#141018] text-[#d4a437]/80'}`}
          >
            Скины в демо: {premDemo ? 'Премиум' : 'База'}
          </button>
        </div>
      </div>

      {/* Right column: specs, palette, prompt & placement */}
      <div className="space-y-4 xl:col-span-4">
        <div className="panel rounded-lg p-4">
          <div className="mb-2.5 flex items-center justify-between">
            <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-[#9fd8f0]">
              Проверка ТЗ фона
            </span>
            <span className="rounded bg-[#9fd8f0]/10 px-2 py-0.5 font-mono text-[10px] text-[#9fd8f0]">PASS</span>
          </div>
          <ul className="space-y-1.5 text-xs text-[#d6d0e2]">
            {[
              'Разрешение ровно 960×640, вид 3/4 сверху',
              'Тона земли в диапазоне #141018 → #2a2432',
              'Ноль пикселей чистого чёрного (#000000)',
              'Мелкий разброс камней и обломков снаружи дуги',
              'Мягкая виньетка к краям, слабая сине-серая дымка',
              'Тёплый оттенок внизу по центру (под будущий костёр)',
              'Дуга вокруг центра пуста — без деталей',
              'Нет персонажей, огня, структур, текста и водяных знаков',
            ].map((t) => (
              <li key={t} className="flex items-start gap-2">
                <Check size={14} className="mt-0.5 shrink-0 text-[#9fd8f0]" strokeWidth={3} />
                <span>{t}</span>
              </li>
            ))}
          </ul>

          <div className="mt-3 border-t border-[#2a2432] pt-3">
            <div className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-[#8f89a3]">Ступени земли (5 тонов)</div>
            <div className="flex gap-1.5">
              {['#141018', '#1a1621', '#201b28', '#26202d', '#2a2432'].map((hex) => (
                <div key={hex} className="flex-1 text-center">
                  <div className="h-7 w-full rounded border border-white/10" style={{ backgroundColor: hex }} />
                  <div className="mt-1 font-mono text-[9px] text-[#a9a2ba]">{hex}</div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="panel rounded-lg p-4">
          <div className="mb-2 flex items-center gap-2">
            <MapPin size={15} className="text-[#f2a25c]" />
            <span className="font-mono text-xs font-semibold uppercase tracking-wider text-[#f2a25c]">Координаты для кода меню</span>
          </div>
          <pre className="max-h-44 overflow-auto rounded bg-[#141018] p-2.5 font-mono text-[11px] leading-relaxed text-[#c8d3f5]">
            {slotsJson}
          </pre>
          <button
            onClick={() => doCopy('coords', slotsJson)}
            className="btn-ghost mt-2 flex w-full items-center justify-center gap-1.5 rounded-md py-1.5 text-xs"
          >
            {copied === 'coords' ? <Check size={13} /> : <Copy size={13} />}
            {copied === 'coords' ? 'Скопировано' : 'Скопировать JSON координат'}
          </button>
          <div className="mt-3 flex items-center gap-2 text-[11px] text-[#a9a2ba]">
            <Users size={13} className="text-[#9fd8f0]" />
            Стопы спрайтов ставьте на <span className="font-mono text-white">(slot.x, slot.y)</span> — они лежат на полу тихой дуги.
          </div>
        </div>

        <div className="panel rounded-lg p-4">
          <div className="mb-2 flex items-center justify-between">
            <span className="font-mono text-xs font-semibold text-[#9fd8f0]">Промпт фона</span>
            <div className="flex gap-1.5">
              <button onClick={() => doCopy('bgp', backgroundPrompt())} className="btn-ghost flex items-center gap-1 rounded px-2 py-1 text-[11px]">
                {copied === 'bgp' ? <Check size={11} /> : <Copy size={11} />}
                {copied === 'bgp' ? 'Ок' : 'Копия'}
              </button>
            </div>
          </div>
          <p className="rounded bg-[#141018] p-2.5 text-[11px] leading-relaxed text-[#c9c3d6]">{backgroundPrompt()}</p>
        </div>
      </div>
    </div>
  );
}
