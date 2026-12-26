import { BOSSES } from './bosses';
import { MINIONS } from './minions';
import type { EnemyDef } from './helpers';

export type { AnimDef, EnemyDef } from './helpers';

/** Полный кодекс: 13 врагов + боссы. */
export const ENEMIES: EnemyDef[] = [...MINIONS, ...BOSSES];
