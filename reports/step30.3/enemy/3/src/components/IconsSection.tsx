import { useState } from "react";
import { ScanSearch } from "lucide-react";
import { ALL, ICONS_SHEET } from "../data/enemies";
import { Icon } from "./Sprite";
import { Reveal, SectionHead } from "./ui";

export default function IconsSection() {
  const [test, setTest] = useState(false);

  return (
    <section id="icons" className="relative border-t border-line py-24 md:py-32">
      <div className="mx-auto max-w-7xl px-6">
        <SectionHead
          kicker="РАЗДЕЛ 03 · ИКОНКИ КОДЕКСА"
          title="Иконки"
          desc="Каждая тварь — крупным планом, чистый силуэт, квадратная компоновка, без фона-плитки. Включи тест — иконки ужмутся до игровых 40 пикселей."
        />

        <Reveal>
          <div className="mb-10 flex items-center justify-between gap-4">
            <button
              onClick={() => setTest((t) => !t)}
              className={`inline-flex items-center gap-3 border px-5 py-3 font-pixel text-[8px] tracking-widest transition-colors ${
                test ? "border-transparent bg-gold text-ink" : "border-line text-dim hover:border-faint hover:text-bone"
              }`}
            >
              <ScanSearch className="h-4 w-4" />
              {test ? "ТЕСТ 40PX · ВКЛ" : "ТЕСТ 40PX · ВЫКЛ"}
            </button>
            <span className="hidden font-pixel text-[7px] tracking-[0.25em] text-faint md:block">
              ЛИСТ ICONS.PNG · СЕТКА 6×3
            </span>
          </div>
        </Reveal>

        <div className={`grid gap-4 ${test ? "grid-cols-6 sm:grid-cols-9 lg:grid-cols-[repeat(18,minmax(0,1fr))]" : "grid-cols-2 sm:grid-cols-3 lg:grid-cols-6"}`}>
          {ALL.map((e, i) => (
            <Reveal key={e.id} delay={test ? 0 : (i % 6) * 50}>
              <div
                className={`group border border-line bg-panel text-center transition-colors hover:border-bone/40 ${test ? "p-1.5" : "p-4"}`}
                title={`${e.name} · ${e.latin}`}
              >
                <div className={`flex items-center justify-center ${test ? "" : "mb-3"}`}>
                  <Icon index={e.icon} size={test ? 40 : 108} />
                </div>
                {!test && (
                  <>
                    <div className="font-display text-xs font-bold uppercase text-bone">{e.name}</div>
                    <div className="mt-1 font-pixel text-[6px] tracking-widest" style={{ color: e.accent }}>
                      {e.latin}
                    </div>
                  </>
                )}
              </div>
            </Reveal>
          ))}
        </div>

        <Reveal>
          <p className="mt-8 max-w-xl text-xs leading-relaxed text-faint">
            {test
              ? "Силуэт читается даже в 40 пикселях: преувеличенные черты — глотка, когти, жало, мешок — делают своё дело."
              : "Квадратная компоновка, тёмный контур в тон палитры, никакого неона и глоу. Иконка берётся прямо из листа icons.png."}
          </p>
        </Reveal>

        {/* raw sheet link */}
        <Reveal>
          <a
            href={ICONS_SHEET.src}
            download
            className="mt-6 inline-flex items-center gap-2 border border-line px-4 py-3 font-pixel text-[7px] tracking-widest text-dim transition-colors hover:border-ember hover:text-ember"
          >
            СКАЧАТЬ ЛИСТ ИКОНОК PNG
          </a>
        </Reveal>
      </div>
    </section>
  );
}
