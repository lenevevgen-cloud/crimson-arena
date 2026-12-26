import { useMemo } from 'react';
import type { EnemyDef } from '../game/enemies';
import { downloadCanvas, frameURL, iconCanvas, iconURL, scaleCanvas, sheetCanvas } from '../game/sprites';

/** Целочисленный масштаб кадра на странице (пиксель-перфект). */
const SCALE = 2;

export default function EnemyCard({ enemy }: { enemy: EnemyDef }) {
  const icon = useMemo(() => iconURL(enemy), [enemy]);
  const rows = useMemo(
    () => enemy.anims.map((a) => ({ anim: a, urls: a.labels.map((_, i) => frameURL(enemy, a, i)) })),
    [enemy],
  );
  const frameCount = enemy.anims.reduce((n, a) => n + a.labels.length, 0);
  const frameSize = enemy.size * SCALE;

  const exportSheet = () => downloadCanvas(sheetCanvas(enemy), `${enemy.id}-sheet.png`);
  const exportIcon = () => {
    const src = iconCanvas(enemy);
    const factor = Math.max(1, Math.floor(256 / src.width));
    downloadCanvas(scaleCanvas(src, factor), `${enemy.id}-icon.png`);
  };

  const isBoss = enemy.kind === 'boss';

  return (
    <article className="rounded-2xl border border-[#2b2733] bg-[#15131b] p-5 shadow-lg shadow-black/40">
      <header className="flex flex-col gap-4 sm:flex-row sm:items-start">
        {/* Иконка кодекса крупно */}
        <div className="flex shrink-0 flex-col items-center gap-3">
          <div className="flex h-40 w-40 items-center justify-center rounded-xl border border-[#2b2733] bg-[#0f0e14]">
            <img src={icon} alt={`${enemy.name} — иконка`} className="max-h-36 max-w-36" style={{ imageRendering: 'pixelated' }} />
          </div>
          {/* Превью 40 px — проверка читаемости в кодексе */}
          <div className="flex items-center gap-2 text-[11px] text-stone-500">
            <div className="flex h-10 w-10 items-center justify-center rounded border border-[#2b2733] bg-[#0f0e14]">
              <img src={icon} alt="" width={40} height={40} className="h-10 w-10 object-contain" style={{ imageRendering: 'auto' }} />
            </div>
            40 px
          </div>
        </div>

        <div className="min-w-0 flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-2xl font-semibold tracking-tight text-[#e6dccb]">{enemy.name}</h2>
            <span
              className={`rounded px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider ${
                isBoss ? 'bg-[#4a1d24] text-[#e0a08a]' : 'bg-[#2a2630] text-stone-400'
              }`}
            >
              {isBoss ? 'босс' : 'враг'}
            </span>
          </div>
          <p className="text-sm text-stone-400">{enemy.role}</p>
          <p className="text-sm leading-relaxed text-stone-300">{enemy.blurb}</p>
          <p className="text-xs text-stone-500">
            Кадр {enemy.size}×{enemy.size} px · кадров: {frameCount}
          </p>
          <div className="flex flex-wrap gap-2 pt-1">
            <button
              onClick={exportSheet}
              className="rounded-lg border border-[#3a3442] bg-[#22202a] px-3 py-1.5 text-xs text-stone-200 transition hover:bg-[#2c2935]"
            >
              Лист PNG
            </button>
            <button
              onClick={exportIcon}
              className="rounded-lg border border-[#3a3442] bg-[#22202a] px-3 py-1.5 text-xs text-stone-200 transition hover:bg-[#2c2935]"
            >
              Иконка PNG
            </button>
          </div>
        </div>
      </header>

      {/* Лист спрайтов: строки = состояния, колонки = кадры */}
      <div className="mt-5 space-y-5">
        {rows.map(({ anim, urls }) => (
          <section key={anim.key}>
            <h3 className="mb-2 text-xs font-medium uppercase tracking-widest text-[#b08d6a]">
              {anim.label} <span className="text-stone-600">· {urls.length} кад.</span>
            </h3>
            <div className="flex gap-3 overflow-x-auto pb-2">
              {urls.map((url, i) => (
                <figure key={`${anim.key}-${i}`} className="flex shrink-0 flex-col items-center gap-1.5">
                  <div
                    className="flex items-center justify-center rounded-md border border-[#262330] bg-[#100f15]"
                    style={{ width: frameSize + 8, height: frameSize + 8 }}
                  >
                    <img
                      src={url}
                      alt={`${enemy.name}, кадр ${i + 1}, ${anim.label}`}
                      width={frameSize}
                      height={frameSize}
                      style={{ imageRendering: 'pixelated', width: frameSize, height: frameSize }}
                    />
                  </div>
                  <figcaption className="text-center text-[11px] leading-snug text-stone-400" style={{ width: frameSize + 8 }}>
                    <span className="text-stone-200">{enemy.name}</span> · кадр {String(i + 1).padStart(2, '0')} ·{' '}
                    {anim.label.split(' · ')[0]}: {anim.labels[i]}
                  </figcaption>
                </figure>
              ))}
            </div>
          </section>
        ))}
      </div>
    </article>
  );
}
