"""
Вид дерева умений (ход 36): правила отображения поверх skilltree.py. Без pygame.

Покупку, цены и статусы здесь не определяют: они остаются в skilltree.py (try_buy, node_status,
next_rank_cost). Модуль только переводит состояние дерева в данные для рисования:
- requires_of / requirements_met — массив требований узла, семантика «достаточно одного из»;
  сейчас у каждого узла в игре один родитель, поэтому массив содержит 0 или 1 uid;
- edge_state — состояние связи (закрыта / открыта / пройдена) для пунктира и линии;
- path_ends — узлы, на которых кончается пройденный путь (там ставится точка);
- clamp_axis — панорамирование, которое не уводит дерево за края видимой области;
- zoom_target — зум только между ×1 и ×2 (колесо вверх/вниз);
- SCENARIOS — пять состояний узла для кадров превью (данные — из skilltree, ничего не придумано).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

import skilltree as T

if TYPE_CHECKING:
    from save_manager import SaveManager

ZOOM_LEVELS = (1.0, 2.0)  # докрутка ход 36, п.4: только ×1 и ×2, дробных состояний нет
ZOOM_MIN = min(ZOOM_LEVELS)
ZOOM_MAX = max(ZOOM_LEVELS)
DRAG_PX = 4               # сдвиг мыши, с которого нажатие считается перетаскиванием


def requires_of(node: T.SkillNode) -> List[str]:
    """Требования узла: родители, любой из которых открывает узел. Корень — пустой список."""
    return [node.parent_uid] if node.parent_uid is not None else []


def requirements_met(save: "SaveManager", node: T.SkillNode) -> bool:
    """Семантика «достаточно одного из»: хотя бы одно требование куплено на PARENT_MIN_RANK рангов.
    Совпадает с skilltree.is_parent_ready (тест сверяет на всех узлах)."""
    reqs = requires_of(node)
    if not reqs:
        return True
    return any(T.rank_of(save, uid) >= T.PARENT_MIN_RANK for uid in reqs)


def edge_state(save: "SaveManager", parent_uid: str, child_uid: str) -> str:
    """«passed» — потомок куплен; «open» — родитель открыт, потомок ещё нет; «closed» — родитель закрыт."""
    if T.rank_of(save, child_uid) > 0:
        return "passed"
    if T.rank_of(save, parent_uid) >= T.PARENT_MIN_RANK:
        return "open"
    return "closed"


def path_ends(save: "SaveManager") -> List[str]:
    """Конец пройденного пути: купленный узел, у которого нет купленных потомков."""
    ends = []
    for node in T.SKILL_NODES:
        if T.rank_of(save, node.uid) <= 0:
            continue
        if any(T.rank_of(save, child.uid) > 0 for child in T.children_of(node.uid)):
            continue
        ends.append(node.uid)
    return ends


def branch_progress(save: "SaveManager", branch: str) -> Tuple[int, int]:
    """(изучено рангов, всего рангов) по ветке."""
    nodes = [n for n in T.SKILL_NODES if n.branch == branch]
    have = sum(T.rank_of(save, n.uid) for n in nodes)
    total = sum(n.max_rank for n in nodes)
    return have, total


def total_progress(save: "SaveManager") -> Tuple[int, int]:
    """(изучено рангов, всего рангов) по всему дереву."""
    have = sum(T.rank_of(save, n.uid) for n in T.SKILL_NODES)
    total = sum(n.max_rank for n in T.SKILL_NODES)
    return have, total


def clamp_axis(pos: float, view_len: float, content_len: float) -> float:
    """Смещение оси: меньше области — по центру; больше — не уводит край дальше границы."""
    if content_len <= view_len:
        return (view_len - content_len) / 2.0
    return min(0.0, max(view_len - content_len, pos))


def clamp_zoom(zoom: float) -> float:
    """Ближайший допустимый уровень зума (×1 или ×2)."""
    return min(ZOOM_LEVELS, key=lambda level: abs(level - zoom))


def zoom_target(current: float, wheel: int) -> float:
    """Колесо вверх (wheel > 0) — ×2; вниз — ×1; без прокрутки — без изменений."""
    if wheel > 0:
        return ZOOM_MAX
    if wheel < 0:
        return ZOOM_MIN
    return clamp_zoom(current)


# Пять состояний узла для кадров превью. Состояние собирается покупками через skilltree.try_buy.
# «Следующий» — узел, который открывается после покупки предыдущего шага (кадры 4 и 5).
SCENARIOS: Tuple[Dict, ...] = (
    {"title": "Доступен", "uid": "atk_caliber",
     "ranks": {"core": 1}, "points": 5,
     "expect": "available"},
    {"title": "Недоступен: не хватает требования", "uid": "sur_fortress",
     "ranks": {}, "points": 5,
     "expect": "locked"},
    {"title": "Куплен", "uid": "atk_caliber",
     "ranks": {"core": 1, "atk_caliber": 2}, "points": 5,
     "expect": "owned"},
    {"title": "Следующий доступный", "uid": "atk_rapid",
     "ranks": {"core": 1, "atk_caliber": 2}, "points": 5,
     "expect": "available"},
    {"title": "Следующий заблокированный", "uid": "atk_velocity",
     "ranks": {"core": 1, "atk_caliber": 2}, "points": 5,
     "expect": "locked"},
)


def scenario_save(scenario: Dict, save: "SaveManager") -> None:
    """Выставляет состояние сценария: очки, затем покупки в порядке дерева (через try_buy)."""
    save.skill_points = 50
    order = sorted(scenario["ranks"].items(), key=lambda kv: 0 if kv[0] == T.ROOT_UID else 1)
    for uid, rank in order:
        for _ in range(rank):
            T.try_buy(save, uid)
    save.skill_points = scenario["points"]
