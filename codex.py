"""
Кодекс (шаг 23): данные вкладок без отрисовки — что показывать и в каком статусе.

Статусы записи (приоритет сверху вниз):
- ОТКРЫТО — накопитель в progress.json: получено/куплено хоть раз за историю;
- ВСТРЕЧЕНО — появлялось в этом забеге (последнем запущенном): предложено как улучшение
  или показано в магазине; для узлов дерева — доступно к покупке или куплено;
- НЕ ВСТРЕЧЕНО — силуэт и «???» вместо описания и эффекта.

Тексты эффектов берутся из rankfx (те же формулы, что в игре), не из отдельных строк.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List

import evolutions
import rankfx
import shop
import skilltree
import upgrades
from player import CHARACTER_CLASSES, CLASS_ORDER
from save_manager import ALWAYS_OPEN_WEAPONS, CLASS_UNLOCK, WEAPON_CAMPAIGN_UNLOCK
from skilltree import NodeStatus
from weapons import WEAPON_ORDER, WEAPONS

STATUS_OPEN = "open"
STATUS_SEEN = "seen"
STATUS_UNKNOWN = "unknown"
STATUS_LABEL = {
    STATUS_OPEN: "ОТКРЫТО",
    STATUS_SEEN: "ВСТРЕЧЕНО",
    STATUS_UNKNOWN: "НЕ ВСТРЕЧЕНО",
}
UNKNOWN_TEXT = "???"

KIND_UPGRADE = "upgrade"   # пул улучшений уровня (upgrades.UPGRADE_POOL)
KIND_SKILL = "skill"       # узел дерева умений (skilltree.SKILL_NODES)
KIND_SHOP = "shop"         # товар магазина (shop.SHOP_POOL)


@dataclass(frozen=True)
class CodexEntry:
    kind: str           # KIND_*
    uid: str
    name: str           # название видно всегда
    description: str    # для «не встречено» — «???»
    effect: str         # для «не встречено» — «???»
    status: str         # STATUS_*


def upgrade_status(save, uid: str, run_seen: Iterable[str]) -> str:
    if uid in save.codex_upgrades:
        return STATUS_OPEN
    if uid in run_seen:
        return STATUS_SEEN
    return STATUS_UNKNOWN


def shop_status(save, uid: str, run_seen: Iterable[str]) -> str:
    if uid in save.codex_shop:
        return STATUS_OPEN
    if uid in run_seen:
        return STATUS_SEEN
    return STATUS_UNKNOWN


def skill_status(save, uid: str) -> str:
    if uid in save.codex_skills or save.skill_rank(uid) > 0:
        return STATUS_OPEN
    if skilltree.node_status(save, uid) is not NodeStatus.LOCKED:
        return STATUS_SEEN   # доступен к покупке: узел уже виден игроку в дереве
    return STATUS_UNKNOWN


def upgrade_entries(save, run_seen: Iterable[str]) -> List[CodexEntry]:
    seen = set(run_seen)
    out: List[CodexEntry] = []
    for u in upgrades.UPGRADE_POOL:
        st = upgrade_status(save, u.uid, seen)
        known = st != STATUS_UNKNOWN
        out.append(CodexEntry(
            kind=KIND_UPGRADE, uid=u.uid, name=u.name,
            description=u.description if known else UNKNOWN_TEXT,
            effect=rankfx.upgrade_next_rank(u.uid, 0) if known else UNKNOWN_TEXT,
            status=st,
        ))
    return out


def skill_entries(save) -> List[CodexEntry]:
    out: List[CodexEntry] = []
    for n in skilltree.SKILL_NODES:
        st = skill_status(save, n.uid)
        known = st != STATUS_UNKNOWN
        rank = min(save.skill_rank(n.uid), n.max_rank)
        out.append(CodexEntry(
            kind=KIND_SKILL, uid=n.uid, name=n.name,
            description=n.description if known else UNKNOWN_TEXT,
            effect=rankfx.skill_next_rank(n.uid, rank) if known else UNKNOWN_TEXT,
            status=st,
        ))
    return out


def shop_entries(save, run_seen: Iterable[str]) -> List[CodexEntry]:
    seen = set(run_seen)
    out: List[CodexEntry] = []
    for s in shop.SHOP_POOL:
        st = shop_status(save, s.uid, seen)
        known = st != STATUS_UNKNOWN
        out.append(CodexEntry(
            kind=KIND_SHOP, uid=s.uid, name=s.name,
            description=s.description if known else UNKNOWN_TEXT,
            effect=rankfx.shop_next_rank(s.uid, 0, s.max_rank) if known else UNKNOWN_TEXT,
            status=st,
        ))
    return out


def upgrade_tab_sections(save, run_seen_upgrades: Iterable[str], run_seen_shop: Iterable[str]) -> List[tuple]:
    """Разделы вкладки «Улучшения»: (заголовок, записи). Порядок: улучшения, дерево, магазин."""
    return [
        ("Улучшения", upgrade_entries(save, run_seen_upgrades)),
        ("Дерево умений", skill_entries(save)),
        ("Магазин", shop_entries(save, run_seen_shop)),
    ]


def count_open(entries: Iterable[CodexEntry]) -> int:
    return sum(1 for e in entries if e.status == STATUS_OPEN)


# ----------------------------------------------------------------------
# Вкладка «Оружие и классы» (шаг 23 E) и раздел «Эволюции» (шаг 26 D)
# ----------------------------------------------------------------------
ARSENAL_OPEN = "open"
ARSENAL_CLOSED = "closed"


@dataclass(frozen=True)
class ArsenalEntry:
    kind: str          # "weapon" | "class"
    uid: str
    name: str
    status: str        # ARSENAL_OPEN | ARSENAL_CLOSED
    condition: str     # условие открытия или причина открытия
    detail: str        # для класса: стартовое оружие и правило; для оружия — пусто


def _campaign_text(idx: int) -> str:
    return f"пройти уровень {idx + 1}"


def _class_rule_text(kind: str, idx: int) -> str:
    return _campaign_text(idx) if kind == "level" else f"победить босса уровня {idx + 1}"


def weapon_entries(save) -> List[ArsenalEntry]:
    out: List[ArsenalEntry] = []
    for wid in WEAPON_ORDER:
        spec = WEAPONS[wid]
        opened = save.weapon_open(wid)
        if wid in ALWAYS_OPEN_WEAPONS:
            cond = "открыто с начала"
        elif save.all_weapons_open:
            cond = "открыто переключателем «Всё оружие открыто»"
        elif opened:
            cond = f"открыто: {_campaign_text(WEAPON_CAMPAIGN_UNLOCK[wid])}"
        else:
            cond = f"открывается: {_campaign_text(WEAPON_CAMPAIGN_UNLOCK[wid])}"
        out.append(ArsenalEntry(
            kind="weapon", uid=wid, name=spec.name,
            status=ARSENAL_OPEN if opened else ARSENAL_CLOSED,
            condition=cond, detail="",
        ))
    return out


def class_entries(save) -> List[ArsenalEntry]:
    out: List[ArsenalEntry] = []
    for cid in CLASS_ORDER:
        spec = CHARACTER_CLASSES[cid]
        opened = save.class_unlocked(cid)
        if cid == "rifleman":
            cond = "открыт с начала"
        else:
            kind, idx = CLASS_UNLOCK[cid]
            prefix = "открыт" if opened else "открывается"
            cond = f"{prefix}: {_class_rule_text(kind, idx)}"
        out.append(ArsenalEntry(
            kind="class", uid=cid, name=spec.name,
            status=ARSENAL_OPEN if opened else ARSENAL_CLOSED,
            condition=cond,
            detail=f"Стартом: {WEAPONS[spec.weapon].name}. {spec.rule}",
        ))
    return out


def count_arsenal_open(entries: Iterable[ArsenalEntry]) -> int:
    return sum(1 for e in entries if e.status == ARSENAL_OPEN)


# ----------------------------------------------------------------------
# Раздел «Эволюции» (шаг 26 D). Все рецепты видны; до первой активации рецепт и эффект — «???».
# Название видно всегда (как у «не встречено» в других разделах). Ни название оружия, ни предмет-ингредиент,
# ни формула до активации не показываются. Открытие — накопитель save.codex_evolutions, навсегда.
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class EvoEntry:
    uid: str
    name: str
    status: str     # ARSENAL_OPEN | ARSENAL_CLOSED
    recipe: str     # «База + предмет, ранг N» или «???»
    effect: str     # описание карточки или «???»


def evolution_entries(save) -> List[EvoEntry]:
    out: List[EvoEntry] = []
    for e in evolutions.EVOLUTIONS:
        opened = e.uid in save.codex_evolutions
        out.append(EvoEntry(
            uid=e.uid, name=e.name,
            status=ARSENAL_OPEN if opened else ARSENAL_CLOSED,
            recipe=f"{e.formula}, предмет ранга {e.item_rank}" if opened else UNKNOWN_TEXT,
            effect=e.effect if opened else UNKNOWN_TEXT,
        ))
    return out


def evolution_arsenal_entries(save) -> List[ArsenalEntry]:
    """Записи раздела в форме карточек вкладки «Оружие и классы» (та же отрисовка)."""
    return [
        ArsenalEntry(
            kind="evolution", uid=e.uid, name=e.name, status=e.status,
            condition=f"рецепт: {e.recipe}", detail=e.effect,
        )
        for e in evolution_entries(save)
    ]
