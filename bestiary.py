"""
Бестиарий (шаг 23, D): записи о типах монстров и боссах, без отрисовки.

- Обычные монстры — 8 типов из MONSTER_SPECS (элита — не отдельный тип, это тот же тип с аффиксом).
- Боссы — роли расписания сложности (boss_schedule), по одному на уровень с боссом (ключ «boss:N», N — номер уровня).
- Уровни появления: по составам волн (levels.LEVELS); для босса — его уровень и пулы призыва
  из профиля (призванные монстры тоже появляются на этом уровне).
- Механика: однострочное описание по коду. Числа — из констант monsters.py и профилей боссов;
  у взрывателя радиус и урон живут в main.py, здесь они продублированы и сверяются тестом.
- Статус: «встречен» — убит хоть раз (накопитель progress.json codex_monsters), иначе «не встречен».
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple

import levels
import monsters as mon
import boss_schedule as _sched  # ход 26: боссы бестиария — по сложности

BESTIARY_MONSTERS: Tuple[str, ...] = (
    "zombie", "sprinter", "tank", "spitter", "bomber", "shield", "toxic", "buffer",
    "burrower", "resonator", "wasp", "collector",  # шаг 30: новые виды (карточка по стадиям знания, см. ниже)
)
NEW_TYPES: Tuple[str, ...] = ("burrower", "resonator", "wasp", "collector")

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
    "burrower": "Выпрыгивает из-под ног — следи за маркером на полу",
    "resonator": "Ускоряет соседей — толпа становится быстрой",
    "wasp": "Пикирует с воздуха по пунктиру",
    "collector": "Крадёт предметы с пола — забирай раньше или догоняй",
}

# Карточка нового вида (шаг 30 K). Стадии знания по числу убийств: 0 — «опасен»; 1+ — «контрится» и «роняет»;
# 25+ — точные цифры. Тексты короткие: строка в карточке ~58 символов, на карточке 4 строки.
# «Роняет» — по дроп-таблице вида (monsters.roll_drops); патроны падают с любого врага, не с этого вида.
COUNTER_TEXT: Dict[str, str] = {
    "burrower": "Отходи с маркера. Взрывы бьют холмик (30% урона). После прыжка беззащитен 1,1 с",
    "resonator": "Убей первым или держи дистанцию. Сам бьёт слабо",
    "wasp": "Шаг вбок от пунктира. Дробовик в упор, пока оглушена. Крио роняет на землю",
    "collector": "Урона не наносит. Смерть возвращает украденное на пол",
}
# Строка «роняет» (правка шага 30, часть 2): патроны и аптечка падают с ЛЮБОГО убийства
# (main._on_monster_killed), поэтому их не приписываем виду; у каждого вида — свои монеты и оружие.
GLOBAL_DROPS_TEXT = "Патроны и аптечка — как с любого врага"
# Резонатор, веспа и сборщик роняют монеты и оружие по общим шансам (monsters.roll_drops, ветка else):
# строка говорит это прямо, хотя редактура предлагала только патроны и аптечку (см. отчёт части 3).
DROPS_TEXT: Dict[str, str] = {
    "burrower": "Монеты. " + GLOBAL_DROPS_TEXT,
    "resonator": "Монеты и оружие. " + GLOBAL_DROPS_TEXT,
    "wasp": "Монеты и оружие. " + GLOBAL_DROPS_TEXT,
    "collector": "Украденное, монеты и оружие. " + GLOBAL_DROPS_TEXT,
}
KNOW_KILLS_COUNTER = 1    # убийств, с которых видна строка «контрится» и «роняет»
KNOW_KILLS_NUMBERS = 25   # убийств, с которых видны точные цифры

def _ru(x: float) -> str:
    """Число для текста по-русски: без хвостовых нулей, десятичная запятая (57.6 → «57,6»)."""
    return f"{x:g}".replace(".", ",")


def numbers_text(mtype: str) -> str:
    """Точные цифры вида из констант monsters_new (ТЗ): HP, скорость, радиусы, кулдауны. Сверяется тестом."""
    import monsters_new as MN
    if mtype == "burrower":
        return (f"HP {_ru(MN.BURROW_HP)} · скорость под землёй {_ru(MN.BURROW_SPEED[0])}–{_ru(MN.BURROW_SPEED[1])} "
                f"px/с · цикл {_ru(MN.BURROW_TIME[0])}–{_ru(MN.BURROW_TIME[1])} с · маркер ~{_ru(MN.BURROW_BLAST_R)} px")
    if mtype == "resonator":
        return (f"HP {_ru(MN.RES_HP)} · скорость {_ru(MN.RES_SPEED)} px/с · импульс раз в ~{_ru(MN.RES_PULSE_CYCLE)} с · "
                f"радиус {_ru(MN.RES_EFFECT_R)} px")
    if mtype == "wasp":
        return (f"HP {_ru(MN.WASP_HP)} · z {_ru(MN.WASP_Z)} · пике раз в {_ru(MN.WASP_CD[0])}–{_ru(MN.WASP_CD[1])} с, "
                f"{_ru(MN.WASP_DIVE_V)} px/с · удар {_ru(MN.WASP_ZOMBIE_CONTACT * MN.WASP_HIT_MULT)}")
    if mtype == "collector":
        return (f"HP {_ru(MN.COLLECTOR_HP)} · {_ru(MN.COLLECTOR_SPEED)} px/с · "
                f"канал подбора {_ru(MN.COLLECTOR_CHANNEL_S)} с · без контакта")
    raise KeyError(mtype)


# Ход 30, пункт 4: подмена иконок бестиария авторскими картинками (значки «мыло» — решение автора).
# Файл bestiary_icons/<ключ>.png (ключ: тип монстра, для боссов «boss_N» вместо «boss:N») — заменяет
# отрисовку в карточке; нет файла — прежний путь. Картинка проходит тот же contain в BEST_ICON_BOX.
BESTIARY_ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bestiary_icons")


def override_path(key: str) -> Optional[str]:
    """Путь к авторской иконке вида или None. Ключ с «:» (boss:N) сохраняется в имени файла как «boss_N»."""
    path = os.path.join(BESTIARY_ICON_DIR, key.replace(":", "_") + ".png")
    return path if os.path.isfile(path) else None


def load_override(key: str):
    """Поверхность авторской иконки или None. Загрузка — без кэша здесь (кэшируют карточки в hud)."""
    path = override_path(key)
    if path is None:
        return None
    import pygame
    return pygame.image.load(path).convert_alpha()


def make_icon_monster(mtype: str) -> "mon.Monster":
    """Экземпляр вида для иконки карточки (отрисовка существующим Monster.draw). Состояние random не сдвигает:
    конструктор монстра тянет глобальный random, поэтому снимаем и возвращаем его состояние."""
    import random
    state = random.getstate()
    try:
        m = mon.Monster(mtype, 0.0, 0.0, elite=False)
    finally:
        random.setstate(state)
    m.z = 0.0  # иконка — на земле, без тени и подъёма
    return m


def knowledge_stage(kills: int) -> int:
    """0 — только «опасен»; 1 — + контрится и роняет; 2 — + точные цифры."""
    if kills >= KNOW_KILLS_NUMBERS:
        return 2
    if kills >= KNOW_KILLS_COUNTER:
        return 1
    return 0


def new_card_rows(mtype: str, kills: int) -> Tuple[Tuple[str, str], ...]:
    """Строки карточки нового вида по стадии знания: (подпись, текст)."""
    rows = [("опасен", DANGER_TEXT[mtype])]
    stage = knowledge_stage(kills)
    if stage >= 1:
        rows.append(("контрится", COUNTER_TEXT[mtype]))
        rows.append(("роняет", DROPS_TEXT[mtype]))
    if stage >= 2:
        rows.append(("цифры", numbers_text(mtype)))
    return tuple(rows)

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
    kills: int = 0            # убийств этого вида (шаг 30 K)
    deaths: int = 0           # смертей игрока от этого вида (шаг 30 K)


def kill_key(mtype: str, level_num: int) -> str:
    """Ключ накопителя убийства: тип для обычных, «boss:N» для босса уровня N."""
    return f"boss:{level_num}" if mtype == "boss" else mtype


def _monster_levels(mtype: str) -> Tuple[int, ...]:
    found = []
    for lvl in levels.LEVELS:
        in_waves = any(w.counts.get(mtype, 0) > 0 for w in lvl.waves)
        boss = mon.BOSS_PROFILES.get(lvl.level_num) if _sched.default_role(lvl.level_num) else None  # L1 — резерв, без босса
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
    if mtype in NEW_TYPES:
        return f"{DANGER_TEXT[mtype]} {COUNTER_TEXT[mtype]}"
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


def entries(save, diff_idx: int = 0) -> Tuple[BestiaryEntry, ...]:
    """Все записи бестиария: сначала обычные монстры, затем боссы уровней выбранной сложности.
    Ход 26: роль босса — из расписания сложности (boss_schedule); ключ boss:N — номер уровня (структура сохранений не меняется)."""
    out = []
    for mtype in BESTIARY_MONSTERS:
        key = mtype
        if mtype in NEW_TYPES:
            # Новые виды: «встречен» — появился в бою (codex_seen); счётчики — для стадий карточки
            status = MET if save.is_seen(mtype) else UNMET
        else:
            status = MET if key in save.codex_monsters else UNMET
        out.append(BestiaryEntry(
            kind=KIND_MONSTER, key=key, mtype=mtype, name=_name(mtype),
            mechanic=monster_mechanic(mtype), levels=_monster_levels(mtype),
            status=status,
            kills=save.kill_count(key), deaths=save.death_count(key),
        ))
    for level_num in _sched.boss_levels(diff_idx):
        p = mon.ROLE_BOSS_PROFILE[_sched.boss_entry(diff_idx, level_num)[0]]
        key = kill_key("boss", level_num)
        out.append(BestiaryEntry(
            kind=KIND_BOSS, key=key, mtype="boss", name=p.name,
            mechanic=boss_mechanic(p), levels=(level_num,),
            status=MET if key in save.codex_monsters else UNMET,
            boss_profile=p,
        ))
    return tuple(out)


def appears_text(levels: Tuple[int, ...], fits: Optional[Callable[[str], bool]] = None) -> str:
    """Строка карточки «Появляется» (шаг 30, часть 3, п.5).

    Полный список с диапазонами подряд идущих уровней: «ур. 3, 5–10». Один уровень — без «+» («ур. 4»).
    Если полная строка не помещается (fits(текст) → False), сокращаем до открытого диапазона с первого уровня:
    «ур. 3+». Пустой список — «—». fits=None — полная строка без проверки ширины."""
    if not levels:
        return "Появляется: —"
    if len(levels) == 1:
        return f"Появляется: ур. {levels[0]}"
    full = f"Появляется: ур. {format_levels(levels)}"
    if fits is None or fits(full):
        return full
    return f"Появляется: ур. {min(levels)}+"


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
