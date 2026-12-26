import { useEffect, useMemo, useState } from "react";
import { Download, X } from "lucide-react";
import { ENEMIES, frameMeta, type EnemyDef } from "../data/enemies";
import { Sprite, Frame, Icon, SpriteBox } from "./Sprite";
import { Reveal, SectionHead, ThreatPips, StatBar } from "./ui";

/* ------------------------------------------------------------------ */
/*  Карточка врага                                                     */
/* ------------------------------------------------------------------ */

function EnemyCard({ e, onOpen, index }: { e: EnemyDef; onOpen: (e: EnemyDef) => void; index: number }) {
  const [stateIdx, setStateIdx] = useState(0);
  const [hover, setHover] = useState(false);
  const state = e.states[stateIdx];

  return (
    <Reveal delay={(index % 4) * 70}>
      <article
        onMouseEnter={() => {
          setHover(true);
          setStateIdx(e.states.length - 1); // attack on hover
        }}
        onMouseLeave={() => {
          setHover(false);
          setStateIdx(0);
        }}
        onClick={() => onOpen(e)}
        className="group relative cursor-pointer border border-line bg-panel transition-colors duration-300 hover:border-bone/40"
      >
        {/* header */}
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <span className="font-pixel text-[8px] text-faint">{e.num}</span>
          <span
            className="px-2 py-1 font-pixel text-[7px] tracking-widest"
            style={{ background: `${e.accent}1f`, color: e.accent, boxShadow: `inset 0 0 0 1px ${e.accent}55` }}
          >
            {e.role}
          </span>
        </div>

        {/* sprite */}
        <SpriteBox height={190} accent={e.accent}>
          <div className="relative z-10 transition-transform duration-300 group-hover:scale-105">
            <Sprite
              row={e.row}
              frames={state.frames}
              fps={hover ? 9 : state.key === "idle" ? 3 : 7}
              height={150}
            />
          </div>
        </SpriteBox>

        {/* state chips */}
        <div className="flex gap-1 px-4 pt-3">
          {e.states.map((s, i) => (
            <button
              key={s.key}
              onClick={(ev) => {
                ev.stopPropagation();
                setStateIdx(i);
              }}
              className={`h-1.5 flex-1 transition-colors ${i === stateIdx ? "" : "bg-line hover:bg-faint"}`}
              style={i === stateIdx ? { background: e.accent } : undefined}
              aria-label={s.label}
            />
          ))}
        </div>

        {/* body */}
        <div className="px-4 pb-4 pt-3">
          <div className="flex items-baseline justify-between gap-2">
            <h3 className="font-display text-lg font-bold uppercase leading-none text-bone">
              {e.name}
            </h3>
            <span className="font-pixel text-[7px] tracking-widest text-faint">{e.latin}</span>
          </div>
          <div className="mt-3 flex items-center justify-between">
            <ThreatPips n={e.threat} color={e.accent} />
            <span className="font-pixel text-[7px] text-faint">{state.short}</span>
          </div>
        </div>

        <div className="tick-corners pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
      </article>
    </Reveal>
  );
}

/* ------------------------------------------------------------------ */
/*  Детальный просмотр листа                                           */
/* ------------------------------------------------------------------ */

