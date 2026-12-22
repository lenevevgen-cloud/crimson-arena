"""Шаг 30.3, UI-пакет: группа 03 — экранные макеты 960×640 (порт reference/ui_ai2/src/font/screens.ts, раунд 2).

Только визуал: герои и демо-персонажи не рисуются. Заголовки — шрифтом ASHEN-5×9.
Раунд 2: единообразие надписей (заголовок ×3 капсом, подзаголовок ×1, метка «СЛОВО: ЗНАЧЕНИЕ»,
подсказка ×1), единая нижняя планка и кнопка «НАЗАД [Esc]» на всех трёх экранах.
"""

from __future__ import annotations

import math
from typing import List, NamedTuple, Tuple

from . import engine as E
from .draws import T, tw
from .engine import BASE, Buffer, fill_rect, set_pixel
from .ui import (
    C,
    draw9slice,
    draw_button,
    draw_coin_counter,
    draw_icon,
    draw_link,
    draw_plate,
    draw_progress_bar,
    draw_seam,
    draw_skill_node,
    draw_slot_frame,
    draw_stars,
    draw_text_panel,
    draw_title_plate,
)

SCREEN_W = 960
SCREEN_H = 640

# Единая нижняя планка всех трёх экранов
BAR_SEAM_Y = 572
BAR_STAT_Y = 584
BAR_HINT_Y = 612
BUTTON = {"x": 720, "y": 580, "w": 216, "h": 42}


def draw_floor(buf: Buffer) -> None:
    """Подложка сцены: пепельный пол с редкими точками, без случайности."""
    fill_rect(buf, 0, 0, buf.width, buf.height, BASE["ASHFLOOR"])
    for y in range(0, buf.height, 6):
        for x in range(0, buf.width, 6):
            n = (x * 7 + y * 13 + ((x * y) % 11)) % 29
            if n == 0:
                set_pixel(buf, x, y, C.lo)


def _bottom_bar(buf: Buffer, stat: str, hint: str) -> None:
    draw_seam(buf, 24, BAR_SEAM_Y, 912)
    T(buf, stat, 24, BAR_STAT_Y, 2, C.gold)
    T(buf, hint, 24, BAR_HINT_Y, 1, C.ash)
    draw_button(buf, BUTTON["x"], BUTTON["y"], BUTTON["w"], BUTTON["h"], "НАЗАД [Esc]", "normal", 2)


def _fit_title(name: str, max_w: int) -> List[Tuple[str, int]]:
    """Название карточки: одна строка, либо перенос по словам, либо отступление к ×1."""
    if tw(name, 2) <= max_w:
        return [(name, 2)]
    words = name.split(" ")
    if len(words) >= 2:
        half = math.ceil(len(words) / 2)
        a = " ".join(words[:half])
        b = " ".join(words[half:])
        if tw(a, 2) <= max_w and tw(b, 2) <= max_w:
            return [(a, 2), (b, 2)]
    return [(name, 1)]


# ═══════════════════════════════════════════════════════════════════════
# МАКЕТ 1 · ДЕРЕВО УМЕНИЙ
# ═══════════════════════════════════════════════════════════════════════

class SkillNode(NamedTuple):
    id: int
    name: str
    rank: str
    state: str
    col: int
    row: int


TREE_NODES: List[SkillNode] = [
    SkillNode(0, "ЯДРО ГЕРОЯ", "1/3", "owned", 0, 2),
    SkillNode(1, "КРЕПОСТЬ", "0/3", "available", 1, 1),
    SkillNode(2, "КАЛИБР", "2/3", "owned", 1, 2),
    SkillNode(3, "ЛЁГКАЯ ПОХОДКА", "0/2", "available", 1, 3),
    SkillNode(4, "БРОНЯ", "0/3", "locked", 2, 0),
    SkillNode(5, "РЕГЕНЕРАЦИЯ", "0/2", "available", 2, 1),
    SkillNode(6, "ТОЧНЫЙ ПРИЦЕЛ", "1/3", "owned", 2, 2),
    SkillNode(7, "РЕАКТИВНЫЙ РЫВОК", "0/2", "locked", 2, 3),
    SkillNode(8, "СТАЛЬНОЙ ДУХ", "0/3", "locked", 3, 0),
    SkillNode(9, "ПОЛЕВОЙ РЕМОНТ", "0/2", "locked", 3, 1),
    SkillNode(10, "СКОРОСТНЫЕ ПУЛИ", "0/3", "available", 3, 2),
    SkillNode(11, "ПРИЗРАЧНЫЙ ШАГ", "0/2", "locked", 3, 3),
]

