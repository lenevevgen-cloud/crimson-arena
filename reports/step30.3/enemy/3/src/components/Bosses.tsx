import { useState } from "react";
import { AlertTriangle, Download, Swords } from "lucide-react";
import { BOSSES, frameMeta, type EnemyDef } from "../data/enemies";
import { Sprite, Icon, SpriteBox } from "./Sprite";
import { Reveal, SectionHead, ThreatPips, StatBar } from "./ui";

function BossPlate({ b, flip }: { b: EnemyDef; flip: boolean }) {
  const [stateIdx, setStateIdx] = useState(0);
  const state = b.states[stateIdx];
  const meta = frameMeta(b);

  return (
    <Reveal>
      <article
        id={b.id}
        className="relative overflow-hidden border border-line bg-panel"
        style={{ boxShadow: `inset 0 0 120px ${b.accent}0d` }}
      >
        {/* watermark index */}
        <span className="pointer-events-none absolute -right-6 -top-10 select-none font-display text-[11rem] font-black leading-none text-bone/[0.04] md:text-[15rem]">
          {b.num}
        </span>

        <div className={`relative grid md:grid-cols-2 ${flip ? "md:[direction:rtl]" : ""}`}>
          {/* visual side */}
          <div className="[direction:ltr]">
            <SpriteBox height={340} accent={b.accent}>
              <div className="relative z-10">
                <Sprite row={b.row} frames={state.frames} fps={state.key === "idle" ? 2.5 : 5} height={280} />
              </div>
            </SpriteBox>

            {/* state tabs */}
            <div className="grid grid-cols-2 gap-px border-t border-line bg-line md:grid-cols-4">
              {b.states.map((s, i) => (
                <button
                  key={s.key}
                  onClick={() => setStateIdx(i)}
                  className={`px-2 py-3 text-center transition-colors ${
                    i === stateIdx ? "text-ink" : "bg-panel text-dim hover:text-bone"
                  }`}
                  style={i === stateIdx ? { background: s.telegraph ? "#c9963c" : b.accent } : undefined}
                >
                  <span className="block font-pixel text-[7px] leading-relaxed tracking-wider">
                    {s.short}
                  </span>
                  <span className="mt-1 block text-[10px] opacity-70">{s.frames.length} кадра</span>
                </button>
              ))}
            </div>

            {/* mini frame strip */}
            <div className="flex gap-1 overflow-hidden border-t border-line bg-[#05060a] p-2">
              {meta.map((m) => (
                <div
                  key={m.i}
                  className="flex-1 border border-line/60 p-1"
                  style={m.telegraph ? { boxShadow: "inset 0 0 0 1px rgba(201,150,60,0.6)" } : undefined}
                >
                  <Sprite row={b.row} frames={[m.i]} fps={1} playing={false} height={44} className="mx-auto" />
                  <div
                    className="mt-1 truncate text-center font-pixel text-[5px]"
                    style={{ color: m.telegraph ? "#c9963c" : "#5b564a" }}
                  >
                    {String(m.i + 1).padStart(2, "0")}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* text side */}
          <div className="relative flex flex-col justify-between p-6 [direction:ltr] md:p-10">
            <div>
              <div className="flex items-center gap-3">
                <Icon index={b.icon} size={56} />
                <div>
                  <div className="font-pixel text-[8px] tracking-[0.3em]" style={{ color: b.accent }}>
                    ИСПОЛИН {b.num} · {b.role}
                  </div>
                  <h3 className="mt-1 font-display text-3xl font-black uppercase leading-none text-bone md:text-4xl">
                    {b.name}
                  </h3>
                </div>
              </div>

              <p className="mt-6 max-w-md text-sm leading-relaxed text-dim">{b.desc}</p>

              <div className="mt-6 flex items-center gap-4">
                <ThreatPips n={b.threat} color={b.accent} />
                <span className="font-pixel text-[7px] tracking-widest text-faint">УГРОЗА МАКС.</span>
              </div>

              {/* attacks */}
              <div className="mt-8 space-y-3">
                {b.attacks?.map((a, i) => (
                  <div key={a.name} className="flex gap-3 border border-line bg-panel2 p-3">
                    <span
                      className="flex h-7 w-7 shrink-0 items-center justify-center font-pixel text-[8px] text-ink"
                      style={{ background: b.accent }}
                    >
                      {String.fromCharCode(1040 + i)}
                    </span>
                    <div>
                      <div className="flex items-center gap-2 font-display text-sm font-bold uppercase text-bone">
                        <Swords className="h-3.5 w-3.5" style={{ color: b.accent }} />
                        {a.name}
                      </div>
                      <div className="mt-1 text-xs leading-relaxed text-dim">{a.desc}</div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-6 flex items-center gap-2 border border-gold/30 bg-gold/5 px-3 py-2">
                <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-gold" />
                <span className="font-pixel text-[6px] leading-relaxed tracking-wider text-gold/90">
                  ТЕЛЕГРАФ-КАДРЫ ПЕРЕД УДАРОМ — ЧИТАЙ И УХОДИ ИЗ СЕКТОРА
                </span>
              </div>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <div className="flex-1 space-y-2">
                <StatBar label="ЗДОРОВЬЕ" value={b.hp} color={b.accent} />
                <StatBar label="СКОРОСТЬ" value={b.spd} color={b.accent} />
                <StatBar label="УРОН" value={b.dmg} color={b.accent} />
              </div>
              <a
                href={b.row.src}
                download
                className="inline-flex items-center gap-2 border border-line px-4 py-3 font-pixel text-[7px] tracking-widest text-dim transition-colors hover:border-ember hover:text-ember"
              >
                <Download className="h-3.5 w-3.5" />
                ЛИСТ 128×128
              </a>
            </div>
          </div>
        </div>
      </article>
    </Reveal>
  );
}

export default function Bosses() {
  return (
    <section id="bosses" className="relative border-t border-line bg-[#090b10] py-24 md:py-32">
      <div className="mx-auto max-w-7xl px-6">
        <SectionHead
          kicker="РАЗДЕЛ 02 · ИСПОЛИНЫ"
          title="Боссы"
          accent="#c9963c"
          desc="Пять исполинских версий ролей — у каждой собственный силуэт, две атаки и читаемые телеграф-кадры перед ударом. Листы 128×128."
        />
        <div className="space-y-10">
          {BOSSES.map((b, i) => (
            <BossPlate key={b.id} b={b} flip={i % 2 === 1} />
          ))}
        </div>
      </div>
    </section>
  );
}
