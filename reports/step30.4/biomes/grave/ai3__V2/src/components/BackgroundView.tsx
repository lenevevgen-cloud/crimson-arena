import { ARENA_H, ARENA_W, FLOOR, STATS } from "@/data/props";

const NOTES: [string, string][] = [
  ["Пол", "Тёмная земля, битый камень, оливковый мох, корни и тёмные лужи — фактура по всей площади, без ровной сетки."],
  ["Стена", "Рельефная полоса руин по периметру прямоугольника: кладка со сколами, мхом и осыпями; светлее и жёстче пола."],
  ["Проёмы", "Разрушенные ворота по центру верхней и нижней стены — читаемые входы на арену."],
  ["Свет", "Приглушённые тёплые пятна, холодные сырые тени, углы уходят в затемнение."],
];

export default function BackgroundView() {
  return (
    <div>
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="font-serif text-xl text-[#efe6d4]">Фон и стена без предметов</h2>
          <p className="mt-1 max-w-2xl text-sm leading-relaxed text-amber-50/45">
            Отдельный слой: пол и рельефная стена по периметру. Предметов и героя на нём нет.
          </p>
        </div>
        <a
          href={FLOOR}
          download={`grave_arena_floor_${ARENA_W}x${ARENA_H}.webp`}
          className="rounded-full border border-amber-200/25 bg-amber-100/5 px-4 py-1.5 text-[12px] tracking-wide text-amber-100/80 no-underline transition-colors hover:border-amber-200/50 hover:bg-amber-200/10"
        >
          ↓ фон · WebP {STATS.masterW}×{STATS.masterH}
        </a>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="overflow-hidden rounded-2xl border border-amber-100/10 bg-[#0d0b08] p-2 shadow-[0_36px_90px_-36px_rgba(0,0,0,0.95)] sm:p-3">
          <img
            src={FLOOR}
            alt="Фон арены без предметов"
            draggable={false}
            className="w-full rounded-xl object-cover"
            style={{ aspectRatio: `${ARENA_W} / ${ARENA_H}` }}
          />
        </div>

        <aside className="flex flex-col gap-3">
          {NOTES.map(([title, text]) => (
            <div key={title} className="rounded-xl border border-amber-100/10 bg-[#17130f] px-4 py-3">
              <h3 className="text-[12px] uppercase tracking-[0.18em] text-amber-200/60">{title}</h3>
              <p className="mt-1 text-[12.5px] leading-relaxed text-amber-50/50">{text}</p>
            </div>
          ))}
          <div className="rounded-xl border border-amber-100/10 bg-[#17130f] px-4 py-3">
            <h3 className="text-[12px] uppercase tracking-[0.18em] text-amber-200/60">Тон</h3>
            <p className="mt-1 text-[12.5px] leading-relaxed text-amber-50/50">
              Средняя яркость пола {STATS.lumaFloor.toFixed(2)} (0–1), разброс по площади{" "}
              {STATS.tileLumaMin.toFixed(2)}–{STATS.tileLumaMax.toFixed(2)}: тёмные пятна, мох и
              сырые проплешины чередуются, световые акценты приглушены.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
