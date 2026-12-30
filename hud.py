"""
Модуль hud.py — интерфейс игрока (HUD) и все игровые экраны:
меню, пауза, выбор улучшений, завершение уровня, смерть и победа.
"""

from __future__ import annotations

import logging
import os
import math
import random
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

import pygame
from typography import HINT_ROLE, make_font, render_text
import hud_text as HT
import level_map as LM
from display import MODE_NAMES
from display import mouse_pos as _mouse_pos  # W1.1: координаты курсора — в логическом кадре 1280×720

import assets
import rankfx
import skilltree
import skilltree_view
import upgrade_screen_c3 as UC3
import codex_icons
import bestiary
import codex
from bestiary import KIND_BOSS, KIND_MONSTER, MET, MET_LABEL, UNKNOWN_TEXT, UNMET_LABEL, appears_text
from ru_plural import deaths_line
from codex import (
    ARSENAL_CLOSED,
    ARSENAL_OPEN,
    STATUS_LABEL,
    STATUS_OPEN,
    STATUS_SEEN,
    STATUS_UNKNOWN,
    count_open,
    upgrade_tab_sections,
)
from evolutions import EVOLUTION_MAP, EvolutionDef, is_evolution
from levels import DIFFICULTIES, LEVELS
from monsters import MONSTER_SPECS, Monster, _hue_shifted
from player import CHARACTER_CLASSES, CLASS_ORDER, INVENTORY_SLOTS, Player
from upgrades import SYNERGIES_BY_UPGRADE, UpgradeDef
from shop import SHOP_MAP, SHOP_POOL
from weapons import WEAPON_ORDER, WEAPONS
from save_manager import MAX_NAME_LEN
from version import VERSION

if TYPE_CHECKING:
    from save_manager import SaveManager

# Дерево умений (ход 36, вид ИИ2): шаг сетки между узлами (пиксели в области дерева, зум 1.0)
SKILL_CELL_X = 128
SKILL_CELL_Y = 78
SKILL_NODE_W = 118
SKILL_CORE_D = 92           # ядро — восьмиугольник, зона нажатия 92×92
SKILL_VIEW_TOP = 64         # верх области дерева; низ — над полосой футера (80 px)
SKILL_ICON_SMALL = 18       # значок узла на карточке
SKILL_ICON_CORE = 36        # значок ядра
SKILL_ICON_PANEL = 40       # значок в панели узла
CODEX_TABS = ("Оружие и классы", "Улучшения", "Бестиарий")  # вкладки Кодекса (шаг 23 B)
# сетка вкладки «Улучшения» (шаг 23 C)
CODEX_CARD_W, CODEX_CARD_H, CODEX_COLS, CODEX_GAP = 266, 144, 4, 10
# M (перенос названия на две строки, шрифт sm у всех карточек): раскладка карточки улучшения/магазина/дерева
CODEX_ICON_X = 8              # иконка 64 px: x+8 … x+72
CODEX_TEXT_X = 80             # колонка текста: x+80 … правый край − 6 px
CODEX_TEXT_W = CODEX_CARD_W - CODEX_TEXT_X - 6   # 180 px ≥ самого длинного слова («Самонаводящиеся» 178 px)
CODEX_NAME_Y, CODEX_NAME_LINE_H, CODEX_NAME_MAX = 24, 18, 2
CODEX_DESC_Y, CODEX_DESC_LINE_H, CODEX_DESC_MAX = 66, 14, 3
CODEX_DIV_Y = 108
CODEX_EFF_Y, CODEX_EFF_LINE_H, CODEX_EFF_MAX = 112, 13, 2
CODEX_HEAD_H = 30
# сетка «Бестиария»: две колонки широких карточек (шаг 23 D)
BEST_COLS, BEST_CARD_W, BEST_CARD_H = 2, 536, 96
BEST_SPRITE = 60
# N5 (зам. 7): новые виды с ролью ai2 — ключ «<тип>_<состояние>» как в бою (ai2_monsters.SLICE2_STATES)
BEST_ROLE_STATE = {"burrower": "leap", "collector": "run", "wasp": "flight"}
BEST_ICON_BOX = 68  # единый бокс иконки вида в карточке бестиария (шаг 30.1, п.3а): contain, одинаковый для всех видов
# карточки «Оружие и классы» (шаг 23 E): оружие — строка, класс — с описанием стартового оружия и правила
ARSENAL_W_H, ARSENAL_C_H = 56, 84
# ключ иконки в словаре icons по виду записи (шаг 30.1, п.4б/в): спрайт ствола, бейдж класса, иконка эволюции
ARSENAL_ICON_KEY = {"weapon": "wpn:", "class": "cls:", "evolution": "evo:"}
ARSENAL_E_H = 84   # карточка эволюции: описание эффекта в две строки (шаг 26 D)
ARSENAL_LABEL = {"open": "ОТКРЫТО", "closed": "ЗАКРЫТО"}
SKILL_NODE_H = 62  # W2.4: было 56 — место под ранг ×2 (подпись «1/2» крупнее)
SKILL_PANEL = pygame.Rect(918, 92, 340, 538)  # размер панели узла; при 1280×720 — эта позиция (правый край −22 px)

# Выбор уровня: сетка карточек 5 x 2
# Экран выбора уровня — макет menu_mock_v1 (ход 27, часть 3): карта мира слева, панель уровня справа.
LEVEL_PANEL_W = 460         # панель области: по центру поверх карты (принято автором, ход 27)
LEVEL_PANEL_PAD = 20
LEVEL_PANEL_ROWS_Y = 114    # первый ряд уровней (относительно верха панели)
LEVEL_ROW_STEP = 40         # шаг строки уровня: высота 36 + зазор 4
LEVEL_ROW_H = 36
LEVEL_MARKER_R = 27         # радиус маркера области
LEVEL_MARKER_HIT = 31       # зона нажатия маркера (с подсветкой)
LEVEL_BADGE_FILES = {"done": "badge_done_x8.png", "open": "badge_open_x8.png", "locked": "badge_locked_x12.png"}  # замок ÷12 (правка автора: ÷8 крупнее глифов)  # глифы в маркере (вариант А)
LEVEL_OPEN_RING = (110, 190, 110)   # доступен: зелёное кольцо (зелёного в палитре ui2 нет — только кольца маркеров)
LEVEL_LOCKED_RING = (90, 96, 110)   # закрыт: тусклое кольцо
_WORLD_ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "world_art")
# шрифт экранов меню и лагеря — ui2 через адаптер hud_text.Face (шаг 30.3, этап 3a): мелкий текст карточек ×1
# как в макете 03.2 (ui2/screens.py), названия и подсказка ×2, заголовок ×4; кнопка «Назад» ×3 (HT.scale_of("md"))
FONT_SMALL = HT.Face(1)
FONT_TEXT = HT.Face(2)
FONT_TITLE = HT.Face(4)
ROMAN_NUMERALS = ("I", "II", "III", "IV", "V")

# Магазин: сетка 4 x 3, карточка 210 x 132 (как раньше), окно и нижняя полоса
SHOP_CARD_W = 210
SHOP_CARD_H = 132
SHOP_COLS = 5
SHOP_GAP_X = 24
SHOP_GAP_Y = 14
SHOP_WIN_PAD_X = 24
SHOP_WIN_PAD_Y = 20
SHOP_CARD_PAD = 12
SHOP_FOOTER_H = 80

def _rgb(hex_color: str) -> Tuple[int, int, int]:
    """Тон пакета (строка #rrggbb) — кортеж для pygame.draw."""
    c = pygame.Color(hex_color)
    return (c.r, c.g, c.b)


# Дерево умений (3c): тона только из палитры ui2 (HT.PALETTE)
SKILL_NODE_STYLE = {
    # ход 36: «active» (ember — оранжевый) убран: куплен — скин «done», выделение — цветом ветки
    skilltree.NodeStatus.OWNED: ("done", HT.HEAD, HT.GOLD),
    skilltree.NodeStatus.AVAILABLE: ("open", HT.TEXT, HT.INFO),
    skilltree.NodeStatus.LOCKED: ("locked", HT.DIM, HT.DIM),  # подписи и счётчик: P05 (~6:1 к подложке), было M04 (~2.9:1)
}
SKILL_STATUS_TONE = {
    skilltree.NodeStatus.OWNED: HT.GOLD,
    skilltree.NodeStatus.AVAILABLE: HT.INFO,
    skilltree.NodeStatus.LOCKED: HT.DIM,   # ход 36: был ACCENT (оранжевый); «ТРЕБУЕТСЯ» — приглушённо
}
# ход 36, докрутка п.5: четыре ветки — разные тона палитры ui2; золотой (P10 = купленное) не используется
SKILL_BRANCH_TONE = {
    "core": HT.HEAD,
    "attack": HT.DANGER,                 # Нападение — красный
    "survival": HT.PALETTE["M03"],       # Живучесть — светлый коралл (была голубая, как Подвижность)
    "mobility": HT.INFO,                 # Подвижность — светло-голубой
    "loot": HT.PALETTE["M05"],           # Добыча — сталь (было золото = цвет купленного)
}
SKILL_SHADOW = 2            # тень карточки, px — тёмный тон P00 (п.10)
SKILL_SELECT_RING = 3       # кольцо выбранного узла снаружи карточки, px
SKILL_ARROWS = False        # докрутка п.9: вариант А — True (стрелки в середине открытых путей), вариант Б — False
SKILL_MAP_DIM_ALPHA = 190   # приглушение фона карты уровней (0 — без затемнения, 255 — сплошной фон)
SKILL_BG = (16, 19, 27)     # фон экрана дерева (как у выбора уровня)
SKILL_RHOMB_R = 6           # полуразмер ромба прогресса — как в меню v3 (_draw_level_rows, звёзды)
SKILL_RHOMB_GAP = 14


def _rhombus(surf: pygame.Surface, cx: int, cy: int, filled: bool, color: str, r: int = SKILL_RHOMB_R) -> None:
    """Строгий ромб прогресса (меню v3): заливка тоном, пустой — контур HT.DIM 1 px (п.11: светлее HT.OFF)."""
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    if filled:
        pygame.draw.polygon(surf, _rgb(color), pts)
    else:
        pygame.draw.polygon(surf, _rgb(HT.DIM), pts, 1)


def _border_point(rect: pygame.Rect, toward: Tuple[int, int]) -> Tuple[int, int]:
    """Точка на границе прямоугольника в сторону toward (от его центра): конец пройденного пути."""
    cx, cy = rect.center
    dx, dy = toward[0] - cx, toward[1] - cy
    tx = (rect.w / 2) / abs(dx) if dx else float("inf")
    ty = (rect.h / 2) / abs(dy) if dy else float("inf")
    t = min(tx, ty)
    return (round(cx + dx * t), round(cy + dy * t))


def _card_point(rect: pygame.Rect, toward: Tuple[int, int], core: bool) -> Tuple[int, int]:
    """Начало/конец связи на границе узла: карточка — по прямоугольнику, ядро — по восьмиугольнику (внутри)."""
    if not core:
        return _border_point(rect, toward)
    cx, cy = rect.center
    dx, dy = toward[0] - cx, toward[1] - cy
    length = math.hypot(dx, dy) or 1.0
    d = SKILL_CORE_D // 2 - 6      # внутри восьмиугольника: линия не оставляет просвета у ядра
    return (round(cx + dx / length * d), round(cy + dy / length * d))


def _arrow(surf: pygame.Surface, color: str, a: Tuple[int, int], b: Tuple[int, int]) -> None:
    """Стрелка-треугольник в середине открытого пути (вариант А, докрутка п.9): 4 px, обводка P01 1 px."""
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    if length < 8:
        return
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    pts = [
        (mx + ux * 4, my + uy * 4),
        (mx - ux * 2 - uy * 3, my - uy * 2 + ux * 3),
        (mx - ux * 2 + uy * 3, my - uy * 2 - ux * 3),
    ]
    pygame.draw.polygon(surf, _rgb(color), pts)
    pygame.draw.polygon(surf, _rgb(HT.PALETTE["P01"]), pts, 1)


def _skill_card(surf: pygame.Surface, rect: pygame.Rect, locked: bool, tone: str, selected: bool) -> None:
    """Карточка узла (докрутка п.10): тень 2 px тёмным тоном, одинарная рамка, один стиль на состояние.
    Закрыт — тёмная подложка и приглушённый контур; доступен и куплен — рамка цвета ветки.
    Выбранный узел — тонкое кольцо снаружи, цвет HEAD."""
    pygame.draw.rect(surf, _rgb(HT.PALETTE["P00"]), rect.move(SKILL_SHADOW, SKILL_SHADOW))
    pygame.draw.rect(surf, _rgb(HT.PALETTE["P00"] if locked else HT.PALETTE["P02"]), rect)
    pygame.draw.rect(surf, _rgb(HT.PALETTE["P04"] if locked else tone), rect, 1)
    if selected:
        ring = SKILL_SELECT_RING * 2
        pygame.draw.rect(surf, _rgb(HT.HEAD), rect.inflate(ring, ring), 1)


def _octagon_pts(cx: float, cy: float, r: float) -> List[Tuple[float, float]]:
    """Восьмиугольник ядра: вершины через 45°, со сдвигом 22.5° (плоские верх и низ)."""
    return [(cx + r * math.cos(math.radians(22.5 + 45 * k)), cy + r * math.sin(math.radians(22.5 + 45 * k)))
            for k in range(8)]

def _face_lines(text: str, face: "HT.Face", max_w: int) -> List[str]:
    """Перенос по словам под ширину max_w (тот же алгоритм, что у _draw_wrapped_text)."""
    lines: List[str] = []
    line = ""
    for word in text.split(" "):
        test = (line + " " + word).strip()
        if face.size(test)[0] <= max_w:
            line = test
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _face_wrap(surf, text: str, x: int, y: int, max_w: int, color: str, face: "HT.Face",
               gap: int = 3, max_lines: Optional[int] = None) -> int:
    """Абзац на шрифте ui2; возвращает y после последней строки (с зазором gap)."""
    lines = _face_lines(text, face, max_w)
    if max_lines is not None:
        lines = lines[:max_lines]
    for line in lines:
        surf.blit(face.render(line, True, color), (x, y))
        y += face.get_linesize() + gap
    return y


def _face_line(surf, text: str, x: int, y: int, color: str, face: "HT.Face") -> int:
    """Одна строка на шрифте ui2; возвращает y для следующей строки."""
    surf.blit(face.render(text, True, color), (x, y))
    return y + face.get_linesize() + 5


def _weapons_word(n: int) -> str:
    """Падеж слова «оружие»: 1 оружие, 2–4 оружия, 5+ оружий."""
    if 11 <= n % 100 <= 14:
        return "оружий"
    r = n % 10
    if r == 1:
        return "оружие"
    if 2 <= r <= 4:
        return "оружия"
    return "оружий"


def _draw_star(surf: pygame.Surface, cx: int, cy: int, r: int, filled: bool) -> None:
    """Звезда из полигона (без зависимости от шрифта с глифом ★)."""
    pts = []
    for i in range(10):
        angle = -math.pi / 2 + i * math.pi / 5
        radius = r if i % 2 == 0 else r * 0.45
        pts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    if filled:
        pygame.draw.polygon(surf, (255, 210, 80), pts)
    else:
        pygame.draw.polygon(surf, (70, 76, 94), pts)
        pygame.draw.polygon(surf, (110, 115, 130), pts, 1)


# ----------------------------------------------------------------------
# Оформление меню и магазина. Спрайты берутся из assets (menu_background, shop_panel,
# shop_frame). Генерация выполняется один раз за процесс. Если спрайтов нет, экран
# рисуется прежними прямоугольниками, игра не падает.
# ----------------------------------------------------------------------
# Панель управления в главном меню: y верхнего края (шаг 29 C). Было 232; сдвинута на 4 px вверх,
# чтобы нижний край (332) не заходил на верх кнопки «ИГРАТЬ» (≈328). Строки текста — относительно панели.
MENU_PANEL_Y = 228
_UI_SPRITE_KEYS = ("menu_background", "shop_panel", "shop_frame")
_UI_SPRITES: Dict[str, Optional[pygame.Surface]] = {}
_UI_CACHE: Dict[tuple, pygame.Surface] = {}

# Состояние карточки -> (множитель фона, множитель рамки)
_SHOP_STATE_LOOK: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = {
    "locked": ((110, 104, 116), (95, 95, 105)),
    "maxed": ((150, 205, 160), (140, 255, 165)),
    "poor": ((225, 225, 235), (165, 168, 178)),
    "afford": ((255, 255, 255), (255, 228, 150)),
}
_SHOP_HOVER_ADD = (18, 22, 30)


def preload_ui_sprites(data: Dict[str, object]) -> None:
    """Берёт фоновые спрайты магазина/меню из уже сгенерированного набора (Game отдаёт его при старте).

    Без этого первый кадр магазина сам генерировал весь набор спрайтов (~0.3 с) — пик первой отрисовки.
    """
    for key in _UI_SPRITE_KEYS:
        _UI_SPRITES[key] = data.get(key)


_log = logging.getLogger("crimson_arena.loading")  # тот же канал, что у фолбэков сборки ассетов (loading.py)


def _load_ui_sprites() -> None:
    if _UI_SPRITES:
        return
    try:
        data = assets.generate_all_assets()
        for key in _UI_SPRITE_KEYS:
            _UI_SPRITES[key] = data.get(key)
    except Exception as exc:  # графика не должна ронять игру: остаётся запасной вид, но ошибка видна в логе
        _log.error("спрайты HUD не загружены, запасной вид: %s", exc, exc_info=True)
    for key in _UI_SPRITE_KEYS:
        _UI_SPRITES.setdefault(key, None)


def _tinted(src: pygame.Surface, rgb: Tuple[int, int, int]) -> pygame.Surface:
    """Копия спрайта, умноженная на цвет (альфа сохраняется)."""
    out = src.copy()
    out.fill((rgb[0], rgb[1], rgb[2], 255), special_flags=pygame.BLEND_RGBA_MULT)
    return out


def _nine_slice(src: pygame.Surface, size: Tuple[int, int], border: int) -> pygame.Surface:
    """
    9-slice для рамки: углы берутся как есть, края растягиваются (nearest, пиксель-арт не размыт),
    центр остаётся прозрачным — его заполняет фон под рамкой.
    """
    w, h = size
    sw, sh = src.get_size()
    b = border
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    if w <= 2 * b or h <= 2 * b or sw <= 2 * b or sh <= 2 * b:
        return out
    mid_w, mid_h = w - 2 * b, h - 2 * b
    src_mid_w, src_mid_h = sw - 2 * b, sh - 2 * b
    out.blit(src, (0, 0), (0, 0, b, b))
    out.blit(src, (w - b, 0), (sw - b, 0, b, b))
    out.blit(src, (0, h - b), (0, sh - b, b, b))
    out.blit(src, (w - b, h - b), (sw - b, sh - b, b, b))
    top = pygame.transform.scale(src.subsurface((b, 0, src_mid_w, b)), (mid_w, b))
    bottom = pygame.transform.scale(src.subsurface((b, sh - b, src_mid_w, b)), (mid_w, b))
    left = pygame.transform.scale(src.subsurface((0, b, b, src_mid_h)), (b, mid_h))
    right = pygame.transform.scale(src.subsurface((sw - b, b, b, src_mid_h)), (b, mid_h))
    out.blit(top, (b, 0))
    out.blit(bottom, (b, h - b))
    out.blit(left, (0, b))
    out.blit(right, (w - b, b))
    return out


def _menu_background(size: Tuple[int, int]) -> Optional[pygame.Surface]:
    _load_ui_sprites()
    src = _UI_SPRITES.get("menu_background")
    if src is None:
        return None
    key = ("menu_bg", size)
    if key not in _UI_CACHE:
        _UI_CACHE[key] = src if src.get_size() == size else pygame.transform.smoothscale(src, size)
    return _UI_CACHE[key]


def _menu_overlay(size: Tuple[int, int]) -> pygame.Surface:
    """Затемнение поверх фона меню (~37%), чтобы пункты читались."""
    key = ("menu_ov", size)
    if key not in _UI_CACHE:
        ov = pygame.Surface(size, pygame.SRCALPHA)
        ov.fill((8, 9, 13, 96))
        _UI_CACHE[key] = ov
    return _UI_CACHE[key]


def _shop_window(size: Tuple[int, int]) -> Optional[pygame.Surface]:
    """Окно магазина: фон из тайлов shop_panel и рамка shop_frame (9-slice)."""
    _load_ui_sprites()
    panel = _UI_SPRITES.get("shop_panel")
    frame = _UI_SPRITES.get("shop_frame")
    if panel is None or frame is None:
        return None
    key = ("shop_win", size)
    if key not in _UI_CACHE:
        w, h = size
        out = pygame.Surface(size, pygame.SRCALPHA)
        tw, th = panel.get_size()
        for yy in range(0, h, th):
            for xx in range(0, w, tw):
                out.blit(panel, (xx, yy))
        out.blit(_nine_slice(frame, size, assets.SHOP_FRAME_BORDER), (0, 0))
        _UI_CACHE[key] = out
    return _UI_CACHE[key]


def _shop_card(size: Tuple[int, int], state: str, hovered: bool) -> Optional[pygame.Surface]:
    """Фон и рамка карточки магазина для состояния (кэшируется по размеру, состоянию и наведению)."""
    _load_ui_sprites()
    panel = _UI_SPRITES.get("shop_panel")
    frame = _UI_SPRITES.get("shop_frame")
    if panel is None or frame is None:
        return None
    key = ("shop_card", size, state, hovered)
    if key not in _UI_CACHE:
        w, h = size
        bg_mul, frame_mul = _SHOP_STATE_LOOK[state]
        base = _tinted(panel.subsurface((0, 0, w, h)).copy(), bg_mul)
        if hovered:
            base.fill(_SHOP_HOVER_ADD, special_flags=pygame.BLEND_RGB_ADD)
            frame_mul = (255, 240, 190)
        card = pygame.Surface(size, pygame.SRCALPHA)
        card.blit(base, (0, 0))
        card.blit(_nine_slice(_tinted(frame, frame_mul), size, assets.SHOP_FRAME_BORDER), (0, 0))
        _UI_CACHE[key] = card
    return _UI_CACHE[key]


