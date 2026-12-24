import { useEffect, useMemo, useRef, useState } from 'react';
import { Pix } from '../art/engine';

type Props = {
  w: number;
  h: number;
  render: (p: Pix) => void;
  deps: React.DependencyList;
  scale?: number;
  code: string;
  title: string;
  meta?: string;
  fileName: string;
  audit?: boolean;
  silhouette?: boolean;
  className?: string;
};

function download(canvas: HTMLCanvasElement, name: string) {
  const a = document.createElement('a');
  a.download = name;
  a.href = canvas.toDataURL('image/png');
  a.click();
}

function AuditList({ pix }: { pix: Pix }) {
  const [open, setOpen] = useState(false);
  const list = useMemo(() => pix.audit(), [pix]);
  const top = list.slice(0, 8);
  return (
    <div className="mt-2 border-t border-[#2a3050] pt-2">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <span className="micro text-[#6b7fb0]">аудит · {list.length} тонов</span>
        {top.map((e) => (
          <span key={e.hex} className="flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-[#8f9cc4]">
            <i className="inline-block h-2.5 w-2.5 border border-[#2a3050]" style={{ background: e.hex }} />
            {e.hex}
            <b className="font-medium text-[#5f6b93]">{e.count.toLocaleString('ru-RU')}</b>
          </span>
        ))}
        {list.length > 8 && (
          <button className="micro text-[#9fd8f0] underline decoration-dotted underline-offset-2" onClick={() => setOpen(!open)}>
            {open ? 'свернуть' : `+${list.length - 8}`}
          </button>
        )}
      </div>
      {open && (
        <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1">
          {list.map((e) => (
            <span key={e.hex} className="flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-[#6f7ba6]">
              <i className="inline-block h-2.5 w-2.5 border border-[#2a3050]" style={{ background: e.hex }} />
              {e.hex} {e.count.toLocaleString('ru-RU')}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default function PixelPlate({
  w,
  h,
  render,
  deps,
  scale = 3,
  code,
  title,
  meta,
  fileName,
  audit = true,
  silhouette = true,
  className = '',
}: Props) {
  const ref = useRef<HTMLCanvasElement>(null);
  const [pin, setPin] = useState(false);
  const [hover, setHover] = useState(false);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const pix = useMemo(() => {
    const p = new Pix(w, h);
    render(p);
    return p;
  }, deps);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const sil = useMemo(() => pix.silhouette('#6b7fb0'), [pix]);

  const showSil = silhouette && (hover || pin);

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, w, h);
    ctx.putImageData((showSil ? sil : pix).imageData(), 0, 0);
  }, [pix, sil, showSil, w, h]);

  return (
    <figure
      className={`group relative border border-[#2a3050] bg-[#171a27] p-3 transition-colors duration-200 hover:border-[#4a5b8c] ${className}`}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
    >
      <figcaption className="mb-2 flex items-baseline justify-between gap-2 border-b border-[#2a3050] pb-1.5">
        <span className="micro text-[#9fd8f0]">{code}</span>
        <span className="truncate font-mono text-[11px] text-[#8f9cc4]">{title}</span>
      </figcaption>

      <div className="flex min-h-[120px] items-center justify-center overflow-hidden bg-[#12141d] py-2">
        <canvas
          ref={ref}
          width={w}
          height={h}
          className="pixelated block max-w-full"
          style={{ width: w * scale, height: 'auto' }}
        />
      </div>

      <div className="mt-2 flex items-center justify-between gap-2">
        <span className="font-mono text-[11px] tabular-nums text-[#5f6b93]">
          {w}×{h} px {meta ? `· ${meta}` : ''}
        </span>
        <span className="flex items-center gap-2">
          {silhouette && (
            <button
              className="micro border border-[#2a3050] px-1.5 py-0.5 text-[#8f9cc4] transition-colors hover:border-[#9fd8f0] hover:text-[#9fd8f0] aria-pressed:border-[#9fd8f0]"
              aria-pressed={pin}
              onClick={() => setPin(!pin)}
            >
              силуэт
            </button>
          )}
          <button
            className="micro border border-[#2a3050] px-1.5 py-0.5 text-[#8f9cc4] transition-colors hover:border-[#e2653f] hover:text-[#e2653f]"
            onClick={() => ref.current && download(ref.current, fileName)}
          >
            png ↓
          </button>
        </span>
      </div>

      {audit && <AuditList pix={pix} />}
    </figure>
  );
}
