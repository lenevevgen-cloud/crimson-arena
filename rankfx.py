"""
Модуль rankfx.py — строки «Ранг N → N+1: эффект A → B» для карточек и узлов.

Значения берутся из тех же функций, что и игра:
  - улучшения уровня: UpgradeManager (upgrades.py);
  - узлы дерева: skilltree.SKILL_MAP и эффекты узла (per_rank), базовый рывок — player.DASH_COOLDOWN;
  - магазин: shop.belt_damage / drone_damage / orbital_damage / orbital_radius,
    player.orbital_cooldown_for / slowmo_cooldown_for / slowmo_duration_for, константы TITAN_*.

Если ранг не меняет эффект, строка честно говорит «без изменений» (такие ранги в магазине есть,
см. отчёт о шагах 18.5 и 19).
"""
from __future__ import annotations

from typing import Callable, List, Optional, Tuple

import player as player_mod
import shop
import skilltree
from upgrades import UPGRADE_MAP, UpgradeManager

# Значение эффекта по уровню/рангу: None — эффект ещё не действует (для магазина до покупки)
Fn = Callable[[int], Optional[str]]
Entry = Tuple[str, Fn]


def _pct(x: float) -> str:
    """Со знаком: +15%, -10%, +0%."""
    return f"{round(x * 100):+d}%"


def _pct_abs(x: float) -> str:
    """Без знака: 12%."""
    return f"{round(x * 100)}%"


# ----------------------------------------------------------------------
# Улучшения уровня (карточка при левел-апе). Уровень 0..max_level.
# ----------------------------------------------------------------------
def _um(uid: str, level: int) -> UpgradeManager:
    m = UpgradeManager()
    if level > 0:
        m.levels = {uid: level}
    return m


UPGRADE_EFFECTS: dict = {
    "damage": [("урон оружия", lambda L: _pct(_um("damage", L).damage_mult() - 1))],
    "fire_rate": [("скорострельность", lambda L: _pct(_um("fire_rate", L).fire_rate_mult() - 1))],
    "move_speed": [("скорость передвижения", lambda L: _pct(_um("move_speed", L).move_speed_mult() - 1))],
    "bullet_speed": [("скорость пуль", lambda L: _pct(_um("bullet_speed", L).bullet_speed_mult() - 1))],
    "magnet": [("радиус притяжения", lambda L: f"{_um('magnet', L).magnet_radius():.0f} px")],
    "xp_bonus": [("опыт", lambda L: _pct(_um("xp_bonus", L).xp_mult() - 1))],
    "max_hp": [("макс. HP", lambda L: f"+{25 * L}")],
    "regen": [("регенерация", lambda L: f"{_um('regen', L).regen_per_sec():.1f} HP/с")],
    "explosion": [("радиус взрыва", lambda L: _pct(_um("explosion", L).explosion_mult() - 1))],
    "crit": [("шанс крита", lambda L: _pct_abs(_um("crit", L).crit_chance()))],
    "multishot": [("доп. снарядов", lambda L: f"+{_um('multishot', L).extra_projectiles()}")],
    "dash_cd": [("перезарядка рывка",
                 lambda L: f"{player_mod.DASH_COOLDOWN * _um('dash_cd', L).dash_cd_mult():.2f} с")],
    "armor": [("входящий урон", lambda L: _pct(_um("armor", L).damage_taken_mult() - 1))],
    "vampirism": [("шанс +2 HP за убийство", lambda L: _pct_abs(_um("vampirism", L).vampirism_chance()))],
    "pierce": [("пробитие пуль", lambda L: f"+{_um('pierce', L).extra_pierce()}")],
    "ammo_pack": [("патроны из ящиков", lambda L: _pct(_um("ammo_pack", L).ammo_mult() - 1))],
    "accuracy": [("разброс", lambda L: _pct(_um("accuracy", L).spread_mult() - 1))],
    "knockback": [("отбрасывание", lambda L: _pct(_um("knockback", L).knockback_mult() - 1))],
    "luck": [("шанс дропа", lambda L: _pct(_um("luck", L).drop_luck_mult() - 1))],
    "berserk": [("урон при HP 0", lambda L: _pct(_um("berserk", L).damage_mult(hp_ratio=0.0) - 1))],
}


def upgrade_next_rank(uid: str, level: int) -> str:
    """Строка для карточки улучшения: что даёт ранг level+1."""
    u = UPGRADE_MAP[uid]
    if level >= u.max_level:
        return "Ранг полностью открыт"
    parts = []
    for label, fn in UPGRADE_EFFECTS[uid]:
        before, after = fn(level), fn(level + 1)
        if before != after:
            # «+0 → +1» связано неразрывными пробелами: перенос не рвёт пару (этап C, п.3)
            parts.append(f"{label} {before}\u00a0→\u00a0{after}")
    body = "; ".join(parts) if parts else "без изменений"
    return f"Ранг {level}\u00a0→\u00a0{level + 1}: {body}"


# ----------------------------------------------------------------------
# Дерево умений: эффект узла = per_rank * ранг (суммируется в compute_bonuses)
# ----------------------------------------------------------------------
def _skill_value(stat: str, per_rank: float, rank: int) -> str:
    total = per_rank * rank
    if stat == "dash_cd_mult":
        return f"{player_mod.DASH_COOLDOWN * (1.0 + total):.2f} с"  # базовый рывок 1.65 с
    if stat == "dash_charges_add":
        return f"+{round(total)}"
    if stat == "max_hp_add":
        return f"+{total:g}"
    if stat == "regen_add":
        return f"+{total:.1f} HP/с"
    if stat == "magnet_radius_add":
        return f"+{total:g} px"
    if stat == "elite_coin_add":
        return f"+{total:g}"
    if stat == "dash_iframes_add":
        return f"+{total:.1f} с"
    if stat == "level_start_heal_add":
        return f"{round(total * 100)}% макс. HP"
    if stat == "crit_chance_add":
        return _pct_abs(total)
    if stat == "crit_damage_mult":
        return _pct(total)
    return _pct(total)  # остальные _mult: доля, 0.05 = +5%


