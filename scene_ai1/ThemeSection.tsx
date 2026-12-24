import PixelPlate from './PixelPlate';
import ScenePlate from './ScenePlate';
import Reveal from './Reveal';
import { drawTileSample } from '../art/tiles';
import { DECOR } from '../art/decor';
import { ART, type Theme } from '../data/themes';

export default function ThemeSection({ theme }: { theme: Theme }) {
  const P = ART[theme.level];

  return (
    <section id={`l${theme.level}`} className="scroll-mt-20 border-t border-[#2a3050] pt-10">
      <div className="grid gap-8 lg:grid-cols-[minmax(0,25rem)_minmax(0,1fr)]">
        {/* ── текстовая колонка (липкая) ─────────────── */}
        <div className="lg:sticky lg:top-6 lg:self-start">
          <div className="flex items-end gap-3">
            <span className="disp text-[54px] leading-[0.8] text-[#4a5b8c]">{String(theme.level).padStart(2, '0')}</span>
            <span className="micro pb-1 text-[#9fd8f0]">{theme.id}</span>
          </div>
          <h3 className="disp mt-2 text-[27px] leading-tight text-[#e8ecf7]">{theme.title}</h3>

          <div className="mt-3 flex flex-wrap items-center gap-2 font-mono text-[11px]">
            <span className="border border-[#2a3050] px-1.5 py-0.5 text-[#8f9cc4]">база пола {P.base}</span>
            <span className="border border-[#2a3050] px-1.5 py-0.5 text-[#8f9cc4]">
              {theme.scene.obstacles.filter((o) => o.k === 'C').length} колонн ·{' '}
              {theme.scene.obstacles.filter((o) => o.k === 'K').length} ящиков
            </span>
          </div>

          <p className="mt-4 text-[13px] leading-6 text-[#a9b4d4]">
            <b className="micro mr-2 text-[#6b7fb0]">пол</b>
            {theme.concept}
          </p>

          <p className="mt-3 border-l border-[#e2653f] pl-3 text-[12px] leading-5 text-[#8f9cc4]">{theme.baseNote}</p>

          <table className="mt-4 w-full border-collapse font-mono text-[11px]">
            <thead>
              <tr className="border-y border-[#2a3050] text-left">
                <th className="micro py-1 font-medium text-[#6b7fb0]">вариант</th>
                <th className="micro py-1 font-medium text-[#6b7fb0]">раскладка</th>
              </tr>
            </thead>
            <tbody>
              {theme.variants.map((v) => (
                <tr key={v.code} className="border-b border-[#21263a] align-top">
                  <td className="py-1.5 pr-2 text-[#9fd8f0]">{v.code}</td>
                  <td className="py-1.5 text-[#8f9cc4]">
                    {v.name}
                    <span className="block text-[#5f6b93]">{v.note}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* ── плашки арта ────────────────────────────── */}
        <div>
          <p className="micro mb-2 text-[#6b7fb0]">ПЛ-1 · пол, образцы тайла 48×48 · наведите — силуэт</p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            {theme.variants.map((v) => (
              <PixelPlate
                key={v.code}
                w={48}
                h={48}
                scale={4}
                code={v.code}
                title={v.name}
                meta={`пепел ${Math.round(v.cfg.ash * 100)}%`}
                fileName={`tile-l${theme.level}-${v.cfg.seed}.png`}
                render={(p) => drawTileSample(p, P, v.cfg)}
                deps={[v.cfg]}
              />
            ))}
          </div>

          <p className="micro mb-2 mt-6 text-[#6b7fb0]">ПЛ-2 · каталог декора · без коллизий</p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
            {theme.decor.map((id, i) => {
              const d = DECOR[id];
              return (
                <PixelPlate
                  key={id}
                  w={d.w}
                  h={d.h}
                  scale={3}
                  code={`${theme.level}.${i + 1} · ${d.role}`}
                  title={d.name}
                  meta={d.lum}
                  fileName={`decor-${d.id}.png`}
                  render={(p) => d.draw(p, P)}
                  deps={[id, theme.level]}
                />
              );
            })}
          </div>

          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {theme.decor.map((id) => {
              const d = DECOR[id];
              return (
                <div key={`t-${id}`} className="border border-[#2a3050] bg-[#171a27] p-3">
                  <p className="font-mono text-[12px] leading-5 text-[#a9b4d4]">
                    <b className="text-[#e8ecf7]">{d.name}</b>
                    <span className="ml-2 text-[#5f6b93]">
                      {d.w}×{d.h} px
                    </span>
                  </p>
                  <p className="mt-1 text-[12px] leading-5 text-[#8f9cc4]">
                    <span className="micro mr-2 text-[#6b7fb0]">силуэт</span>
                    {d.silhouette}
                  </p>
                  <p className="mt-1 text-[12px] leading-5 text-[#8f9cc4]">
                    <span className="micro mr-2 text-[#6b7fb0]">где</span>
                    {d.where}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <Reveal className="mt-6">
        <ScenePlate theme={theme} />
      </Reveal>
    </section>
  );
}