TREE_LINKS = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (2, 5), (2, 6), (3, 7), (4, 8), (5, 9), (6, 10), (7, 11)]

NODE_W = 132
NODE_H = 52
COL_X = [24, 178, 332, 486]
ROW_Y = [130, 218, 306, 394]


def draw_tree_screen(buf: Buffer) -> None:
    draw_floor(buf)

    draw_title_plate(buf, 24, 18, 560, 68, "ДЕРЕВО УМЕНИЙ", scale=3,
                     sub="12 УЗЛОВ · 3 ВЕТКИ · ВЫБРАН УЗЕЛ: КАЛИБР")
    draw_coin_counter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ")
    draw_progress_bar(buf, 700, 96, 236, 18, 0.6, "xp", "ОПЫТ: 6 020 / 10 000")

    for a, b in TREE_LINKS:
        na = TREE_NODES[a]
        nb = TREE_NODES[b]
        draw_link(buf, COL_X[na.col] + NODE_W, ROW_Y[na.row] + NODE_H // 2,
                  COL_X[nb.col], ROW_Y[nb.row] + NODE_H // 2, nb.state)

    for n in TREE_NODES:
        draw_skill_node(buf, COL_X[n.col], ROW_Y[n.row], NODE_W, NODE_H,
                        n.name, f"РАНГ: {n.rank}", n.state, n.id == 2)

    draw_text_panel(buf, 660, 122, 276, 418, "ВЕТКА: ЯДРО", [
        {"text": "КАЛИБР", "color": C.text_hi, "scale": 3},
        {"text": "Основа ветки огня.", "color": C.text, "scale": 2},
        {"text": "За ранг +5% скорости", "color": C.text, "scale": 2},
        {"text": "стрельбы и +2% урона", "color": C.text, "scale": 2},
        {"text": "РАНГ: 2 / 3", "color": C.text_hi, "scale": 2},
        {"text": "ЦЕНА: 3 ОЧКА", "color": C.gold, "scale": 2},
        {"text": "СОСТОЯНИЕ: КУПЛЕН", "color": C.cyan, "scale": 2},
        {"text": "БОНУСЫ:", "color": C.ember, "scale": 2},
        {"text": "скорость огня +10%", "color": C.cyan, "scale": 2},
        {"text": "урон +4%", "color": C.cyan, "scale": 2},
        {"text": "опыт +5%", "color": C.cyan, "scale": 2},
    ])

    _bottom_bar(buf, "ОЧКИ МАСТЕРСТВА: 60", "ЛКМ ПО УЗЛУ — КУПИТЬ РАНГ")


# ═══════════════════════════════════════════════════════════════════════
# МАКЕТ 2 · МЕНЮ ВЫБОРА УРОВНЯ
# ═══════════════════════════════════════════════════════════════════════

class LevelCard(NamedTuple):
    n: int
    name: str
    state: str  # done / open / closed
    stars: int
    diff: int


LEVELS: List[LevelCard] = [
    LevelCard(1, "ЗАСТАВА", "done", 3, 3),
    LevelCard(2, "СКЛАД", "done", 2, 2),
    LevelCard(3, "РЕАКТОРНАЯ", "open", 0, 1),
    LevelCard(4, "КРОВАВЫЙ ДВОР", "closed", 0, 0),
    LevelCard(5, "ЛОГОВО ВЛАДЫКИ", "closed", 0, 0),
    LevelCard(6, "ЛАБОРАТОРИЯ", "closed", 0, 0),
    LevelCard(7, "ЗАТОПЛЕННЫЙ ДОК", "closed", 0, 0),
    LevelCard(8, "ПУСТОШЬ", "closed", 0, 0),
    LevelCard(9, "КРИПТОХРАМ", "closed", 0, 0),
    LevelCard(10, "ТРОННЫЙ ЗАЛ", "closed", 0, 0),
]

DIFF_NAME = ["", "I РЯДОВОЙ", "II ВЕТЕРАН", "III КОШМАР"]


def _draw_level_card(buf: Buffer, x, y, l: LevelCard) -> None:
    w, h = 172, 186
    inner = w - 20  # поля карточки: по 10 px, текст дальше не идёт

    if l.state == "open":
        skin = {"edge": C.cyan, "face": C.face, "hi": C.cyan_dark, "lo": C.steel0}
    elif l.state == "done":
        skin = {"edge": C.steel3, "face": C.face, "hi": C.steel2, "lo": C.steel0}
    else:
        skin = {"edge": C.lo, "face": C.sunk, "hi": C.lo, "lo": C.steel0}
    draw9slice(buf, x, y, w, h, skin)

    dim = l.state == "closed"
    T(buf, f"УРОВЕНЬ {l.n}", x + 10, y + 8, 1, C.lo if dim else C.ash)

    # заголовок карточки: 1 или 2 строки, всегда внутри плашки
    for i, (text, scale) in enumerate(_fit_title(l.name, inner)):
        T(buf, text, x + 10, y + 20 + i * 18, scale, C.lo if dim else C.text_hi)

    # превью уровня: обломки и костёр, без персонажей
    px = x + 10
    py = y + 62
    pw = inner
    ph = 40
    fill_rect(buf, px, py, pw, ph, C.steel0)
    for k in range(pw):
        set_pixel(buf, px + k, py, C.lo)
        set_pixel(buf, px + k, py + ph - 1, C.lo)
    for i in range(22):
        dx = px + 5 + ((i * 37 + l.n * 13) % (pw - 10))
        dy = py + 5 + ((i * 17 + l.n * 7) % (ph - 10))
        dot = C.lo if dim else C.plate
        set_pixel(buf, dx, dy, dot)
        set_pixel(buf, dx + 1, dy, dot)
    fill_rect(buf, px + pw - 42, py + ph - 18, 30, 18, C.sunk if dim else C.plate)
    fill_rect(buf, px + pw - 42, py + ph - 18, 30, 1, C.lo if dim else C.steel3)
    fx = px + 16
    fy = py + ph - 10
    set_pixel(buf, fx, fy, C.ember)
    set_pixel(buf, fx + 1, fy - 1, C.ember_light)
    set_pixel(buf, fx + 2, fy, C.ember)
    set_pixel(buf, fx + 1, fy, C.ember_core)

    # состояние + звёзды
    if l.state == "done":
        state_label, state_color = "ПРОЙДЕН", C.text_hi
    elif l.state == "open":
        state_label, state_color = "ДОСТУПЕН", C.cyan
    else:
        state_label, state_color = "ЗАКРЫТ", C.lo
    T(buf, state_label, x + 10, y + 110, 1, state_color)
    draw_stars(buf, x + w - 43, y + 108, l.stars)

    # подпись сложности — всегда на одном месте
    diff_text = "СЛОЖНОСТЬ: НЕ ОТКРЫТА" if dim else f"СЛОЖНОСТЬ: {DIFF_NAME[l.diff]}"
    T(buf, diff_text, x + 10, y + 126, 1, C.lo if dim else C.ash)

    # выбор сложности: кнопки не пересекаются с хинтом
    for d in range(3):
        bx = x + 10 + d * 51
        active = (not dim) and l.diff == d + 1
        if active:
            st = "primary"
        elif dim:
            st = "disabled"
        else:
            st = "normal"
        draw_button(buf, bx, y + 142, 46, 22, ["I", "II", "III"][d], st, 1)

    # хинт — под кнопками, с зазором
    if l.state == "done":
        hint = f"ЛУЧШИЙ РЕЗУЛЬТАТ: {l.stars} / 3"
    elif l.state == "open":
        hint = "ГОТОВ К ЗАПУСКУ"
    else:
        hint = f"ПРОЙДИ УРОВЕНЬ {l.n - 1}"
    T(buf, hint, x + 10, y + 172, 1, C.lo if dim else C.ash)


def draw_levels_screen(buf: Buffer) -> None:
    draw_floor(buf)
    draw_title_plate(buf, 24, 18, 560, 68, "ВЫБОР УРОВНЯ", scale=3,
                     sub="10 УРОВНЕЙ · 3 СЛОЖНОСТИ · ВЫБРАН УРОВЕНЬ: РЕАКТОРНАЯ")
    draw_coin_counter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ")

    classes = [
        ("РЯДОВОЙ", "ОСНОВНОЙ КЛАСС"),
        ("ДИВЕРСАНТ", "ОТКРЫЕТСЯ: УРОВЕНЬ 3"),
        ("БАРАБАНЩИК", "ОТКРЫЕТСЯ: УРОВЕНЬ 5"),
        ("БЕРСЕРК", "ОТКРЫЕТСЯ: УРОВЕНЬ 7"),
    ]
    T(buf, "ВЫБОР КЛАССА [Tab]", 24, 100, 1, C.ash)
    for i, (name, note) in enumerate(classes):
        x = 24 + i * 232
        draw9slice(buf, x, 114, 220, 56, {
            "edge": C.ember if i == 0 else C.lo,
            "face": C.face if i == 0 else C.sunk,
            "hi": C.ember_dark if i == 0 else C.lo,
            "lo": C.steel0,
        })
        T(buf, name, x + 12, 124, 2, C.text_hi if i == 0 else C.lo)
        T(buf, note, x + 12, 150, 1, C.ember_light if i == 0 else C.lo)

    for i, l in enumerate(LEVELS):
        _draw_level_card(buf, 24 + (i % 5) * 184, 186 + (i // 5) * 190, l)

    _bottom_bar(buf, "ВСЕГО ЗВЁЗД: 5 / 30", "ЛКМ ПО КАРТОЧКЕ — ВЫБРАТЬ УРОВЕНЬ")


# ═══════════════════════════════════════════════════════════════════════
# МАКЕТ 3 · УЛУЧШЕНИЯ ЗА МОНЕТЫ
# ═══════════════════════════════════════════════════════════════════════

class Upgrade(NamedTuple):
    name: str
    note: str
    icon: str
    level: str
    price: str
    state: str  # buy / owned / poor


UPGRADES: List[Upgrade] = [
    Upgrade("УСИЛЕННЫЙ ЗАТВОР", "+8% скорострельности", "bolt", "2 / 5", "450", "buy"),
    Upgrade("БРОНЕПЛАСТИНА", "+15 к максимуму HP", "shield", "3 / 5", "720", "buy"),
    Upgrade("МАГНИТ ДОБЫЧИ", "+25% радиуса сбора", "core", "1 / 3", "1 240", "owned"),
    Upgrade("ПОЛЕВОЙ РЕМОНТ", "+1.5 HP в секунду", "flask", "0 / 3", "980", "poor"),
    Upgrade("ОСТРОЕ ЛЕЗВИЕ", "+12% урона вблизи", "blade", "1 / 4", "640", "buy"),
    Upgrade("ПЫЛАЮЩЕЕ ЯДРО", "+10% урона огнём", "ember", "0 / 4", "1 500", "poor"),
    Upgrade("СТАЛЬНОЙ ДУХ", "-8% получаемого урона", "star", "2 / 4", "860", "buy"),
    Upgrade("СЧАСТЛИВАЯ МОНЕТА", "+20% золота с волн", "coin", "1 / 2", "2 000", "owned"),
]


def _draw_upgrade_row(buf: Buffer, x, y, u: Upgrade) -> None:
    w, h = 448, 104
    draw9slice(buf, x, y, w, h, {
        "edge": C.gold_dark if u.state == "owned" else (C.lo if u.state == "poor" else C.steel3),
        "face": C.face,
        "hi": C.lo if u.state == "poor" else C.steel2,
        "lo": C.steel0,
    })

    if u.state == "owned":
        slot_state = "owned"
    elif u.state == "poor":
        slot_state = "locked"
    else:
        slot_state = "available"
    draw_slot_frame(buf, x + 10, y + 20, 64, slot_state, u.icon)

    name_color = C.ash if u.state == "poor" else C.text_hi
    T(buf, u.name, x + 86, y + 14, 2, name_color)
    T(buf, u.note, x + 86, y + 38, 1, C.lo if u.state == "poor" else C.ash)
    T(buf, f"УРОВЕНЬ: {u.level}", x + 86, y + 54, 1, C.cyan)

    draw_icon(buf, "coin", x + 86, y + 70, C.gold_dark if u.state == "poor" else C.gold, C.gold_light, 2)
    T(buf, f"ЦЕНА: {u.price}", x + 112, y + 71, 2, C.gold_dark if u.state == "poor" else C.gold)

    if u.state == "owned":
        draw_button(buf, x + 300, y + 30, 138, 44, "КУПЛЕНО", "disabled", 2)
    elif u.state == "poor":
        draw_button(buf, x + 300, y + 30, 138, 44, "НЕ ХВАТАЕТ", "disabled", 1)
    else:
        draw_button(buf, x + 300, y + 30, 138, 44, "КУПИТЬ", "primary", 2)


def draw_shop_screen(buf: Buffer) -> None:
    draw_floor(buf)
    draw_title_plate(buf, 24, 18, 560, 68, "УЛУЧШЕНИЯ ЗА МОНЕТЫ", scale=3,
                     sub="8 УЛУЧШЕНИЙ · 4 КУПЛЕНО · ЦЕНЫ В ЗОЛОТЕ")
    draw_coin_counter(buf, 700, 18, 236, 68, "1 240", "МОНЕТЫ")

    for i, u in enumerate(UPGRADES):
        _draw_upgrade_row(buf, 24 + (i % 2) * 464, 110 + (i // 2) * 112, u)

    _bottom_bar(buf, "КУПЛЕНО УЛУЧШЕНИЙ: 4 / 8", "ЛКМ ПО КНОПКЕ — КУПИТЬ УЛУЧШЕНИЕ")
