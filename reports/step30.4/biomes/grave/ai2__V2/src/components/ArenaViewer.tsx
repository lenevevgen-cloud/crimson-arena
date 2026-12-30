import { useMemo, useRef, useState } from 'react';
import { ASSETS, grave, layoutRaw, typeInfo } from '@/lib/assets';
import { downloadBlob, triggerDownload } from '@/lib/download';
import { cn } from '@/utils/cn';
import { HeroToken } from './Hero';
import { Btn, DownloadIcon, Segmented, Toggle } from './ui';

const W = grave.arena.w;
const H = grave.arena.h;
const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
const SIZE = `${W}x${H}`;

type Zoom = 'fit' | '1' | '2';

export function ArenaViewer({ variant }: { variant: 'arena' | 'floor' }) {
  const isArena = variant === 'arena';
  const [objects, setObjects] = useState(true);
  const [mask, setMask] = useState(false);
  const [zones, setZones] = useState(false);
  const [groups, setGroups] = useState(false);
  const [heroOn, setHeroOn] = useState(isArena);
  const [zoom, setZoom] = useState<Zoom>('fit');
  const [hero, setHero] = useState({ x: W / 2, y: H / 2 });
  const [cursor, setCursor] = useState<{ x: number; y: number } | null>(null);
  const boxRef = useRef<HTMLDivElement>(null);

  const showObjects = isArena && objects;
  const src = showObjects ? ASSETS.arenaPng : ASSETS.floorPng;
  const P = grave.arena.playable;
  const C = grave.arena.centerZone;

  const groupBoxes = useMemo(() => {
    const m = new Map<string, { x0: number; y0: number; x1: number; y1: number; n: number }>();
    for (const it of grave.layout) {
      const g = m.get(it.group) ?? { x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9, n: 0 };
      g.x0 = Math.min(g.x0, it.left);
      g.y0 = Math.min(g.y0, it.top);
      g.x1 = Math.max(g.x1, it.left + it.w);
      g.y1 = Math.max(g.y1, it.top + it.h);
      g.n++;
      m.set(it.group, g);
    }
    return [...m.entries()];
  }, []);

  const toArena = (cx: number, cy: number) => {
    const r = boxRef.current!.getBoundingClientRect();
    return { x: clamp(((cx - r.left) / r.width) * W, 0, W), y: clamp(((cy - r.top) / r.height) * H, 0, H) };
  };

  const hovered = useMemo(() => {
    if (!cursor || !showObjects) return null;
    const hits = grave.layout.filter(
      (it) => cursor.x >= it.left && cursor.x <= it.left + it.w && cursor.y >= it.top && cursor.y <= it.top + it.h,
    );
    if (!hits.length) return null;
    return hits.reduce((a, b) => (a.top + a.h > b.top + b.h ? a : b));
  }, [cursor, showObjects]);

  const boxWidth = zoom === 'fit' ? '100%' : `${W * Number(zoom)}px`;

  return (
    <div className="space-y-3">
      {/* toolbar */}
      <div className="flex flex-wrap items-center gap-2">
        {isArena && (
          <Toggle on={objects} onChange={setObjects} title="Показать / скрыть предметы">
            Предметы
          </Toggle>
        )}
        {isArena && (
          <Toggle on={mask} onChange={setMask} title="Маска коллизий: стены по периметру + силуэты предметов">
            Коллизии
          </Toggle>
        )}
        {isArena && (
          <Toggle on={groups} onChange={setGroups} title="Рамки групп 2–4 предмета">
            Группы
          </Toggle>
        )}
        <Toggle on={zones} onChange={setZones} title="Игровая зона и свободный центр (28% площади)">
          Зоны
        </Toggle>
        <Toggle on={heroOn} onChange={setHeroOn} title="Токен героя 68 px — можно перетаскивать">
          Герой 68 px
        </Toggle>
        <div className="ml-auto">
          <Segmented<Zoom>
            value={zoom}
            onChange={setZoom}
            options={[
              { value: 'fit', label: 'Вписать' },
              { value: '1', label: '100%' },
              { value: '2', label: '200%' },
            ]}
          />
        </div>
      </div>

      {/* canvas */}
      <div
        className={cn(
          'frame-glow scrollbar-thin relative overflow-auto rounded-2xl border border-ink-700 bg-[#0d0c0a]',
          zoom !== 'fit' && 'max-h-[82vh]',
        )}
      >
        <div
          ref={boxRef}
          className="relative mx-auto select-none"
          style={{ width: boxWidth, maxWidth: zoom === 'fit' ? W : undefined }}
          onPointerMove={(e) => setCursor(toArena(e.clientX, e.clientY))}
          onPointerLeave={() => setCursor(null)}
        >
          <img
            src={src}
            alt={showObjects ? 'Арена «Кладбище» с предметами' : 'Пол арены со стенами, без предметов'}
            width={W}
            height={H}
            draggable={false}
            className="block h-auto w-full"
          />
          {showObjects && mask && (
            <img
              src={ASSETS.maskPng}
              alt=""
              draggable={false}
              className="pointer-events-none absolute inset-0 h-full w-full opacity-55 mix-blend-screen"
            />
          )}
          <svg viewBox={`0 0 ${W} ${H}`} className="pointer-events-none absolute inset-0 h-full w-full">
            {zones && (
              <g>
                <rect
                  x={P.x0}
                  y={P.y0}
                  width={P.x1 - P.x0}
                  height={P.y1 - P.y0}
                  fill="none"
                  stroke="#b4bf78"
                  strokeWidth={2}
                  strokeDasharray="10 7"
                />
                <text x={P.x0 + 8} y={P.y0 + 20} fill="#b4bf78" fontSize={15} fontFamily="Manrope, sans-serif" fontWeight={700}>
                  игровая зона {P.x1 - P.x0}×{P.y1 - P.y0}
                </text>
                <rect
                  x={C.x0}
                  y={C.y0}
                  width={C.x1 - C.x0}
                  height={C.y1 - C.y0}
                  fill="rgba(225,160,90,0.07)"
                  stroke="#e1a05a"
                  strokeWidth={2}
                  strokeDasharray="6 6"
                />
                <text x={C.x0 + 8} y={C.y0 + 20} fill="#e1a05a" fontSize={15} fontFamily="Manrope, sans-serif" fontWeight={700}>
                  свободный центр · {grave.stats.centerZonePct}% площади
                </text>
              </g>
            )}
            {showObjects &&
              groups &&
              groupBoxes.map(([id, g]) => (
                <g key={id}>
                  <rect
                    x={g.x0 - 6}
                    y={g.y0 - 6}
                    width={g.x1 - g.x0 + 12}
                    height={g.y1 - g.y0 + 12}
                    rx={10}
                    fill="rgba(236,227,205,0.04)"
                    stroke="#ece3cd"
                    strokeOpacity={0.75}
                    strokeWidth={1.6}
                    strokeDasharray="5 4"
                  />
                  <rect x={g.x0 - 6} y={g.y0 - 26} width={58} height={19} rx={5} fill="rgba(11,10,8,0.85)" />
                  <text x={g.x0 + 1} y={g.y0 - 12} fill="#ece3cd" fontSize={12} fontFamily="Manrope, sans-serif" fontWeight={700}>
                    {id} · {g.n} шт
                  </text>
                </g>
              ))}
            {hovered && (
              <rect
                x={hovered.left - 3}
                y={hovered.top - 3}
                width={hovered.w + 6}
                height={hovered.h + 6}
                rx={6}
                fill="none"
                stroke="#b4bf78"
                strokeWidth={1.5}
              />
            )}
          </svg>
          {heroOn && <HeroToken x={hero.x} y={hero.y} arenaW={W} arenaH={H} toArena={toArena} onMove={(p) => setHero({ x: clamp(p.x, 0, W), y: clamp(p.y, 0, H) })} />}
        </div>
      </div>

      {/* status + downloads */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <div className="min-h-[20px] font-mono text-xs text-bone-500">
          {cursor ? (
            <>
              x <span className="text-bone-200">{Math.round(cursor.x)}</span> · y <span className="text-bone-200">{Math.round(cursor.y)}</span>
              {hovered && (
                <>
                  {' '}
                  · <span className="text-moss-300">{typeInfo(hovered.type).ru}</span>{' '}
                  <span className="text-bone-400">
                    {hovered.sprite} · {hovered.w}×{hovered.h} px · группа {hovered.group}
                  </span>
                </>
              )}
            </>
          ) : (
            <span>
              {W}×{H} px · наведите на предмет, чтобы увидеть спрайт; героя можно перетаскивать
            </span>
          )}
        </div>
        <div className="ml-auto flex flex-wrap gap-2">
          {isArena ? (
            <>
              <Btn size="sm" variant="primary" onClick={() => triggerDownload(ASSETS.arenaPng, `grave_arena_${SIZE}.png`)}>
                <DownloadIcon /> Арена PNG {W}×{H}
              </Btn>
              <Btn size="sm" onClick={() => triggerDownload(ASSETS.maskPng, `grave_arena_mask_${SIZE}.png`)}>
                <DownloadIcon /> Маска коллизий PNG
              </Btn>
              <Btn size="sm" onClick={() => downloadBlob(new Blob([layoutRaw], { type: 'application/json' }), 'grave_layout.json')}>
                <DownloadIcon /> layout.json
              </Btn>
            </>
          ) : (
            <Btn size="sm" variant="primary" onClick={() => triggerDownload(ASSETS.floorPng, `grave_floor_${SIZE}.png`)}>
              <DownloadIcon /> Фон PNG {W}×{H}
            </Btn>
          )}
        </div>
      </div>
    </div>
  );
}
