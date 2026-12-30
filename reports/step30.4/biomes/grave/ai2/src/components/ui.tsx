import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '@/utils/cn';

export function Section({
  id,
  index,
  kicker,
  title,
  subtitle,
  aside,
  children,
}: {
  id: string;
  index: string;
  kicker: string;
  title: string;
  subtitle?: ReactNode;
  aside?: ReactNode;
  children: ReactNode;
}) {
  return (
    <section id={id} className="scroll-mt-24">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-ink-700/70 pb-5">
        <div className="min-w-0">
          <div className="mb-2 flex items-center gap-3 text-[11px] font-semibold uppercase tracking-[0.28em] text-moss-400">
            <span className="font-display text-sm tracking-normal text-bone-400">{index}</span>
            <span className="h-px w-8 bg-moss-600/70" />
            {kicker}
          </div>
          <h2 className="font-display text-2xl text-bone-50 sm:text-[2rem]">{title}</h2>
          {subtitle && <p className="mt-2 max-w-3xl text-sm leading-relaxed text-bone-400">{subtitle}</p>}
        </div>
        {aside && <div className="flex flex-wrap items-center gap-2">{aside}</div>}
      </div>
      {children}
    </section>
  );
}

type BtnProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'ghost' | 'subtle'; size?: 'sm' | 'md' };

export function Btn({ className, variant = 'ghost', size = 'md', ...rest }: BtnProps) {
  return (
    <button
      type="button"
      className={cn(
        'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors disabled:cursor-wait disabled:opacity-60',
        size === 'sm' ? 'h-8 px-3 text-xs' : 'h-10 px-4 text-sm',
        variant === 'primary' &&
          'bg-moss-500 text-ink-950 shadow-[inset_0_1px_0_rgba(255,255,255,0.25)] hover:bg-moss-400 active:bg-moss-600',
        variant === 'ghost' && 'border border-ink-600 bg-ink-850 text-bone-200 hover:border-ink-500 hover:bg-ink-800 hover:text-bone-50',
        variant === 'subtle' && 'text-bone-400 hover:bg-ink-800 hover:text-bone-100',
        className,
      )}
      {...rest}
    />
  );
}

export function Toggle({ on, onChange, children, title }: { on: boolean; onChange: (v: boolean) => void; children: ReactNode; title?: string }) {
  return (
    <button
      type="button"
      title={title}
      aria-pressed={on}
      onClick={() => onChange(!on)}
      className={cn(
        'inline-flex h-8 items-center gap-2 rounded-full border px-3 text-xs font-medium transition-colors',
        on ? 'border-moss-500/70 bg-moss-600/25 text-moss-300' : 'border-ink-600 bg-ink-850 text-bone-400 hover:text-bone-200',
      )}
    >
      <span className={cn('h-2 w-2 rounded-full transition-colors', on ? 'bg-moss-300 shadow-[0_0_8px_rgba(180,191,120,0.8)]' : 'bg-ink-500')} />
      {children}
    </button>
  );
}

export function Segmented<T extends string | number>({
  value,
  options,
  onChange,
}: {
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
}) {
  return (
    <div className="inline-flex h-8 items-center rounded-full border border-ink-600 bg-ink-850 p-0.5">
      {options.map((o) => (
        <button
          key={String(o.value)}
          type="button"
          onClick={() => onChange(o.value)}
          className={cn(
            'h-full rounded-full px-3 text-xs font-medium transition-colors',
            o.value === value ? 'bg-bone-200 text-ink-950' : 'text-bone-400 hover:text-bone-100',
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function DownloadIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={cn('h-4 w-4', className)} aria-hidden>
      <path d="M10 3v9m0 0 3.5-3.5M10 12 6.5 8.5M4 14.5V16h12v-1.5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Stat({ label, value, hint, tone = 'default' }: { label: string; value: ReactNode; hint?: ReactNode; tone?: 'default' | 'ok' }) {
  return (
    <div className="rounded-xl border border-ink-700 bg-ink-900/70 px-4 py-3">
      <div className="text-[11px] uppercase tracking-[0.18em] text-bone-500">{label}</div>
      <div className={cn('mt-1 font-display text-xl', tone === 'ok' ? 'text-moss-300' : 'text-bone-50')}>{value}</div>
      {hint && <div className="mt-0.5 text-xs text-bone-500">{hint}</div>}
    </div>
  );
}
