import { Sun, Layers, ArrowDownToLine, Ban, CircleDot, Grid3X3 } from "lucide-react";
import { Reveal, SectionHead } from "./ui";

const RULES = [
  {
    icon: Sun,
    n: "01",
    t: "Один свет",
    d: "Главный источник строго сверху-слева. Тонкий rim-light только на освещённой стороне.",
  },
  {
    icon: Layers,
    n: "02",
    t: "2–3 ступени",
    d: "Светотень укладывается в две–три ступени на каждом объёме. Никаких плоских заливок.",
  },
  {
    icon: ArrowDownToLine,
    n: "03",
    t: "AO по кромке",
    d: "Затенение по нижней кромке форм и мягкая контактная тень под существом.",
  },
  {
    icon: Ban,
    n: "04",
    t: "Запреты",
    d: "Белый контур, неон, глоу и сглаживание — вне кодекса. Контур тёмный, в тон палитры.",
  },
  {
    icon: CircleDot,
    n: "05",
    t: "Силуэт в толпе",
    d: "Преувеличенные ключевые черты: глотка, когти, жало, мешок. Читается на тёмном фоне.",
  },
  {
    icon: Grid3X3,
    n: "06",
    t: "Чистая сетка",
    d: "Пиксельная сетка без anti-aliasing. Кадры не повторяются и не зеркалятся.",
  },
];

export function ArtDirection() {
  return (
    <section id="style" className="relative border-t border-line bg-[#090b10] py-24 md:py-32">
      <div className="mx-auto max-w-7xl px-6">
        <SectionHead
          kicker="РАЗДЕЛ 04 · АРТ-БИБЛИЯ"
          title="Закон партии"
          desc="Шесть правил, по которым построен каждый кадр партии — от Роевого до Жнеца."
        />
        <div className="grid gap-px border border-line bg-line sm:grid-cols-2 lg:grid-cols-3">
          {RULES.map((r, i) => (
            <Reveal key={r.n} delay={(i % 3) * 70} className="bg-panel">
              <div className="group h-full p-7 transition-colors hover:bg-panel2">
                <div className="flex items-center justify-between">
                  <r.icon className="h-5 w-5 text-ember transition-transform group-hover:-translate-y-0.5" strokeWidth={2} />
                  <span className="font-pixel text-[8px] text-faint">{r.n}</span>
                </div>
                <h3 className="mt-5 font-display text-lg font-bold uppercase text-bone">{r.t}</h3>
                <p className="mt-3 text-sm leading-relaxed text-dim">{r.d}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto max-w-7xl px-6 py-14">
        <div className="flex flex-col items-start justify-between gap-8 md:flex-row md:items-center">
          <div>
            <div className="font-display text-2xl font-black uppercase text-bone">
              Кодекс <span className="text-ember">Роя</span>
            </div>
            <div className="mt-2 font-pixel text-[7px] tracking-[0.3em] text-faint">
              ПАРТИЯ 01 · 13 ТВАРЕЙ · 5 ИСПОЛИНОВ · 18 ИКОНОК
            </div>
          </div>
          <div className="flex items-center gap-6 font-pixel text-[7px] tracking-widest text-faint">
            <a href="#swarm" className="transition-colors hover:text-bone">РОЙ</a>
            <a href="#bosses" className="transition-colors hover:text-bone">ИСПОЛИНЫ</a>
            <a href="#icons" className="transition-colors hover:text-bone">ИКОНКИ</a>
            <a href="#style" className="transition-colors hover:text-bone">ЗАКОН</a>
          </div>
        </div>
        <div className="mt-10 border-t border-line pt-6 font-pixel text-[6px] leading-relaxed tracking-widest text-faint/60">
          СОБРАНО В ПИКСЕЛЯХ. ОДИН СВЕТ СВЕРХУ-СЛЕВА, ДВЕ СТУПЕНИ ТЕНИ, КОНТАКТНАЯ ТЕНЬ ПОД НОГАМИ.
        </div>
      </div>
    </footer>
  );
}
