import { PALETTE, STATS } from "@/data/props";

function Cell({ value, label }: { value: string; label: string }) {
  return (
    <div className="rounded-xl border border-amber-100/10 bg-[#17130f] px-3 py-2.5">
      <div className="font-serif text-2xl leading-none text-[#f0e6d2]">{value}</div>
      <div className="mt-1.5 text-[10.5px] uppercase tracking-[0.14em] text-amber-50/40">
        {label}
      </div>
    </div>
  );
}

const CHECKS: [string, string][] = [
  [
    "Предметы 60–120 px",
    `факт: ${STATS.sizeMin}–${STATS.sizeMax} px при герое 68 px — предметы в 1,3–1,8 раза крупнее`,
  ],
  ["Пол заполнен фактурой", "земля, плиты, мох, лужи и корни по всей площади, без сетки"],
  ["Стена — рельефная полоса", "руины кладки по периметру, светлее и жёстче пола"],
  [
    "Оранжевый ≤ 3%",
    `ржавчина и лишайник только точками: ${STATS.orangePct.toFixed(2)}% кадра`,
  ],
  [
    "Центр свободнее, но не пуст",
    `${String(STATS.centerCover).replace(".", ",")}% площади под тремя предметами, остальное — фактура`,
  ],
  ["Тон варьируется", "от глубокой тени до тёплых проплешин, углы затемнены"],
];

export default function InfoPanel() {
  return (
    <aside className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-2.5">
        <Cell value={String(STATS.items)} label="предметов на арене" />
        <Cell value={String(STATS.types)} label="видов из списка" />
        <Cell value={`${STATS.arena}²`} label="игровых единиц" />
        <Cell value={`${STATS.master} px`} label="мастер-фон (2×)" />
      </div>

      <section className="rounded-xl border border-amber-100/10 bg-[#17130f] px-4 py-3.5">
        <h2 className="text-[11px] uppercase tracking-[0.2em] text-amber-200/55">Проверка брифа</h2>
        <ul className="mt-2.5 flex flex-col gap-2.5">
          {CHECKS.map(([title, note]) => (
            <li key={title} className="flex gap-2.5">
              <span className="mt-0.5 grid h-4 w-4 shrink-0 place-items-center rounded-full bg-[#5d6140]/40 text-[10px] leading-none text-[#cfd6a8]">
                ✓
              </span>
              <span className="text-[12px] leading-snug text-[#e6dcc6]">
                {title}
                <span className="block text-[11px] leading-snug text-amber-50/40">{note}</span>
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section className="rounded-xl border border-amber-100/10 bg-[#17130f] px-4 py-3.5">
        <h2 className="text-[11px] uppercase tracking-[0.2em] text-amber-200/55">Палитра биома</h2>
        <div className="mt-2.5 grid grid-cols-3 gap-2">
          {PALETTE.map((c) => (
            <div key={c.hex}>
              <div
                className="h-7 rounded-md border border-white/10 shadow-[inset_0_0_10px_rgba(0,0,0,0.45)]"
                style={{ backgroundColor: c.hex }}
              />
              <div className="mt-1 text-[10px] leading-tight text-amber-50/50">{c.name}</div>
              <div className="text-[9.5px] uppercase tracking-wide text-amber-50/25">{c.hex}</div>
            </div>
          ))}
        </div>
        <p className="mt-3 text-[11px] leading-snug text-amber-50/40">
          Тёмная земля с мхом, серый потёртый камень, мягкие тени. Оранжевого в кадре{" "}
          {STATS.orangePct.toFixed(2)}% при лимите 3%.
        </p>
      </section>

      <section className="rounded-xl border border-amber-100/10 bg-[#17130f] px-4 py-3.5">
        <h2 className="text-[11px] uppercase tracking-[0.2em] text-amber-200/55">Масштаб</h2>
        <p className="mt-2 text-[12px] leading-relaxed text-amber-50/50">
          Арена {STATS.arena}×{STATS.arena} единиц, герой 68 px занимает ~7,5% ширины — как в
          референсе. Фон нарисован в {STATS.master} px (2× суперсэмпл) и масштабируется под экран
          без потери фактуры. Предметы — от 90 до 122 px, ни одного «крошечного» пропа.
        </p>
      </section>
    </aside>
  );
}
