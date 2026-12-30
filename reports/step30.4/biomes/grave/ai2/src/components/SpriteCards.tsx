import { grave, silSrc, spriteSrc, typeInfo } from '@/lib/assets';
import { triggerDownload } from '@/lib/download';
import { cn } from '@/utils/cn';
import { HeroRing } from './Hero';
import { Btn, DownloadIcon } from './ui';

export function SpriteGrid({ scale }: { scale: 1 | 2 }) {
  return (
    <div className={cn('grid gap-4', scale === 1 ? 'sm:grid-cols-2 xl:grid-cols-3' : 'lg:grid-cols-2')}>
      {grave.types.map((t, i) => (
        <TypeCard key={t.id} typeId={t.id} index={i + 1} scale={scale} />
      ))}
    </div>
  );
}

function TypeCard({ typeId, index, scale }: { typeId: string; index: number; scale: 1 | 2 }) {
  const t = typeInfo(typeId);
  const variants = grave.sprites.filter((s) => s.type === typeId);
  const uses = grave.layout.filter((l) => l.type === typeId).length;
  return (
    <article className="flex flex-col rounded-2xl border border-ink-700 bg-ink-900/70 p-4 transition-colors hover:border-ink-600">
      <header className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="text-[10px] font-semibold uppercase tracking-[0.24em] text-bone-500">
            {String(index).padStart(2, '0')} · {t.en}
          </div>
          <h3 className="mt-1 font-display text-lg leading-tight text-bone-50">{t.ru}</h3>
        </div>
        <div className="flex shrink-0 flex-col items-end gap-1">
          <span className="rounded-full border border-ink-600 px-2 py-0.5 text-[10px] text-bone-400">на арене ×{uses}</span>
          <span className="rounded-full border border-ink-600 px-2 py-0.5 text-[10px] text-bone-400">
            {t.tall ? 'высокий' : 'плоский'}
          </span>
        </div>
      </header>

      <div
        className="checker scrollbar-thin mt-3 flex flex-1 items-end justify-center gap-5 overflow-x-auto rounded-xl px-4 pb-3 pt-5"
        style={{ minHeight: 150 * scale }}
      >
        {variants.map((v) => (
          <figure key={v.id} className="flex shrink-0 flex-col items-center gap-1.5">
            <img
              src={spriteSrc(v.id)}
              alt={`${t.ru}, вариант ${v.variant.toUpperCase()}`}
              width={v.w * scale}
              height={v.h * scale}
              style={{ width: v.w * scale, height: v.h * scale }}
              draggable={false}
            />
            <figcaption className="font-mono text-[10px] text-bone-400">
              {v.variant.toUpperCase()} · {v.w}×{v.h}
            </figcaption>
          </figure>
        ))}
        <HeroRing scale={scale} />
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {variants.map((v) => (
          <Btn key={v.id} size="sm" onClick={() => triggerDownload(spriteSrc(v.id), `${v.id}.png`)}>
            <DownloadIcon /> {v.id}.png
          </Btn>
        ))}
      </div>
    </article>
  );
}

export function SilhouetteGrid({ scale, inverted }: { scale: 1 | 2; inverted: boolean }) {
  return (
    <div
      className={cn(
        'grid gap-3',
        scale === 1 ? 'grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6' : 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3',
      )}
    >
      {grave.sprites.map((s) => (
        <figure key={s.id} className="flex flex-col rounded-xl border border-ink-700 bg-ink-900/70 p-2">
          <div
            className={cn('flex items-center justify-center overflow-hidden rounded-lg', inverted ? 'checker' : 'checker-light')}
            style={{ height: 136 * scale }}
          >
            <img
              src={silSrc(s.id)}
              alt={`Силуэт: ${typeInfo(s.type).ru} ${s.variant.toUpperCase()}`}
              draggable={false}
              style={{ width: s.w * scale, height: s.h * scale, maxWidth: '100%', objectFit: 'contain', filter: inverted ? 'invert(1)' : undefined }}
            />
          </div>
          <figcaption className="mt-2 flex items-center justify-between gap-2 px-1">
            <span className="min-w-0">
              <span className="block truncate text-xs text-bone-200">
                {typeInfo(s.type).ru} {s.variant.toUpperCase()}
              </span>
              <span className="block font-mono text-[10px] text-bone-500">
                {s.w}×{s.h}
              </span>
            </span>
            <button
              type="button"
              onClick={() => triggerDownload(silSrc(s.id), `${s.id}_sil.png`)}
              title={`Скачать ${s.id}_sil.png`}
              className="grid h-8 w-8 shrink-0 place-items-center rounded-lg border border-ink-600 text-bone-300 transition-colors hover:border-ink-500 hover:bg-ink-800 hover:text-bone-50"
            >
              <DownloadIcon />
            </button>
          </figcaption>
        </figure>
      ))}
    </div>
  );
}
