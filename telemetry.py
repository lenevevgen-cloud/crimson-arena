"""
Телеметрия забега (шаг 27, задачи A и B). Только данные: на геймплей не влияет.

Собирается за один забег и сохраняется в progress.json (поле last_run) при конце забега.
Экран итогов (шаг 27 C) читает то же самое через to_dict().

Группы урона (задача B, «оружие / эволюция / расходник / прочее»):
- weapon: удары стволов игрока — прямые, взрывы, рикошеты (projectile) и цепная молния (chain);
- evolution: вторичный урон эволюций (source == evolution);
- consumable: орбитальный удар (Q) — единственный расходник, который наносит урон;
- other: лужи, дрон, всё остальное.
"""
from __future__ import annotations

from typing import Dict, Optional

import damage as D

GROUP_WEAPON = "weapon"
GROUP_EVOLUTION = "evolution"
GROUP_CONSUMABLE = "consumable"
GROUP_OTHER = "other"
GROUPS = (GROUP_WEAPON, GROUP_EVOLUTION, GROUP_CONSUMABLE, GROUP_OTHER)
GROUP_LABEL = {
    GROUP_WEAPON: "оружие",
    GROUP_EVOLUTION: "эволюция",
    GROUP_CONSUMABLE: "расходник",
    GROUP_OTHER: "прочее",
}

_SOURCE_GROUP = {
    D.SOURCE_WEAPON: GROUP_WEAPON,
    D.SOURCE_EXPLOSION: GROUP_WEAPON,
    D.SOURCE_CHAIN: GROUP_WEAPON,
    D.SOURCE_PROJECTILE: GROUP_WEAPON,
    D.SOURCE_EVOLUTION: GROUP_EVOLUTION,
    D.SOURCE_ORBITAL: GROUP_CONSUMABLE,
}

# Подписи причины смерти, если убийцу-монстра определить нельзя (удар без монстра-источника).
DEATH_SOURCE_LABEL = {
    D.SOURCE_PROJECTILE: "снаряд",
    D.SOURCE_CONTACT: "контакт",
    D.SOURCE_EXPLOSION: "взрыв",
    D.SOURCE_PUDDLE: "лужа",
    D.SOURCE_CHAIN: "цепь",
    D.SOURCE_ORBITAL: "орбитальный удар",
    D.SOURCE_EVOLUTION: "эволюция",
    D.SOURCE_DRONE: "дрон",
}


def source_group(source: str) -> str:
    """Группа урона для источника удара по монстру. Неизвестный источник — «прочее»."""
    return _SOURCE_GROUP.get(source, GROUP_OTHER)


class RunTelemetry:
    """Счётчики одного забега. Сбрасывается в начале каждого забега (Game.start_new_run)."""

    def __init__(self) -> None:
        self.run_time = 0.0
        self.kills: Dict[str, int] = {}
        self.damage: Dict[str, float] = {g: 0.0 for g in GROUPS}
        self.shield_homing_kills = 0          # смерти щитоносцев от наводящихся пуль (для решения по наведению)
        self.shield_hits = 0                  # попадания по щитоносцам (подсказка D, шаг 29)
        self.shield_dmg_total = 0.0           # урон по щитоносцам до щита, всего
        self.shield_dmg_blocked = 0.0         # часть урона, которую щит принял (спереди/сбоку по directional_mult)
        self.carry_time: Dict[str, float] = {}  # секунды в руках по каждому оружию
        self.fire_time: Dict[str, float] = {}   # секунды стрельбы по каждому оружию (кадры с выстрелом)
        self.weapon_pickups = 0               # подборы в пустой слот
        self.weapon_replacements = 0          # осознанные замены полного слота
        self.duplicates = 0                   # дубликаты, сконвертированные в патроны и монеты
        self.dup_ammo = 0
        self.dup_coins = 0
        self.death: Optional[Dict[str, object]] = None

    def add_time(self, wid: str, dt: float, firing: bool) -> None:
        self.carry_time[wid] = self.carry_time.get(wid, 0.0) + dt
        if firing:
            self.fire_time[wid] = self.fire_time.get(wid, 0.0) + dt

    def add_shield_hit(self, amount: float, blocked: float) -> None:
        """Попадание по щитоносцу: amount — урон до щита, blocked — часть, принятая щитом (шаг 29 D)."""
        self.shield_hits += 1
        self.shield_dmg_total += max(0.0, amount)
        self.shield_dmg_blocked += max(0.0, min(amount, blocked))

    def add_kill(self, mtype: str) -> None:
        self.kills[mtype] = self.kills.get(mtype, 0) + 1

    def add_damage(self, source: str, amount: float) -> None:
        if amount > 0.0:
            group = source_group(source)
            self.damage[group] = self.damage.get(group, 0.0) + amount

    def set_death(self, killer: str, source: str, weapon: str, level_num: int,
                  x: Optional[float] = None, y: Optional[float] = None) -> None:
        """Записывает смерть один раз за забег: монстр-убийца (если известен), источник, оружие, уровень, время."""
        if self.death is not None:
            return
        self.death = {
            "killer": killer,                         # mtype монстра или ""
            "source": DEATH_SOURCE_LABEL.get(source, source or "неизвестно"),
            "weapon": weapon,
            "level": level_num,
            "time": round(self.run_time, 1),
            # место смерти для контуров прошлых забегов (шаг 29 F); только для отображения
            **({"x": round(float(x), 1), "y": round(float(y), 1)} if x is not None and y is not None else {}),
        }

    def to_dict(self) -> Dict[str, object]:
        """JSON-словарь для progress.json и экрана итогов. Числа округлены до разумной точности."""
        return {
            "run_time": round(self.run_time, 1),
            "kills": dict(sorted(self.kills.items())),
            "damage": {g: round(self.damage.get(g, 0.0), 1) for g in GROUPS},
            "shield_homing_kills": self.shield_homing_kills,
            "shield_hits": self.shield_hits,
            "shield_dmg_total": round(self.shield_dmg_total, 1),
            "shield_dmg_blocked": round(self.shield_dmg_blocked, 1),
            "carry_time": {k: round(v, 1) for k, v in sorted(self.carry_time.items())},
            "fire_time": {k: round(v, 1) for k, v in sorted(self.fire_time.items())},
            "weapon_pickups": self.weapon_pickups,
            "weapon_replacements": self.weapon_replacements,
            "duplicates": self.duplicates,
            "dup_ammo": self.dup_ammo,
            "dup_coins": self.dup_coins,
            "death": dict(self.death) if self.death is not None else None,
        }