function SheetModal({ e, onClose }: { e: EnemyDef; onClose: () => void }) {
  const [stateIdx, setStateIdx] = useState(0);
  const state = e.states[stateIdx];
  const meta = frameMeta(e);

  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => ev.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    document.body.style.overflow = "hidden";
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [onClose]);

  const fw = 100 / e.row.count;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 md:p-8">
      <div className="absolute inset-0 bg-ink/90 backdrop-blur-sm" onClick={onClose} />
      <div className="relative flex max-h-full w-full max-w-6xl flex-col overflow-hidden border border-line bg-panel hard-shadow">
        {/* head */}
        <div className="flex items-center justify-between gap-4 border-b border-line px-5 py-4">
          <div className="flex items-center gap-4">
            <Icon index={e.icon} size={44} />
            <div>
              <div className="flex items-baseline gap-3">
                <h3 className="font-display text-xl font-black uppercase text-bone md:text-2xl">{e.name}</h3>
                <span className="font-pixel text-[8px] tracking-widest" style={{ color: e.accent }}>
                  {e.latin}
                </span>
              </div>
              <div className="mt-1 font-pixel text-[7px] tracking-[0.25em] text-faint">
                {e.num} · {e.role} · {e.traits[0]}
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <a
              href={e.row.src}
              download
              onClick={(ev) => ev.stopPropagation()}
              className="hidden items-center gap-2 border border-line px-3 py-2 font-pixel text-[7px] tracking-widest text-dim transition-colors hover:border-ember hover:text-ember md:inline-flex"
            >
              <Download className="h-3.5 w-3.5" />
              ЛИСТ PNG
            </a>
            <button
              onClick={onClose}
              className="border border-line p-2 text-dim transition-colors hover:border-ember hover:text-ember"
              aria-label="Закрыть"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* content */}
        <div className="grid flex-1 gap-0 overflow-y-auto md:grid-cols-[300px_1fr]">
          {/* left: preview + states */}
          <div className="border-b border-line md:border-b-0 md:border-r">
            <SpriteBox height={230} accent={e.accent}>
              <div className="relative z-10">
                <Sprite row={e.row} frames={state.frames} fps={state.key === "idle" ? 3 : 7} height={180} />
              </div>
            </SpriteBox>
            <div className="space-y-1 p-4">
              {e.states.map((s, i) => (
                <button
                  key={s.key}
                  onClick={() => setStateIdx(i)}
                  className={`flex w-full items-center justify-between border px-3 py-2.5 text-left transition-colors ${
                    i === stateIdx
                      ? "border-transparent text-ink"
                      : "border-line text-dim hover:border-faint hover:text-bone"
                  }`}
                  style={i === stateIdx ? { background: e.accent } : undefined}
                >
                  <span className="font-pixel text-[8px] tracking-wider">{s.label}</span>
                  <span className="font-pixel text-[7px] opacity-70">{s.frames.length} к.</span>
                </button>
              ))}
            </div>
            <div className="space-y-2 border-t border-line p-4">
              <StatBar label="ЗДОРОВЬЕ" value={e.hp} color={e.accent} />
              <StatBar label="СКОРОСТЬ" value={e.spd} color={e.accent} />
              <StatBar label="УРОН" value={e.dmg} color={e.accent} />
            </div>
          </div>

          {/* right: sheet + frames */}
          <div className="min-w-0 p-5">
            <p className="mb-5 text-sm leading-relaxed text-dim">{e.desc}</p>

            <div className="mb-2 flex items-center justify-between">
              <span className="font-pixel text-[8px] tracking-[0.25em] text-faint">ЛИСТ СПРАЙТОВ</span>
              <span className="font-pixel text-[7px] text-faint">{e.row.count} кадров · без повторов</span>
            </div>

            {/* sheet plate with ruler */}
            <div className="relative overflow-hidden border border-line bg-[#05060a]">
              <img src={e.row.src} alt={`Лист спрайтов: ${e.name}`} className="pixelated block w-full" loading="lazy" />
              {/* frame grid overlay on the enemy row */}
              <div
                className="absolute left-0 right-0"
                style={{ top: `${(e.row.y / e.row.h) * 100}%`, height: `${(e.row.rh / e.row.h) * 100}%` }}
              >
                <div className="flex h-full">
                  {meta.map((m) => (
                    <div
                      key={m.i}
                      className="h-full border-l border-bone/10 first:border-l-0"
                      style={{ width: `${fw}%`, boxShadow: m.telegraph ? "inset 0 0 0 1px rgba(201,150,60,0.5)" : undefined }}
                    />
                  ))}
                </div>
              </div>
            </div>

            {/* frame labels */}
            <div className="mt-3 grid gap-2" style={{ gridTemplateColumns: `repeat(${e.row.count}, minmax(0,1fr))` }}>
              {meta.map((m) => (
                <button
                  key={m.i}
                  onClick={() => {
                    const si = e.states.findIndex((s) => s.frames.includes(m.i));
                    if (si >= 0) setStateIdx(si);
                  }}
                  className={`border p-2 text-left transition-colors ${
                    state.frames.includes(m.i)
                      ? "border-transparent"
                      : "border-line hover:border-faint"
                  }`}
                  style={state.frames.includes(m.i) ? { background: `${e.accent}22`, boxShadow: `inset 0 0 0 1px ${e.accent}` } : undefined}
                >
                  <Frame row={e.row} frame={m.i} height={56} className="mx-auto" />
                  <div className="mt-2 font-pixel text-[6px] leading-relaxed" style={{ color: m.telegraph ? "#c9963c" : "#8b8574" }}>
                    КАДР {String(m.i + 1).padStart(2, "0")}
                  </div>
                  <div className="font-pixel text-[6px] leading-relaxed" style={{ color: e.accent }}>
                    {m.state}
                  </div>
                  <div className="mt-1 hidden text-[10px] leading-tight text-faint lg:block">{m.sub}</div>
                </button>
              ))}
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              {e.traits.map((t) => (
                <span key={t} className="pix-tag bg-panel2 px-3 py-1.5 font-pixel text-[7px] tracking-wider text-dim">
                  {t}
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Секция роя                                                         */
/* ------------------------------------------------------------------ */

export default function Roster() {
  const roles = useMemo(() => ["все", ...Array.from(new Set(ENEMIES.map((e) => e.role)))], []);
  const [filter, setFilter] = useState("все");
  const [open, setOpen] = useState<EnemyDef | null>(null);

  const list = filter === "все" ? ENEMIES : ENEMIES.filter((e) => e.role === filter);

  return (
    <section id="swarm" className="relative mx-auto max-w-7xl px-6 py-24 md:py-32">
      <SectionHead
        kicker="РАЗДЕЛ 01 · БЕСТИАРИЙ"
        title="Рой"
        desc="Тринадцать ролей живой массы. Наведи курсор — тварь покажет атаку. Открой лист — увидишь каждый кадр с подписью состояния."
      />

      {/* filters */}
      <Reveal>
        <div className="mb-10 flex flex-wrap gap-2">
          {roles.map((r) => (
            <button
              key={r}
              onClick={() => setFilter(r)}
              className={`border px-4 py-2 font-pixel text-[8px] tracking-widest transition-colors ${
                filter === r
                  ? "border-transparent bg-ember text-ink"
                  : "border-line text-dim hover:border-faint hover:text-bone"
              }`}
            >
              {r}
            </button>
          ))}
        </div>
      </Reveal>

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {list.map((e, i) => (
          <EnemyCard key={e.id} e={e} onOpen={setOpen} index={i} />
        ))}
      </div>

      {open && <SheetModal e={open} onClose={() => setOpen(null)} />}
    </section>
  );
}
