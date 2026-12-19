"""
Модуль skilltree.py — постоянное дерево умений героя Crimson Arena.

Только данные и логика: без pygame, без отрисовки и без ввода.
Отрисовку и управление делают hud.py / main.py.

Структура:
- корневой узел-ядро ("core") открывает все четыре ветки;
- ветки: «Нападение», «Живучесть», «Подвижность», «Добыча»;
- у каждого узла до 3 рангов; цена ранга N (1, 2, 3) = N очков мастерства;
- узел доступен, только если его родитель куплен хотя бы на 1 ранг.

Статусы узла:
- КУПЛЕНО            — все ранги куплены;
- ДОСТУПНО           — родитель готов, можно купить следующий ранг;
- ТРЕБУЕТСЯ: <имя>   — не куплен родительский узел.

Бонусы: compute_bonuses(save) возвращает словарь «стат -> значение».
Статы с суффиксом _mult — итоговый множитель (1.0 = без изменений),
статы с суффиксом _add — итоговая прибавка (0.0 = без изменений).
Эффекты узлов суммируются: множитель = 1 + сумма процентов по всем узлам.

Интеграция с save_manager.SaveManager (duck typing):
- чтение рангов: save.skill_rank(uid);
- баланс очков: save.skill_points;
- покупка: save.purchase_skill(uid, cost, max_rank) — баланс и запись делает SaveManager.
Очки мастерства начисляет save_manager.register_clear; здесь их только тратят.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:  # только для подсказок типов, без импорта в рантайме
    from save_manager import SaveManager


ROOT_UID = "core"          # uid корневого узла-ядра
MAX_RANK = 3               # верхняя граница рангов у любого узла
# Цена следующего ранга по номеру ранга: ранг 1 — 1 очко, ранг 2 — 3, ранг 3 — 6 (нелинейно)
RANK_COSTS = (1, 3, 6)
PARENT_MIN_RANK = 1        # родитель должен быть куплен хотя бы на столько рангов

BRANCH_ORDER: Tuple[str, ...] = ("attack", "survival", "mobility", "loot")
BRANCH_NAMES: Dict[str, str] = {
    "core": "Ядро",
    "attack": "Нападение",
    "survival": "Живучесть",
    "mobility": "Подвижность",
    "loot": "Добыча",
}


class NodeStatus(Enum):
    """Статус узла. Значение — подпись для интерфейса (без имени родителя)."""

    OWNED = "КУПЛЕНО"
    AVAILABLE = "ДОСТУПНО"
    LOCKED = "ТРЕБУЕТСЯ"


# Стат -> тип: "mult" (итог = 1 + сумма) или "add" (итог = сумма)
STAT_KINDS: Dict[str, str] = {
    "damage_mult": "mult",            # урон оружия
    "fire_rate_mult": "mult",         # скорострельность
    "crit_chance_add": "add",         # шанс крита (доля, 0.03 = +3%)
    "crit_damage_mult": "mult",       # множитель урона крита поверх базового
    "bullet_speed_mult": "mult",      # скорость полёта пуль
    "max_hp_add": "add",              # максимальное HP
    "regen_add": "add",               # HP в секунду
    "level_start_heal_add": "add",    # доля макс. HP, восстанавливаемая в начале уровня
    "damage_taken_mult": "mult",      # входящий урон (меньше 1.0 = защита)
    "move_speed_mult": "mult",        # скорость передвижения
    "dash_cd_mult": "mult",           # перезарядка рывка (меньше 1.0 = быстрее)
    "dash_charges_add": "add",        # заряды рывка
    "dash_iframes_add": "add",        # секунды неуязвимости во время рывка
    "dash_speed_mult": "mult",        # скорость рывка
    "coin_mult": "mult",              # монеты
    "drop_luck_mult": "mult",         # шанс дропа
    "ammo_mult": "mult",              # патроны из ящиков
    "magnet_radius_add": "add",       # радиус притяжения кристаллов, пиксели
    "elite_coin_add": "add",          # монеты с элитного монстра
    "xp_mult": "mult",                # получаемый опыт
}


@dataclass(frozen=True)
class SkillEffect:
    """Эффект за ранг: stat += per_rank * rank (для _mult — доля, 0.05 = +5%)."""

    stat: str
    per_rank: float


@dataclass(frozen=True)
class SkillNode:
    uid: str
    name: str
    branch: str                       # ключ из BRANCH_NAMES
    description: str
    max_rank: int                     # 1..MAX_RANK
    parent_uid: Optional[str]         # None только у корня
    x: int                            # координаты сетки для отрисовки (HUD масштабирует сам)
    y: int
    effects: Tuple[SkillEffect, ...]


SKILL_NODES: Tuple[SkillNode, ...] = (
    # --- Ядро ---
    SkillNode(
        uid=ROOT_UID, name="Ядро героя", branch="core",
        description="Основа дерева. За ранг +5% получаемого опыта.",
        max_rank=3, parent_uid=None, x=0, y=0,
        effects=(SkillEffect("xp_mult", 0.05),),
    ),

    # --- Нападение ---
    SkillNode(
        uid="atk_caliber", name="Калибр", branch="attack",
        description="+5% урона оружия за ранг.",
        max_rank=2, parent_uid=ROOT_UID, x=0, y=-1,
        effects=(SkillEffect("damage_mult", 0.05),),
    ),
    SkillNode(
        uid="atk_rapid", name="Быстрый курок", branch="attack",
        description="+5% скорострельности за ранг.",
        max_rank=2, parent_uid="atk_caliber", x=-1, y=-2,
        effects=(SkillEffect("fire_rate_mult", 0.05),),
    ),
    SkillNode(
        uid="atk_precision", name="Точный прицел", branch="attack",
        description="+3% шанса крита за ранг.",
        max_rank=2, parent_uid="atk_caliber", x=1, y=-2,
        effects=(SkillEffect("crit_chance_add", 0.03),),
    ),
    SkillNode(
        uid="atk_velocity", name="Скоростные пули", branch="attack",
        description="+8% скорости полёта пуль за ранг.",
        max_rank=2, parent_uid="atk_rapid", x=-2, y=-3,
        effects=(SkillEffect("bullet_speed_mult", 0.08),),
    ),
    SkillNode(
        uid="atk_lethal", name="Смертельный удар", branch="attack",
        description="+15% урона от критического попадания за ранг.",
        max_rank=2, parent_uid="atk_precision", x=2, y=-3,
        effects=(SkillEffect("crit_damage_mult", 0.15),),
    ),

    # --- Живучесть ---
    SkillNode(
        uid="sur_fortress", name="Крепость", branch="survival",
        description="+10 к максимальному HP за ранг.",
        max_rank=2, parent_uid=ROOT_UID, x=-1, y=0,
        effects=(SkillEffect("max_hp_add", 10.0),),
    ),
    SkillNode(
        uid="sur_regen", name="Регенерация", branch="survival",
        description="+0.5 HP в секунду за ранг.",
        max_rank=2, parent_uid="sur_fortress", x=-2, y=-1,
        effects=(SkillEffect("regen_add", 0.5),),
    ),
    SkillNode(
        uid="sur_armor", name="Броня", branch="survival",
        description="-5% входящего урона за ранг.",
        max_rank=2, parent_uid="sur_fortress", x=-2, y=1,
        effects=(SkillEffect("damage_taken_mult", -0.05),),
    ),
    SkillNode(
        uid="sur_field_repair", name="Полевой ремонт", branch="survival",
        description="+10% макс. HP восстанавливается в начале уровня за ранг.",
        max_rank=2, parent_uid="sur_regen", x=-3, y=-2,
        effects=(SkillEffect("level_start_heal_add", 0.10),),
    ),
    SkillNode(
        uid="sur_steel_will", name="Стальной дух", branch="survival",
        description="-3% входящего урона за ранг.",
        max_rank=2, parent_uid="sur_armor", x=-3, y=2,
        effects=(SkillEffect("damage_taken_mult", -0.03),),
    ),

    # --- Подвижность ---
    SkillNode(
        uid="mob_stride", name="Лёгкая походка", branch="mobility",
        description="+5% скорости передвижения за ранг.",
        max_rank=2, parent_uid=ROOT_UID, x=0, y=1,
        effects=(SkillEffect("move_speed_mult", 0.05),),
    ),
    SkillNode(
        uid="mob_reactive", name="Реактивный рывок", branch="mobility",
        description="-10% перезарядки рывка за ранг.",
        max_rank=2, parent_uid="mob_stride", x=-1, y=2,
        effects=(SkillEffect("dash_cd_mult", -0.10),),
    ),
    SkillNode(
        uid="mob_extra_charge", name="Запасной заряд", branch="mobility",
        description="+1 заряд рывка за ранг.",
        max_rank=2, parent_uid="mob_reactive", x=-2, y=3,
        effects=(SkillEffect("dash_charges_add", 1.0),),
    ),
    SkillNode(
        uid="mob_phantom", name="Призрачный шаг", branch="mobility",
        description="+0.1 с неуязвимости во время рывка за ранг.",
        max_rank=2, parent_uid="mob_reactive", x=0, y=3,
        effects=(SkillEffect("dash_iframes_add", 0.1),),
    ),
    SkillNode(
        uid="mob_power_dash", name="Мощный рывок", branch="mobility",
        description="+8% скорости рывка за ранг.",
        max_rank=2, parent_uid="mob_stride", x=1, y=2,
        effects=(SkillEffect("dash_speed_mult", 0.08),),
    ),

    # --- Добыча ---
    SkillNode(
        uid="loot_hunter", name="Охотник за монетами", branch="loot",
        description="+15% получаемых монет за ранг.",
        max_rank=2, parent_uid=ROOT_UID, x=1, y=0,
        effects=(SkillEffect("coin_mult", 0.15),),
    ),
    SkillNode(
        uid="loot_luck", name="Чутьё добычи", branch="loot",
        description="+10% шанса выпадения дропа за ранг.",
        max_rank=2, parent_uid="loot_hunter", x=2, y=-1,
        effects=(SkillEffect("drop_luck_mult", 0.10),),
    ),
    SkillNode(
        uid="loot_stash", name="Запасливость", branch="loot",
        description="+10% патронов из ящиков за ранг.",
        max_rank=2, parent_uid="loot_hunter", x=2, y=1,
        effects=(SkillEffect("ammo_mult", 0.10),),
    ),
    SkillNode(
        uid="loot_magnet", name="Магнит добычи", branch="loot",
        description="+20 к радиусу притяжения кристаллов за ранг.",
        max_rank=2, parent_uid="loot_luck", x=3, y=-2,
        effects=(SkillEffect("magnet_radius_add", 20.0),),
    ),
    SkillNode(
        uid="loot_elite", name="Элитный трофей", branch="loot",
        description="+1 монета с элитного монстра за ранг.",
        max_rank=2, parent_uid="loot_stash", x=3, y=2,
        effects=(SkillEffect("elite_coin_add", 1.0),),
    ),
)

SKILL_MAP: Dict[str, SkillNode] = {node.uid: node for node in SKILL_NODES}


# ----------------------------------------------------------------------
# Запросы к дереву
# ----------------------------------------------------------------------
def get_node(uid: str) -> Optional[SkillNode]:
    return SKILL_MAP.get(uid)


def _node(uid: str) -> SkillNode:
    node = SKILL_MAP.get(uid)
    if node is None:
        raise KeyError(f"Неизвестный узел дерева умений: {uid!r}")
    return node


def children_of(uid: str) -> List[SkillNode]:
    return [node for node in SKILL_NODES if node.parent_uid == uid]


def rank_of(save: "SaveManager", uid: str) -> int:
    """Текущий ранг узла (читается через save.skill_rank)."""
    _node(uid)
    return max(0, int(save.skill_rank(uid)))


def is_parent_ready(save: "SaveManager", uid: str) -> bool:
    """Родитель куплен хотя бы на PARENT_MIN_RANK рангов (у корня родителя нет)."""
    node = _node(uid)
    if node.parent_uid is None:
        return True
    return rank_of(save, node.parent_uid) >= PARENT_MIN_RANK


def node_status(save: "SaveManager", uid: str) -> NodeStatus:
    node = _node(uid)
    if rank_of(save, uid) >= node.max_rank:
        return NodeStatus.OWNED
    if is_parent_ready(save, uid):
        return NodeStatus.AVAILABLE
    return NodeStatus.LOCKED


def status_text(save: "SaveManager", uid: str) -> str:
    """Строка для интерфейса: «КУПЛЕНО», «ДОСТУПНО» или «ТРЕБУЕТСЯ: <имя родителя>»."""
    status = node_status(save, uid)
    if status is NodeStatus.LOCKED:
        parent = SKILL_MAP[_node(uid).parent_uid]  # type: ignore[index]
        return f"{status.value}: {parent.name}"
    return status.value


def next_rank_cost(save: "SaveManager", uid: str) -> Optional[int]:
    """Цена следующего ранга (RANK_COSTS). None, если узел уже куплен полностью."""
    node = _node(uid)
    rank = rank_of(save, uid)
    if rank >= node.max_rank:
        return None
    return RANK_COSTS[rank]


def can_buy(save: "SaveManager", uid: str) -> bool:
    """Статус ДОСТУПНО и хватает очков мастерства на следующий ранг."""
    cost = next_rank_cost(save, uid)
    if cost is None or not is_parent_ready(save, uid):
        return False
    return save.skill_points >= cost


def try_buy(save: "SaveManager", uid: str) -> bool:
    """
    Покупает один ранг узла. Проверяет родителя и статус здесь;
    баланс очков, лимит ранга и запись файла делает save.purchase_skill.
    """
    if not can_buy(save, uid):
        return False
    cost = next_rank_cost(save, uid)
    if cost is None:
        return False
    return bool(save.purchase_skill(uid, cost, _node(uid).max_rank))


# ----------------------------------------------------------------------
# Суммарные бонусы героя
# ----------------------------------------------------------------------
def compute_bonuses(save: "SaveManager") -> Dict[str, float]:
    """
    Словарь всех статов дерева с итоговыми значениями.
    Пустое дерево -> все _mult = 1.0, все _add = 0.0.
    Применяется к герою на старте уровня поверх улучшений забега.
    """
    bonuses: Dict[str, float] = {
        stat: (1.0 if kind == "mult" else 0.0) for stat, kind in STAT_KINDS.items()
    }
    for node in SKILL_NODES:
        rank = min(node.max_rank, rank_of(save, node.uid))
        if rank <= 0:
            continue
        for effect in node.effects:
            bonuses[effect.stat] += effect.per_rank * rank
    for stat, kind in STAT_KINDS.items():
        value = bonuses[stat]
        if kind == "mult":
            value = max(0.0, value)
        bonuses[stat] = round(value, 6)
    return bonuses


# ----------------------------------------------------------------------
# Проверка целостности данных
# ----------------------------------------------------------------------
def validate_tree() -> List[str]:
    """Возвращает список ошибок структуры (пустой список — дерево корректно)."""
    errors: List[str] = []
    uids = [node.uid for node in SKILL_NODES]
    if len(uids) != len(set(uids)):
        errors.append("повторяются uid узлов")
    if not 20 <= len(SKILL_NODES) <= 24:
        errors.append(f"узлов {len(SKILL_NODES)}, нужно 20–24")
    coords = [(node.x, node.y) for node in SKILL_NODES]
    if len(coords) != len(set(coords)):
        errors.append("повторяются координаты узлов")
    roots = [node for node in SKILL_NODES if node.parent_uid is None]
    if [node.uid for node in roots] != [ROOT_UID]:
        errors.append("корень должен быть единственным узлом без родителя и иметь uid 'core'")
    for node in SKILL_NODES:
        if node.branch not in BRANCH_NAMES:
            errors.append(f"{node.uid}: неизвестная ветка {node.branch!r}")
        if not 1 <= node.max_rank <= MAX_RANK:
            errors.append(f"{node.uid}: max_rank вне 1..{MAX_RANK}")
        if node.parent_uid is not None and node.parent_uid not in SKILL_MAP:
            errors.append(f"{node.uid}: родитель {node.parent_uid!r} не найден")
        for effect in node.effects:
            if effect.stat not in STAT_KINDS:
                errors.append(f"{node.uid}: неизвестный стат {effect.stat!r}")
    # Достижимость от корня (заодно ловит циклы)
    reached = set()
    frontier = [ROOT_UID]
    while frontier:
        current = frontier.pop()
        if current in reached:
            continue
        reached.add(current)
        frontier.extend(child.uid for child in children_of(current))
    unreachable = sorted(set(uids) - reached)
    if unreachable:
        errors.append(f"недостижимы от корня (или цикл): {', '.join(unreachable)}")
    return errors