PANEL_INNER_W = 236  # внутренняя ширина правой панели HUD (260 минус отступы)
PANEL_ROW_H = 24     # шаг строк правой панели (y = 22, 46, 70, 94)
RIGHT_ROW_Y = (22, 46, 70, 94, 118)  # y строк правой панели: название (1–2 строки), волна, счёт, монеты (шаг 30.3 W0.1, п.17/21)
# баннеры «СИНЕРГИЯ» / «НОВЫЙ ВИД»: текст не шире BANNER_MAX_W (между боковыми панелями HUD по центру 702 px)
BANNER_MAX_W = 660
BANNER_PAD = 12  # по вертикали: 6 сверху, 2 между строками, 4 снизу (раньше 16: баннер доходил до 153 и наезжал на 150)
# строка «КОМБО» и её полоса затухания (раздел 4д): текст ниже «КЛАСС» на зазор не меньше высоты строки (18 px),
# полоса — сразу под ink комбо (ink строки КОМБО: y+3..y+23). «КЛАСС» (ink 130–145) и правило Берсерка (ink 148–163) не двигаются.
# Ход 30, рестайл HUD боя (решения автора): полоса HP — сегменты + красный хвост урона; кольцо отката рывка
# вокруг героя; компактная панель расходников; полоса босса появляется и исчезает плавно.
HP_FILL_COL = (196, 44, 54)      # заливка HP — темнее хвоста (правка автора, ход 30)
HP_TAIL_S = 0.5                  # хвост урона затухает за 0.5 с
HP_TRACK_COL = (38, 22, 26)         # подложка полосы HP
HP_TAIL_COL = (170, 40, 48)      # цвет хвоста урона — заливка, чуть приглушённая (темнее заливки на красном канале, заметно светлее трека)
HP_TAIL_ALPHA_START = 0.70       # хвост урона: непрозрачность 70 % у стыка с текущим HP …
HP_TAIL_ALPHA_END = 0.20         # … плавно до 20 % у правого края полосы (правка автора 5: удар должен читаться сразу)
HP_TAIL_JOIN_PX = 3              # мини-градиент на стыке заливки и хвоста, 3 px — без резкой границы
HP_EDGE_COL = (240, 120, 120)    # кайма 1 px по правому краю заливки — светло-красная (правка автора 5)
HP_TAIL_MIN_PX = 4               # короткий удар всё равно виден
DASH_RING_R = 18                 # радиус кольца отката: чуть больше хитбокса героя (PLAYER_RADIUS = 15)
DASH_RING_W = 2                  # толщина дуги отката, px
DASH_RING_ALPHA = 102            # прозрачность кольца отката ≈ 40 %; рисуется ТОЛЬКО во время отката
BOSS_FADE_S = 0.3                # появление и исчезновение полосы босса
COMBO_TEXT_Y = 160           # обычный класс: 145 + 18 = 163 ≤ 160 + 3
COMBO_TEXT_Y_BERSERK = 178   # Берсерк (правило в строке y=146, ink до 163): 163 + 18 = 181 ≤ 178 + 3
COMBO_BAR_DY = 26            # полоса затухания: верх текста + 26 (ink кончается на +23, зазор 2 px)
COMBO_HUD_MIN_KILLS = 3  # строка комбо показывается, начиная с трёх убийств подряд
WAVE_COLOR = HT.INFO        # статус таймерной волны (тон палитры ui2)
FINAL_COLOR = HT.ACCENT_LT   # финальная волна (тон палитры ui2)


def _shrink_to_cell(surf: pygame.Surface, max_w: int, max_h: int) -> pygame.Surface:
    """Уменьшает готовую строку, если она шире max_w или выше max_h (крайний случай при очень большом шрифте)."""
    w, h = surf.get_size()
    k = min(1.0, max_w / max(1, w), max_h / max(1, h))
    if k >= 1.0:
        return surf
    return pygame.transform.smoothscale(surf, (max(1, int(w * k)), max(1, int(h * k))))


def _banner_surfaces(prefix: str, name: str, sub: str, title_col: str, sub_col: str):
    """Заголовок и подстрока баннера шрифтом ui2. Заголовок: «префикс + имя», если влезает, иначе одно имя.
    Подстрока — целиком; «...» только если не влезает даже она (на данных игры не случается, см. тест)."""
    full = prefix + name
    title_src = full if HT.measure(full, "md") <= BANNER_MAX_W else name
    return HT.fit(title_src, "md", title_col, BANNER_MAX_W), HT.fit(sub, "xs", sub_col, BANNER_MAX_W)


def wave_status(wave_num: int, total_waves: int, next_wave_in: Optional[float]) -> Tuple[str, Tuple[int, int, int]]:
    """
    Одна строка статуса волны для правой панели. Номер «Волна N» — только для таймерных волн.
    При финальной волне строки с номером нет: либо «зачистите поле», либо «Финальная волна».
    """
    # варианты от полного к краткому: берётся первый, что влезает в панель (шрифт ui2 ×2, ~19 символов);
    # число секунд при этом не обрезается многоточием
    if next_wave_in is not None:
        secs = int(math.ceil(next_wave_in))
        for text in (f"Волна {wave_num} · след. через {secs}с", f"Волна {wave_num} · через {secs}с",
                     f"Волна {wave_num} · {secs}с"):
            if HT.measure(text, "sm") <= PANEL_INNER_W:
                return text, WAVE_COLOR
        return f"Волна {wave_num} · {secs}с", WAVE_COLOR
    if wave_num < total_waves:
        for text in ("Финальная волна: зачистите поле", "Финал: зачистите поле", "Зачистите поле"):
            if HT.measure(text, "sm") <= PANEL_INNER_W:
                return text, FINAL_COLOR
        return "Зачистите поле", FINAL_COLOR
    return "Финальная волна", FINAL_COLOR


def _btn_w(font: pygame.font.Font, label: str, min_w: int, pad: int = 40) -> int:
    """Ширина кнопки по подписи: не меньше min_w и не уже текста с отступами (замер font.size)."""
    return max(min_w, font.size(label)[0] + pad)


# Палитры рамок и акцентов (шаг 27 F). Обычная — прежняя (серо-синяя рамка, золотой акцент);
# альтернативная включается пасхалкой в главном меню. Только цвета, без игровых эффектов.
THEME_DEFAULT = {"frame": (60, 68, 86), "accent": (255, 215, 85), "accent_text": (255, 235, 170)}
THEME_ALT = {"frame": (58, 128, 150), "accent": (120, 235, 255), "accent_text": (200, 245, 255)}


def _fmt_mmss(sec: float) -> str:
    """Время забега MM:SS (шаг 27 C)."""
    total = max(0, int(sec))
    return f"{total // 60:02d}:{total % 60:02d}"


# Порядок и подписи групп урона на итогах (шаг 27 B: оружие / эволюция / расходник / прочее)
DAMAGE_GROUP_ORDER = ("weapon", "evolution", "consumable", "other")
GROUP_LABEL_RU = {"weapon": "оружие", "evolution": "эволюция", "consumable": "расходник", "other": "прочее"}
# Цвета групп урона на итогах (шаг 27 B; порт на ui2, шаг 30.3 п.3d). В палитре ui2 нет зелёного и фиолетового.
# оружие — ACCENT P08; эволюция — INFO P09 (решение автора: GOLD P10 — только UI-премиум, на оружие не ставим);
# расходник — TEXT P06 (нейтральный: третьего хроматического тона в палитре нет); прочее — DIM P05.
DAMAGE_GROUP_TONE = {"weapon": HT.ACCENT, "evolution": HT.INFO, "consumable": HT.TEXT, "other": HT.DIM}


# W2.2: шрифты кодекса — ui2 (адаптер hud_text.Face). Старый RGB кодекса → тон палитры ui2.
# Таблица и контраст по фонам: reports/step30.3/w2_2/REPORT_w22.md (порог текста ≥3:1, измерением).
CODEX_TONE = {
    (255, 215, 90): "M07",    # заголовки кодекса (золото UI → светлый тон золота)
    (250, 250, 255): "P07",   # имя известного
    (235, 240, 250): "P07",   # заголовок раздела
    (255, 255, 255): "P07",   # подпись кнопки
    (200, 210, 225): "P06",   # описание известного
    (130, 230, 255): "P09",   # эффект / «открыто» (информация)
    (120, 225, 150): "P09",   # статус «открыто» — в ui2 нет зелёного
    (114, 151, 172): "M05",   # статус «встречено» (было 130,230,255 — совпадало с эффектом)
    (120, 126, 140): "P05",   # имя/описание неизвестного
    (150, 156, 170): "P05",   # вторичное в арсенале
    (105, 112, 128): "M10",   # отключено / «не встречено»
    (150, 165, 190): "P05",   # подсказка переключателя арсенала (вторичное)
    (150, 200, 255): "P09",   # подпись «появляется» в бестиарии (информация)
    (205, 212, 226): "P06",   # тело записи бестиария
    (255, 170, 130): "P08",   # строка смертей: тёплый акцент ui2
}


class CodexFace:
    """Шрифт кодекса: ui2 через hud_text.Face; цвет — кортеж RGB из CODEX_TONE (или hex палитры)."""

    def __init__(self, scale: int) -> None:
        self._f = HT.Face(scale)

    def _c(self, color) -> str:
        if isinstance(color, str):
            return color
        return HT.PALETTE[CODEX_TONE[tuple(color[:3])]]

    def get_linesize(self) -> int:
        return self._f.get_linesize()

    def size(self, text: str):
        return self._f.size(text)

    def render(self, text: str, antialias: bool = True, color=(255, 255, 255), background=None) -> pygame.Surface:
        return self._f.render(text, antialias, self._c(color), background)


ROUTE_DASH = 10.0                 # штрих пунктира маршрута, px (как раньше)
ROUTE_GAP = 7.0                   # пропуск, px (как раньше)
ROUTE_FLOW_PX_PER_S = 60.0        # ход 32: бегущий штрих — скорость сдвига фазы, px/с (≈ шаг героя, см. отчёт)


def route_phase(t: float) -> float:
    """Ход 32, пункт 4: фаза бегущего пунктира по времени (сдвиг в px, по модулю периода штрих+пропуск)."""
    return (t * ROUTE_FLOW_PX_PER_S) % (ROUTE_DASH + ROUTE_GAP)


def _dashed_line(surf: pygame.Surface, color, a, b, width: int = 2, dash: float = 10.0, gap: float = 7.0,
                 phase: float = 0.0) -> None:
    """Пунктир между точками (pygame пунктира не умеет): штрихи по dash, пропуски по gap.
    phase — сдвиг узора вдоль линии от a к b (ход 32, бегущий пунктир); при phase=0 — прежний рисунок."""
    ax, ay = a
    bx, by = b
    length = math.hypot(bx - ax, by - ay)
    if length < 1:
        return
    ux, uy = (bx - ax) / length, (by - ay) / length
    period = dash + gap
    t = -(phase % period)
    while t < length:
        t0 = max(0.0, t)
        t2 = min(length, t + dash)
        if t2 > t0:
            pygame.draw.line(surf, color, (ax + ux * t0, ay + uy * t0), (ax + ux * t2, ay + uy * t2), width)
        t += period


