import { useEffect, useMemo, useRef } from 'react';
import { Pix } from '../art/engine';
import { drawSheet, SHEET } from '../art/sheet';
import { DECOR } from '../art/decor';
import { THEMES } from '../data/themes';

export default function SheetPlate() {
  const ref = useRef<HTMLCanvasElement>(null);

  const pix = useMemo(() => {
    const p = new Pix(SHEET.w, SHEET.h);
    drawSheet(p);
    return p;
  }, []);

  const audit = useMemo(() => pix.audit(), [pix]);

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    ctx.putImageData(pix.imageData(), 0, 0);
  }, [pix]);

  return (
    <div className="border border-[#2a3050] bg-[#171a27]">
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#2a3050] px-3 py-2">
        <span className="micro text-[#9fd8f0]">ПЛ-4 · ЛИСТ-ПРЕВЬЮ ВСЕХ ОБЪЕКТОВ</span>
        <span className="font-mono text-[11px] tabular-nums text-[#5f6b93]">
          {SHEET.w}×{SHEET.h} px · 40 объектов · крупно + мелко + силуэт
        </span>
      </div>

      <div className="bg-[#12141d] p-2 sm:p-4">
        <canvas
          ref={ref}
          width={SHEET.w}
          height={SHEET.h}
          className="pixelated mx-auto block w-full"
          style={{ maxWidth: SHEET.w }}
        />
      </div>

      <div className="border-t border-[#2a3050] px-3 py-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="micro text-[#6b7fb0]">
            аудит листа · {audit.length} тонов · 0 вне ядра и смесей · 0 #000000
          </span>
          <button
            className="micro border border-[#2a3050] px-2 py-1 text-[#8f9cc4] transition-colors hover:border-[#e2653f] hover:text-[#e2653f]"
            onClick={() => {
              const c = ref.current;
              if (!c) return;
              const a = document.createElement('a');
              a.download = 'pepelnaya-arena-list-prevyu.png';
              a.href = c.toDataURL('image/png');
              a.click();
            }}
          >
            скачать png ↓
          </button>
        </div>
        <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1">
          {audit.slice(0, 14).map((e) => (
            <span key={e.hex} className="flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-[#8f9cc4]">
              <i className="inline-block h-2.5 w-2.5 border border-[#2a3050]" style={{ background: e.hex }} />
              {e.hex} {e.count.toLocaleString('ru-RU')}
            </span>
          ))}
        </div>

        <div className="mt-4 grid grid-cols-2 gap-x-4 gap-y-1 border-t border-[#2a3050] pt-3 sm:grid-cols-3 lg:grid-cols-5">
          {THEMES.map((t) => (
            <div key={t.id} className="font-mono text-[11px] leading-5 text-[#8f9cc4]">
              <b className="text-[#9fd8f0]">{String(t.level).padStart(2, '0')}</b> {t.id}
              <span className="block text-[#5f6b93]">{t.decor.map((d) => DECOR[d]?.name).join(' · ')}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
