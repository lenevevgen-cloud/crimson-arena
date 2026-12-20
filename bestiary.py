"""
Бестиарий (шаг 23, D): записи о типах монстров и боссах, без отрисовки.

- Обычные монстры — 8 типов из MONSTER_SPECS (элита — не отдельный тип, это тот же тип с аффиксом).
- Боссы — 10 профилей из BOSS_PROFILES, по одному на уровень (ключ «boss:N», N — номер уровня).
- Уровни появления: по составам волн (levels.LEVELS); для босса — его уровень и пулы призыва
  из профиля (призванные монстры тоже появляются на этом уровне).
- Механика: однострочное описание по коду. Числа — из констант monsters.py и профилей боссов;
  у взрывателя радиус и урон живут в main.py, здесь они продублированы и сверяются тестом.
- Статус: «встречен» — убит хоть раз (накопитель progress.json codex_monsters), иначе «не встречен».
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

import levels
import monsters as mon

BESTIARY_MONSTERS: Tuple[str, ...] = (
    "zombie", "sprinter", "tank", "spitter", "bomber", "shield", "toxic", "buffer",
)

MET = "met"
UNMET = "unmet"
MET_LABEL = "ВСТРЕЧЕН"
UNMET_LABEL = "НЕ ВСТРЕЧЕН"
UNKNOWN_TEXT = "???"

# Значения, продублированные из main.py (тест tests/test_bestiary.py сверяет с ним)
BOMBER_FUSE_DIST = 68.0
BOMBER_FUSE_S = 0.55
BOMBER_BLAST_RADIUS = 95.0
BOMBER_BLAST_DAMAGE = 26.0

KIND_MONSTER = "monster"

# Строка «опасен» для презентаций и карточек (шаг 30). Виды без строки не показывают баннер текста.
DANGER_TEXT: Dict[str, str] = {
    "burrower": "Выпрыгивает из-под ног по маркеру.",
    "resonator": "Ускоряет соседей: толпа становится быстрой.",
    "wasp": "Пикирует по пунктиру: уходи вбок.",
    "collector": "Крадёт оружие с пола: убей, и оно вернётся.",
}
KIND_BOSS = "boss"


@dataclass(frozen=True)
class BestiaryEntry:
    kind: str                 # KIND_MONSTER | KIND_BOSS
    key: str                  # «zombie» или «boss:6» — ключ накопителя
    mtype: str                # тип спрайта: «zombie» … «boss»
    name: str
    mechanic: str
    levels: Tuple[int, ...]   # номера уровней появления
    status: str               # MET | UNMET
    boss_profile: "mon.BossProfile | None" = None


def kill_key(mtype: str, level_num: int) -> str:
    """Ключ накопителя убийства: тип для обычных, «boss:N» для босса уровня N."""
    return f"boss:{level_num}" if mtype == "boss" else mtype


def _monster_levels(mtype: str) -> Tuple[int, ...]:
    found = []
    for lvl in levels.LEVELS:
        in_waves = any(w.counts.get(mtype, 0) > 0 for w in lvl.waves)
        boss = mon.BOSS_PROFILES.get(lvl.level_num)
        in_summons = boss is not None and any(
            mtype in pool for pool in (boss.summon_pool_1, boss.summon_pool_2)
        )
        if in_waves or in_summons:
            found.append(lvl.level_num)
    return tuple(found)


def _name(mtype: str) -> str:
    return mon.MONSTER_SPECS[mtype].name


def monster_mechanic(mtype: str) -> str:
    """Одна строка механики обычного монстра (по коду monsters.py)."""
    if mtype == "zombie":
        return "Идёт прямо на игрока, особых приёмов нет."
    if mtype == "sprinter":
        return "Быстрый; пока игрок дальше 90 px, идёт зигзагом."
    if mtype == "tank":
        return (f"Медленный и живучий; монету роняет в {mon.TANK_COIN_DROP_CHANCE:.0%} случаев, "
                f"оружие — в {mon.TANK_WEAPON_DROP_CHANCE:.0%}.")
    if mtype == "spitter":
        return "Держит дистанцию 210–330 px и стреляет по игроку (урон 20)."
    if mtype == "bomber":
        return (f"Бежит на игрока; у {BOMBER_FUSE_DIST:.0f} px запускает фитиль {BOMBER_FUSE_S:g} с "
                f"и взрывается (радиус {BOMBER_BLAST_RADIUS:.0f}, урон {BOMBER_BLAST_DAMAGE:.0f}).")
    if mtype == "shield":
        return (f"Щит спереди: урон ×{mon.SHIELD_FRONT_MULT:g}, в спину ×{mon.SHIELD_BACK_MULT:g}; "
                "щит поворачивается к игроку.")
    if mtype == "toxic":
        return (f"Держит {mon.TOXIC_NEAR:.0f}–{mon.TOXIC_FAR:.0f} px и плюёт кислотой: "
                f"на месте игрока остаётся лужа (радиус {mon.TOXIC_PUDDLE_R:.0f}, {mon.TOXIC_PUDDLE_S:g} с).")
    if mtype == "buffer":
        return (f"Держится позади; каждые {mon.BUFFER_PULSE_S:g} с даёт до {mon.BUFFER_MAX_TARGETS} союзникам "
                f"в радиусе {mon.BUFFER_RADIUS:.0f} px бафф на {mon.BUFFER_BUFF_S:g} с "
                f"(скорость ×{mon.BUFFER_SPEED_MULT:g}, урон ×{mon.BUFFER_DMG_MULT:g}); боссу не действует.")
    raise KeyError(mtype)


def boss_mechanic(p: "mon.BossProfile") -> str:
    """Одна строка механики босса: веер, нова, рывок, призыв и вторая фаза (по профилю)."""
    parts = [f"веер {p.fan_count_1}/{p.fan_count_2} снарядов"]
    if p.nova_count:
        parts.append(f"нова {p.nova_count} снарядов с фазы {p.nova_phase}")
    if p.charge_phase:
        parts.append(f"рывок с фазы {p.charge_phase}")
    parts.append(f"призыв {p.summon_count_1}/{p.summon_count_2}")
    return "; ".join(parts) + "; при HP ≤50% — вторая фаза (скорость ×1.38)."


def entries(save) -> Tuple[BestiaryEntry, ...]:
    """Все записи бестиария: сначала обычные монстры, затем боссы по уровням."""
    out = []
    for mtype in BESTIARY_MONSTERS:
        key = mtype
        out.append(BestiaryEntry(
            kind=KIND_MONSTER, key=key, mtype=mtype, name=_name(mtype),
            mechanic=monster_mechanic(mtype), levels=_monster_levels(mtype),
            status=MET if key in save.codex_monsters else UNMET,
        ))
    for level_num in sorted(mon.BOSS_PROFILES):
        p = mon.BOSS_PROFILES[level_num]
        key = kill_key("boss", level_num)
        out.append(BestiaryEntry(
            kind=KIND_BOSS, key=key, mtype="boss", name=p.name,
            mechanic=boss_mechanic(p), levels=(level_num,),
            status=MET if key in save.codex_monsters else UNMET,
            boss_profile=p,
        ))
    return tuple(out)


def format_levels(levels: Tuple[int, ...]) -> str:
    """Номера уровней строкой с диапазонами: (1,2,3,5,8,9,10) → «1–3, 5, 8–10»."""
    if not levels:
        return "—"
    parts = []
    start = prev = levels[0]
    for n in levels[1:] + (None,):
        if n is not None and n == prev + 1:
            prev = n
            continue
        parts.append(str(start) if start == prev else f"{start}–{prev}")
        if n is not None:
            start = prev = n
    return ", ".join(parts)


def counts(es) -> Dict[str, int]:
    return {
        "met": sum(1 for e in es if e.status == MET),
        "total": len(es),
    }
