"""
Кодекс (шаг 23): данные вкладок без pygame — что показывать и в каком статусе.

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

import rankfx
import shop
import skilltree
import upgrades
from skilltree import NodeStatus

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
