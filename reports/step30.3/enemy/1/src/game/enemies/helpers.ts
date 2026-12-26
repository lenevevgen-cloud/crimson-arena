import type { Drawing, Part, SDF, Shapes } from '../../engine/pixel';

export interface AnimDef {
  key: string;
  label: string;
  /** подписи кадров: длина массива = число кадров */
  labels: string[];
  draw: (s: Shapes, i: number) => Drawing;
}

export interface EnemyDef {
  id: string;
  name: string;
  role: string;
  kind: 'enemy' | 'boss';
  size: number;
  blurb: string;
  anims: AnimDef[];
}

export const IDLE_LABELS = ['вдох', 'выдох'];
export const WALK_LABELS = ['контакт правой', 'проход', 'контакт левой', 'проход'];

/** Фаза цикла ходьбы для кадра i из 4: контакт / проход / контакт / проход. */
export function cyc(i: number) {
  const ph = (i * Math.PI) / 2;
  return { sw: Math.cos(ph), arm: Math.sin(ph), bob: i % 2 === 1 ? -1 : 0 };
}

/** Сборщик частей кадра (порядок = порядок наложения, позже = выше). */
export function bag(s: Shapes) {
  const parts: Part[] = [];
  return {
    parts,
    add(f: SDF, m: string) {
      parts.push(s.P(f, m));
    },
    all(ps: Part[]) {
      parts.push(...ps);
    },
  };
}

/** Двухсегментная нога с коленом (IK). */
export function leg(s: Shapes, hx: number, hy: number, fx: number, fy: number, side: number, m: string, r = 2.8): Part[] {
  const [kx, ky] = s.ik(hx, hy, fx, fy, 8, 7, side);
  return s.limb(
    [
      [hx, hy, r],
      [kx, ky, r * 0.8],
      [fx, fy, r * 0.6],
    ],
    m,
  );
}

/** Двухсегментная рука с локтем (IK). */
export function arm(s: Shapes, sx: number, sy: number, hx: number, hy: number, side: number, m: string, r = 2.4): Part[] {
  const [ex, ey] = s.ik(sx, sy, hx, hy, 6, 5.5, side);
  return s.limb(
    [
      [sx, sy, r],
      [ex, ey, r * 0.85],
      [hx, hy, r * 0.65],
    ],
    m,
  );
}
