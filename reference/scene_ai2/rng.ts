/**
 * Детерминированный PRNG. Никакого Math.random: вся «случайность» сцены —
 * фиксированные сиды + детерминированные последовательности.
 */

export class Rng {
  private a: number;

  constructor(seed: number) {
    this.a = seed >>> 0;
  }

  /** Следующее число в [0, 1). Стрелочное свойство — можно передавать отдельно от объекта. */
  float = (): number => {
    this.a = (this.a + 0x6d2b79f5) | 0;
    let t = Math.imul(this.a ^ (this.a >>> 15), 1 | this.a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };

  range = (a: number, b: number): number => {
    return a + this.float() * (b - a);
  };

  /** Целое в [a, b] включительно. */
  int = (a: number, b: number): number => {
    return Math.floor(this.range(a, b + 1));
  };

  pick = <T,>(arr: readonly T[]): T => {
    return arr[Math.min(arr.length - 1, Math.floor(this.float() * arr.length))];
  };

  chance = (p: number): boolean => {
    return this.float() < p;
  };

  sign = (): number => {
    return this.float() < 0.5 ? -1 : 1;
  };
}
