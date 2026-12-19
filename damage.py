"""
Единая точка урона (шаг 24, B).

Каждый удар по монстру или игроку описывается объектом Damage. Его проводят через
Game._hit_monster и Game._hit_player (main.py): там же живут визуальные и звуковые реакции.
Новые источники урона (эволюции, шаг 24 C/D) идут только этим путём.

Свойства удара:
- owner: кто бьёт (player, drone, monster);
- source: откуда (weapon, explosion, puddle, contact, projectile, chain, orbital, drone, evolution);
- kind: форма (direct — прямое, blast — взрыв по площади, zone — зона: лужа, орбита);
- secondary: вторичный эффект. Не критует, не даёт вампиризм и лечение на убийстве,
  урон по боссу ×BOSS_SECONDARY_MULT. Цепные реакции вторичный удар не запускает:
  это проверяет вызывающий код по флагу Bullet.secondary;
- crit: крит, уже решённый стрелком (для вторичного всегда False);
- lifesteal: убийство даёт вампиризм, лечение «Кровавой жатвы» и Берсерка;
- kx, ky: импульс отбрасывания.

Числа боя здесь не меняются: для первичного удара effective() возвращает тот же объект.
"""
from dataclasses import dataclass, replace
from typing import Optional, Tuple

OWNER_PLAYER = "player"
OWNER_DRONE = "drone"
OWNER_MONSTER = "monster"

SOURCE_WEAPON = "weapon"
SOURCE_EXPLOSION = "explosion"
SOURCE_PUDDLE = "puddle"
SOURCE_CONTACT = "contact"
SOURCE_PROJECTILE = "projectile"
SOURCE_CHAIN = "chain"
SOURCE_ORBITAL = "orbital"
SOURCE_DRONE = "drone"
SOURCE_EVOLUTION = "evolution"

KIND_DIRECT = "direct"
KIND_BLAST = "blast"
KIND_ZONE = "zone"

BOSS_SECONDARY_MULT = 0.5   # вторичный урон по боссу (правило шага 24 D)


@dataclass(frozen=True)
class Damage:
    amount: float
    owner: str = OWNER_PLAYER
    source: str = SOURCE_WEAPON
    kind: str = KIND_DIRECT
    secondary: bool = False
    crit: bool = False
    lifesteal: bool = True
    kx: float = 0.0
    ky: float = 0.0

    def effective(self, is_boss: bool) -> "Damage":
        """Удар с учётом правил вторичного эффекта. Для первичного возвращает self."""
        if not self.secondary:
            return self
        amount = self.amount * (BOSS_SECONDARY_MULT if is_boss else 1.0)
        return replace(self, amount=amount, crit=False, lifesteal=False)


@dataclass(frozen=True)
class HitFx:
    """Визуал попадания по монстру. По умолчанию — ничего, кроме урона и смерти."""
    blood: int = 0                                  # число капель крови; 0 — без крови
    blood_angle: float = 0.0                        # направление брызг
    blood_pos: Optional[Tuple[float, float]] = None  # None — в точке монстра (пули — в точке пули)
    number: bool = False                            # число урона над монстром (с учётом брони)
    text_color: Optional[Tuple[int, int, int]] = None  # обычная надпись урона вместо числа (цепная молния)
