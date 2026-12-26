import { useEffect, useMemo, useRef, useState } from 'react';
import { Eye, Grid2X2, Layers } from 'lucide-react';
import { CLASSES } from '../art/meta';
import { ClassId } from '../art/characters';
import { getCachedGrid } from './SpriteCanvas';
import { gridToCanvas } from '../utils/export';

// Renders a true 30x30 nearest-neighbor downsample (alpha/crisp pixels), displayed at any integer zoom.
function ThirtyCanvas({
  classId,
  premium,
  displaySize,
  mode,
}: {
  classId: ClassId;
  premium: boolean;
  displaySize: number;
  mode: 'color' | 'darkSil' | 'cyanSil';
}) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const c = ref.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    ctx.imageSmoothingEnabled = false;

    // Offscreen 30x30 buffer using nearest-neighbor sampling from 64x64
    const off = document.createElement('canvas');
    off.width = 30;
    off.height = 30;
    const octx = off.getContext('2d')!;
    octx.imageSmoothingEnabled = false;
    octx.drawImage(gridToCanvas(getCachedGrid(classId, premium, false)), 0, 0, 30, 30);

    if (mode === 'color') {
      ctx.drawImage(off, 0, 0);
    } else {
      const im = octx.getImageData(0, 0, 30, 30);
      for (let i = 0; i < 30 * 30; i++) {
        const a = im.data[i * 4 + 3];
        if (a > 0) {
          const col = mode === 'darkSil' ? [28, 31, 46] : [159, 216, 240];
          im.data[i * 4] = col[0];
          im.data[i * 4 + 1] = col[1];
          im.data[i * 4 + 2] = col[2];
          im.data[i * 4 + 3] = 255;
        }
      }
      ctx.putImageData(im, 0, 0);
    }
  }, [classId, premium, mode]);

  return (
    <canvas
      ref={ref}
      width={30}
      height={30}
      className="pixelated block"
      style={{ width: displaySize, height: displaySize }}
    />
  );
}

function computeIoU(aId: ClassId, bId: ClassId, premium: boolean): number {
  const a = getCachedGrid(aId, premium, false);
  const b = getCachedGrid(bId, premium, false);
  let inter = 0;
  let union = 0;
  for (let i = 0; i < 64 * 64; i++) {
    const x = a.buf[i] !== 0;
    const y = b.buf[i] !== 0;
    if (x && y) inter++;
    if (x || y) union++;
  }
  return union ? inter / union : 1;
}