SKILL_LABELS = {
    "damage_mult": "урон оружия",
    "fire_rate_mult": "скорострельность",
    "crit_chance_add": "шанс крита",
    "crit_damage_mult": "урон крита",
    "bullet_speed_mult": "скорость пуль",
    "max_hp_add": "макс. HP",
    "regen_add": "регенерация",
    "level_start_heal_add": "лечение в начале уровня",
    "damage_taken_mult": "входящий урон",
    "move_speed_mult": "скорость передвижения",
    "dash_cd_mult": "перезарядка рывка",
    "dash_charges_add": "заряды рывка",
    "dash_iframes_add": "неуязвимость рывка",
    "dash_speed_mult": "скорость рывка",
    "coin_mult": "монеты",
    "drop_luck_mult": "шанс дропа",
    "ammo_mult": "патроны из ящиков",
    "magnet_radius_add": "радиус притяжения",
    "elite_coin_add": "монет с элитного монстра",
    "xp_mult": "опыт",
}


def skill_next_rank(uid: str, rank: int) -> str:
    """Строка для панели узла: что даёт ранг rank+1 (эффект узла, при базовых значениях)."""
    node = skilltree.get_node(uid)
    if node is None:
        return ""
    if rank >= node.max_rank:
        return "Ранг полностью куплен"
    parts = []
    for eff in node.effects:
        label = SKILL_LABELS.get(eff.stat, eff.stat)
        before = _skill_value(eff.stat, eff.per_rank, rank)
        after = _skill_value(eff.stat, eff.per_rank, rank + 1)
        parts.append(f"{label} {before} → {after}")
    return f"Ранг {rank} → {rank + 1}: " + "; ".join(parts)


# ----------------------------------------------------------------------
# Магазин: до покупки (ранг 0) эффекта ещё нет — показываем только значение после покупки
# ----------------------------------------------------------------------
def _titan(rank: int) -> str:
    return _pct(player_mod.TITAN_REDUCTION[min(3, rank)] - 1)


SHOP_EFFECTS: dict = {
    "grenadier_belt": [
        ("урон взрыва", lambda R: None if R == 0 else f"{shop.belt_damage(R):g}"),
    ],
    "orbital_strike": [
        ("урон удара", lambda R: None if R == 0 else f"{shop.orbital_damage(R):g}"),
        ("радиус", lambda R: None if R == 0 else f"{shop.orbital_radius(R):g} px"),
        ("кд", lambda R: None if R == 0 else f"{player_mod.orbital_cooldown_for(R):.1f} с"),
    ],
    "double_dash": [
        ("заряды рывка", lambda R: None if R == 0 else "2"),
    ],
    "combat_drone": [
        ("урон дрона", lambda R: None if R == 0 else f"{shop.drone_damage(R):g}"),
    ],
    "titanium_skin": [
        ("входящий урон", lambda R: None if R == 0 else _titan(R)),
        ("макс. HP", lambda R: None if R == 0 else f"+{player_mod.TITAN_HP_PER_RANK * R:g}"),
    ],
    "time_dilation": [
        ("кд", lambda R: None if R == 0 else f"{player_mod.slowmo_cooldown_for(R):.1f} с"),
        ("длительность", lambda R: None if R == 0 else f"{player_mod.slowmo_duration_for(R):.2f} с"),
    ],
    "ricochet": [("отскоков от препятствий", lambda R: None if R == 0 else "1")],
    "homing": [("самонаведение", lambda R: None if R == 0 else "включено")],
    "chain_lightning": [
        ("целей дуги", lambda R: None if R == 0 else "2"),
        ("урон дуги", lambda R: None if R == 0 else "35%"),
    ],
    "ice_aura": [("замедление", lambda R: None if R == 0 else "30%")],
    "blood_harvest": [("HP за убийство", lambda R: None if R == 0 else f"+{4 * R}")],
    "pain_fury": [("скорострельность после ранения", lambda R: None if R == 0 else f"+60% на {player_mod.PAIN_FURY_S:g} с")],
}


CONSUMABLE_TEXT = {
    "reroll_pack": "+1 переброс улучшений (R)",
    "medkit_pack": "аптечка: +40% HP (клавиша H)",
    "shield_pack": "щит: поглотит 1 удар",
}


def shop_next_rank(uid: str, rank: int, max_rank: int) -> str:
    """Строка для карточки магазина: что даёт следующая покупка."""
    if shop.SHOP_MAP[uid].consumable:
        return f"Купить: {CONSUMABLE_TEXT[uid]}; куплено в забеге: {rank}"
    if rank >= max_rank:
        return "Ранг полностью куплен"
    parts = []
    for label, fn in SHOP_EFFECTS[uid]:
        before, after = fn(rank), fn(rank + 1)
        if after is None or before == after:
            continue
        parts.append(f"{label} {after}" if before is None else f"{label} {before} → {after}")
    if rank == 0:
        return "После покупки: " + ("; ".join(parts) if parts else "без изменений")
    body = "; ".join(parts) if parts else "без изменений"
    return f"Ранг {rank} → {rank + 1}: {body}"

