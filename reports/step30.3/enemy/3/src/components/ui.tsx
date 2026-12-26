import { useEffect, useRef, useState, type ReactNode } from "react";

/* ---------- Reveal on scroll ---------- */
export function Reveal({
  children,
  delay = 0,
  className = "",
}: {
  children: ReactNode;
  delay?: number;
  className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [vis, setVis] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) {
          setVis(true);
          io.disconnect();
        }
      },
      { threshold: 0.12 }
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);

  return (
    <div
      ref={ref}
      className={`reveal ${vis ? "is-visible" : ""} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
}

/* ---------- Section heading ---------- */
export function SectionHead({
  kicker,
  title,
  desc,
  accent = "#d4483b",
}: {
  kicker: string;
  title: string;
  desc?: string;
  accent?: string;
}) {
  return (
    <div className="mb-12 md:mb-16">
      <Reveal>
        <div className="mb-4 flex items-center gap-3">
          <span className="inline-block h-2 w-2" style={{ background: accent }} />
          <span className="font-pixel text-[9px] tracking-[0.35em] text-dim">{kicker}</span>
          <span className="h-px flex-1 bg-line" />
        </div>
      </Reveal>
      <Reveal delay={80}>
        <h2 className="font-display text-4xl font-black uppercase leading-[0.95] tracking-tight text-bone md:text-6xl">
          {title}
        </h2>
      </Reveal>
      {desc && (
        <Reveal delay={160}>
          <p className="mt-5 max-w-xl text-sm leading-relaxed text-dim md:text-base">{desc}</p>
        </Reveal>
      )}
    </div>
  );
}

/* ---------- Threat pips ---------- */
export function ThreatPips({ n, max = 5, color = "#d4483b" }: { n: number; max?: number; color?: string }) {
  return (
    <div className="flex items-center gap-1">
      {Array.from({ length: max }).map((_, i) => (
        <span
          key={i}
          className="inline-block h-2 w-2"
          style={{ background: i < n ? color : "#232a3a" }}
        />
      ))}
    </div>
  );
}

/* ---------- Stat bar ---------- */
export function StatBar({ label, value, max = 10, color }: { label: string; value: number; max?: number; color: string }) {
  return (
    <div className="flex items-center gap-2">
      <span className="w-14 font-pixel text-[7px] text-dim">{label}</span>
      <div className="flex flex-1 gap-[3px]">
        {Array.from({ length: max }).map((_, i) => (
          <span
            key={i}
            className="h-[6px] flex-1"
            style={{ background: i < value ? color : "#1a2030" }}
          />
        ))}
      </div>
    </div>
  );
}

/* ---------- Marquee ---------- */
export function Marquee({ items }: { items: string[] }) {
  const row = (
    <>
      {items.map((t, i) => (
        <span key={i} className="mx-6 inline-flex items-center gap-6">
          <span className="font-pixel text-[10px] tracking-widest text-faint">{t}</span>
          <span className="inline-block h-1.5 w-1.5 rotate-45 bg-ember/60" />
        </span>
      ))}
    </>
  );
  return (
    <div className="relative overflow-hidden border-y border-line bg-panel py-4">
      <div className="animate-marquee flex w-max whitespace-nowrap">
        <div className="flex">{row}</div>
        <div className="flex">{row}</div>
      </div>
    </div>
  );
}