export function SilhouetteTab() {
  const [premium, setPremium] = useState(false);
  const [board, setBoard] = useState<'floor' | 'contrast'>('floor');

  const matrix = useMemo(() => {
    return CLASSES.map((a) => CLASSES.map((b) => (a.id === b.id ? 1 : computeIoU(a.id, b.id, premium))));
  }, [premium]);

  const avgIou = useMemo(() => {
    const vals: number[] = [];
    matrix.forEach((row, i) => row.forEach((v, j) => i !== j && vals.push(v)));
    return vals.reduce((s, v) => s + v, 0) / vals.length;
  }, [matrix]);

  return (
    <div className="space-y-4">
      <div className="panel flex flex-wrap items-center justify-between gap-3 rounded-lg px-4 py-3">
        <div>
          <h2 className="font-display text-base font-bold text-[#efeaf6]">Проверка силуэтов: читаемость в 30×30</h2>
          <p className="text-xs text-[#a9a2ba]">
            Не перекраска одного тела — у каждого класса своя форма головы, плеч, оружия и стойки. Контур отрисован честным даунсемплом до 30×30 (без новых пикселей).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex rounded-md border border-[#2a2432] bg-[#141018] p-0.5 font-mono text-xs">
            <button
              onClick={() => setPremium(false)}
              className={`rounded px-3 py-1.5 ${!premium ? 'bg-[#6b7fb0] text-[#141018]' : 'text-[#a9b0c8]'}`}
            >
              База
            </button>
            <button
              onClick={() => setPremium(true)}
              className={`rounded px-3 py-1.5 ${premium ? 'bg-[#d4a437] text-[#141018]' : 'text-[#d4a437]'}`}
            >
              Премиум
            </button>
          </div>
          <button
            onClick={() => setBoard((b) => (b === 'floor' ? 'contrast' : 'floor'))}
            className="btn-ghost flex items-center gap-1.5 rounded-md px-3 py-1.5 font-mono text-xs"
          >
            <Layers size={13} /> {board === 'floor' ? 'Фон плашки #6b7fb0' : 'Фон плашки светлый'}
          </button>
        </div>
      </div>

      {/* Pure contour side-by-side */}
      <div className="panel rounded-lg p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Eye size={16} className="text-[#9fd8f0]" />
            <span className="font-display text-sm font-bold">Чистый силуэт без цвета — только контур (30×30 → ×7)</span>
          </div>
          <span className="font-mono text-xs text-[#9fd8f0]">Среднее перекрытие IoU: {(avgIou * 100).toFixed(1)}%</span>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {CLASSES.map((m) => (
            <div key={m.id} className="panel-floor rounded-lg p-4 text-center">
              <div className="mb-1 font-display text-sm font-bold text-[#efeaf6]">{m.name}</div>
              <div className="mb-4 font-mono text-[11px] uppercase tracking-wider text-[#9fd8f0]">{m.enName}</div>
              <div
                className="mx-auto flex w-fit items-center justify-center rounded p-2"
                style={{ backgroundColor: board === 'floor' ? '#6b7fb0' : '#e7e3f0' }}
              >
                <ThirtyCanvas classId={m.id} premium={premium} displaySize={210} mode="darkSil" />
              </div>
              <p className="mt-3 text-left text-xs leading-relaxed text-[#c9c3d6]">{m.contourRu}</p>
            </div>
          ))}
        </div>
        <p className="mt-3 text-center font-mono text-[11px] text-[#8f89a3]">
          Фигуры тёмным тоном #1c1f2e — ровно та же информация, что видит игрок за 0.1 секунды боя.
        </p>
      </div>

      {/* Color at 30px: 1:1 and enlarged */}
      <div className="panel rounded-lg p-5">
        <div className="mb-4 flex items-center gap-2">
          <Grid2X2 size={16} className="text-[#f2a25c]" />
          <span className="font-display text-sm font-bold">Цветной спрайт в 30×30 на игровом полу #141018</span>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {CLASSES.map((m) => (
            <div key={m.id} className="panel-floor rounded-lg p-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-display text-sm font-bold">{m.name}</div>
                  <div className="text-xs text-[#a9a2ba]">{m.roleRu}</div>
                </div>
                <span className="rounded bg-[#221d2b] px-2 py-1 font-mono text-[10px] text-[#9fd8f0]">{m.code}</span>
              </div>
              <div className="mt-3 flex items-end justify-around rounded bg-[#141018] px-3 py-4">
                <div className="flex flex-col items-center gap-2">
                  <div className="flex h-32 w-32 items-end justify-center">
                    <ThirtyCanvas classId={m.id} premium={premium} displaySize={30} mode="color" />
                  </div>
                  <span className="font-mono text-[10px] text-[#9fd8f0]">1:1 (30px)</span>
                </div>
                <div className="flex flex-col items-center gap-2">
                  <ThirtyCanvas classId={m.id} premium={premium} displaySize={128} mode="color" />
                  <span className="font-mono text-[10px] text-[#8f89a3]">те же пиксели ×4</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Pairwise overlap matrix */}
      <div className="panel rounded-lg p-5">
        <h3 className="font-display text-sm font-bold">Матрица перекрытия контуров (IoU масок 64×64)</h3>
        <p className="mb-4 mt-1 text-xs text-[#a9a2ba]">
          Доля общих непрозрачных пикселей при наложении в одной точке. Чем ниже число вне диагонали — тем меньше два силуэта похожи друг на друга.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full max-w-xl border-collapse font-mono text-xs">
            <thead>
              <tr>
                <th className="p-2 text-left text-[#8f89a3]">Класс</th>
                {CLASSES.map((m) => (
                  <th key={m.id} className="p-2 text-center font-semibold text-[#9fd8f0]">
                    {m.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {CLASSES.map((row, i) => (
                <tr key={row.id}>
                  <td className="p-2 font-semibold text-[#efeaf6]">{row.name}</td>
                  {matrix[i].map((val, j) => (
                    <td key={j} className="p-1.5">
                      <div
                        className={`rounded py-2 text-center ${i === j ? 'bg-[#2a2432] text-[#8f89a3]' : 'border border-[#2a2432] bg-[#141018] text-[#f2a25c]'}`}
                      >
                        {(val * 100).toFixed(1)}%
                      </div>
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