class HUD:
    """Отрисовка интерфейса и интерактивных кнопок."""

    def __init__(self, screen_w: int, screen_h: int) -> None:
        self.w = screen_w
        self.h = screen_h
        self.alt_theme = False  # выставляет Game из save.alt_theme (шаг 27 F)
        # ход 30 (рестайл боя): состояние анимаций HUD — хвост урона, появление полосы босса
        self._hp_seen = None        # доля HP на предыдущем кадре
        self._hp_tail_from = 0.0    # доля HP в момент удара (начало красного хвоста)
        self._hp_tail_t = -1e9      # время последнего удара, с
        self._boss_alpha = 0.0      # видимость полосы босса 0..1
        self._boss_ghost = None     # последнее состояние полосы босса (для плавного исчезновения)
        self._hud_last = None       # время предыдущего кадра HUD, с
        self._hud_now = 0.0
        self._hud_dt = 0.0
        # шрифты — из единой системы (typography.py, шаг 29б): роли и размеры в одном месте
        self.font_xs = make_font("xs")
        self.font_sm = make_font("sm")
        self.font_md = make_font("md")
        self.font_lg = make_font("lg")
        self.font_xl = make_font("xl")
        self.font_tiny = make_font("tiny")  # запасной для правой панели HUD
        # W2.2: шрифты кодекса — ui2 (локально в кодексе; общие font_* HUD не меняются)
        self.cx_font = {"xs": CodexFace(1), "sm": CodexFace(2), "md": CodexFace(2), "lg": CodexFace(4)}
        # W2.3: меню Esc (пауза) — ui2, масштабы из ROLE_SCALE (заголовок lg, подсказка sm, кнопки md)
        self.pause_font = {
            "title": CodexFace(HT.scale_of("lg")),
            "hint": CodexFace(HT.scale_of("sm")),
            "btn": CodexFace(HT.scale_of("md")),
        }
        self.font_hint = make_font(HINT_ROLE)  # подсказка на итогах забега (шаг 29б)

        # Прямоугольники кликабельных элементов
        # Ширина кнопок не меньше прежней, но и не уже подписи: шрифт на машине игрока может быть шире
        self.menu_start_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ИГРАТЬ", 260), 56)
        self.menu_quit_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ВЫХОД", 260), 48)
        self.restart_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ИГРАТЬ СНОВА", 260), 54)
        self.gameover_menu_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "В МЕНЮ", 260), 48)
        self.hint_rect = pygame.Rect(0, 0, 0, 0)   # строка подсказки на итогах: клик ведёт в Кодекс (шаг 29 D)
        self.bestiary_diff_idx = 0                  # ход 26: сложность, по которой бестиарий показывает роли боссов
        self.bestiary_focus = ""                   # карточка Бестиария, выделенная переходом из подсказки (шаг 29 D)
        self.next_level_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "СЛЕДУЮЩИЙ УРОВЕНЬ [Enter]", 340), 54)
        self.upgrade_rects: List[pygame.Rect] = []
        self.shop_rects: List[pygame.Rect] = []
        # Экраны дерева умений и выбора уровня
        self.menu_skills_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ДЕРЕВО УМЕНИЙ", 260), 48)
        self.skill_back_rect = pygame.Rect(0, 0, max(200, HT.measure("НАЗАД [Esc]", "md") + 56), 48)
        self.level_back_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАЗАД [Esc]", 260), 48)
        self._level_map: Optional[pygame.Surface] = None   # фон карты мира (ход 27)
        self._level_badges: Dict[str, pygame.Surface] = {}
        self._open_biome: Optional["LM.Biome"] = None      # панель области (None — только карта)
        self._sel_level: Optional[int] = None              # выбранный уровень в панели (0-based)
        self._sel_diff: Optional[int] = None               # выбранная сложность; None — лучшая доступная
        self._last_focus: Optional[int] = None             # последний фокус клавиатуры (смена → панель)
        self.level_assets: Optional[Dict[str, object]] = None  # assets для миниатюр уровня (main задаёт при старте)
        # Настройки и пауза: кнопка настроек в главном меню, кнопки паузы, «Назад» в настройках
        self.menu_settings_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАСТРОЙКИ", 260), 48)
        # Кодекс (шаг 23 B): кнопка в меню, вкладки и «Назад»
        self.menu_codex_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "КОДЕКС [C]", 260), 48)
        self.codex_back_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАЗАД [Esc]", 260), 48)
        self.codex_tab_rects: List[pygame.Rect] = []
        self.codex_scroll_max = 0                      # предел прокрутки вкладки «Улучшения» (пересчитывает draw)
        self._codex_silhouettes: Dict[str, pygame.Surface] = {}
        self._bestiary_sprites: Dict[str, pygame.Surface] = {}
        self._bestiary_silhouettes: Dict[str, pygame.Surface] = {}
        self._new_icons: Dict[str, pygame.Surface] = {}  # силуэты новых видов для карточек (шаг 30 K)
        self.codex_toggle_rect = pygame.Rect(0, 0, 0, 0)  # переключатель «Всё оружие открыто» (E)
        # W2.7: «ПРОДОЛЖИТЬ ИГРУ» — первая кнопка паузы; Esc тоже продолжает (main.py)
        self.pause_continue_rect = pygame.Rect(0, 0, _btn_w(self.pause_font["btn"], "ПРОДОЛЖИТЬ ИГРУ", 300), 48)
        self.pause_settings_rect = pygame.Rect(0, 0, _btn_w(self.pause_font["btn"], "НАСТРОЙКИ", 300), 48)
        self.pause_menu_rect = pygame.Rect(0, 0, _btn_w(self.pause_font["btn"], "В ГЛАВНОЕ МЕНЮ", 300), 48)
        self.settings_back_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАЗАД [Esc]", 260), 48)
        self.skill_node_rects: Dict[str, pygame.Rect] = {}
        self._skill_selected: Optional[str] = None
        self._click_state: Dict[str, Tuple[bool, int]] = {}
        self._release_state: Dict[str, Tuple[bool, bool, int]] = {}  # (нажата, армирован, время)
        # ход 36: вид дерева — зум колесом, панорама, перетаскивание; слой дерева и кэш значков
        self._skill_zoom: float = 1.0
        self._skill_pan: List[float] = [0.0, 0.0]        # смещение слоя от левого верхнего угла области дерева
        self._skill_drag: Optional[Dict] = None          # {"start", "pan", "moved"} — перетаскивание
        self._skill_btn_prev: bool = False               # любая кнопка мыши нажата в прошлом кадре
        self._skill_layer: Optional[pygame.Surface] = None
        self._skill_local_rects: Dict[str, pygame.Rect] = {}
        self._skill_icon_cache: Dict[Tuple[str, int], pygame.Surface] = {}
        self._skill_overlay: Optional[pygame.Surface] = None

    def _draw_combo(self, surf: pygame.Surface, mult: float, decay: float, flash: float, text_y: int = COMBO_TEXT_Y) -> None:
        """Строка «КОМБО xN» и полоска затухания. На вехе x2/x3 показатель вспыхивает и увеличивается."""
        # шрифт ui2, целое масштабирование: вспышка вехи — смена тона (без сглаженного увеличения)
        color = HT.ACCENT if flash <= 0.0 else HT.HEAD
        txt = HT.render(f"КОМБО x{mult:.2f}", "md", color)
        surf.blit(txt, (18, text_y))
        # полоска затухания: доля оставшихся до сброса секунд
        bar_w = 230
        bar_y = text_y + COMBO_BAR_DY
        pygame.draw.rect(surf, (38, 32, 20), (18, bar_y, bar_w, 8), border_radius=3)
        fill = int(bar_w * max(0.0, min(1.0, decay)))
        if fill > 0:
            pygame.draw.rect(surf, (255, 180, 60), (18, bar_y, fill, 8), border_radius=3)

    def _fit_line(self, text: str, color: str) -> pygame.Surface:
        """Строка правой панели шрифтом ui2 (×2, высота 18 ≤ PANEL_ROW_H), не шире PANEL_INNER_W.
        Длинное название уровня обрезается с «...»: при ×2 влезает около 19 символов."""
        return HT.fit(text, "sm", color, PANEL_INNER_W)

    def right_panel_rows(
        self,
        level_name: str,
        wave_num: int,
        total_waves: int,
        next_wave_in: Optional[float],
        score: int,
        coins: int,
    ) -> List[Tuple[int, pygame.Surface]]:
        """Строки правой панели HUD: (y относительно панели, поверхность). Тот же код рисует игра и тесты."""
        status_text, status_col = wave_status(wave_num, total_waves, next_wave_in)
        # название уровня: в одну строку, если влезает; иначе перенос после «Уровень N:» (вторая строка — до ширины панели)
        name_rows: List[pygame.Surface] = []
        if HT.measure(level_name, "sm") <= PANEL_INNER_W or ": " not in level_name:
            name_rows.append(self._fit_line(level_name, HT.HEAD))
        else:
            head, _, rest = level_name.partition(": ")
            name_rows.append(HT.render(head + ":", "sm", HT.HEAD))
            name_rows.append(HT.fit(rest, "sm", HT.HEAD, PANEL_INNER_W))
        # строки идут подряд: при однострочном названии остальные поднимаются (5 строк — панель 128, иначе 104)
        rows = [(RIGHT_ROW_Y[i], surf) for i, surf in enumerate(name_rows)]
        k = len(name_rows)
        rows += [
            (RIGHT_ROW_Y[k], self._fit_line(status_text, status_col)),
            (RIGHT_ROW_Y[k + 1], self._fit_line(f"Счёт: {score}", HT.TEXT)),
            (RIGHT_ROW_Y[k + 2], self._fit_line(f"Монеты: {coins}", HT.GOLD)),
        ]
        return rows

    def draw_hud(
        self,
        surf: pygame.Surface,
        player: Player,
        level_name: str,
        wave_num: int,
        total_waves: int,
        weapon_sprites: Dict[str, pygame.Surface],
        boss: Optional[Monster] = None,
        next_wave_in: Optional[float] = None,
        combo_mult: float = 1.0,
        combo_count: int = 0,
        combo_decay: float = 0.0,
        combo_flash: float = 0.0,
        weapon_open=None,
        banner_on: bool = False,
        hud_icons: Optional[Dict[str, pygame.Surface]] = None,
    ) -> None:
        """weapon_open — функция wid -> bool из прогресса; None — всё оружие считается открытым.
        hud_icons — иконки из assets (ход 31, п.1): «wpnhud:<wid>» — слот оружия в бою; без них — weapon_sprites.
        banner_on — на экране баннер (синергия или вид): строка правила Берсерка не рисуется (раздел 4д, решение автора)."""
        """Рисует боевой HUD поверх экрана. next_wave_in — секунды до следующей таймерной волны (None — финальная).
        combo_* — комбо-множитель: множитель, число убийств, доля оставшегося времени (0..1), вспышка вехи (0..1)."""
        # время кадра HUD для анимаций (хвост урона, полоса босса)
        now = pygame.time.get_ticks() / 1000.0
        self._hud_dt = 0.0 if self._hud_last is None else max(0.0, min(0.1, now - self._hud_last))
        self._hud_last = now
        self._hud_now = now

        # --- Левый верхний угол: HP, XP, Рывок ---
        panel = pygame.Surface((290, 108), pygame.SRCALPHA)
        panel.fill((14, 16, 22, 185))
        surf.blit(panel, (14, 14))
        pygame.draw.rect(surf, (60, 68, 86), (14, 14, 290, 108), 2, border_radius=6)

        # Полоса HP (ход 30): сегменты; при ударе красный хвост от старого значения к новому затухает за HP_TAIL_S
        hp_ratio = max(0.0, min(1.0, player.hp / max(1.0, player.max_hp)))
        self._update_hp_tail(hp_ratio)
        self._draw_hp_segments(surf, hp_ratio)
        hp_txt = HT.render(f"HP: {int(player.hp)} / {int(player.max_hp)}", "sm", HT.HEAD)
        surf.blit(hp_txt, (34, 28))

        # Полоса опыта + Уровень
        xp_ratio = max(0.0, min(1.0, player.xp / max(1, player.xp_to_next)))
        pygame.draw.rect(surf, (32, 46, 66), (26, 56, 266, 18), border_radius=4)          # дорожка светлее панели (ход 30, д)
        pygame.draw.rect(surf, (70, 90, 120), (26, 56, 266, 18), 1, border_radius=4)       # обводка: полоса видна на тёмном поле
        pygame.draw.rect(surf, (70, 195, 255), (26, 56, int(266 * xp_ratio), 18), border_radius=4)
        xp_txt = HT.render(f"Ур. {player.level}  ({player.xp}/{player.xp_to_next} XP)", "xs", HT.HEAD)
        surf.blit(xp_txt, (34, 57))

        # Рывок (ход 30): время отката — кольцо вокруг героя (draw_dash_ring); здесь — подпись и заряды
        dash_ready = player.dash_charges > 0
        dash_col = HT.INFO if dash_ready else HT.DIM
        surf.blit(HT.render("РЫВОК [Space]", "xs", dash_col), (26, 84))
        if player.max_dash_charges > 1:
            ctxt = HT.render(f"x{player.dash_charges}", "xs", dash_col)
            surf.blit(ctxt, (292 - ctxt.get_width(), 84))

        # Класс под левой панелью; у Берсерка — короткая заметка правила (шаг 22 C)
        spec = CHARACTER_CLASSES.get(getattr(player, "char_class", "rifleman"), CHARACTER_CLASSES["rifleman"])
        surf.blit(HT.render(f"КЛАСС: {spec.name}", "xs", HT.GOLD), (16, 128))
        if spec.cid == "berserker" and not banner_on:  # правило скрыто, пока висит баннер: не наезжает на него
            surf.blit(HT.render(spec.rule, "xs", HT.ACCENT_LT), (16, 146))

        # Комбо-множитель под левой панелью: «КОМБО xN», полоска затухания сжимается за 3 с без убийств
        if combo_count >= COMBO_HUD_MIN_KILLS:
            combo_y = COMBO_TEXT_Y_BERSERK if spec.cid == "berserker" else COMBO_TEXT_Y
            self._draw_combo(surf, combo_mult, combo_decay, combo_flash, text_y=combo_y)

        # --- Правый верхний угол: уровень, волна, счёт, монеты ---
        right_rows = self.right_panel_rows(level_name, wave_num, total_waves, next_wave_in, player.score, player.coins)
        rh = 128 if len(right_rows) == 5 else 104  # высота по числу строк: двустрочное название — 5 строк
        rpanel = pygame.Surface((260, rh), pygame.SRCALPHA)
        rpanel.fill((14, 16, 22, 185))
        rx = self.w - 274
        surf.blit(rpanel, (rx, 14))
        pygame.draw.rect(surf, (60, 68, 86), (rx, 14, 260, rh), 2, border_radius=6)
        for row_y, row in right_rows:
            surf.blit(row, (rx + 12, row_y))

        # --- Полоса Босса (шаг 30.3 W0.1, п.24–26; ход 30 — плавное появление и исчезновение за BOSS_FADE_S) ---
        self._draw_boss_bar(surf, boss)

        # --- Нижняя панель оружия: 4 слота инвентаря (шаг 27 E). Слот 1 — пистолет ---
        gap = 10
        slot_w = 178
        slot_h = 56
        total_w = INVENTORY_SLOTS * slot_w + (INVENTORY_SLOTS - 1) * gap
        sx0 = (self.w - total_w) // 2
        sy0 = self.h - slot_h - 14

        # Индикатор разгона минигана над панелью оружия
        if player.current_weapon == "minigun":
            spin = getattr(player, "spinup", 0.0)
            bar_w = 180
            bar_x = (self.w - bar_w) // 2
            bar_y = self.h - 56 - 30
            pygame.draw.rect(surf, (18, 20, 26), (bar_x - 2, bar_y - 2, bar_w + 4, 12), border_radius=4)
            spin_col = HT.DIM if spin < 0.99 else HT.GOLD
            pygame.draw.rect(surf, spin_col, (bar_x, bar_y, int(bar_w * spin), 8), border_radius=3)
            label = "МИНИГАН: ПОЛНЫЙ РАЗГОН" if spin >= 0.99 else f"РАЗГОН: {int(spin * 100)}%"
            surf.blit(HT.render(label, "xs", spin_col), (bar_x, bar_y - 15))

        self._draw_consumables(surf, player)  # панель расходников слева внизу (шаг 27 D)

        for idx, wid in enumerate(player.inventory_slots()):
            x = sx0 + idx * (slot_w + gap)
            owned = wid is not None
            spec = WEAPONS[wid] if owned else None
            empty = owned and (not spec.infinite_ammo) and player.ammo.get(wid, 0) <= 0
            usable = owned and not empty
            active = owned and player.current_weapon == wid and usable
            bg = (40, 52, 72, 225) if active else ((16, 20, 28, 190) if usable else (10, 12, 16, 150))
            border = (255, 210, 80) if active else ((65, 72, 90) if usable else (36, 40, 50))
            evo_uid = getattr(player, "evolved", {}).get(wid) if owned else None  # эволюция: золотая рамка (шаг 24 E)
            if evo_uid:
                border = (255, 226, 110)

            slot_surf = pygame.Surface((slot_w, slot_h), pygame.SRCALPHA)
            slot_surf.fill(bg)
            surf.blit(slot_surf, (x, sy0))
            pygame.draw.rect(surf, border, (x, sy0, slot_w, slot_h), 2 if active else 1, border_radius=6)

            label = f"[{idx + 1}] {spec.name}" if owned else f"[{idx + 1}] пусто"
            name_col = HT.HEAD if usable else (HT.DIM if owned else HT.OFF)
            name_lines = HT.wrap_lines(label, "xs", slot_w - 12) if owned else [label]
            wrapped = len(name_lines) > 1
            if not wrapped:
                surf.blit(HT.fit(label, "xs", name_col, slot_w - 12), (x + 6, sy0 + 4))
            else:
                # имя длиннее поля: две строки по смысловым единицам; значок встаёт справа от второй строки
                for li, ltxt in enumerate(name_lines):
                    surf.blit(HT.fit(ltxt, "xs", name_col, slot_w - 12), (x + 6, sy0 + 4 + li * HT.line_height("xs")))
            if owned:
                hud_spr = (hud_icons or {}).get(f"wpnhud:{wid}")  # ход 31, п.1: авторский HUD-кроп (ink от 0,0)
                wspr = hud_spr if hud_spr is not None else weapon_sprites.get(wid)
                if wspr is not None:
                    spr = wspr if usable else wspr.copy()
                    if not usable:
                        spr.set_alpha(60)
                    if wrapped:
                        line2_w = HT.measure(name_lines[1], "xs")
                        if hud_spr is not None:
                            surf.blit(spr, (x + 6 + line2_w + 8, sy0 + 20))  # зазор 8 px после второй строки
                        else:
                            # ink значка 24 px от смещения (3, 4): зазор 8 px после второй строки
                            surf.blit(spr, (x + 6 + line2_w + 8 - 3, sy0 + 16))
                    else:
                        surf.blit(spr, (x + 11, sy0 + 28) if hud_spr is not None else (x + 8, sy0 + 24))

            if evo_uid:
                etxt = HT.fit("ЭВО: " + EVOLUTION_MAP[evo_uid].name, "xs", HT.GOLD, slot_w - 12)
                # при двух строках имени «ЭВО» сдвигается вниз (ink второй строки кончается на y+37, ЭВО с y+39)
                evo_dy = 1 if wrapped else 3
                surf.blit(etxt, (x + 6, sy0 + slot_h - etxt.get_height() - evo_dy))

            if not owned:
                ammo_str, ammo_col = "—", HT.OFF
            elif spec.infinite_ammo:
                ammo_str, ammo_col = "inf", HT.INFO  # ∞ нет в маске пакета: «inf» (шаг 27 E)
            else:
                ammo_str = str(player.ammo.get(wid, 0))
                ammo_col = HT.TEXT if player.ammo.get(wid, 0) > 0 else HT.DANGER
            atxt = HT.render(ammo_str, "sm", ammo_col)
            surf.blit(atxt, (x + slot_w - atxt.get_width() - 8, sy0 + 27))

    def _draw_consumables(self, surf: pygame.Surface, player: Player) -> None:
        """Панель расходников (шаг 27 D): аптечка [H], щит (пассивно), орбитальный удар [Q], замедление [E].
        Кулдауны — из Player (orbital_cd / slowmo_cd); неприобретённые показываются «не куплено».
        Панель слева внизу, арсенал и верхние панели не трогает."""
        rows = 4
        pw, ph = 246, 30 + rows * 24 + 8
        px, py = 14, self.h - 14 - ph
        panel = pygame.Surface((pw, ph), pygame.SRCALPHA)
        panel.fill((14, 16, 22, 185))
        surf.blit(panel, (px, py))
        pygame.draw.rect(surf, (60, 68, 86), (px, py, pw, ph), 2, border_radius=6)
        surf.blit(HT.render("РАСХОДНИКИ", "xs", HT.GOLD), (px + 10, py + 8))

        dim = HT.DIM
        ok = HT.INFO
        y = py + 30

        def row(label: str, value: str, col, bar: float = -1.0) -> None:
            nonlocal y
            vtxt = HT.render(value, "xs", col)
            # значение не режем; метка подрезается «...», чтобы не наезжать на значение (ширина ui2 ×2)
            label_max = pw - 20 - vtxt.get_width() - 6
            ltxt = HT.fit(label, "xs", HT.TEXT if col != dim else dim, label_max)
            surf.blit(ltxt, (px + 10, y))
            surf.blit(vtxt, (px + pw - vtxt.get_width() - 10, y))
            if bar >= 0.0:  # полоска кулдауна под строкой
                pygame.draw.rect(surf, (30, 34, 44), (px + 10, y + 17, pw - 20, 3), border_radius=2)
                pygame.draw.rect(surf, (120, 170, 220), (px + 10, y + 17, int((pw - 20) * max(0.0, min(1.0, bar))), 3), border_radius=2)
            y += 24

        row("[H] аптечка", f"x{player.medkits}", ok if player.medkits > 0 else dim)
        row("щит (авто)", f"x{player.shield_charges}", ok if player.shield_charges > 0 else dim)

        if player.shop_rank("orbital_strike") > 0:
            if player.orbital_cd > 0.0:
                frac = player.orbital_cd / max(0.01, player.orbital_cd_total)
                row("[Q] орбит.", f"{player.orbital_cd:.1f}с", HT.INFO, bar=1.0 - frac)
            else:
                row("[Q] орбит.", "ГОТОВ", ok)
        else:
            row("[Q] орбит.", "нет", dim)

        if player.shop_rank("time_dilation") > 0:
            if player.slowmo_timer > 0.0:
                row("[E] замедл.", f"{player.slowmo_timer:.1f}с", HT.INFO)
            elif player.slowmo_cd > 0.0:
                frac = player.slowmo_cd / max(0.01, player.slowmo_cd_total)
                row("[E] замедл.", f"{player.slowmo_cd:.1f}с", HT.INFO, bar=1.0 - frac)
            else:
                row("[E] замедл.", "ГОТОВ", ok)
        else:
            row("[E] замедл.", "нет", dim)

    # ------------------------------------------------------------------
    # Ход 30, рестайл HUD боя
    # ------------------------------------------------------------------
    def _update_hp_tail(self, ratio: float) -> None:
        """Хвост урона: при падении HP запоминается старое значение (красный хвост), при лечении хвост сбрасывается."""
        now = self._hud_now
        if self._hp_seen is None or ratio >= self._hp_seen:
            self._hp_seen = ratio
            self._hp_tail_from = ratio
            return
        if self._hp_tail_alpha() > 0.0:
            self._hp_tail_from = max(self._hp_tail_from, self._hp_seen)   # хвост ещё виден — тянем его дальше
        else:
            self._hp_tail_from = self._hp_seen
        self._hp_tail_t = now
        self._hp_seen = ratio

    def _hp_tail_alpha(self) -> float:
        return max(0.0, 1.0 - (self._hud_now - self._hp_tail_t) / HP_TAIL_S)

    def _draw_hp_segments(self, surf: pygame.Surface, ratio: float) -> None:
        """Полоса HP (правка автора, ход 30): сплошная полоса без делений; хвост урона — полупрозрачный призрак
        потерянного HP внутри полосы (темнее заливки), гаснет за HP_TAIL_S. Рамка и текст HP — прежние."""
        bx, by, bw, bh = 26, 26, 266, 22
        track = HP_TRACK_COL
        pygame.draw.rect(surf, track, (bx, by, bw, bh), border_radius=4)
        self._draw_hp_tail(surf, ratio, self._hp_tail_alpha(), bx, by, bw, bh)
        fill_w = int(bw * ratio)
        if fill_w > 0:
            pygame.draw.rect(surf, HP_FILL_COL, (bx, by, fill_w, bh), border_radius=4)
        if 0 < fill_w < bw:   # кайма по правому краю заливки (правка автора 5): край читается как оформление, не обрыв
            ex = bx + fill_w - 1
            pygame.draw.line(surf, HP_EDGE_COL, (ex, by + 4), (ex, by + bh - 5))

    def _draw_hp_tail(self, surf: pygame.Surface, ratio: float, a: float, bx: int, by: int, bw: int, bh: int) -> None:
        """Хвост урона (правка автора 5): полупрозрачный призрак потерянного HP — цвет HP_TAIL_COL (темнее заливки),
        непрозрачность 70 % у стыка с текущим HP и плавно 20 % у правого края. На стыке — мини-градиент HP_TAIL_JOIN_PX
        от заливки к хвосту, без резкой границы. Гаснет за HP_TAIL_S (множитель a). Внутри полосы; углы — как у подложки."""
        if a <= 0.0 or self._hp_tail_from <= ratio:
            return
        x1 = int(bw * ratio)                       # первый пиксель потерянного HP — ровно за заливкой (как fill_w)
        x2 = min(bw, max(int(round(bw * self._hp_tail_from)), x1 + HP_TAIL_MIN_PX))
        if x2 <= x1:
            return
        span = max(1, bw - x1)
        tail = pygame.Surface((bw, bh), pygame.SRCALPHA)
        for xi in range(x1, x2):
            frac = (xi - x1) / span
            k = a * (HP_TAIL_ALPHA_START + (HP_TAIL_ALPHA_END - HP_TAIL_ALPHA_START) * frac)
            j = xi - x1
            if j < HP_TAIL_JOIN_PX:
                # стык: opaque-пиксель, смесь заливки и хвоста над треком (без резкой границы)
                t = (j + 1) / (HP_TAIL_JOIN_PX + 1)
                over = tuple(int(round(track_c + k * (tail_c - track_c))) for track_c, tail_c in zip(HP_TRACK_COL, HP_TAIL_COL))
                rgb = tuple(int(round(f + (o - f) * t)) for f, o in zip(HP_FILL_COL, over))
                pygame.draw.line(tail, rgb + (255,), (xi, 0), (xi, bh - 1))
            else:
                pygame.draw.line(tail, HP_TAIL_COL + (int(round(255 * k)),), (xi, 0), (xi, bh - 1))
        mask = pygame.Surface((bw, bh), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, bw, bh), border_radius=4)
        tail.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)   # углы полосы — как у подложки
        surf.blit(tail, (bx, by))

    def _draw_boss_bar(self, surf: pygame.Surface, boss: Optional[Monster]) -> None:
        """Полоса босса (ход 30): появляется и исчезает за BOSS_FADE_S; после смерти — последнее состояние затухает."""
        alive = boss is not None and not boss.dead
        step = self._hud_dt / BOSS_FADE_S
        if alive:
            self._boss_alpha = min(1.0, self._boss_alpha + step)
            phase_txt = "ФАЗА II: ЯРОСТЬ" if boss.phase == 2 else "ФАЗА I"
            title_src = f"{boss.display_name} ({phase_txt})"
            free_w = (self.w - 274) - 304 - 16  # между панелями: правая начинается с w-274, левая кончается на 304
            bw = min(max(480, HT.measure(title_src, "xs") + 16), free_w)
            self._boss_ghost = {
                "title": title_src, "bw": bw,
                "ratio": max(0.0, boss.hp / max(1.0, boss.max_hp)),
                "col": (210, 35, 65) if boss.phase == 1 else (255, 85, 35),
                "hp": f"{int(boss.hp)} / {int(boss.max_hp)}",
            }
        else:
            self._boss_alpha = max(0.0, self._boss_alpha - step)
        g = self._boss_ghost
        if g is None or self._boss_alpha <= 0.0:
            return
        bw = g["bw"]
        bx = (self.w - bw) // 2
        by = 18
        box_h = 46
        tmp = pygame.Surface((bw + 8, box_h), pygame.SRCALPHA)
        pygame.draw.rect(tmp, (20, 16, 22, 255), (0, 0, bw + 8, box_h), border_radius=6)
        pygame.draw.rect(tmp, (190, 45, 70, 255), (0, 0, bw + 8, box_h), 2, border_radius=6)
        tmp.blit(HT.fit(g["title"], "xs", HT.HEAD, bw - 8), (8, 3))
        bar_y, bar_h = 21, 20
        pygame.draw.rect(tmp, (45, 20, 28, 255), (4, bar_y, bw, bar_h), border_radius=3)
        pygame.draw.rect(tmp, g["col"] + (255,), (4, bar_y, int(bw * g["ratio"]), bar_h), border_radius=3)
        hp_txt = HT.render(g["hp"], "xs", HT.HEAD)
        tmp.blit(hp_txt, (4 + (bw - hp_txt.get_width()) // 2, bar_y + (bar_h - hp_txt.get_height()) // 2))
        tmp.set_alpha(int(round(255 * self._boss_alpha)))
        surf.blit(tmp, (bx - 4, by - 4))

    def draw_dash_ring(self, surf: pygame.Surface, sx: int, sy: int, player: Player) -> None:
        """Кольцо отката вокруг героя (правка автора, ход 30): рисуется ТОЛЬКО во время отката; готовый рывок —
        ничего. Дуга 2 px, прозрачность ≈40 %, радиус чуть больше хитбокса (DASH_RING_R). Заполняется по часовой
        от верха. sx, sy — экранная точка героя (как у таймера на полу)."""
        if player.dash_charges >= player.max_dash_charges:
            return
        total = max(0.01, player.dash_cd_total)
        progress = max(0.0, min(1.0, 1.0 - player.dash_cd_timer / total))
        if progress <= 0.0:
            return
        r = DASH_RING_R
        size = 2 * r + 4
        tmp = pygame.Surface((size, size), pygame.SRCALPHA)
        rect = pygame.Rect(2, 2, 2 * r, 2 * r)
        start = math.pi / 2 - 2 * math.pi * progress
        pygame.draw.arc(tmp, tuple(pygame.Color(HT.INFO))[:3] + (255,), rect, start, math.pi / 2, DASH_RING_W)
        tmp.set_alpha(DASH_RING_ALPHA)
        surf.blit(tmp, (int(sx) - size // 2, int(sy) - size // 2))

    def draw_floor_timer(self, surf: pygame.Surface, sx: int, sy: int, ttl: float, now_ms: int) -> None:
        """Таймер оружия на полу (шаг 27 E, N15 ход 10, вариант «а» — решение автора). Рисуется ПОСЛЕ препятствий
        (main.py): цифры не перекрываются ящиком/колонной. Крупные цифры над дропом на тёмной плашке P00:
        целые секунды (`lg`), десятые мельче («19,4»). Последние 5 секунд — красным и мигает (пропуск кадров раз в 150 мс)."""
        tenths = max(0, int(ttl * 10 + 1e-9))
        whole, frac = tenths // 10, tenths % 10
        urgent = ttl <= 5.0
        if urgent and (now_ms // 150) % 2 == 1:
            return  # мигание: в «выключенной» фазе число не рисуем
        col = HT.DANGER if urgent else HT.GOLD_LT
        w_txt = HT.render(str(whole), "lg", col)
        f_txt = HT.render(f",{frac}", "xs", col)
        x0 = sx - (w_txt.get_width() + f_txt.get_width()) // 2
        y = sy - 56
        pad = 4
        plate = pygame.Rect(x0 - pad, y - pad, w_txt.get_width() + f_txt.get_width() + 2 * pad,
                            w_txt.get_height() + 2 * pad)
        pygame.draw.rect(surf, HT.PALETTE["P00"], plate, border_radius=4)
        surf.blit(w_txt, (x0, y))
        surf.blit(f_txt, (x0 + w_txt.get_width(), y + 8))

    def draw_replace_hold(self, surf: pygame.Surface, sx: int, sy: int, ratio: float) -> None:
        """Полоска удержания замены под дропом (шаг 27 E): растёт за REPLACE_HOLD_S; при 100% — цифры работают как замена."""
        bw, bh = 60, 7
        x, y = sx - bw // 2, sy + 22
        pygame.draw.rect(surf, (18, 20, 26), (x - 2, y - 2, bw + 4, bh + 4), border_radius=3)
        fill_col = (255, 205, 90) if ratio >= 1.0 else (150, 160, 185)  # цвет полоски (не текст)
        pygame.draw.rect(surf, fill_col, (x, y, int(bw * max(0.0, min(1.0, ratio))), bh), border_radius=2)
        lbl = HT.render("ЗАМЕНА: F + 1–4" if ratio >= 1.0 else "удерживай F", "xs", HT.GOLD if ratio >= 1.0 else HT.DIM)
        surf.blit(lbl, (sx - lbl.get_width() // 2, y + bh + 4))

    def draw_menu(self, surf: pygame.Surface, mouse_pos: Tuple[int, int], fx=None, focus: Optional[str] = None) -> None:
        """Главное меню: фон-арена (assets["menu_background"]) с затемнением, заголовок, панель управления, кнопки.
        fx — живое меню (menu_fx.MenuFire, шаг 29 B): силуэты под кнопками, повреждения кнопок, герой поверх."""
        size = surf.get_size()
        bg = _menu_background(size)
        if bg is not None:
            surf.blit(bg, (0, 0))
            surf.blit(_menu_overlay(size), (0, 0))
        else:
            surf.fill((18, 21, 28))
        if fx is not None:
            fx.draw_under(surf)  # силуэты и след лазера приглушены затемнением фона

        title = self.font_xl.render("CRIMSON ARENA", True, (235, 65, 75))
        title_shadow = self.font_xl.render("CRIMSON ARENA", True, (0, 0, 0))
        tx = self.w // 2 - title.get_width() // 2
        surf.blit(title_shadow, (tx + 3, 113))
        surf.blit(title, (tx, 110))
        sub = self.font_md.render("Шутер на выживание • 10 уровней • Босс • 20 улучшений • 9 стволов", True, (185, 195, 215))
        surf.blit(sub, (self.w // 2 - sub.get_width() // 2, 185))

        # Панель управления: полупрозрачная, чтобы строки читались на фоне арены
        panel = pygame.Rect(self.w // 2 - 440, MENU_PANEL_Y, 880, 100)  # выше на 4 px: не перекрывает «ИГРАТЬ»
        panel_surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surf.fill((10, 12, 18, 150))
        surf.blit(panel_surf, panel.topleft)
        pygame.draw.rect(surf, self._theme()["frame"], panel, 2, border_radius=10)

        controls = [
            "WASD — движение   |   Мышь — прицел   |   ЛКМ — стрельба",
            "1–4 или колесо мыши — оружие   |   F + 1–4 — замена у дропа   |   Space — рывок",
            "Q — орбитальный удар   |   E — замедление времени   |   Esc / P — пауза",
        ]
        for i, line in enumerate(controls):
            t = self.font_sm.render(line, True, (150, 165, 190))
            surf.blit(t, (self.w // 2 - t.get_width() // 2, MENU_PANEL_Y + 13 + i * 26))

        self.menu_start_rect.center = (self.w // 2, 356)
        self.menu_settings_rect.center = (self.w // 2, 428)
        self.menu_codex_rect.center = (self.w // 2, 500)
        self.menu_quit_rect.center = (self.w // 2, 572)  # ВЫХОД — последней кнопкой списка (решение автора)
        self._draw_menu_button(surf, self.menu_codex_rect, "КОДЕКС [C]", mouse_pos, (55, 62, 78), key="codex", fx=fx, focus=focus)
        hint = self.font_xs.render("Улучшения, монстры, оружие и классы — клавиша C", True, (150, 165, 190))
        surf.blit(hint, (self.w // 2 - hint.get_width() // 2, 610))
        self._draw_menu_button(surf, self.menu_start_rect, "ИГРАТЬ", mouse_pos, (195, 48, 60), primary=True, key="start", fx=fx, focus=focus)
        self._draw_menu_button(surf, self.menu_settings_rect, "НАСТРОЙКИ", mouse_pos, (55, 62, 78), key="settings", fx=fx, focus=focus)
        self._draw_menu_button(surf, self.menu_quit_rect, "ВЫХОД", mouse_pos, (55, 62, 78), key="quit", fx=fx, focus=focus)
        if fx is not None:
            fx.draw_over(surf)  # герой, дым и фрагменты — поверх кнопок, текст читается (рисуется в draw_button)

        # Версия — мелко в правом нижнем углу, вне кнопок и рамки панели (шаг 26а)
        ver = self.font_xs.render(f"v{VERSION}", True, (120, 130, 150))
        surf.blit(ver, (self.w - ver.get_width() - 10, self.h - ver.get_height() - 8))

    def _draw_menu_button(
        self,
        surf: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        mouse_pos: Tuple[int, int],
        base_color: Tuple[int, int, int],
        primary: bool = False,
        key: Optional[str] = None,
        fx=None,
        focus: Optional[str] = None,
    ) -> None:
        """Кнопка главного меню. При наведении: золотая рамка, акцентная полоса слева, сдвиг текста вправо.
        С fx (шаг 29 B): кнопка собирается из слоёв повреждений, надпись рисуется поверх."""
        hovered = rect.collidepoint(mouse_pos)
        th = self._theme()
        if fx is not None and key is not None:
            text_color = th["accent_text"] if hovered else (255, 255, 255)
            fx.draw_button(surf, key, rect, label, self.font_md, hovered, primary, base_color,
                           focus == key, th["accent"], text_color)
            return
        fill = tuple(min(255, c + 24) for c in base_color) if hovered else base_color
        pygame.draw.rect(surf, fill, rect, border_radius=8)
        if hovered:
            pygame.draw.rect(surf, th["accent"], rect, 3, border_radius=8)
            pygame.draw.rect(surf, th["accent"], (rect.x + 6, rect.y + 9, 5, rect.h - 18), border_radius=2)
        else:
            edge = (235, 240, 250) if primary else (150, 160, 182)
            pygame.draw.rect(surf, edge, rect, 2, border_radius=8)
        txt = self.font_md.render(label, True, th["accent_text"] if hovered else (255, 255, 255))
        shift = 8 if hovered else 0
        surf.blit(txt, (rect.centerx - txt.get_width() // 2 + shift, rect.centery - txt.get_height() // 2))

    def _theme(self) -> Dict[str, Tuple[int, int, int]]:
        """Палитра рамок и акцентов: обычная или альтернативная (пасхалка, шаг 27 F)."""
        return THEME_ALT if self.alt_theme else THEME_DEFAULT

    def draw_pause(self, surf: pygame.Surface) -> None:
        """Оверлей паузы: «Продолжить игру» (первая строка), «Настройки», «В главное меню» (W2.7)."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((10, 12, 18, 175))
        surf.blit(overlay, (0, 0))
        # W2.3: текст паузы — ui2 (hex-тоны палитры: заголовок P07, подсказка P06)
        t1 = self.pause_font["title"].render("ПАУЗА", True, HT.PALETTE["P07"])
        t2 = self.pause_font["hint"].render("Нажмите Esc или P чтобы продолжить • R — рестарт", True, HT.PALETTE["P06"])
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, self.h // 2 - 50))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, self.h // 2 + 16))
        mouse = _mouse_pos()
        self.pause_continue_rect.center = (self.w // 2, self.h // 2 + 84)
        self.pause_settings_rect.center = (self.w // 2, self.h // 2 + 144)
        self.pause_menu_rect.center = (self.w // 2, self.h // 2 + 204)
        self._draw_button(surf, self.pause_continue_rect, "ПРОДОЛЖИТЬ ИГРУ", mouse, (55, 62, 78), font=self.pause_font["btn"])
        self._draw_button(surf, self.pause_settings_rect, "НАСТРОЙКИ", mouse, (55, 62, 78), font=self.pause_font["btn"])
        self._draw_button(surf, self.pause_menu_rect, "В ГЛАВНОЕ МЕНЮ", mouse, (55, 62, 78), font=self.pause_font["btn"])

    # Геометрия экрана настроек (шаг 30.1, п.3б): строки 40 px с шагом 50 внутри панели, подсказка — под строками,
    # а не под ними. Панель 222..616, кнопка «Назад» 636..684 — между ними зазор.
    def settings_panel_rect(self) -> pygame.Rect:
        return pygame.Rect(self.w // 2 - 380, 222, 760, 394)

    def settings_toggle_rect(self) -> pygame.Rect:
        """Строка «Всё оружие открыто» под ползунками (ряд 2)."""
        return pygame.Rect(self.w // 2 - 300, 438, 600, 40)

    def settings_shake_rect(self) -> pygame.Rect:
        """Строка «Тряска экрана» под переключателем «Всё оружие открыто» (шаг 29 A)."""
        return pygame.Rect(self.w // 2 - 300, 488, 600, 40)

    def settings_display_rect(self) -> pygame.Rect:
        """Строка «Режим экрана» под «Тряской» (ряд 4, шаг 29б): клик и Enter переключают окно / без рамки."""
        return pygame.Rect(self.w // 2 - 300, 538, 600, 40)

    def settings_hint_rect(self) -> pygame.Rect:
        """Подсказка управления: под последней строкой и внутри панели (шаг 30.1, п.3б)."""
        return pygame.Rect(self.w // 2 - 380, 590, 760, 18)

    def settings_track_rect(self, row: int) -> pygame.Rect:
        """Шкала ползунка громкости: row 0 — «Музыка», row 1 — «Звуки»."""
        return pygame.Rect(self.w // 2 - 300, 300 + row * 100, 600, 18)

    def draw_settings(
        self,
        surf: pygame.Surface,
        music_v: float,
        sound_v: float,
        active: int,
        mouse_pos: Tuple[int, int],
        all_weapons_open: bool = False,
        screen_shake: bool = True,
        display_mode: int = 0,
    ) -> None:
        """Экран настроек в стиле главного меню: два ползунка (0..1), переключатели «Всё оружие открыто»
        и «Тряска экрана» (шаг 29 A, строка 3), «Назад»."""
        size = surf.get_size()
        bg = _menu_background(size)
        if bg is not None:
            surf.blit(bg, (0, 0))
            surf.blit(_menu_overlay(size), (0, 0))
        else:
            surf.fill((18, 21, 28))

        title = self.font_lg.render("НАСТРОЙКИ", True, (235, 65, 75))
        title_shadow = self.font_lg.render("НАСТРОЙКИ", True, (0, 0, 0))
        tx = self.w // 2 - title.get_width() // 2
        surf.blit(title_shadow, (tx + 3, 113))
        surf.blit(title, (tx, 110))
        sub = self.font_md.render("Громкость сохраняется в прогрессе", True, (185, 195, 215))
        surf.blit(sub, (self.w // 2 - sub.get_width() // 2, 185))

        panel = self.settings_panel_rect()
        panel_surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surf.fill((10, 12, 18, 150))
        surf.blit(panel_surf, panel.topleft)
        pygame.draw.rect(surf, (60, 68, 86), panel, 2, border_radius=10)

        gold = (255, 215, 85)
        for row, (label, value) in enumerate((("Музыка", music_v), ("Звуки", sound_v))):
            track = self.settings_track_rect(row)
            is_active = row == active
            label_col = gold if is_active else (235, 240, 250)
            if is_active:
                pygame.draw.rect(surf, gold, (panel.x + 16, track.y - 44, 5, 72), border_radius=2)
            lab = self.font_md.render(label, True, label_col)
            surf.blit(lab, (track.x, track.y - 40))
            pct = self.font_md.render(f"{round(value * 100)}%", True, (235, 240, 250))
            surf.blit(pct, (track.right - pct.get_width(), track.y - 40))

            pygame.draw.rect(surf, (40, 46, 60), track, border_radius=9)
            fill_w = int(track.w * max(0.0, min(1.0, value)))
            if fill_w > 0:
                pygame.draw.rect(surf, (195, 48, 60), (track.x, track.y, fill_w, track.h), border_radius=9)
            pygame.draw.rect(surf, (70, 78, 98), track, 1, border_radius=9)
            knob_x = track.x + int(track.w * max(0.0, min(1.0, value)))
            pygame.draw.circle(surf, (235, 240, 250), (knob_x, track.centery), 13)
            pygame.draw.circle(surf, gold if is_active else (150, 160, 182), (knob_x, track.centery), 13, 3)

        hint = self.font_xs.render(
            "Влево/вправо — шаг 5%   |   Вверх/вниз — выбор ползунка   |   ЛКМ по шкале — задать громкость",
            True,
            (150, 165, 190),
        )
        hint_rect = self.settings_hint_rect()
        surf.blit(hint, (hint_rect.centerx - hint.get_width() // 2, hint_rect.y))

        toggle = self.settings_toggle_rect()
        t_active = active == 2
        t_bg = (46, 40, 22) if t_active else (24, 28, 38)
        pygame.draw.rect(surf, t_bg, toggle, border_radius=8)
        pygame.draw.rect(surf, gold if t_active else (70, 78, 98), toggle, 2, border_radius=8)
        state_txt = "ВКЛЮЧЕНО" if all_weapons_open else "ВЫКЛЮЧЕНО"
        state_col = (120, 230, 140) if all_weapons_open else (200, 120, 120)
        label = self.font_sm.render("Всё оружие открыто (без прохождения уровней):", True, (235, 240, 250))
        state = self.font_sm.render(state_txt, True, state_col)
        surf.blit(label, (toggle.x + 14, toggle.centery - label.get_height() // 2))
        surf.blit(state, (toggle.right - state.get_width() - 14, toggle.centery - state.get_height() // 2))

        shake_rect = self.settings_shake_rect()
        s_active = active == 3
        s_bg = (46, 40, 22) if s_active else (24, 28, 38)
        pygame.draw.rect(surf, s_bg, shake_rect, border_radius=8)
        pygame.draw.rect(surf, gold if s_active else (70, 78, 98), shake_rect, 2, border_radius=8)
        sh_txt = "ВКЛЮЧЕНА" if screen_shake else "ВЫКЛЮЧЕНА"
        sh_col = (120, 230, 140) if screen_shake else (200, 120, 120)
        sh_label = self.font_sm.render("Тряска экрана (удары и взрывы; HUD не дрожит):", True, (235, 240, 250))
        sh_state = self.font_sm.render(sh_txt, True, sh_col)
        surf.blit(sh_label, (shake_rect.x + 14, shake_rect.centery - sh_label.get_height() // 2))
        surf.blit(sh_state, (shake_rect.right - sh_state.get_width() - 14, shake_rect.centery - sh_state.get_height() // 2))

        disp_rect = self.settings_display_rect()
        d_active = active == 4
        d_bg = (46, 40, 22) if d_active else (24, 28, 38)
        pygame.draw.rect(surf, d_bg, disp_rect, border_radius=8)
        pygame.draw.rect(surf, gold if d_active else (70, 78, 98), disp_rect, 2, border_radius=8)
        d_txt = MODE_NAMES.get(display_mode, MODE_NAMES[0]).upper()
        d_label = self.font_sm.render("Режим экрана (Alt+Enter, F11):", True, (235, 240, 250))
        d_state = self.font_sm.render(d_txt, True, (120, 200, 255))
        surf.blit(d_label, (disp_rect.x + 14, disp_rect.centery - d_label.get_height() // 2))
        surf.blit(d_state, (disp_rect.right - d_state.get_width() - 14, disp_rect.centery - d_state.get_height() // 2))

        self.settings_back_rect.center = (self.w // 2, self.h - 60)
        self._draw_button(surf, self.settings_back_rect, "НАЗАД [Esc]", mouse_pos, (55, 62, 78))

    def _wrap_px(self, font, text: str, max_w: int, max_lines: int | None = None) -> List[str]:
        """Перенос по пробелам той же логикой, что _draw_wrapped_text, но возвращает строки (для раскладки)."""
        lines: List[str] = []
        line = ""
        for w in text.split(" "):
            test = (line + " " + w).strip()
            if font.size(test)[0] <= max_w:
                line = test
            else:
                lines.append(line)
                line = w
        if line:
            lines.append(line)
        return lines if max_lines is None else lines[:max_lines]


    def draw_upgrade_screen(
        self,
        surf: pygame.Surface,
        choices: List[object],
        player: Player,
        icons: Dict[str, pygame.Surface],
        mouse_pos: Tuple[int, int],
        rerolls_left: int = 0,
        reroll_enabled: bool = False,
        banish_left: int = 0,
    ) -> None:
        """Экран выбора одного из 3 улучшений при левел-апе.

        R — переброс (rerolls_left, reroll_enabled); X — исключить карточку под курсором (banish_left);
        Tab — пропустить выбор. Исключённая карточка перечёркнута и не выбирается."""
        # W2.9 часть 2: экран по концепту 3 (кристалл) + заимствования из концепта 1; шрифт ui2 (upgrade_screen_c3)
        self.upgrade_rects = UC3.draw_screen(
            surf, self.w, self.h, player.level, choices, player, icons, mouse_pos,
            rerolls_left, reroll_enabled, banish_left,
        )

    def draw_monster_banner(self, surf: pygame.Surface, name: str, danger: str, time_left: float) -> None:
        """Презентация нового вида (шаг 30 V): «ВИД: ИМЯ» и строка «опасен», под баннером синергии.
        Гаснет за последние 0.4 с, как баннер синергии."""
        alpha = int(255 * min(1.0, max(0.0, time_left) / 0.4))
        title, sub = _banner_surfaces("НОВЫЙ ВИД: ", name, danger, HT.ACCENT_LT, HT.TEXT)
        w = max(title.get_width(), sub.get_width()) + 40
        h = title.get_height() + sub.get_height() + BANNER_PAD
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        panel.fill((30, 18, 12, 205))
        pygame.draw.rect(panel, (230, 140, 70), panel.get_rect(), 2, border_radius=8)
        panel.blit(title, (w // 2 - title.get_width() // 2, 6))
        panel.blit(sub, (w // 2 - sub.get_width() // 2, 6 + title.get_height() + 2))
        panel.set_alpha(alpha)
        surf.blit(panel, (self.w // 2 - w // 2, 150))

    def draw_synergy_banner(self, surf: pygame.Surface, name: str, effect: str, time_left: float) -> None:
        """Баннер «СИНЕРГИЯ: …» вверху по центру, 2 с, не перекрывает игровую зону. Гаснет за последние 0.4 с."""
        alpha = int(255 * min(1.0, max(0.0, time_left) / 0.4))
        title, sub = _banner_surfaces("СИНЕРГИЯ: ", name, effect, HT.GOLD_LT, HT.TEXT)
        w = max(title.get_width(), sub.get_width()) + 40
        h = title.get_height() + sub.get_height() + BANNER_PAD
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        panel.fill((20, 14, 30, 200))
        pygame.draw.rect(panel, (170, 110, 220), panel.get_rect(), 2, border_radius=8)
        panel.blit(title, (w // 2 - title.get_width() // 2, 6))
        panel.blit(sub, (w // 2 - sub.get_width() // 2, 6 + title.get_height() + 2))
        panel.set_alpha(alpha)
        surf.blit(panel, (self.w // 2 - w // 2, 92))

    def draw_level_clear(self, surf: pygame.Surface, level_name: str, player: Player, mouse_pos: Tuple[int, int]) -> None:
        """Короткий экран результата после прохождения уровня."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((12, 16, 24, 200))
        surf.blit(overlay, (0, 0))

        t1 = self.font_lg.render("УРОВЕНЬ ПРОЙДЕН!", True, (110, 240, 155))
        t2 = self.font_md.render(level_name, True, (235, 240, 250))
        t3 = self.font_sm.render(
            f"Счёт: {player.score}   |   Убито монстров: {player.kills}   |   Уровень героя: {player.level}",
            True,
            (200, 215, 230),
        )
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, 175))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, 240))
        surf.blit(t3, (self.w // 2 - t3.get_width() // 2, 290))

        self.next_level_rect.center = (self.w // 2, 385)
        self._draw_button(surf, self.next_level_rect, "СЛЕДУЮЩИЙ УРОВЕНЬ", mouse_pos, (48, 155, 95))

    def draw_game_over(
        self, surf: pygame.Surface, player: Player, level_num: int, victory: bool,
        mouse_pos: Tuple[int, int], entries=None, run: Optional[Dict[str, object]] = None,
        hint: Optional[Dict[str, str]] = None, record: Optional[int] = None,
    ) -> None:
        """Экран итогов забега (шаг 27 C; порт на ui2, шаг 30.3 п.3d): смерть или победа.

        Текст — шрифт ui2 (HT.render), плашки и кнопки — из пакета (HT.plate, HT.button), все тона — из палитры
        пакета (PALETTE). Читает словарь телеметрии забега run (RunTelemetry.to_dict(), тот же, что сохраняется в
        progress.json). Слева — сводка и урон по источникам, справа — топ-5 и убийства по типам; внизу кнопки и версия.
        Состав информации и логика не менялись.
        """
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((*_rgb(HT.PALETTE["P00"]), 255 if victory else 215))  # тон сцены P00; победа — непрозрачно: HUD не просвечивает (п.27)
        surf.blit(overlay, (0, 0))
        run = run or {}

        # заголовок стоит на оверлее (не на плашке): DANGER P11 даёт 3.7:1 к P00, на плашке M08 — 2.1:1
        title_text = "ПОБЕДА!" if victory else "ВЫ ПОГИБЛИ"
        title_col = HT.ACCENT if victory else HT.DANGER
        t1 = HT.render(title_text, "xl", title_col)
        sub = "Владыка повержен — арена зачищена!" if victory else f"Вы пали на уровне {level_num}"
        t2 = HT.render(sub, "md", HT.HEAD)
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, 18))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, 84))

        # подсказка по данным забега (шаг 29 D): одна строка, клик ведёт на карточку врага в Кодексе
        self.hint_rect = pygame.Rect(0, 0, 0, 0)
        if hint:
            line = f"{hint['text']}   — открыть в Кодексе"  # без «→»: в шрифте нет глифа (шаг 29 D)
            ht = HT.render(line, "xs", HT.ACCENT_LT)
            hx, hy = self.w // 2 - ht.get_width() // 2, 120
            self.hint_rect = pygame.Rect(hx - 8, hy - 4, ht.get_width() + 16, ht.get_height() + 8)
            if self.hint_rect.collidepoint(mouse_pos):
                pygame.draw.rect(surf, _rgb(HT.PALETTE["M08"]), self.hint_rect, border_radius=6)
            surf.blit(ht, (hx, hy))

        # --- левая панель: сводка ---
        left = pygame.Rect(40, 140, 600, 500)  # шире (600): колонка «носил/стрелял» не налезает на названия (п.27)
        self._plate(surf, left)
        x0, x1 = left.x + 18, left.right - 18
        surf.blit(HT.render("ИТОГИ ЗАБЕГА", "md", HT.ACCENT_LT), (x0, left.y + 10))
        run_time = float(run.get("run_time", 0.0) or 0.0)
        surf.blit(HT.render(f"Уровень: {level_num}   Время: {_fmt_mmss(run_time)}", "xs", HT.TEXT), (x0, left.y + 48))
        if record is not None:  # рекорд счёта (progress.json best_score), справа в той же строке (п.6, решение автора)
            rec = HT.render(f"Рекорд: {record}", "xs", HT.TEXT)
            surf.blit(rec, (x1 - rec.get_width(), left.y + 48))
        surf.blit(HT.render(
            f"Счёт: {player.score}   Убито: {player.kills}   Уровень героя: {player.level}",
            "xs", HT.TEXT), (x0, left.y + 72))

        death = run.get("death")
        if victory or not death:
            line, col = ("Смертей в забеге не было", HT.INFO) if not death else ("", HT.TEXT)
        else:
            killer = death.get("killer") or ""
            spec = MONSTER_SPECS.get(killer)
            who = spec.name if spec is not None else (killer or str(death.get("source", "неизвестно")))
            t_death = f"{float(death.get('time', 0.0)):.1f}".replace(".", ",")  # запятая, как в HUD («17,4»)
            line = f"Погиб: {who} ({death.get('source', 'неизвестно')}), ур. {death.get('level', level_num)}, {t_death} с"
            col = HT.ACCENT_LT  # красный P11 к плашке 2.1:1 — мелкий текст не проходит; светлый край акцента M03 — 4.7:1 (≥4.5)
        if line:
            surf.blit(HT.render(line, "xs", col), (x0, left.y + 96))
        cur = WEAPONS.get(death.get("weapon")) if death and not victory else None
        if cur is not None:
            surf.blit(HT.render(f"В руках в момент смерти: {cur.name}", "xs", HT.TEXT), (x0, left.y + 118))

        # урон по источникам: доли от суммы
        dmg = run.get("damage", {}) or {}
        surf.blit(HT.render("УРОН ПО ИСТОЧНИКАМ", "xs", HT.ACCENT_LT), (x0, left.y + 144))
        total = sum(float(dmg.get(g, 0.0)) for g in DAMAGE_GROUP_ORDER) or 1.0
        for i, g in enumerate(DAMAGE_GROUP_ORDER):
            v = float(dmg.get(g, 0.0))
            y = left.y + 166 + i * 24
            surf.blit(HT.render(GROUP_LABEL_RU[g], "xs", HT.TEXT), (x0, y + 2))
            bx, bw = x0 + 120, 256  # подпись «расходник» шире прежних 96 px: полоса сдвинута; значение справа с зазором 18 px
            pygame.draw.rect(surf, _rgb(HT.PALETTE["P01"]), (bx, y + 4, bw, 10), border_radius=3)
            frac = v / total
            if frac > 0.0:
                pygame.draw.rect(surf, _rgb(DAMAGE_GROUP_TONE[g]), (bx, y + 4, max(3, int(bw * frac)), 10), border_radius=3)
            vt = HT.render(f"{int(round(v))}  ({int(round(100 * frac))}%)", "xs", HT.HEAD)
            surf.blit(vt, (x1 - vt.get_width(), y + 2))

        # носил / стрелял по каждому оружию
        carry = run.get("carry_time", {}) or {}
        fire = run.get("fire_time", {}) or {}
        surf.blit(HT.render("НОСИЛ / СТРЕЛЯЛ", "xs", HT.ACCENT_LT), (x0, left.y + 294))
        order = sorted(carry.keys(), key=lambda w: -float(carry[w]))[:6]
        if not order:
            surf.blit(HT.render("оружие не использовалось", "xs", HT.TEXT), (x0, left.y + 316))
        # колонки: названия слева; «носил» — после самого длинного названия; «стрелял» — прижат к правому краю (п.27)
        names = {wid: (WEAPONS[wid].name if WEAPONS.get(wid) is not None else wid) for wid in order}
        name_col = max((HT.measure(n, "xs") for n in names.values()), default=0) + 16
        for i, wid in enumerate(order):
            y = left.y + 316 + i * 22
            surf.blit(HT.render(names[wid], "xs", HT.HEAD), (x0, y))
            carry_t = HT.render(f"носил {_fmt_mmss(float(carry[wid]))}", "xs", HT.TEXT)
            fire_t = HT.render(f"стрелял {_fmt_mmss(float(fire.get(wid, 0.0)))}", "xs", HT.TEXT)
            surf.blit(carry_t, (x0 + name_col, y))
            surf.blit(fire_t, (x1 - fire_t.get_width(), y))

        if not victory:  # версия на окне победы убрана (п.27); на главном экране она есть (шаг 26а)
            ver = HT.render(f"версия {VERSION}", "xs", HT.TEXT)
            surf.blit(ver, (x1 - ver.get_width(), left.bottom - 22))

        # --- правая колонка: топ-5 и убийства (ширина 400: строки «герой ур.N • лв.N» и подпись щитоносцев не режутся) ---
        rx, rw = self.w - 40 - 400, 400
        if entries:
            panel = pygame.Rect(rx, 140, rw, 250)
            self._plate(surf, panel)
            head5 = HT.render("ТОП-5 ЗАБЕГОВ", "md", HT.ACCENT_LT)
            surf.blit(head5, (panel.centerx - head5.get_width() // 2, panel.y + 12))
            for i, e in enumerate(entries[:5]):
                y = panel.y + 56 + i * 36
                is_current = e.score == player.score and e.kills == player.kills
                col = HT.ACCENT_LT if is_current else HT.HEAD
                surf.blit(HT.render(f"{i + 1}.", "xs", col), (panel.x + 16, y))
                surf.blit(HT.render(str(e.score), "xs", col), (panel.x + 55, y))
                info = HT.render(f"герой ур.{e.hero_level} • лв.{e.reached_level}", "xs", HT.TEXT)
                surf.blit(info, (panel.x + 134, y))

        kills_top = 402 if entries else 140  # без топ-5 блок убийств поднимается, без дыры справа
        kills_panel = pygame.Rect(rx, kills_top, rw, 238 if entries else 500)
        self._plate(surf, kills_panel)
        surf.blit(HT.render("УБИЙСТВА ПО ТИПАМ", "xs", HT.ACCENT_LT), (kills_panel.x + 16, kills_panel.y + 12))
        kills = run.get("kills", {}) or {}
        ranked = sorted(kills.items(), key=lambda kv: (-int(kv[1]), kv[0]))[:7]
        if not ranked:
            surf.blit(HT.render("убийств нет", "xs", HT.TEXT), (kills_panel.x + 16, kills_panel.y + 40))
        for i, (mtype, cnt) in enumerate(ranked):
            spec = MONSTER_SPECS.get(mtype)
            name = spec.name if spec is not None else "Неизвестный вид"  # без сырых ключей в итогах (шаг 30, часть 2)
            y = kills_panel.y + 36 + i * 22
            surf.blit(HT.render(name, "xs", HT.HEAD), (kills_panel.x + 16, y))
            ct = HT.render(str(cnt), "xs", HT.ACCENT_LT)
            surf.blit(ct, (kills_panel.right - 16 - ct.get_width(), y))
        shield_kills = int(run.get("shield_homing_kills", 0) or 0)
        surf.blit(HT.render(f"щитоносцы, сбитые наводкой: {shield_kills}", "xs", HT.TEXT),
                  (kills_panel.x + 16, kills_panel.bottom - 24))

        # --- кнопки: скин пакета ui2 ---
        self.restart_rect.center = (self.w // 2 - 160, 676)
        self._draw_ui2_button(surf, self.restart_rect, "ЗАНОВО", mouse_pos, primary=True)
        self.gameover_menu_rect.center = (self.w // 2 + 160, 676)
        self._draw_ui2_button(surf, self.gameover_menu_rect, "В МЕНЮ", mouse_pos, primary=False)

    @staticmethod
    def _plate(surf: pygame.Surface, rect: pygame.Rect) -> None:
        """Панель экрана итогов: плашка пакета ui2 (скин title, основа M08)."""
        surf.blit(HT.plate(rect.w, rect.h, "title"), rect.topleft)

    @staticmethod
    def _draw_ui2_button(surf: pygame.Surface, rect: pygame.Rect, label: str, mouse_pos: Tuple[int, int],
                         primary: bool = False) -> None:
        """Кнопка из пакета ui2 (HT.button). «primary» — основное действие (всегда); остальные — при наведении."""
        state = "primary" if primary or rect.collidepoint(mouse_pos) else "normal"
        surf.blit(HT.button(rect.w, rect.h, label, state, HT.scale_of("md")), rect.topleft)

    def draw_shop_screen(self, surf, player, shop_state, mouse_pos) -> None:
        """
        Магазин улучшений между уровнями: окно с рамкой (shop_frame, 9-slice) и фоном (shop_panel),
        карточки 210x132 в той же рамке. Клик по карточке — покупка (main.py читает shop_rects).
        Купленные ранги помечены галочкой, максимальный ранг — зелёным тоном.
        """
        surf.fill((16, 19, 27))

        title = self.font_md.render("МАГАЗИН УЛУЧШЕНИЙ", True, (255, 215, 90))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 14))
        sub = self.font_xs.render("Покупки действуют до конца забега", True, (170, 180, 200))
        surf.blit(sub, (self.w // 2 - sub.get_width() // 2, 48))

        cols = SHOP_COLS
        rows = (len(SHOP_POOL) + cols - 1) // cols
        grid_w = cols * SHOP_CARD_W + (cols - 1) * SHOP_GAP_X
        grid_h = rows * SHOP_CARD_H + (rows - 1) * SHOP_GAP_Y
        win = pygame.Rect(0, 0, grid_w + 2 * SHOP_WIN_PAD_X, grid_h + 2 * SHOP_WIN_PAD_Y)
        win.centerx = self.w // 2
        area_top = 76
        area_bottom = self.h - SHOP_FOOTER_H
        win.y = area_top + max(0, (area_bottom - area_top - win.h) // 2)
        win_img = _shop_window(win.size)
        if win_img is not None:
            surf.blit(win_img, win.topleft)
        else:
            pygame.draw.rect(surf, (24, 28, 40), win, border_radius=10)
            pygame.draw.rect(surf, (60, 68, 86), win, 2, border_radius=10)

        x0 = win.x + SHOP_WIN_PAD_X
        y0 = win.y + SHOP_WIN_PAD_Y
        self.shop_rects = []
        for idx, item in enumerate(SHOP_POOL):
            col, row = idx % cols, idx // cols
            rect = pygame.Rect(
                x0 + col * (SHOP_CARD_W + SHOP_GAP_X),
                y0 + row * (SHOP_CARD_H + SHOP_GAP_Y),
                SHOP_CARD_W,
                SHOP_CARD_H,
            )
            self.shop_rects.append(rect)
            self._draw_shop_card(surf, player, shop_state, item, rect, mouse_pos)

        # Нижняя полоса в стиле дерева умений: монеты слева, подсказка справа, кнопка по центру
        strip = pygame.Rect(0, self.h - SHOP_FOOTER_H, self.w, SHOP_FOOTER_H)
        pygame.draw.rect(surf, (22, 26, 36), strip)
        pygame.draw.line(surf, (60, 68, 86), (0, strip.y), (self.w, strip.y), 2)
        coins = self.font_md.render(f"Монеты: {player.coins}", True, (255, 210, 80))
        surf.blit(coins, (24, strip.centery - coins.get_height() // 2))
        hint = self.font_xs.render("ЛКМ по карточке — купить следующий ранг", True, (170, 180, 200))
        surf.blit(hint, (self.w - 24 - hint.get_width(), strip.centery - hint.get_height() // 2))

        # Что даёт следующая покупка: строка над футером для карточки под курсором
        for idx, item in enumerate(SHOP_POOL):
            rect = self.shop_rects[idx]
            if not rect.collidepoint(mouse_pos):
                continue
            rank = player.shop_rank(item.uid)
            locked = item.requires is not None and player.shop_rank(item.requires) <= 0
            if locked:
                break
            line = rankfx.shop_next_rank(item.uid, rank, item.max_rank)
            t = render_text(self.font_xs, line, (130, 230, 255))  # N3: стрелки маской ui2
            if t.get_width() > self.w - 48:
                break
            bg = pygame.Surface((t.get_width() + 20, t.get_height() + 6), pygame.SRCALPHA)
            bg.fill((10, 12, 20, 210))
            bx = self.w // 2 - bg.get_width() // 2
            by = strip.y - bg.get_height() - 6
            surf.blit(bg, (bx, by))
            surf.blit(t, (bx + 10, by + 3))
            break

        self.next_level_rect.center = (self.w // 2, self.h - 44)
        self._draw_button(surf, self.next_level_rect, "СЛЕДУЮЩИЙ УРОВЕНЬ [Enter]", mouse_pos, (48, 155, 95))

    def _draw_shop_card(self, surf, player, shop_state, item, rect: pygame.Rect, mouse_pos) -> None:
        """Карточка магазина из кэшированного слоя: перерисовка только при смене ранга, цены, состояния или наведения."""
        rank = player.shop_rank(item.uid)
        locked = item.requires is not None and player.shop_rank(item.requires) <= 0
        maxed = rank >= item.max_rank
        price = shop_state.price_of(item.uid)
        afford = player.coins >= price
        hovered = rect.collidepoint(mouse_pos) and not locked and not maxed
        if locked:
            state = "locked"
        elif maxed:
            state = "maxed"
        elif afford:
            state = "afford"
        else:
            state = "poor"
        key = ("shop_card_layer", item.uid, rect.size, rank, locked, maxed, price, afford, hovered, state)
        layer = _UI_CACHE.get(key)
        if layer is None:
            layer = pygame.Surface(rect.size, pygame.SRCALPHA)
            self._paint_shop_card(
                layer, pygame.Rect(0, 0, rect.w, rect.h), item, rank, locked, maxed, price, afford, hovered, state
            )
            if len(_UI_CACHE) > 400:  # грубый потолок: слои пересоздаются при необходимости
                _UI_CACHE.clear()
            _UI_CACHE[key] = layer
        surf.blit(layer, rect.topleft)

    def _paint_shop_card(self, surf, rect: pygame.Rect, item, rank, locked, maxed, price, afford, hovered, state) -> None:
        """Одна карточка магазина в локальных координатах rect: фон, рамка, название, описание, цена или статус."""
        card = _shop_card(rect.size, state, hovered)
        if card is not None:
            surf.blit(card, rect.topleft)
        else:
            fallback_bg = {"locked": (22, 20, 26), "maxed": (30, 46, 34)}.get(state, (32, 38, 52))
            pygame.draw.rect(surf, fallback_bg, rect, border_radius=10)
            fallback_border = {"maxed": (140, 220, 120), "afford": (255, 210, 80)}.get(state, (70, 76, 94))
            pygame.draw.rect(surf, fallback_border, rect, 2, border_radius=10)

        pad = SHOP_CARD_PAD
        name_col = (120, 120, 130) if locked else (240, 240, 245)
        name_room = rect.w - 2 * pad - (26 if rank > 0 else 0)
        name_font = self.font_sm if self.font_sm.size(item.name)[0] <= name_room else self.font_xs
        surf.blit(name_font.render(item.name, True, name_col), (rect.x + pad, rect.y + 9))
        if rank > 0 and not item.consumable:
            self._draw_owned_badge(surf, (rect.right - 18, rect.y + 18))
        pygame.draw.line(
            surf, (50, 52, 60) if locked else (74, 84, 106),
            (rect.x + pad, rect.y + 34), (rect.right - pad, rect.y + 34),
        )

        # D (W2.9 часть 2): слот иконки 64 px в левой колонке карточки (иконка пака ИИ3, nearest);
        # описание и «Требуется» — в правой колонке рядом с иконкой
        icon = codex_icons.ai3_icon(item.uid, codex_icons.ICON_SIZE)
        if locked:
            icon = icon.copy()
            icon.set_alpha(90)
        surf.blit(icon, (rect.x + pad, rect.y + 42))
        text_x = rect.x + pad + codex_icons.ICON_SIZE + 8
        text_w = rect.w - 2 * pad - codex_icons.ICON_SIZE - 8
        self._draw_wrapped_text(
            surf, item.description, text_x, rect.y + 42, text_w,
            (110, 110, 120) if locked else (200, 210, 225),
            font=self.font_xs, line_h=15, max_lines=4 if not locked else 3,
        )

        bottom = rect.bottom - 26  # верх нижней строки
        if locked:
            req_name = SHOP_MAP[item.requires].name
            self._draw_wrapped_text(
                surf, f"Требуется: {req_name}", text_x, rect.y + 42 + 3 * 15 + 2, text_w,
                (235, 130, 90), font=self.font_xs, line_h=13, max_lines=2,
            )
        elif maxed:
            t = self.font_xs.render("МАКС. РАНГ", True, (140, 235, 150))
            surf.blit(t, (rect.x + pad, bottom))
        else:
            self._draw_coin(surf, (rect.x + pad + 7, bottom + 9), 7)
            price_col = (255, 210, 80) if afford else (235, 90, 90)
            surf.blit(self.font_sm.render(str(price), True, price_col), (rect.x + pad + 18, bottom - 2))

        if not locked:
            label = f"куплено {rank}" if item.consumable else f"ранг {rank}/{item.max_rank}"
            rank_t = self.font_sm.render(label, True, (170, 180, 200))  # sm: в 13 px слеш пропадает на тусклом фоне
            surf.blit(rank_t, (rect.right - pad - rank_t.get_width(), bottom + 2))

    def _draw_owned_badge(self, surf, center: Tuple[int, int]) -> None:
        """Галочка в углу карточки: улучшение куплено хотя бы на один ранг."""
        pygame.draw.circle(surf, (38, 112, 64), center, 9)
        pygame.draw.circle(surf, (150, 240, 170), center, 9, 1)
        pts = [(center[0] - 4, center[1]), (center[0] - 1, center[1] + 3), (center[0] + 4, center[1] - 3)]
        pygame.draw.lines(surf, (230, 255, 236), False, pts, 2)

    def _draw_coin(self, surf, center: Tuple[int, int], r: int) -> None:
        """Монета-значок перед ценой."""
        pygame.draw.circle(surf, (120, 84, 20), center, r + 1)
        pygame.draw.circle(surf, (255, 210, 80), center, r)
        pygame.draw.circle(surf, (255, 240, 180), (center[0] - r // 3, center[1] - r // 3), max(1, r // 3))

    def draw_name_entry(self, surf, name: str, record, mouse_pos) -> None:
        """Экран ввода имени для попавшего в топ забега. Рисуется поверх замершей сцены."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((14, 10, 14, 215))
        surf.blit(overlay, (0, 0))

        t1 = self.font_xl.render("НОВЫЙ РЕКОРД!", True, (255, 215, 80))
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, 165))
        t2 = self.font_md.render("Введите имя для таблицы рекордов", True, (230, 230, 240))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, 245))
        t3 = self.font_sm.render(
            f"Счёт: {record.get('score', 0)}   |   Убито: {record.get('kills', 0)}   |   "
            f"Уровень героя: {record.get('hero_level', 1)}",
            True,
            (195, 205, 220),
        )
        surf.blit(t3, (self.w // 2 - t3.get_width() // 2, 295))

        box = pygame.Rect(0, 0, 560, 64)
        box.center = (self.w // 2, 380)
        pygame.draw.rect(surf, (24, 28, 40), box, border_radius=10)
        pygame.draw.rect(surf, (235, 170, 90), box, 2, border_radius=10)
        txt = self.font_lg.render(name, True, (250, 250, 255))
        text_x = box.x + 18
        surf.blit(txt, (text_x, box.centery - txt.get_height() // 2))
        # мигающий курсор: полсекунды виден, полсекунды скрыт
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            cx = text_x + txt.get_width() + 4
            pygame.draw.rect(surf, (255, 215, 80), (cx, box.y + 12, 3, box.h - 24))

        counter = self.font_xs.render(f"{len(name)} / {MAX_NAME_LEN}", True, (150, 160, 185))
        surf.blit(counter, (box.right - counter.get_width(), box.bottom + 6))

        hint = self.font_sm.render(
            "Enter — сохранить   •   Backspace — стереть   •   Esc — без имени", True, (190, 200, 220)
        )
        surf.blit(hint, (self.w // 2 - hint.get_width() // 2, 470))
        rules = self.font_xs.render(
            f"До {MAX_NAME_LEN} символов: русские и латинские буквы, цифры, пробел", True, (150, 160, 185)
        )
        surf.blit(rules, (self.w // 2 - rules.get_width() // 2, 500))

    def _poll_click(self, key: str) -> bool:
        """Фронт нажатия ЛКМ без pygame.event: True только в кадре, где кнопка нажата впервые."""
        pressed = bool(pygame.mouse.get_pressed(num_buttons=3)[0])
        now = pygame.time.get_ticks()
        prev = self._click_state.get(key)
        self._click_state[key] = (pressed, now)
        if prev is None or now - prev[1] > 200:
            # Первый кадр после входа на экран: запоминаем состояние кнопки, клик не засчитываем
            return False
        return pressed and not prev[0]

    def _poll_release(self, key: str) -> bool:
        """
        Клик = отпускание ЛКМ после нажатия, начатого уже на этом экране.
        True только в кадре отпускания. Так клик, который меняет состояние в main
        (выбор уровня), заканчивается до того, как кнопка перестанет быть нажатой,
        и не доходит до стрельбы в первом кадре арены.
        Кнопка, уже зажатая при входе на экран (клик по меню), не засчитывается.
        """
        pressed = bool(pygame.mouse.get_pressed(num_buttons=3)[0])
        now = pygame.time.get_ticks()
        prev = self._release_state.get(key)
        if prev is None or now - prev[2] > 200:
            # Первый кадр после входа на экран: состояние кнопки запоминаем, нажатие не армируем
            was_pressed, armed = pressed, False
        else:
            was_pressed, armed = prev[0], prev[1]
        if pressed and not was_pressed:
            armed = True
        clicked = (not pressed) and was_pressed and armed
        if clicked:
            armed = False
        self._release_state[key] = (pressed, armed, now)
        return clicked

    # ------------------------------------------------------------------
    # Дерево умений (ход 36, вид ИИ2; заимствования ИИ1 — пунктир, зум, панорама; ИИ3 — requires).
    # Покупка — только skilltree.try_buy по клику на узел; здесь её нет.
    # ------------------------------------------------------------------
    def skill_view_reset(self) -> None:
        """Вход на экран дерева: зум 1.0, дерево по центру области."""
        self._skill_zoom = 1.0
        self._skill_pan = [0.0, 0.0]
        self._skill_drag = None
        self._skill_btn_prev = False

    def _skill_panel_rect(self) -> pygame.Rect:
        """Панель узла: правый край с отступом 22 px (1280×720 → x 918, как раньше)."""
        return pygame.Rect(self.w - SKILL_PANEL.w - 22, SKILL_PANEL.y, SKILL_PANEL.w, self.h - 80 - 10 - SKILL_PANEL.y)

    def _skill_view_rect(self) -> pygame.Rect:
        """Область дерева: слева от панели, между заголовком и полосой футера."""
        panel = self._skill_panel_rect()
        return pygame.Rect(0, SKILL_VIEW_TOP, panel.x - 16, self.h - 80 - 8 - SKILL_VIEW_TOP)

    def _skill_local_center(self, node: skilltree.SkillNode) -> Tuple[int, int]:
        """Центр узла в слое дерева (зум 1.0): та же сетка, центр — середина области."""
        view = self._skill_view_rect()
        return (view.w // 2 + node.x * SKILL_CELL_X, view.h // 2 + node.y * SKILL_CELL_Y)

    def _skill_center(self, node: skilltree.SkillNode) -> Tuple[int, int]:
        """Центр узла на экране с учётом зума и сдвига (клик и тесты — по нему)."""
        lx, ly = self._skill_local_center(node)
        view = self._skill_view_rect()
        z = self._skill_zoom
        return (round(view.x + self._skill_pan[0] + lx * z), round(view.y + self._skill_pan[1] + ly * z))

    def _skill_node_size(self, uid: str) -> Tuple[int, int]:
        return (SKILL_CORE_D, SKILL_CORE_D) if uid == skilltree.ROOT_UID else (SKILL_NODE_W, SKILL_NODE_H)

    def _skill_build_rects(self) -> None:
        """Прямоугольники узлов: локальные (рисуются в слое) и экранные (нажатия)."""
        z = self._skill_zoom
        self._skill_local_rects = {}
        self.skill_node_rects = {}
        for node in skilltree.SKILL_NODES:
            w, h = self._skill_node_size(node.uid)
            local = pygame.Rect(0, 0, w, h)
            local.center = self._skill_local_center(node)
            self._skill_local_rects[node.uid] = local
            screen = pygame.Rect(0, 0, round(w * z), round(h * z))
            screen.center = self._skill_center(node)
            self.skill_node_rects[node.uid] = screen

    def _skill_clamp_pan(self) -> None:
        view = self._skill_view_rect()
        z = self._skill_zoom
        self._skill_pan = [
            skilltree_view.clamp_axis(self._skill_pan[0], view.w, view.w * z),
            skilltree_view.clamp_axis(self._skill_pan[1], view.h, view.h * z),
        ]

    def skill_zoom_at(self, pos: Tuple[int, int], wheel: int) -> bool:
        """Колесо над областью дерева: зум к курсору (как в ai1). wheel > 0 — ближе. True, если вид изменился."""
        view = self._skill_view_rect()
        if not wheel or not view.collidepoint(pos):
            return False
        z_old = self._skill_zoom
        z_new = skilltree_view.zoom_target(z_old, wheel)
        if abs(z_new - z_old) < 1e-9:
            return False
        # точка под курсором остаётся на месте
        lx = (pos[0] - view.x - self._skill_pan[0]) / z_old
        ly = (pos[1] - view.y - self._skill_pan[1]) / z_old
        self._skill_zoom = z_new
        self._skill_pan = [pos[0] - view.x - lx * z_new, pos[1] - view.y - ly * z_new]
        self._skill_clamp_pan()
        return True

    def _skill_update_view(self, mouse: Tuple[int, int], pressed, view: pygame.Rect) -> None:
        """Панорама: ПКМ или СКМ — с любого места области; ЛКМ — с пустого места (с узла клик покупает ранг)."""
        any_now = bool(pressed[0] or pressed[1] or pressed[2])
        if self._skill_drag is None:
            if any_now and not self._skill_btn_prev and view.collidepoint(mouse):
                on_node = self._skill_node_at(mouse) is not None
                if pressed[1] or pressed[2] or (pressed[0] and not on_node):
                    self._skill_drag = {"start": mouse, "pan": list(self._skill_pan), "moved": False}
        elif not any_now:
            self._skill_drag = None
        else:
            sx, sy = self._skill_drag["start"]
            dx, dy = mouse[0] - sx, mouse[1] - sy
            if abs(dx) + abs(dy) > skilltree_view.DRAG_PX:
                self._skill_drag["moved"] = True
            if self._skill_drag["moved"]:
                px, py = self._skill_drag["pan"]
                self._skill_pan = [px + dx, py + dy]
                self._skill_clamp_pan()
        self._skill_btn_prev = any_now

    def _skill_node_at(self, pos: Tuple[int, int]) -> Optional[str]:
        if not self._skill_view_rect().collidepoint(pos):
            return None
        for uid, rect in self.skill_node_rects.items():
            if rect.collidepoint(pos):
                return uid
        return None

    def _skill_icon(self, uid: str, size: int, icons=None) -> Optional[pygame.Surface]:
        """Значок узла из иконок Кодекса (ключ — uid), уменьшенный до size; кэш по (uid, size)."""
        key = (uid, size)
        hit = self._skill_icon_cache.get(key)
        if hit is None:
            src = (icons or {}).get(uid)
            if src is None:
                return None
            hit = pygame.transform.smoothscale(src, (size, size))
            self._skill_icon_cache[key] = hit
        return hit

    def _skill_section(self, surf: pygame.Surface, title: str, x: int, y: int, w: int) -> int:
        """Подпись раздела панели с линией до правого края; возвращает y для содержимого."""
        label = FONT_SMALL.render(title, True, HT.DIM)
        surf.blit(label, (x, y))
        mid = y + label.get_height() // 2
        pygame.draw.line(surf, _rgb(HT.PALETTE["P04"]), (x + label.get_width() + 8, mid), (x + w, mid))
        return y + FONT_SMALL.get_linesize() + 6

    def _skill_dim_overlay(self) -> pygame.Surface:
        """Приглушение фона карты: тон SKILL_BG с альфой SKILL_MAP_DIM_ALPHA; кэш на размер экрана."""
        if self._skill_overlay is None or self._skill_overlay.get_size() != (self.w, self.h):
            ov = pygame.Surface((self.w, self.h))
            ov.fill(SKILL_BG)
            ov.set_alpha(SKILL_MAP_DIM_ALPHA)
            self._skill_overlay = ov
        return self._skill_overlay

    def _skill_layer_surface(self, view: pygame.Rect) -> pygame.Surface:
        if self._skill_layer is None or self._skill_layer.get_size() != view.size:
            self._skill_layer = pygame.Surface(view.size, pygame.SRCALPHA)
        return self._skill_layer

    def _draw_skill_layer(self, layer: pygame.Surface, save: "SaveManager", active_branch: str,
                          phase: float, icons=None) -> None:
        """Слой дерева (координаты области, зум 1.0): связи, узлы, точка на конце пройденного пути."""
        layer.fill((0, 0, 0, 0))  # прозрачный слой: фон карты виден между узлами
        for node in skilltree.SKILL_NODES:
            if node.parent_uid is None:
                continue
            pr = self._skill_local_rects[node.parent_uid]
            cr = self._skill_local_rects[node.uid]
            # докрутка п.9: связь идёт от рамки до рамки, а не от центра — обрывков у края нет
            a = _card_point(pr, cr.center, node.parent_uid == skilltree.ROOT_UID)
            b = _card_point(cr, pr.center, False)
            state = skilltree_view.edge_state(save, node.parent_uid, node.uid)
            tone = SKILL_BRANCH_TONE.get(node.branch, HT.TEXT)
            if state == "passed":
                pygame.draw.line(layer, _rgb(tone), a, b, 3)
            elif state == "open":
                # открытый путь — бегущий пунктир (ai1); цвет ветки — только у активной ветки
                col = tone if node.branch == active_branch else HT.PALETTE["P05"]
                _dashed_line(layer, _rgb(col), a, b, 2, ROUTE_DASH, ROUTE_GAP, phase=phase)
                if SKILL_ARROWS:
                    _arrow(layer, col, a, b)
            else:
                _dashed_line(layer, _rgb(HT.PALETTE["P04"]), a, b, 2, ROUTE_DASH, ROUTE_GAP)
        for node in skilltree.SKILL_NODES:
            self._draw_skill_node(layer, save, node, node.uid == self._skill_selected, icons)
        for uid in skilltree_view.path_ends(save):
            node = skilltree.get_node(uid)
            if node is None or node.parent_uid is None:
                continue
            rect = self._skill_local_rects[uid]
            end = _border_point(rect, self._skill_local_rects[node.parent_uid].center)
            pygame.draw.circle(layer, _rgb(SKILL_BRANCH_TONE.get(node.branch, HT.TEXT)), end, 4)

    def draw_skill_tree(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        hover_uid: Optional[str] = None,
        icons: "Dict | None" = None,
    ) -> Optional[str]:
        """
        Экран дерева умений (ход 36, вид ИИ2). Узлы — skilltree.SKILL_NODES.
        Клик по узлу покупает его следующий ранг (skilltree.try_buy) и выбирает узел. Колесо и ПКМ/ЛКМ-фон — вид.
        Возвращает uid кликнутого узла или None.
        """
        mouse = _mouse_pos()
        pressed = pygame.mouse.get_pressed(num_buttons=3)
        surf.blit(self._level_map_surface(), (0, 0))         # фон карты уровней (п.2) — тот же кроп
        surf.blit(self._skill_dim_overlay(), (0, 0))          # приглушение тоном фона экрана

        title_w = FONT_TITLE.size("ДЕРЕВО УМЕНИЙ")[0]
        plate_w = title_w + 56
        surf.blit(HT.plate(plate_w, 54, "title"), (self.w // 2 - plate_w // 2, 6))
        surf.blit(FONT_TITLE.render("ДЕРЕВО УМЕНИЙ", True, HT.HEAD), (self.w // 2 - title_w // 2, 15))

        view = self._skill_view_rect()
        self._skill_build_rects()
        self._skill_update_view(mouse, pressed, view)
        self._skill_build_rects()

        clicked: Optional[str] = None
        if self._poll_click("skill_tree"):
            clicked = self._skill_node_at(mouse)
            if clicked is not None:
                self._skill_selected = clicked
                skilltree.try_buy(save, clicked)

        hovered = hover_uid if hover_uid is not None else self._skill_node_at(mouse)
        shown = hovered or self._skill_selected or skilltree.ROOT_UID
        active = skilltree.get_node(shown).branch
        phase = route_phase(pygame.time.get_ticks() / 1000.0)

        layer = self._skill_layer_surface(view)
        self._draw_skill_layer(layer, save, active, phase, icons)
        z = self._skill_zoom
        src = layer if abs(z - 1.0) < 1e-9 else pygame.transform.scale(
            layer, (max(1, round(view.w * z)), max(1, round(view.h * z))))
        surf.set_clip(view)
        surf.blit(src, (view.x + round(self._skill_pan[0]), view.y + round(self._skill_pan[1])))
        surf.set_clip(None)

        self._draw_skill_top(surf, save)
        self._draw_skill_details(surf, save, shown, icons)
        return clicked

    def _draw_skill_top(self, surf: pygame.Surface, save: "SaveManager") -> None:
        have, total = skilltree_view.total_progress(save)
        label = FONT_SMALL.render("ИЗУЧЕНО РАНГОВ", True, HT.DIM)
        value = FONT_TEXT.render(f"{have} / {total}", True, HT.HEAD)
        right = self.w - 24
        surf.blit(label, (right - label.get_width(), 14))
        surf.blit(value, (right - value.get_width(), 14 + label.get_height() + 6))

    def _draw_skill_node(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        node: skilltree.SkillNode,
        selected: bool,
        icons=None,
    ) -> None:
        rect = self._skill_local_rects[node.uid]
        status = skilltree.node_status(save, node.uid)
        rank = skilltree.rank_of(save, node.uid)
        skin, name_col, rank_col = SKILL_NODE_STYLE[status]
        tone = SKILL_BRANCH_TONE.get(node.branch, HT.TEXT)

        if node.uid == skilltree.ROOT_UID:
            self._draw_skill_core(surf, save, node, status, rank, selected, icons)
            return

        _skill_card(surf, rect, status is skilltree.NodeStatus.LOCKED, tone, selected)
        # названия — ×2 (FONT_TEXT), до 2 строк (п.5, ход 11); строки ≤ 106 px подобраны в skilltree
        _face_wrap(surf, node.name, rect.x + 6, rect.y + 4, rect.w - 12, name_col, FONT_TEXT, gap=0, max_lines=2)
        # нижняя строка: значок, строгие ромбы прогресса (меню v3), «ранг/макс» справа
        row_cy = rect.bottom - 13
        icon = self._skill_icon(node.uid, SKILL_ICON_SMALL, icons)
        if icon is not None:
            surf.blit(icon, (rect.x + 6, row_cy - SKILL_ICON_SMALL // 2))
        pip_x = rect.x + 6 + SKILL_ICON_SMALL + 6 + SKILL_RHOMB_R
        for i in range(node.max_rank):
            _rhombus(surf, pip_x + i * SKILL_RHOMB_GAP, row_cy, i < rank, tone)
        rank_txt = FONT_SMALL.render(f"{rank}/{node.max_rank}", True, rank_col)
        surf.blit(rank_txt, (rect.right - rank_txt.get_width() - 6, row_cy - rank_txt.get_height() // 2))

    def _draw_skill_core(self, surf, save, node, status, rank, selected, icons=None) -> None:
        """Ядро — восьмиугольник (ИИ2). Цвет контура — по статусу; значок и ромбы внутри."""
        rect = self._skill_local_rects[node.uid]
        cx, cy = rect.center
        r = SKILL_CORE_D // 2 - 2
        locked = status is skilltree.NodeStatus.LOCKED
        edge = HT.PALETTE["P04"] if locked else SKILL_BRANCH_TONE["core"]
        name_col = SKILL_NODE_STYLE[status][1]
        pygame.draw.polygon(surf, _rgb(HT.PALETTE["P00"]), _octagon_pts(cx + SKILL_SHADOW, cy + SKILL_SHADOW, r))
        pts = _octagon_pts(cx, cy, r)
        pygame.draw.polygon(surf, _rgb(HT.PALETTE["P00"] if locked else HT.PALETTE["P02"]), pts)
        pygame.draw.polygon(surf, _rgb(edge), pts, 1)
        if selected:
            pygame.draw.polygon(surf, _rgb(HT.HEAD), _octagon_pts(cx, cy, r + SKILL_SELECT_RING), 1)
        icon = self._skill_icon(node.uid, SKILL_ICON_CORE, icons)
        if icon is not None:
            surf.blit(icon, (cx - SKILL_ICON_CORE // 2, cy - 30))
        name = FONT_SMALL.render(node.name, True, name_col)
        surf.blit(name, (cx - name.get_width() // 2, cy + 9))
        pip_x0 = cx - (node.max_rank - 1) * SKILL_RHOMB_GAP // 2
        for i in range(node.max_rank):
            _rhombus(surf, pip_x0 + i * SKILL_RHOMB_GAP, cy + 26, i < rank, SKILL_BRANCH_TONE["core"])

    def _draw_skill_details(self, surf: pygame.Surface, save: "SaveManager", uid: str, icons=None) -> None:
        node = skilltree.get_node(uid)
        if node is None:
            return
        panel = self._skill_panel_rect()
        surf.blit(HT.plate(panel.w, panel.h, "title"), panel.topleft)
        x = panel.x + 16
        w = panel.w - 32
        y = panel.y + 14
        tone = SKILL_BRANCH_TONE.get(node.branch, HT.TEXT)

        # ветка: название, изучено/всего, полоса
        surf.blit(FONT_SMALL.render("ВЕТКА", True, HT.DIM), (x, y))
        y += FONT_SMALL.get_linesize() + 4
        have, total = skilltree_view.branch_progress(save, node.branch)
        branch_name = skilltree.BRANCH_NAMES.get(node.branch, node.branch)
        surf.blit(FONT_TEXT.render(branch_name, True, tone), (x, y))
        cnt = FONT_TEXT.render(f"{have} / {total}", True, tone)
        surf.blit(cnt, (x + w - cnt.get_width(), y))
        y += FONT_TEXT.get_linesize() + 6
        pygame.draw.rect(surf, _rgb(HT.PALETTE["P03"]), pygame.Rect(x, y, w, 4))
        if total:
            pygame.draw.rect(surf, _rgb(tone), pygame.Rect(x, y, round(w * have / total), 4))
        y += 4 + 12
        pygame.draw.line(surf, _rgb(HT.PALETTE["P04"]), (x, y), (x + w, y))
        y += 10

        # узел: значок, название, статус
        status = skilltree.node_status(save, node.uid)
        rank = skilltree.rank_of(save, node.uid)
        icon = self._skill_icon(node.uid, SKILL_ICON_PANEL, icons)
        if icon is not None:
            surf.blit(icon, (x, y))
        tx = x + SKILL_ICON_PANEL + 8
        tw = w - SKILL_ICON_PANEL - 8
        ty = _face_wrap(surf, node.name, tx, y, tw, HT.HEAD, FONT_TEXT, gap=2, max_lines=2)
        surf.blit(FONT_SMALL.render(skilltree.status_text(save, node.uid), True, SKILL_STATUS_TONE[status]), (tx, ty))
        y = max(y + SKILL_ICON_PANEL, ty + FONT_SMALL.get_linesize()) + 10

        y = _face_wrap(surf, node.description or "", x, y, w, HT.TEXT, FONT_SMALL, gap=3, max_lines=6) + 8

        # ранги: ромб, название ранга, цена (как в ui2: ранг I/II/III)
        y = self._skill_section(surf, "РАНГИ", x, y, w)
        for i in range(node.max_rank):
            row = pygame.Rect(x, y, w, 18)
            bought = i < rank
            is_next = i == rank and status is not skilltree.NodeStatus.OWNED
            if is_next:
                pygame.draw.rect(surf, _rgb(tone), row, 1)
            _rhombus(surf, row.x + 10, row.centery, bought, tone)
            label_col = tone if bought else (HT.TEXT if is_next else HT.DIM)
            surf.blit(FONT_SMALL.render(f"РАНГ {ROMAN_NUMERALS[i]}", True, label_col), (row.x + 24, row.centery - 4))
            if bought:
                right = FONT_SMALL.render("куплен", True, tone)
            else:
                right = FONT_SMALL.render(f"{skilltree.RANK_COSTS[i]} очк.", True, HT.GOLD if is_next else HT.DIM)
            surf.blit(right, (row.right - right.get_width() - 6, row.centery - right.get_height() // 2))
            y += 22

        next_text = rankfx.skill_next_rank(node.uid, rank)
        if next_text:
            y += 2
            pygame.draw.line(surf, _rgb(HT.PALETTE["P04"]), (x, y), (x + w, y))
            y = _face_wrap(surf, next_text, x, y + 8, w, HT.INFO, FONT_SMALL, gap=3, max_lines=6) + 8

        # связи: требование (родитель) и то, что открывает узел
        y = self._skill_section(surf, "СВЯЗИ", x, y, w)
        if node.parent_uid is not None:
            parent = skilltree.get_node(node.parent_uid)
            parent_name = parent.name if parent is not None else node.parent_uid
            reached = skilltree_view.requirements_met(save, node)
            y = _face_wrap(surf, f"← Требуется: {parent_name}", x, y, w,
                           HT.TEXT if reached else HT.DIM, FONT_SMALL, gap=3, max_lines=2) + 4
        else:
            y = _face_wrap(surf, "Корневой узел — открывает все ветки", x, y, w, HT.DIM, FONT_SMALL,
                           gap=3, max_lines=2) + 4
        kids = skilltree.children_of(node.uid)
        if kids:
            y = _face_wrap(surf, "→ Открывает: " + ", ".join(k.name for k in kids), x, y, w, HT.TEXT,
                           FONT_SMALL, gap=3, max_lines=3)

        # низ панели: цена следующего ранга и баланс (покупка — клик по узлу; кнопки нет)
        base = panel.bottom - 84
        pygame.draw.line(surf, _rgb(HT.PALETTE["P04"]), (x, base), (x + w, base))
        surf.blit(FONT_SMALL.render("ЦЕНА СЛЕДУЮЩЕГО РАНГА", True, HT.DIM), (x, base + 10))
        cost = skilltree.next_rank_cost(save, node.uid)
        if cost is None:
            surf.blit(FONT_TEXT.render("Ранг полностью куплен", True, HT.INFO), (x, base + 26))
        else:
            surf.blit(FONT_TEXT.render(f"{cost} очк.", True, HT.GOLD), (x, base + 26))
            have_txt = FONT_SMALL.render(f"у вас {save.skill_points} очк.", True, HT.TEXT)
            surf.blit(have_txt, (x + w - have_txt.get_width(), base + 32))
            if save.skill_points < cost and skilltree_view.requirements_met(save, node):
                short = FONT_SMALL.render(f"Не хватает {cost - save.skill_points} очк.", True, HT.DANGER)
                surf.blit(short, (x, base + 52))

    # ------------------------------------------------------------------
    # Кодекс (шаг 23 B): три вкладки; содержимое вкладок — в draw_codex_body
    # ------------------------------------------------------------------
    def codex_tab_at(self, pos: Tuple[int, int]) -> Optional[int]:
        for idx, rect in enumerate(self.codex_tab_rects):
            if rect.collidepoint(pos):
                return idx
        return None

    def draw_codex(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        tab: int,
        run_seen_upgrades=(),
        run_seen_shop=(),
        icons: "Dict[str, pygame.Surface] | None" = None,
        scroll: int = 0,
        monster_sprites: "Dict | None" = None,
    ) -> None:
        """Экран «Кодекс»: вкладки сверху, панель содержимого, «Назад» внизу (Esc — в меню из любой вкладки)."""
        mouse = _mouse_pos()
        surf.fill((16, 19, 27))
        title = self.cx_font["lg"].render("КОДЕКС", True, (255, 215, 90))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 24))

        tab_w, gap, tab_h = 260, 16, 48
        x0 = self.w // 2 - (len(CODEX_TABS) * tab_w + (len(CODEX_TABS) - 1) * gap) // 2
        self.codex_tab_rects = []
        for idx, label in enumerate(CODEX_TABS):
            rect = pygame.Rect(x0 + idx * (tab_w + gap), 96, tab_w, tab_h)
            self.codex_tab_rects.append(rect)
            self._draw_button(
                surf, rect, label, mouse,
                (195, 48, 60) if idx == tab else (55, 62, 78),
                font=self.cx_font["md"],
            )

        panel = pygame.Rect(self.w // 2 - 560, 164, 1120, self.h - 164 - 100)
        panel_surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surf.fill((10, 12, 18, 170))
        surf.blit(panel_surf, panel.topleft)
        pygame.draw.rect(surf, (60, 68, 86), panel, 2, border_radius=10)
        self.draw_codex_body(surf, save, tab, panel, run_seen_upgrades, run_seen_shop, icons or {}, scroll,
                             monster_sprites or {})

        self.codex_back_rect.center = (self.w // 2, self.h - 50)
        self._draw_button(surf, self.codex_back_rect, "НАЗАД [Esc]", mouse, (55, 62, 78), font=self.cx_font["md"])

    def draw_codex_body(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        tab: int,
        panel: pygame.Rect,
        run_seen_upgrades=(),
        run_seen_shop=(),
        icons: "Dict[str, pygame.Surface]" = None,
        scroll: int = 0,
        monster_sprites: "Dict | None" = None,
    ) -> None:
        """Содержимое вкладки в панели. Вкладка 0 («Оружие и классы») — заголовок до коммита E."""
        if tab == 0:
            self._draw_codex_arsenal(surf, save, panel, scroll, icons)
            return
        if tab == 2:
            self._draw_codex_bestiary(surf, save, panel, monster_sprites or {}, scroll)
            return
        if tab != 1:
            head = self.cx_font["md"].render(CODEX_TABS[tab], True, (235, 240, 250))
            surf.blit(head, (panel.centerx - head.get_width() // 2, panel.y + 20))
            self.codex_scroll_max = 0
            return
        self._draw_codex_upgrades(surf, save, panel, run_seen_upgrades, run_seen_shop, icons or {}, scroll)

    # ------------------------------------------------------------------
    # Кодекс, вкладка «Улучшения» (шаг 23 C): сетка с прокруткой, данные — codex.py
    # ------------------------------------------------------------------
    @staticmethod
    def _codex_silhouette(src: pygame.Surface) -> pygame.Surface:
        """Силуэт серым: яркость в оттенки серого, затемнение; альфа и форма сохраняются."""
        s = pygame.transform.grayscale(src).convert_alpha()
        s.fill((96, 100, 112), special_flags=pygame.BLEND_RGB_MULT)
        return s

    def _fit_text(self, text: str, font: pygame.font.Font, max_w: int) -> str:
        if font.size(text)[0] <= max_w:
            return text
        while text and font.size(text + "…")[0] > max_w:
            text = text[:-1]
        return text + "…"

    def _codex_icon(self, entry, icons: Dict[str, pygame.Surface]) -> pygame.Surface:
        # Улучшения, узлы дерева и товары магазина: иконка по uid из assets (шаг 30.1, п.4г).
        # Нет иконки — KeyError (ошибка сборки ассетов), без буквы-заглушки.
        base = icons[entry.uid]
        if entry.status == STATUS_UNKNOWN:
            cache = self._codex_silhouettes
            if entry.uid not in cache:
                cache[entry.uid] = self._codex_silhouette(base)
            return cache[entry.uid]
        return base

    def _codex_lines(self, text: str, font, max_w: int) -> List[str]:
        """M: перенос по словам на всю строку (без усечения): список строк, каждая ≤ max_w."""
        lines: List[str] = []
        line = ""
        for w in text.split(" "):
            test = (line + " " + w).strip()
            if font.size(test)[0] <= max_w:
                line = test
            else:
                if line:
                    lines.append(line)
                line = w
        if line:
            lines.append(line)
        return lines

    def _paint_codex_card(self, surf, rect: pygame.Rect, entry, icon: pygame.Surface) -> None:
        known = entry.status != STATUS_UNKNOWN
        status_col = {
            STATUS_OPEN: (120, 225, 150),
            STATUS_SEEN: (114, 151, 172),
        }.get(entry.status, (105, 112, 128))
        pygame.draw.rect(surf, (28, 33, 46) if known else (20, 22, 29), rect, border_radius=10)
        pygame.draw.rect(surf, status_col if known else (58, 64, 78), rect, 2, border_radius=10)

        tag = self.cx_font["xs"].render(STATUS_LABEL[entry.status], True, status_col)
        surf.blit(tag, (rect.x + CODEX_ICON_X, rect.y + 6))
        surf.blit(icon, (rect.x + CODEX_ICON_X, rect.y + 24))  # W2.9: иконка 64 px

        text_x = rect.x + CODEX_TEXT_X
        name_col = (250, 250, 255) if known else (120, 126, 140)
        # M: название — sm, до двух строк; описание сдвинуто вниз; ничего не усекается
        name_lines = self._codex_lines(entry.name, self.cx_font["sm"], CODEX_TEXT_W)
        for i, ln in enumerate(name_lines):
            surf.blit(self.cx_font["sm"].render(ln, True, name_col), (text_x, rect.y + CODEX_NAME_Y + i * CODEX_NAME_LINE_H))
        desc_col = (200, 210, 225) if known else (120, 126, 140)
        desc_lines = self._codex_lines(entry.description, self.cx_font["xs"], CODEX_TEXT_W)
        for i, ln in enumerate(desc_lines):
            surf.blit(self.cx_font["xs"].render(ln, True, desc_col), (text_x, rect.y + CODEX_DESC_Y + i * CODEX_DESC_LINE_H))
        pygame.draw.line(surf, (60, 70, 92), (rect.x + 10, rect.y + CODEX_DIV_Y), (rect.right - 10, rect.y + CODEX_DIV_Y))
        eff_col = (130, 230, 255) if known else (120, 126, 140)
        eff_lines = self._codex_lines(entry.effect, self.cx_font["xs"], rect.w - 20)
        for i, ln in enumerate(eff_lines):
            surf.blit(self.cx_font["xs"].render(ln, True, eff_col), (rect.x + 10, rect.y + CODEX_EFF_Y + i * CODEX_EFF_LINE_H))

    def _draw_codex_grid(self, surf, panel, sections, scroll, top_pad: int = 0) -> None:
        """Сетка разделов с прокруткой и отсечением по панели.
        sections — [(заголовок, [элементы], paint(surf, rect, элемент), колонок, ширина, высота карточки)].
        top_pad — полоса над сеткой (кнопка переключателя на вкладке «Оружие и классы»)."""
        area = pygame.Rect(panel.x + 12, panel.y + 12 + top_pad, panel.w - 24, panel.h - 24 - top_pad)
        layout = []   # (вид, y в координатах содержимого, данные…)
        y = 0
        for title, items, paint, cols, card_w, card_h in sections:
            grid_w = cols * card_w + (cols - 1) * CODEX_GAP
            x0 = area.x + (area.w - grid_w) // 2
            layout.append(("head", y, title, x0, grid_w))
            y += CODEX_HEAD_H
            for i in range(0, len(items), cols):
                layout.append(("row", y, items[i:i + cols], paint, x0, card_w, card_h))
                y += card_h + CODEX_GAP
            y += 8
        # шаг 30.1, п.4е: при полной прокрутке нижний край последней карточки совпадает с краем клипа
        content_bottom = max((item[1] + item[6] for item in layout if item[0] == "row"), default=0)
        self.codex_scroll_max = max(0, content_bottom - area.h)
        self.codex_area = area  # область клипа (экранные координаты) — для теста п.4е
        self.codex_last_bottom = area.y + content_bottom - max(0, min(scroll, self.codex_scroll_max))  # нижний край последней карточки на экране
        off = max(0, min(scroll, self.codex_scroll_max))

        clip_prev = surf.get_clip()
        surf.set_clip(area)
        for item in layout:
            if item[0] == "head":
                _, ry, title, x0, grid_w = item
                top = area.y + ry - off
                if top > area.bottom or top + CODEX_HEAD_H < area.y:
                    continue
                head = self.cx_font["sm"].render(title, True, (255, 215, 90))
                surf.blit(head, (x0, top + 6))
                pygame.draw.line(surf, (60, 70, 92), (x0, top + CODEX_HEAD_H - 4), (x0 + grid_w, top + CODEX_HEAD_H - 4))
            else:
                _, ry, cards, paint, x0, card_w, card_h = item
                top = area.y + ry - off
                if top > area.bottom or top + card_h < area.y:
                    continue  # вне области: не рисуем
                for col, c in enumerate(cards):
                    rect = pygame.Rect(x0 + col * (card_w + CODEX_GAP), top, card_w, card_h)
                    paint(surf, rect, c)
        surf.set_clip(clip_prev)
        # W2.2: видимый индикатор прокрутки в правом поле панели (вне клипа карточек), если содержимое не влезает
        if self.codex_scroll_max > 0 and content_bottom > 0:
            track = pygame.Rect(panel.right - 9, area.y, 5, area.h)
            pygame.draw.rect(surf, (40, 46, 60), track, border_radius=2)
            thumb_h = max(28, int(track.h * area.h / float(content_bottom)))
            thumb_y = track.y + int((track.h - thumb_h) * off / float(self.codex_scroll_max))
            pygame.draw.rect(surf, (150, 160, 185), pygame.Rect(track.x, thumb_y, track.w, thumb_h), border_radius=2)

    def _draw_codex_upgrades(self, surf, save, panel, run_seen_upgrades, run_seen_shop, icons, scroll) -> None:
        sections = []
        paint = lambda s, r, e: self._paint_codex_card(s, r, e, self._codex_icon(e, icons))
        for title, entries in upgrade_tab_sections(save, run_seen_upgrades, run_seen_shop):
            open_n = count_open(entries)
            met_n = sum(1 for e in entries if e.status != STATUS_UNKNOWN)
            sections.append((f"{title}: открыто {open_n} из {len(entries)}, встречено {met_n}",
                             entries, paint, CODEX_COLS, CODEX_CARD_W, CODEX_CARD_H))
        self._draw_codex_grid(surf, panel, sections, scroll)

    # ------------------------------------------------------------------
    # Кодекс, вкладка «Оружие и классы» (шаг 23 E): переключатель «Всё оружие открыто», статусы, условия
    # ------------------------------------------------------------------
    def _paint_arsenal_card(self, surf, rect: pygame.Rect, entry, icon=None) -> None:
        """Карточка оружия/класса/эволюции (шаг 30.1, п.4б/в): иконка 40×40 слева (спрайт ствола, бейдж класса,
        иконка эволюции). Текст сдвигается вправо, когда иконка есть."""
        is_open = entry.status == ARSENAL_OPEN
        col = (120, 225, 150) if is_open else (105, 112, 128)
        pygame.draw.rect(surf, (28, 33, 46) if is_open else (20, 22, 29), rect, border_radius=10)
        pygame.draw.rect(surf, col if is_open else (58, 64, 78), rect, 2, border_radius=10)
        tx = rect.x + 14
        if icon is not None:
            surf.blit(icon, (rect.x + 10, rect.y + (rect.h - icon.get_height()) // 2))
            tx = rect.x + 10 + icon.get_width() + 8

        tag = self.cx_font["xs"].render(ARSENAL_LABEL[entry.status], True, col)
        surf.blit(tag, (rect.right - 12 - tag.get_width(), rect.y + 10))
        text_w = rect.right - tx - 14 - tag.get_width() - 12
        name_col = (250, 250, 255) if is_open else (150, 156, 170)
        name = self.cx_font["sm"].render(self._fit_text(entry.name, self.cx_font["sm"], text_w), True, name_col)
        surf.blit(name, (tx, rect.y + 8))
        self._draw_wrapped_text(
            surf, entry.condition, tx, rect.y + 30, rect.right - 14 - tx,
            (130, 230, 255) if is_open else (150, 156, 170), font=self.cx_font["xs"], line_h=14, max_lines=1,
        )
        if entry.detail:
            self._draw_wrapped_text(
                surf, entry.detail, tx, rect.y + 48, rect.right - 14 - tx,
                (200, 210, 225) if is_open else (120, 126, 140), font=self.cx_font["xs"], line_h=14, max_lines=2,
            )

    def _draw_codex_arsenal(self, surf, save, panel, scroll, icons=None) -> None:
        mouse = _mouse_pos()
        wes = codex.weapon_entries(save)
        ces = codex.class_entries(save)
        on = save.all_weapons_open
        self.codex_toggle_rect = pygame.Rect(panel.x + 12, panel.y + 12, 380, 40)
        label = "Всё оружие открыто: " + ("ВКЛ" if on else "ВЫКЛ")
        self._draw_button(surf, self.codex_toggle_rect, label, mouse, (60, 120, 80) if on else (55, 62, 78), font=self.cx_font["md"])
        hint = self.cx_font["xs"].render("клик — переключить; оружие открывается по кампании или этим переключателем",
                                   True, (150, 165, 190))
        surf.blit(hint, (self.codex_toggle_rect.right + 14, self.codex_toggle_rect.centery - hint.get_height() // 2))

        evs = codex.evolution_arsenal_entries(save)
        icons = icons or {}
        def icon_for(e):
            # ход 31, п.1: закрытое оружие — авторский силуэт (wpnsil:), открытое — карточка (wpn:)
            if e.kind == "weapon" and e.status == ARSENAL_CLOSED and icons.get("wpnsil:" + e.uid) is not None:
                return icons["wpnsil:" + e.uid]
            return icons.get(ARSENAL_ICON_KEY.get(e.kind, "") + e.uid)
        paint = lambda s, r, e: self._paint_arsenal_card(s, r, e, icon_for(e))
        sections = [
            (f"Оружие: открыто {codex.count_arsenal_open(wes)} из {len(wes)}",
             wes, paint, 2, BEST_CARD_W, ARSENAL_W_H),
            (f"Классы: открыто {codex.count_arsenal_open(ces)} из {len(ces)}",
             ces, paint, 2, BEST_CARD_W, ARSENAL_C_H),
            (f"Эволюции: открыто {codex.count_arsenal_open(evs)} из {len(evs)}",
             evs, paint, 2, BEST_CARD_W, ARSENAL_E_H),
        ]
        self._draw_codex_grid(surf, panel, sections, scroll, top_pad=56)

    # ------------------------------------------------------------------
    # Кодекс, вкладка «Бестиарий» (шаг 23 D): спрайт, механика, уровни, статус «встречен» (убит хоть раз)
    # ------------------------------------------------------------------
    @staticmethod
    def _icon_contain(src: pygame.Surface, box: int) -> pygame.Surface:
        """Иконка вида (шаг 30.1, п.3а): обрезка по альфе, затем contain в квадрат box — одно правило для всех видов."""
        r = src.get_bounding_rect()
        if r.w > 0 and r.h > 0:
            src = src.subsurface(r).copy()
        w, h = src.get_size()
        k = min(box / max(1, w), box / max(1, h))
        return pygame.transform.smoothscale(src, (max(1, round(w * k)), max(1, round(h * k))))

    @staticmethod
    def _fit_surface(src: pygame.Surface, box: int) -> pygame.Surface:
        w, h = src.get_size()
        k = min(box / max(1, w), box / max(1, h))
        size = (max(1, int(w * k)), max(1, int(h * k)))
        return pygame.transform.smoothscale(src, size)

    def _role_frame(self, entry, sprites):
        """N5: кадр ai2 по роли — тот же ключ, что в бою (Monster.sprite_frame): босс — «boss_<роль>»,
        новые виды с ролью — «<тип>_<состояние>». None, если роли нет (старый путь)."""
        if not sprites:
            return None
        if entry.boss_profile is not None:
            role = getattr(entry.boss_profile, "role", "")
            raw = sprites.get(f"boss_{role}") if role else None
        else:
            state = BEST_ROLE_STATE.get(entry.mtype)
            raw = sprites.get(f"{entry.mtype}_{state}") if state else None
        if raw is None:
            return None
        if isinstance(raw, dict):
            raw = raw.get("down") or next(iter(raw.values()), None)
        if isinstance(raw, pygame.Surface):
            return raw
        return raw[0] if raw else None

    def _bestiary_sprite(self, entry, sprites) -> pygame.Surface:
        """Спрайт записи: contain в BEST_ICON_BOX (шаг 30.1, п.3а). У боссов — оттенок профиля, как в бою.
        N5: если есть роль ai2 — кадр ai2 без оттенка (в бою ai2 по роли не окрашивается)."""
        cache = self._bestiary_sprites
        if entry.key not in cache:
            ov = bestiary.load_override(entry.key)  # ход 30, п.4: авторская иконка, если есть
            if ov is not None:
                cache[entry.key] = self._icon_contain(ov, BEST_ICON_BOX)
                return cache[entry.key]
            role_frame = self._role_frame(entry, sprites)
            if role_frame is not None:
                cache[entry.key] = self._icon_contain(role_frame, BEST_ICON_BOX)
                return cache[entry.key]
            raw = sprites.get(entry.mtype) if sprites else None
            if isinstance(raw, dict):
                raw = raw.get("down") or next(iter(raw.values()), None)
            if isinstance(raw, pygame.Surface):
                frame = raw
            elif raw:
                frame = raw[0]
            else:
                frame = pygame.Surface((BEST_SPRITE, BEST_SPRITE), pygame.SRCALPHA)
                pygame.draw.circle(frame, (200, 70, 80), (BEST_SPRITE // 2, BEST_SPRITE // 2), BEST_SPRITE // 3)
            if entry.boss_profile is not None and entry.boss_profile.hue:
                frame = _hue_shifted(frame, entry.boss_profile.hue)
            cache[entry.key] = self._icon_contain(frame, BEST_ICON_BOX)
        return cache[entry.key]

    def _bestiary_silhouette(self, entry, sprite: pygame.Surface) -> pygame.Surface:
        cache = self._bestiary_silhouettes
        if entry.key not in cache:
            cache[entry.key] = self._codex_silhouette(sprite)
        return cache[entry.key]

    def _paint_bestiary_card_focus(self, surf, rect: pygame.Rect, entry, sprites) -> None:
        """Карточка бестиария; карточка из подсказки итогов обведена (шаг 29 D)."""
        self._paint_bestiary_card(surf, rect, entry, self._bestiary_sprite(entry, sprites),
                                  role=self._role_frame(entry, sprites) is not None)
        if self.bestiary_focus and entry.key == self.bestiary_focus:
            pygame.draw.rect(surf, (255, 210, 120), rect.inflate(8, 8), 3, border_radius=10)

    def _new_icon(self, mtype: str, met: bool) -> pygame.Surface:
        """Иконка нового вида для карточки (шаг 30 K): существующий Monster.draw на холсте, ×3 где влезает в 84 px.
        Встреченный вид — цветной, неизвестный — силуэт (тот же серый фильтр, что у старых карточек)."""
        cache = self._new_icons
        if mtype not in cache:
            ov = bestiary.load_override(mtype)  # ход 30, п.4: авторская иконка, если есть
            if ov is not None:
                cache[mtype] = self._icon_contain(ov, BEST_ICON_BOX)
                img = cache[mtype]
                return img if met else self._codex_silhouette(img)
            m = bestiary.make_icon_monster(mtype)
            canvas = pygame.Surface((120, 120), pygame.SRCALPHA)
            m.draw(canvas, m.x - 60, m.y - 60, {})  # монстр в центре холста
            box = canvas.get_bounding_rect()
            crop = canvas.subsurface(box).copy() if box.w > 0 and box.h > 0 else canvas
            cache[mtype] = self._icon_contain(crop, BEST_ICON_BOX)
        img = cache[mtype]
        return img if met else self._codex_silhouette(img)

    def _paint_appears(self, surf, rect: pygame.Rect, levels, left_x: int) -> None:
        """Строка «Появляется» справа в верхней строке карточки (шаг 30, часть 3, п.5): полный список с диапазонами,
        если помещается между меткой и правым краем; иначе сокращённый «ур. N+»."""
        avail = rect.right - 12 - left_x
        text = appears_text(levels, lambda s: self.cx_font["xs"].size(s)[0] <= avail)
        lv = self.cx_font["xs"].render(text, True, (130, 230, 255))
        surf.blit(lv, (rect.right - 12 - lv.get_width(), rect.y + 6))

    def _paint_new_bestiary_card(self, surf, rect: pygame.Rect, entry, role_icon=None) -> None:
        """Карточка нового вида (шаг 30 K): силуэт слева, строки «опасен / контрится / роняет / цифры» справа,
        личная строка «от него умер: N раз». Строки по одной, усекаются многоточием — высота карточки не меняется."""
        met = entry.status == MET
        status_col = (120, 225, 150) if met else (105, 112, 128)
        pygame.draw.rect(surf, (28, 33, 46) if met else (20, 22, 29), rect, border_radius=10)
        pygame.draw.rect(surf, status_col if met else (58, 64, 78), rect, 2, border_radius=10)

        tag = self.cx_font["xs"].render(MET_LABEL if met else UNMET_LABEL, True, status_col)
        surf.blit(tag, (rect.x + BEST_ICON_BOX + 16, rect.y + 6))  # метка над текстом, не над иконкой (шаг 30 K)
        if met:
            self._paint_appears(surf, rect, entry.levels, rect.x + 12 + tag.get_width() + 12)

        # N5: вид с ролью ai2 — кадр ai2 (как в бою); без роли — прежняя процедурная иконка
        icon = (role_icon if met else self._codex_silhouette(role_icon)) if role_icon is not None else self._new_icon(entry.mtype, met)
        box = pygame.Rect(rect.x + 8, rect.y + 6, BEST_ICON_BOX, BEST_ICON_BOX)
        surf.blit(icon, icon.get_rect(center=box.center))

        text_x = rect.x + BEST_ICON_BOX + 16
        text_w = rect.right - text_x - 12
        name_col = (250, 250, 255) if met else (120, 126, 140)
        name_txt = entry.name if met else UNKNOWN_TEXT
        y_name = rect.y + 22
        death_w = 0
        if met:
            death = self.cx_font["xs"].render(deaths_line(entry.deaths), True, (255, 170, 130))
            surf.blit(death, (rect.right - 12 - death.get_width(), y_name + 4))
            death_w = death.get_width() + 10
        name = self.cx_font["sm"].render(self._fit_text(name_txt, self.cx_font["sm"], text_w - death_w), True, name_col)
        surf.blit(name, (text_x, y_name))

        y = rect.y + 42
        if not met:
            surf.blit(self.cx_font["xs"].render(UNKNOWN_TEXT, True, (120, 126, 140)), (text_x, y))
            return
        for label, text in bestiary.new_card_rows(entry.mtype, entry.kills):
            lab = self.cx_font["xs"].render(label + ": ", True, (150, 200, 255))
            surf.blit(lab, (text_x, y))
            body = self._fit_text(text, self.cx_font["xs"], text_w - lab.get_width())
            surf.blit(self.cx_font["xs"].render(body, True, (205, 212, 226)), (text_x + lab.get_width(), y))
            y += 13

    def _paint_bestiary_card(self, surf, rect: pygame.Rect, entry, sprite: pygame.Surface, role: bool = False) -> None:
        if entry.mtype in bestiary.NEW_TYPES:
            self._paint_new_bestiary_card(surf, rect, entry, sprite if role else None)
            return
        met = entry.status == MET
        status_col = (120, 225, 150) if met else (105, 112, 128)
        pygame.draw.rect(surf, (28, 33, 46) if met else (20, 22, 29), rect, border_radius=10)
        pygame.draw.rect(surf, status_col if met else (58, 64, 78), rect, 2, border_radius=10)

        tag = self.cx_font["xs"].render(MET_LABEL if met else UNMET_LABEL, True, status_col)
        surf.blit(tag, (rect.x + 12, rect.y + 6))
        if met:
            self._paint_appears(surf, rect, entry.levels, rect.x + BEST_ICON_BOX + 16 + tag.get_width() + 12)

        img = sprite if met else self._bestiary_silhouette(entry, sprite)
        box = pygame.Rect(rect.x + 12, rect.y + 24, BEST_ICON_BOX, BEST_ICON_BOX)
        surf.blit(img, img.get_rect(center=box.center))

        text_x = rect.x + BEST_ICON_BOX + 16  # та же текстовая колонка, что у карточек новых видов
        text_w = rect.right - text_x - 12
        name_col = (250, 250, 255) if met else (120, 126, 140)
        name = self.cx_font["sm"].render(self._fit_text(entry.name, self.cx_font["sm"], text_w), True, name_col)
        surf.blit(name, (text_x, rect.y + 24))
        if met:
            self._draw_wrapped_text(surf, entry.mechanic, text_x, rect.y + 48, text_w,
                                    (200, 210, 225), font=self.cx_font["xs"], line_h=14, max_lines=3)
        else:
            surf.blit(self.cx_font["xs"].render(UNKNOWN_TEXT, True, (120, 126, 140)), (text_x, rect.y + 48))

    def _draw_codex_bestiary(self, surf, save, panel, sprites, scroll) -> None:
        es = bestiary.entries(save, self.bestiary_diff_idx)
        mons = [e for e in es if e.kind == KIND_MONSTER]
        bosses = [e for e in es if e.kind == KIND_BOSS]

        def met(lst) -> int:
            return sum(1 for e in lst if e.status == MET)

        sections = [
            (f"Обычные монстры: встречено {met(mons)} из {len(mons)}", mons),
            (f"Боссы: встречено {met(bosses)} из {len(bosses)}", bosses),
        ]
        paint = lambda s, r, e: self._paint_bestiary_card_focus(s, r, e, sprites)
        self._draw_codex_grid(surf, panel, [
            (sections[0][0], mons, paint, BEST_COLS, BEST_CARD_W, BEST_CARD_H),
            (sections[1][0], bosses, paint, BEST_COLS, BEST_CARD_W, BEST_CARD_H),
        ], scroll)

    def draw_skill_tree_footer(self, surf: pygame.Surface, save: "SaveManager") -> None:
        """Нижняя полоса дерева: очки мастерства, подсказка и кнопка «Назад» (rect — skill_back_rect)."""
        mouse = _mouse_pos()
        strip = pygame.Rect(0, self.h - 80, self.w, 80)
        surf.fill((16, 19, 27), strip)
        pygame.draw.line(surf, _rgb(HT.PALETTE["P04"]), (0, strip.y), (self.w, strip.y), 2)

        pts = FONT_TEXT.render(f"Очки мастерства: {save.skill_points}", True, HT.GOLD)
        surf.blit(pts, (24, strip.centery - pts.get_height() // 2))

        hint = FONT_SMALL.render("ЛКМ по узлу — купить ранг · колесо — масштаб · ПКМ — сдвиг", True, HT.DIM)
        surf.blit(hint, (self.w // 2 - hint.get_width() // 2, strip.centery - hint.get_height() // 2))

        self.skill_back_rect.center = (self.w - 130, strip.centery)
        state = "primary" if self.skill_back_rect.collidepoint(mouse) else "normal"
        surf.blit(
            HT.button(self.skill_back_rect.w, self.skill_back_rect.h, "НАЗАД [Esc]", state, HT.scale_of("md")),
            self.skill_back_rect.topleft,
        )

    # ------------------------------------------------------------------
    # Выбор уровня. Возвращает (level_idx, diff_idx) по клику.
    # ------------------------------------------------------------------
    # ── Экран выбора уровня (ход 27, переделка по example_map1–5): карта мира на весь экран, маркеры
    #    четырёх областей, всплывающая панель области по центру. Правила выбора — level_map.py.
    def _map_origin(self) -> Tuple[int, int]:
        """Кроп карты 1254×720: по горизонтали — центр (поля тёмные), по вертикали — LM.MAP_Y0."""
        return (self.w - LM.MAP_SIZE) // 2, LM.MAP_Y0

    def _biome_screen_xy(self, biome: "LM.Biome") -> Tuple[int, int]:
        ox, oy = self._map_origin()
        return biome.marker[0] + ox, biome.marker[1] - oy

    def _level_map_surface(self) -> pygame.Surface:
        """Фон экрана выбора: кроп map_world.png без растяжения; кэш на процесс."""
        if self._level_map is None:
            src = pygame.image.load(os.path.join(_WORLD_ART, "map_world.png")).convert()
            view = pygame.Surface((self.w, self.h))
            view.fill((8, 8, 10))
            ox, oy = self._map_origin()
            view.blit(src, (ox, 0), area=pygame.Rect(0, oy, LM.MAP_SIZE, LM.VIEW_H))
            self._level_map = view
        return self._level_map

    def _level_badge(self, key: str) -> pygame.Surface:
        surf = self._level_badges.get(key)
        if surf is None:
            surf = pygame.image.load(os.path.join(_WORLD_ART, LEVEL_BADGE_FILES[key])).convert_alpha()
            self._level_badges[key] = surf
        return surf

    def _marker_rects(self, biome: "LM.Biome") -> Tuple[pygame.Rect, pygame.Rect]:
        """(круг маркера, плашка подписи) — зона нажатия и отрисовки."""
        cx, cy = self._biome_screen_xy(biome)
        circle = pygame.Rect(cx - LEVEL_MARKER_HIT, cy - LEVEL_MARKER_HIT, 2 * LEVEL_MARKER_HIT, 2 * LEVEL_MARKER_HIT)
        tw = FONT_SMALL.size(biome.title.upper())[0]
        label = pygame.Rect(cx - tw // 2 - 7, cy + LEVEL_MARKER_R + 8, tw + 14, FONT_SMALL.get_linesize() + 6)
        return circle, label

    def _panel_geometry(self, biome: "LM.Biome") -> dict:
        """Раскладка панели области: высота растёт по числу уровней, панель по центру экрана."""
        n = len(biome.levels)
        rows_end = LEVEL_PANEL_ROWS_Y + n * LEVEL_ROW_STEP
        panel_h = rows_end + 120
        panel = pygame.Rect((self.w - LEVEL_PANEL_W) // 2, (self.h - panel_h) // 2, LEVEL_PANEL_W, panel_h)
        x = panel.x + LEVEL_PANEL_PAD
        inner_w = LEVEL_PANEL_W - 2 * LEVEL_PANEL_PAD
        rows = [pygame.Rect(x, panel.y + LEVEL_PANEL_ROWS_Y + i * LEVEL_ROW_STEP, inner_w, LEVEL_ROW_H) for i in range(n)]
        gap = 6
        btn_w = (inner_w - gap * (len(DIFFICULTIES) - 1)) // max(1, len(DIFFICULTIES))
        diffs = [pygame.Rect(x + d * (btn_w + gap), panel.y + rows_end + 26, btn_w, 30) for d in range(len(DIFFICULTIES))]
        enter = pygame.Rect(x, panel.y + rows_end + 66, inner_w, 40)
        return {"panel": panel, "rows": rows, "diffs": diffs, "enter": enter, "cond_y": panel.y + rows_end + 6}

    def reset_level_panel(self) -> None:
        """Выбор уровня открыт заново: панель закрыта, фокус клавиатуры не запомнен."""
        self._open_biome = None
        self._sel_level = None
        self._sel_diff = None
        self._last_focus = None

    def level_panel_open(self) -> bool:
        return self._open_biome is not None

    def close_level_panel(self) -> None:
        self._open_biome = None

    def _panel_pick(self, save: "SaveManager") -> Optional[Tuple[int, int]]:
        """(уровень, сложность) из панели: выбранный уровень открыт; сложность — выбранная или лучшая доступная."""
        if self._open_biome is None or self._sel_level is None or not save.is_level_unlocked(self._sel_level):
            return None
        n = len(DIFFICULTIES)
        if self._sel_diff is not None and save.is_difficulty_unlocked(self._sel_level, self._sel_diff, n):
            return (self._sel_level, self._sel_diff)
        return (self._sel_level, save.highest_available_difficulty(self._sel_level, n))

    def panel_pick(self, save: "SaveManager") -> Optional[Tuple[int, int]]:
        """Enter на панели области: пара для старта или None (панель закрыта / уровень закрыт)."""
        return self._panel_pick(save)

    def _level_click(self, save: "SaveManager", mouse: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        n = len(DIFFICULTIES)
        b = self._open_biome
        if b is not None:
            g = self._panel_geometry(b)
            if g["panel"].collidepoint(mouse):
                if g["enter"].collidepoint(mouse):
                    return self._panel_pick(save)
                for didx, r in enumerate(g["diffs"]):
                    if r.collidepoint(mouse) and self._sel_level is not None \
                            and save.is_difficulty_unlocked(self._sel_level, didx, n):
                        self._sel_diff = didx
                        return None
                for idx, r in zip(b.levels, g["rows"]):
                    if r.collidepoint(mouse) and save.is_level_unlocked(idx):
                        self._sel_level = idx
                        self._sel_diff = None
                        return None
                return None
        for biome in LM.BIOMES:
            circle, label = self._marker_rects(biome)
            if circle.collidepoint(mouse) or label.collidepoint(mouse):
                self._open_biome = biome
                self._sel_level = LM.default_level(biome, None, save.last_level, save.is_level_unlocked)
                self._sel_diff = None
                return None
        self._open_biome = None  # клик по карте мимо панели и маркеров — закрыть панель
        return None

    def open_level_panel_for(self, save: "SaveManager", idx: int) -> None:
        """Ход 29 (9.7): при входе на выбор уровня — панель области уровня idx (первого доступного)."""
        self._open_for_level(save, idx)

    def _open_for_level(self, save: "SaveManager", idx: int) -> None:
        """Клавиатура: фокус на уровне — панель его области, уровень выбран."""
        biome = LM.biome_of(idx)
        if biome is not None:
            self._open_biome = biome
            self._sel_level = idx
            self._sel_diff = None

    def draw_level_select(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        hover: Optional[Tuple[int, int]] = None,
        run_class: str = "rifleman",
        focus: Optional[int] = None,
    ) -> Optional[Tuple[int, int]]:
        """
        Выбор уровня: карта мира на весь экран; клик по маркеру области открывает панель (уровни, сложность,
        «Войти в зону»). Клик по открытому уровню в панели выбирает его; сложность — кнопки над кнопкой входа.
        focus — уровень клавиатурного фокуса: смена фокуса открывает панель его области.
        Возвращает (level_idx, diff_idx) при нажатии «Войти в зону» или None. Кнопка «Назад» — level_back_rect.
        """
        mouse = _mouse_pos()
        if focus is None:
            self._last_focus = None
        elif focus != self._last_focus:
            self._last_focus = focus
            self._open_for_level(save, focus)
        pick = self._level_click(save, mouse) if self._poll_release("level_select") else None

        surf.blit(self._level_map_surface(), (0, 0))
        self._draw_routes(surf, save)
        if self._open_biome is None:
            self._draw_center_label(surf)
        for biome in LM.BIOMES:
            circle, label = self._marker_rects(biome)
            hovered = circle.collidepoint(mouse) or label.collidepoint(mouse)
            self._draw_biome_marker(surf, save, biome, selected=self._open_biome is biome, hovered=hovered)
        if self._open_biome is not None:
            self._draw_level_panel(surf, save, self._open_biome, mouse)
        self._draw_top_hint(surf)

        self.level_back_rect.center = (self.w // 2, self.h - 40)
        back_state = "primary" if self.level_back_rect.collidepoint(mouse) else "normal"
        surf.blit(
            HT.button(self.level_back_rect.w, self.level_back_rect.h, "НАЗАД [Esc]", back_state, HT.scale_of("md")),
            self.level_back_rect.topleft,
        )
        return pick

    def _draw_top_hint(self, surf: pygame.Surface) -> None:
        text = "Выбери область на карте" if self._open_biome is None else "Выбери уровень и сложность"
        t = FONT_SMALL.render(text, True, HT.TEXT)
        bg = pygame.Surface((t.get_width() + 16, t.get_height() + 8), pygame.SRCALPHA)
        bg.fill((10, 10, 14, 190))
        x = self.w // 2 - bg.get_width() // 2
        surf.blit(bg, (x, 12))
        surf.blit(t, (x + 8, 16))

    def _draw_routes(self, surf: pygame.Surface, save: "SaveManager", t: Optional[float] = None) -> None:
        """Ход 29 (9.8), уточнено замечанием автора (ход 30, задача 4): пунктир — ТОЛЬКО к выбранной области.
        У остальных областей линии нет вовсе (не полупрозрачная, не сокращённая). Без выбора карта без пунктиров.
        Закрытая область — серый пунктир, открытая или пройденная — акцентный. Линия начинается у края зоны
        интерфейса и заканчивается у кольца маркера (маркер рисуется поверх)."""
        if self._open_biome is None:
            return                                     # без выбора — ни одной линии
        phase = route_phase(pygame.time.get_ticks() / 1000.0 if t is None else t)  # ход 32: бегущий штрих
        ox, oy = self.w // 2, self.h // 2
        half_w, half_h = 250, 165                      # зона интерфейса в центре (как _draw_center_label)
        for biome in [self._open_biome]:
            cx, cy = self._biome_screen_xy(biome)
            dx, dy = cx - ox, cy - oy
            dist = math.hypot(dx, dy)
            if dist < 1:
                continue
            ux, uy = dx / dist, dy / dist
            # выход луча из прямоугольника зоны интерфейса
            t_exit = min(half_w / abs(ux) if abs(ux) > 1e-6 else float("inf"),
                         half_h / abs(uy) if abs(uy) > 1e-6 else float("inf"))
            start = (ox + ux * (t_exit + 10), oy + uy * (t_exit + 10))
            end = (cx - ux * (LEVEL_MARKER_R + 6), cy - uy * (LEVEL_MARKER_R + 6))
            state = LM.biome_state(biome, lambda i: save.max_cleared_difficulty(i) > 0, save.is_level_unlocked)
            color = LEVEL_LOCKED_RING if state == "locked" else HT.ACCENT
            width = 2 if state == "locked" else 3
            _dashed_line(surf, color, start, end, width, ROUTE_DASH, ROUTE_GAP, phase=phase)

    def _draw_center_label(self, surf: pygame.Surface) -> None:
        """Зона интерфейса в центре карты: пунктир и подписи, пока панель закрыта."""
        cx, cy = self.w // 2, self.h // 2
        rect = pygame.Rect(cx - 250, cy - 165, 500, 330)
        for a in range(0, 360, 14):
            pygame.draw.arc(surf, (150, 150, 160), rect, math.radians(a), math.radians(a + 7), 1)
        t1 = FONT_SMALL.render("ЗОНА ИНТЕРФЕЙСА", True, HT.DIM)
        t2 = FONT_SMALL.render("СПОКОЙНЫЙ ЦЕНТР", True, HT.DIM)
        surf.blit(t1, (cx - t1.get_width() // 2, cy - 12))
        surf.blit(t2, (cx - t2.get_width() // 2, cy + 8))

    def _draw_biome_marker(self, surf, save: "SaveManager", biome: "LM.Biome", selected: bool, hovered: bool) -> None:
        """Состояние внутри маркера (вариант А, решение автора): пройден — золотое кольцо + галочка;
        доступен — зелёное кольцо + стрелка; закрыт — тусклое кольцо + замок ÷8."""
        cx, cy = self._biome_screen_xy(biome)
        state = LM.biome_state(biome, lambda i: save.max_cleared_difficulty(i) > 0, save.is_level_unlocked)
        ring = {"done": HT.GOLD, "open": LEVEL_OPEN_RING, "locked": LEVEL_LOCKED_RING}[state]
        lit = selected or hovered
        r = LEVEL_MARKER_R + (3 if lit else 0)
        pygame.draw.circle(surf, (14, 16, 24), (cx, cy), r)
        pygame.draw.circle(surf, ring, (cx, cy), r, 6 if lit else 4)
        glyph = self._level_badge(state)
        surf.blit(glyph, glyph.get_rect(center=(cx, cy)))
        _circle, label = self._marker_rects(biome)
        plate = pygame.Surface(label.size, pygame.SRCALPHA)
        plate.fill((10, 10, 14, 200))
        surf.blit(plate, label.topleft)
        tone = getattr(HT, biome.text_tone)
        t = FONT_SMALL.render(biome.title.upper(), True, tone if state != "locked" else HT.DIM)
        surf.blit(t, (label.x + 7, label.y + 3))

    def _draw_level_panel(self, surf, save: "SaveManager", biome: "LM.Biome", mouse: Tuple[int, int]) -> None:
        g = self._panel_geometry(biome)
        panel = g["panel"]
        surf.blit(HT.plate(panel.w, panel.h, "open"), panel.topleft)
        tone = getattr(HT, biome.text_tone)
        x, w = panel.x + LEVEL_PANEL_PAD, panel.w - 2 * LEVEL_PANEL_PAD
        surf.blit(FONT_SMALL.render("ОБЛАСТЬ", True, HT.DIM), (x, panel.y + 14))
        surf.blit(FONT_TEXT.render(biome.title, True, tone), (x, panel.y + 30))
        self._draw_wrapped_text(surf, biome.subtitle, x, panel.y + 60, w, HT.DIM,
                                font=FONT_SMALL, line_h=18, max_lines=2)
        pygame.draw.line(surf, (60, 64, 76), (x, panel.y + 104), (x + w, panel.y + 104), 1)

        sel = self._sel_level
        for pos, idx in enumerate(biome.levels):
            self._draw_level_row(surf, save, idx, pos, g["rows"][pos], tone, selected=(idx == sel))

        n = len(DIFFICULTIES)
        pick = self._panel_pick(save)
        if sel is not None and not save.is_level_unlocked(sel):
            cond = FONT_SMALL.render(f"Пройди уровень {sel}, чтобы открыть", True, HT.GOLD)
            surf.blit(cond, (x, g["cond_y"]))
        eff = pick[1] if pick is not None else None
        for didx, r in enumerate(g["diffs"]):
            ok = sel is not None and save.is_difficulty_unlocked(sel, didx, n)
            hot = ok and r.collidepoint(mouse)
            if not ok:
                state = "disabled"
            elif didx == eff:
                state = "primary"
            elif hot:
                state = "pressed"
            else:
                state = "normal"
            roman = ROMAN_NUMERALS[didx] if didx < len(ROMAN_NUMERALS) else str(didx + 1)
            surf.blit(HT.button(r.w, r.h, f"{roman} {DIFFICULTIES[didx].name}", state, 1), r.topleft)
        enter = g["enter"]
        estate = "disabled" if pick is None else ("pressed" if enter.collidepoint(mouse) else "normal")  # приглушённо (решение автора)
        surf.blit(HT.button(enter.w, enter.h, "ВОЙТИ В ЗОНУ", estate, HT.scale_of("md")), enter.topleft)

    def _draw_level_row(self, surf, save: "SaveManager", idx: int, pos: int, row: pygame.Rect, tone, selected: bool) -> None:
        unlocked = save.is_level_unlocked(idx)
        if selected:
            pygame.draw.rect(surf, (34, 38, 50), row, border_radius=6)
            # закрытая строка — без красной полосы (решение автора): полоса серая
            pygame.draw.rect(surf, tone if unlocked else HT.DIM, pygame.Rect(row.x, row.y, 3, row.h))
        roman = ROMAN_NUMERALS[pos] if pos < len(ROMAN_NUMERALS) else str(pos + 1)
        color = HT.HEAD if unlocked else HT.DIM
        surf.blit(FONT_SMALL.render(roman, True, color), (row.x + 12, row.centery - 8))
        _head, _, rest = LEVELS[idx].name.partition(": ")
        name_w = row.w - 40 - 70
        surf.blit(FONT_TEXT.fit_words(rest or LEVELS[idx].name, color, name_w), (row.x + 40, row.centery - 10))
        stars = save.stars(idx) if unlocked else 0
        for k in range(3):
            cx = row.right - 14 - (2 - k) * 18
            cy = row.centery
            pts = [(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)]
            if k < stars:
                pygame.draw.polygon(surf, tone, pts)
            else:
                pygame.draw.polygon(surf, HT.OFF, pts, 1)

    def _draw_button(
        self,
        surf: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        mouse_pos: Tuple[int, int],
        base_color: Tuple[int, int, int],
        font=None,
    ) -> None:
        hovered = rect.collidepoint(mouse_pos)
        col = tuple(min(255, c + 28) for c in base_color) if hovered else base_color
        pygame.draw.rect(surf, col, rect, border_radius=8)
        pygame.draw.rect(surf, (235, 240, 250), rect, 2, border_radius=8)
        txt = (font or self.font_md).render(label, True, (255, 255, 255))
        surf.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))

    def _draw_wrapped_text(
        self,
        surf: pygame.Surface,
        text: str,
        x: int,
        y: int,
        max_w: int,
        color: Tuple[int, int, int],
        font: pygame.font.Font | None = None,
        line_h: int = 22,
        max_lines: int | None = None,
    ) -> None:
        font = font or self.font_sm
        words = text.split(" ")
        line = ""
        cy = y
        drawn = 0
        for w in words:
            test = (line + " " + w).strip()
            if font.size(test)[0] <= max_w:
                line = test
            else:
                surf.blit(font.render(line, True, color), (x, cy))
                drawn += 1
                if max_lines is not None and drawn >= max_lines:
                    return
                cy += line_h
                line = w
        if line:
            surf.blit(font.render(line, True, color), (x, cy))
