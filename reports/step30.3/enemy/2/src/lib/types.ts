import type { Painter } from "./pixel";

export type Mode = "idle" | "walk" | "attack" | "attack2" | "telegraph" | "spawn" | "jump";

export interface FrameSpec {
  mode: Mode;
  frame: number;
}

export interface Stats {
  hp: number; // 1..10
  dmg: number;
  spd: number;
  threat: number;
}

export interface EnemyDef {
  id: string;
  name: string;
  epithet: string;
  role: string; // ключ роли для фильтра
  roleLabel: string;
  tier: "common" | "boss";
  size: number; // размер кадра в px
  desc: string;
  stats: Stats;
  palette: { name: string; hex: string }[];
  frames: FrameSpec[]; // порядок кадров листа спрайтов
  draw: (p: Painter, mode: Mode, frame: number) => void;
}

export const MODE_LABEL: Record<Mode, string> = {
  idle: "покой",
  walk: "ходьба",
  attack: "атака",
  attack2: "атака II",
  telegraph: "телеграф",
  spawn: "появление",
  jump: "прыжок",
};

export const ROLE_LABEL: Record<string, string> = {
  crowd: "Толпа",
  bastion: "Бастион",
  ranged: "Стрелок",
  support: "Поддержка",
  explosive: "Подрыв",
  hunter: "Охотник",
  boss: "Босс",
};

/** кадры одного состояния в порядке листа */
export function framesOf(enemy: EnemyDef, mode: Mode): FrameSpec[] {
  return enemy.frames.filter((f) => f.mode === mode);
}

/** подпись кадра: «Имя · кадр N · состояние» */
export function frameCaption(enemy: EnemyDef, spec: FrameSpec): string {
  const idx = enemy.frames.indexOf(spec) + 1;
  return `${enemy.name} · кадр ${idx} · ${MODE_LABEL[spec.mode]}`;
}
