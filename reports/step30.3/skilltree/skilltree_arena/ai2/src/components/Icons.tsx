import type { ReactNode } from "react";
import type { IconId } from "../data/tree";

const PATHS: Record<IconId, ReactNode> = {
  core: (
    <>
      <path d="M24 3 42 13.5v21L24 45 6 34.5v-21Z" />
      <path d="M24 13 33 24 24 35 15 24Z" fill="currentColor" fillOpacity=".35" />
      <path d="M24 3v10M24 35v10M6 13.500 15 24 6 34.5M42 13.5 33 24l9 10.5" strokeOpacity=".55" />
    </>
  ),
  heal: <path d="M18 7h12v11h11v12H30v11H18V30H7V18h11Z" />,
  repair: (
    <path d="M30.500 7a10.5 10.5 0 0 0-10 13.700L7.800 33.400a4.200 4.200 0 0 0 6 6l12.700-12.700A10.500 10.500 0 0 0 40.200 13l-6.400 6.400-5.600-1.400-1.400-5.600L33.200 6a10.500 10.500 0 0 0-2.700 1Z" />
  ),
  armor: (
    <>
      <path d="M24 5 39 11v12c0 9.500-6 16.500-15 20-9-3.500-15-10.500-15-20V11Z" />
      <path d="M24 12v24M15 20h18" />
    </>
  ),
  aim: (
    <>
      <circle cx="24" cy="24" r="14" />
      <circle cx="24" cy="24" r="3.5" fill="currentColor" />
      <path d="M24 4v12M24 32v12M4 24h12M32 24h12" />
    </>
  ),
  strike: (
    <>
      <path d="M40 6 39 15 21 33l-6-6L33 9Z" />
      <path d="m10 24 14 14M15.500 32.500 7 41" />
    </>
  ),
  loot: (
    <>
      <path d="M7 19 12 9h24l5 10v21H7Z" />
      <path d="M7 19h34M20 19v8h8v-8" />
    </>
  ),
  run: (
    <>
      <path d="M11 42V7" />
      <path d="M11 9h24l-6 7.500 6 7.500H11" />
      <path d="M19 40h5M29 40h5M39 40h3" />
    </>
  ),
  dash: (
    <>
      <path d="m19 10 13 14-13 14M30 10l13 14-13 14" />
      <path d="M4 17h12M7 24h15M4 31h12" />
    </>
  ),
};

export function SkillIcon({ id, size = 44 }: { id: IconId; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.6"
      strokeLinejoin="miter"
      strokeLinecap="square"
      aria-hidden
    >
      {PATHS[id]}
    </svg>
  );
}

export function LockIcon({ size = 16 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" aria-hidden fill="currentColor">
      <path d="M4 7V5a4 4 0 0 1 8 0v2h1.500v8h-11V7Zm2 0h4V5a2 2 0 0 0-4 0Z" />
    </svg>
  );
}

/** Ромбы-пилюли прогресса: заполнен / пуст. */
export function Pips({
  have,
  total,
  color,
  size = 9,
  gap = 7,
  muted = false,
}: {
  have: number;
  total: number;
  color: string;
  size?: number;
  gap?: number;
  muted?: boolean;
}) {
  return (
    <span className="inline-flex items-center" style={{ gap, padding: `0 ${size * 0.2}px` }}>
      {Array.from({ length: total }, (_, i) => (
        <span
          key={i}
          className="block rotate-45"
          style={{
            width: size,
            height: size,
            background: i < have ? color : "rgba(5,7,9,.8)",
            border: `1px solid ${i < have ? color : muted ? "#4b525a" : "#7b838c"}`,
          }}
        />
      ))}
    </span>
  );
}
