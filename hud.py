"""
Модуль hud.py — интерфейс игрока (HUD) и все игровые экраны:
меню, пауза, выбор улучшений, завершение уровня, смерть и победа.
"""

from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

import pygame
from typography import HINT_ROLE, make_font
from display import MODE_NAMES

import assets
import rankfx
import skilltree
import bestiary
import codex
from bestiary import KIND_BOSS, KIND_MONSTER, MET, MET_LABEL, UNKNOWN_TEXT, UNMET_LABEL, appears_text
from ru_plural import deaths_line
from codex import (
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

# Дерево умений: центр сетки и шаг между узлами (пиксели)
SKILL_CX = 452
SKILL_CY = 360
SKILL_CELL_X = 128
SKILL_CELL_Y = 78
SKILL_NODE_W = 118
CODEX_TABS = ("Оружие и классы", "Улучшения", "Бестиарий")  # вкладки Кодекса (шаг 23 B)
# сетка вкладки «Улучшения» (шаг 23 C)
CODEX_CARD_W, CODEX_CARD_H, CODEX_COLS, CODEX_GAP = 262, 112, 4, 10
CODEX_HEAD_H = 30
# сетка «Бестиария»: две колонки широких карточек (шаг 23 D)
BEST_COLS, BEST_CARD_W, BEST_CARD_H = 2, 536, 96
BEST_SPRITE = 60
BEST_ICON_BOX = 68  # единый бокс иконки вида в карточке бестиария (шаг 30.1, п.3а): contain, одинаковый для всех видов
# карточки «Оружие и классы» (шаг 23 E): оружие — строка, класс — с описанием стартового оружия и правила
ARSENAL_W_H, ARSENAL_C_H = 56, 84
# ключ иконки в словаре icons по виду записи (шаг 30.1, п.4б/в): спрайт ствола, бейдж класса, иконка эволюции
ARSENAL_ICON_KEY = {"weapon": "wpn:", "class": "cls:", "evolution": "evo:"}
ARSENAL_E_H = 84   # карточка эволюции: описание эффекта в две строки (шаг 26 D)
ARSENAL_LABEL = {"open": "ОТКРЫТО", "closed": "ЗАКРЫТО"}
SKILL_NODE_H = 56
SKILL_PANEL = pygame.Rect(918, 92, 340, 538)

# Выбор уровня: сетка карточек 5 x 2
LEVEL_CARD_W = 226
LEVEL_CARD_H = 230           # карточка уровня (шаг 29 C: миниатюра и условие, было 220)
LEVEL_GRID_Y = 176           # сетка уровней ниже строки классов (шаг 22 C)
CLASS_ROW_Y = 98             # строка карточек классов над выбором уровня
CLASS_CARD_W = 236
CLASS_CARD_H = 66
CLASS_CARD_GAP = 14
LEVEL_GRID_COLS = 5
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

BRANCH_COLORS: Dict[str, Tuple[int, int, int]] = {
    "core": (210, 215, 230),
    "attack": (225, 80, 90),
    "survival": (95, 205, 125),
    "mobility": (85, 205, 240),
    "loot": (245, 205, 85),
}

STAT_LABELS: Dict[str, str] = {
    "damage_mult": "Урон",
    "fire_rate_mult": "Скорострел.",
    "crit_chance_add": "Шанс крита",
    "crit_damage_mult": "Урон крита",
    "bullet_speed_mult": "Скор. пуль",
    "max_hp_add": "Макс. HP",
    "regen_add": "Регенерация",
    "level_start_heal_add": "Лечение старта",
    "damage_taken_mult": "Входящий урон",
    "move_speed_mult": "Скорость",
    "dash_cd_mult": "Перезар. рывка",
    "dash_charges_add": "Заряды рывка",
    "dash_iframes_add": "Неуяз. рывка",
    "dash_speed_mult": "Скор. рывка",
    "coin_mult": "Монеты",
    "drop_luck_mult": "Шанс дропа",
    "ammo_mult": "Патроны",
    "magnet_radius_add": "Притяжение",
    "elite_coin_add": "Монеты элиты",
    "xp_mult": "Опыт",
}

NODE_STATUS_COLORS: Dict[skilltree.NodeStatus, Tuple[int, int, int]] = {
    skilltree.NodeStatus.OWNED: (110, 240, 155),
    skilltree.NodeStatus.AVAILABLE: (110, 200, 255),
    skilltree.NodeStatus.LOCKED: (240, 150, 90),
}


def _format_bonus(stat: str, value: float) -> str:
    """Запись бонуса для сводки: множители — в процентах, прибавки — в своих единицах."""
    if skilltree.STAT_KINDS.get(stat) == "mult":
        return f"{(value - 1.0) * 100:+.0f}%"
    if stat in ("crit_chance_add", "level_start_heal_add"):
        return f"{value * 100:+.0f}%"
    if stat == "regen_add":
        return f"{value:+.1f}/с"
    if stat == "dash_iframes_add":
        return f"{value:+.1f}с"
    return f"{value:+g}"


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


def _load_ui_sprites() -> None:
    if _UI_SPRITES:
        return
    try:
        data = assets.generate_all_assets()
        for key in _UI_SPRITE_KEYS:
            _UI_SPRITES[key] = data.get(key)
    except Exception:  # графика не должна ронять игру: остаётся запасной вид
        pass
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
RIGHT_ROW_Y = (22, 46, 70, 94)  # y строк правой панели: уровень, волна, счёт, монеты
COMBO_HUD_MIN_KILLS = 3  # строка комбо показывается, начиная с трёх убийств подряд
WAVE_COLOR = (150, 205, 255)
FINAL_COLOR = (255, 150, 110)


def _shrink_to_cell(surf: pygame.Surface, max_w: int, max_h: int) -> pygame.Surface:
    """Уменьшает готовую строку, если она шире max_w или выше max_h (крайний случай при очень большом шрифте)."""
    w, h = surf.get_size()
    k = min(1.0, max_w / max(1, w), max_h / max(1, h))
    if k >= 1.0:
        return surf
    return pygame.transform.smoothscale(surf, (max(1, int(w * k)), max(1, int(h * k))))


def wave_status(wave_num: int, total_waves: int, next_wave_in: Optional[float]) -> Tuple[str, Tuple[int, int, int]]:
    """
    Одна строка статуса волны для правой панели. Номер «Волна N» — только для таймерных волн.
    При финальной волне строки с номером нет: либо «зачистите поле», либо «Финальная волна».
    """
    if next_wave_in is not None:
        return f"Волна {wave_num} • след. через {int(math.ceil(next_wave_in))}с", WAVE_COLOR
    if wave_num < total_waves:
        return "Финальная волна: зачистите поле", FINAL_COLOR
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
DAMAGE_GROUP_COL = {
    "weapon": (255, 190, 90),       # тёплый — стволы
    "evolution": (200, 140, 255),   # фиолетовый — эволюции
    "consumable": (120, 200, 255),  # голубой — орбитальный удар
    "other": (150, 160, 175),       # серый — лужи, дрон, прочее
}


class HUD:
    """Отрисовка интерфейса и интерактивных кнопок."""

    def __init__(self, screen_w: int, screen_h: int) -> None:
        self.w = screen_w
        self.h = screen_h
        self.alt_theme = False  # выставляет Game из save.alt_theme (шаг 27 F)
        # шрифты — из единой системы (typography.py, шаг 29б): роли и размеры в одном месте
        self.font_xs = make_font("xs")
        self.font_sm = make_font("sm")
        self.font_md = make_font("md")
        self.font_lg = make_font("lg")
        self.font_xl = make_font("xl")
        self.font_tiny = make_font("tiny")  # запасной для правой панели HUD
        self.font_hint = make_font(HINT_ROLE)  # подсказка на итогах забега (шаг 29б)

        # Прямоугольники кликабельных элементов
        # Ширина кнопок не меньше прежней, но и не уже подписи: шрифт на машине игрока может быть шире
        self.menu_start_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ИГРАТЬ", 260), 56)
        self.menu_quit_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ВЫХОД", 260), 48)
        self.restart_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ИГРАТЬ СНОВА", 260), 54)
        self.gameover_menu_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "В МЕНЮ", 260), 48)
        self.hint_rect = pygame.Rect(0, 0, 0, 0)   # строка подсказки на итогах: клик ведёт в Кодекс (шаг 29 D)
        self.bestiary_focus = ""                   # карточка Бестиария, выделенная переходом из подсказки (шаг 29 D)
        self.next_level_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "СЛЕДУЮЩИЙ УРОВЕНЬ [Enter]", 340), 54)
        self.upgrade_rects: List[pygame.Rect] = []
        self.shop_rects: List[pygame.Rect] = []
        # Экраны дерева умений и выбора уровня
        self.menu_skills_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "ДЕРЕВО УМЕНИЙ", 260), 48)
        self.skill_back_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАЗАД [Esc]", 200), 48)
        self.level_back_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАЗАД [Esc]", 260), 48)
        self.level_assets: Optional[Dict[str, object]] = None  # assets для миниатюр уровня (main задаёт при старте)
        self._mini_cache: Dict[Tuple[int, int, int, bool], pygame.Surface] = {}  # миниатюры: собираются раз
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
        self.pause_settings_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАСТРОЙКИ", 300), 48)
        self.pause_menu_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "В ГЛАВНОЕ МЕНЮ", 300), 48)
        self.settings_back_rect = pygame.Rect(0, 0, _btn_w(self.font_md, "НАЗАД [Esc]", 260), 48)
        self.skill_node_rects: Dict[str, pygame.Rect] = {}
        self.level_card_rects: List[pygame.Rect] = []
        self.class_card_rects: List[pygame.Rect] = []
        self.level_diff_rects: List[Tuple[pygame.Rect, int, int]] = []  # (кнопка, level_idx, diff_idx)
        self._skill_selected: Optional[str] = None
        self._click_state: Dict[str, Tuple[bool, int]] = {}
        self._release_state: Dict[str, Tuple[bool, bool, int]] = {}  # (нажата, армирован, время)

    def _draw_combo(self, surf: pygame.Surface, mult: float, decay: float, flash: float) -> None:
        """Строка «КОМБО xN» и полоска затухания. На вехе x2/x3 показатель вспыхивает и увеличивается."""
        color = (255, 214, 92) if flash <= 0.0 else (255, 255, 255)
        txt = self.font_md.render(f"КОМБО x{mult:.2f}", True, color)
        if flash > 0.0:
            k = 1.0 + 0.35 * flash
            txt = pygame.transform.smoothscale(txt, (int(txt.get_width() * k), int(txt.get_height() * k)))
        surf.blit(txt, (18, 132))
        # полоска затухания: доля оставшихся до сброса секунд
        bar_w = 230
        pygame.draw.rect(surf, (38, 32, 20), (18, 166, bar_w, 8), border_radius=3)
        fill = int(bar_w * max(0.0, min(1.0, decay)))
        if fill > 0:
            pygame.draw.rect(surf, (255, 180, 60), (18, 166, fill, 8), border_radius=3)

    def _fit_line(self, text: str, color: Tuple[int, int, int], small_first: bool = False) -> pygame.Surface:
        """
        Строка правой панели, не шире PANEL_INNER_W и не выше PANEL_ROW_H: сначала крупный шрифт,
        потом мелкий, в крайнем случае обрезка с многоточием. Если даже мелкий шрифт выше строки
        (очень большой масштаб), готовая строка уменьшается до размеров ячейки: соседние строки не наезжают.
        """
        fonts = (self.font_xs, self.font_sm) if small_first else (self.font_sm, self.font_xs)
        for font in fonts + (self.font_tiny,):
            surf = font.render(text, True, color)
            if surf.get_width() <= PANEL_INNER_W and surf.get_height() <= PANEL_ROW_H:
                return surf
        # Сначала уменьшаем всю строку (число таймера не теряется); обрезка — только если сжатие слишком сильное
        whole = _shrink_to_cell(self.font_tiny.render(text, True, color), PANEL_INNER_W, PANEL_ROW_H)
        if whole.get_width() * 2 >= self.font_tiny.size(text)[0]:
            return whole
        cut = text
        while cut and self.font_tiny.size(cut + "…")[0] > PANEL_INNER_W:
            cut = cut[:-1]
        return _shrink_to_cell(self.font_tiny.render(cut + "…", True, color), PANEL_INNER_W, PANEL_ROW_H)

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
        return [
            (RIGHT_ROW_Y[0], self._fit_line(level_name, (255, 215, 110))),
            (RIGHT_ROW_Y[1], self._fit_line(status_text, status_col)),
            (RIGHT_ROW_Y[2], self._fit_line(f"Счёт: {score}", (130, 245, 175))),
            (RIGHT_ROW_Y[3], self._fit_line(f"Монеты: {coins}", (255, 210, 80), small_first=True)),
        ]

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
    ) -> None:
        """weapon_open — функция wid -> bool из прогресса; None — всё оружие считается открытым."""
        """Рисует боевой HUD поверх экрана. next_wave_in — секунды до следующей таймерной волны (None — финальная).
        combo_* — комбо-множитель: множитель, число убийств, доля оставшегося времени (0..1), вспышка вехи (0..1)."""
        # --- Левый верхний угол: HP, XP, Рывок ---
        panel = pygame.Surface((290, 108), pygame.SRCALPHA)
        panel.fill((14, 16, 22, 185))
        surf.blit(panel, (14, 14))
        pygame.draw.rect(surf, (60, 68, 86), (14, 14, 290, 108), 2, border_radius=6)

        # Полоса HP
        hp_ratio = max(0.0, min(1.0, player.hp / max(1.0, player.max_hp)))
        pygame.draw.rect(surf, (38, 22, 26), (26, 26, 266, 22), border_radius=4)
        pygame.draw.rect(surf, (220, 52, 62), (26, 26, int(266 * hp_ratio), 22), border_radius=4)
        hp_txt = self.font_sm.render(f"HP: {int(player.hp)} / {int(player.max_hp)}", True, (250, 250, 255))
        surf.blit(hp_txt, (34, 28))

        # Полоса опыта + Уровень
        xp_ratio = max(0.0, min(1.0, player.xp / max(1, player.xp_to_next)))
        pygame.draw.rect(surf, (20, 32, 46), (26, 56, 266, 18), border_radius=4)
        pygame.draw.rect(surf, (70, 195, 255), (26, 56, int(266 * xp_ratio), 18), border_radius=4)
        xp_txt = self.font_xs.render(f"Ур. {player.level}  ({player.xp}/{player.xp_to_next} XP)", True, (235, 248, 255))
        surf.blit(xp_txt, (34, 57))

        # Индикатор рывка с зарядами (двойной рывок из магазина)
        dash_ready = player.dash_charges > 0
        dash_col = (100, 235, 200) if dash_ready else (130, 140, 160)
        charges = f" x{player.dash_charges}" if player.max_dash_charges > 1 else ""
        dash_label = f"РЫВОК [Space]: ГОТОВ{charges}" if dash_ready else f"РЫВОК: {max(0.0, player.dash_cd_timer):.1f}с"
        surf.blit(self.font_xs.render(dash_label, True, dash_col), (26, 84))

        # Класс под левой панелью; у Берсерка — короткая заметка правила (шаг 22 C)
        spec = CHARACTER_CLASSES.get(getattr(player, "char_class", "rifleman"), CHARACTER_CLASSES["rifleman"])
        surf.blit(self.font_xs.render(f"КЛАСС: {spec.name}", True, (255, 215, 110)), (16, 128))
        if spec.cid == "berserker":
            surf.blit(self.font_xs.render(spec.rule, True, (255, 150, 120)), (16, 146))

        # Комбо-множитель под левой панелью: «КОМБО xN», полоска затухания сжимается за 3 с без убийств
        if combo_count >= COMBO_HUD_MIN_KILLS:
            self._draw_combo(surf, combo_mult, combo_decay, combo_flash)

        # --- Правый верхний угол: уровень, волна, счёт, монеты ---
        rpanel = pygame.Surface((260, 104), pygame.SRCALPHA)
        rpanel.fill((14, 16, 22, 185))
        rx = self.w - 274
        surf.blit(rpanel, (rx, 14))
        pygame.draw.rect(surf, (60, 68, 86), (rx, 14, 260, 104), 2, border_radius=6)
        for row_y, row in self.right_panel_rows(level_name, wave_num, total_waves, next_wave_in, player.score, player.coins):
            surf.blit(row, (rx + 12, row_y))

        # --- Полоса Босса ---
        if boss is not None and not boss.dead:
            bw = 480
            bx = (self.w - bw) // 2
            by = 18
            pygame.draw.rect(surf, (20, 16, 22), (bx - 4, by - 4, bw + 8, 38), border_radius=6)
            pygame.draw.rect(surf, (190, 45, 70), (bx - 4, by - 4, bw + 8, 38), 2, border_radius=6)
            bratio = max(0.0, boss.hp / max(1.0, boss.max_hp))
            bar_col = (210, 35, 65) if boss.phase == 1 else (255, 85, 35)
            pygame.draw.rect(surf, (45, 20, 28), (bx, by + 16, bw, 14), border_radius=3)
            pygame.draw.rect(surf, bar_col, (bx, by + 16, int(bw * bratio), 14), border_radius=3)
            phase_txt = "ФАЗА II: ЯРОСТЬ" if boss.phase == 2 else "ФАЗА I"
            btitle = self.font_xs.render(f"{boss.display_name} ({phase_txt}) — {int(boss.hp)}/{int(boss.max_hp)}", True, (255, 230, 230))
            surf.blit(btitle, (bx + 4, by - 1))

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
            spin_col = (120, 128, 145) if spin < 0.99 else (255, 205, 90)
            pygame.draw.rect(surf, spin_col, (bar_x, bar_y, int(bar_w * spin), 8), border_radius=3)
            label = "МИНИГАН: ПОЛНЫЙ РАЗГОН" if spin >= 0.99 else f"РАЗГОН: {int(spin * 100)}%"
            surf.blit(self.font_xs.render(label, True, spin_col), (bar_x, bar_y - 15))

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
            name_col = (240, 240, 245) if usable else ((95, 100, 112) if owned else (80, 86, 100))
            name_txt = self.font_xs.render(label, True, name_col)
            if name_txt.get_width() > slot_w - 12:
                name_txt = pygame.transform.smoothscale(name_txt, (slot_w - 12, name_txt.get_height()))
            surf.blit(name_txt, (x + 6, sy0 + 4))
            if owned:
                wspr = weapon_sprites.get(wid)
                if wspr is not None:
                    spr = wspr if usable else wspr.copy()
                    if not usable:
                        spr.set_alpha(60)
                    surf.blit(spr, (x + 8, sy0 + 24))

            if evo_uid:
                etxt = self.font_xs.render("ЭВО: " + EVOLUTION_MAP[evo_uid].name, True, (255, 226, 110))
                if etxt.get_width() > slot_w - 12:
                    etxt = pygame.transform.smoothscale(etxt, (slot_w - 12, etxt.get_height()))
                surf.blit(etxt, (x + 6, sy0 + slot_h - etxt.get_height() - 3))

            if not owned:
                ammo_str, ammo_col = "—", (80, 86, 100)
            elif spec.infinite_ammo:
                ammo_str, ammo_col = "inf", (140, 245, 175)  # ∞ нет в шрифте по умолчанию (шаг 27 E, пустой квадрат)
            else:
                ammo_str = str(player.ammo.get(wid, 0))
                ammo_col = (140, 245, 175) if player.ammo.get(wid, 0) > 0 else (235, 80, 80)
            atxt = self.font_sm.render(ammo_str, True, ammo_col)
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
        surf.blit(self.font_xs.render("РАСХОДНИКИ", True, (255, 215, 110)), (px + 10, py + 8))

        dim = (95, 100, 112)
        ok = (140, 245, 175)
        y = py + 30

        def row(label: str, value: str, col, bar: float = -1.0) -> None:
            nonlocal y
            surf.blit(self.font_xs.render(label, True, (215, 222, 235) if col != dim else dim), (px + 10, y))
            vtxt = self.font_xs.render(value, True, col)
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
                row("[Q] орбитальный удар", f"{player.orbital_cd:.1f}с", (150, 190, 230), bar=1.0 - frac)
            else:
                row("[Q] орбитальный удар", "ГОТОВ", ok)
        else:
            row("[Q] орбитальный удар", "не куплено", dim)

        if player.shop_rank("time_dilation") > 0:
            if player.slowmo_timer > 0.0:
                row("[E] замедление", f"ДЕЙСТВУЕТ {player.slowmo_timer:.1f}с", (150, 220, 255))
            elif player.slowmo_cd > 0.0:
                frac = player.slowmo_cd / max(0.01, player.slowmo_cd_total)
                row("[E] замедление", f"{player.slowmo_cd:.1f}с", (150, 190, 230), bar=1.0 - frac)
            else:
                row("[E] замедление", "ГОТОВ", ok)
        else:
            row("[E] замедление", "не куплено", dim)

    def draw_floor_timer(self, surf: pygame.Surface, sx: int, sy: int, ttl: float, now_ms: int) -> None:
        """Таймер оружия на полу (шаг 27 E): целые секунды крупно, десятые мельче («20», «19,4»).
        Последние 5 секунд — красным и мигает (пропуск кадров раз в 150 мс)."""
        tenths = max(0, int(ttl * 10 + 1e-9))
        whole, frac = tenths // 10, tenths % 10
        urgent = ttl <= 5.0
        if urgent and (now_ms // 150) % 2 == 1:
            return  # мигание: в «выключенной» фазе число не рисуем
        col = (255, 80, 80) if urgent else (255, 236, 180)
        w_txt = self.font_md.render(str(whole), True, col)
        f_txt = self.font_xs.render(f",{frac}", True, col)
        x0 = sx - (w_txt.get_width() + f_txt.get_width()) // 2
        y = sy - 48
        surf.blit(w_txt, (x0, y))
        surf.blit(f_txt, (x0 + w_txt.get_width(), y + 6))

    def draw_replace_hold(self, surf: pygame.Surface, sx: int, sy: int, ratio: float) -> None:
        """Полоска удержания замены под дропом (шаг 27 E): растёт за REPLACE_HOLD_S; при 100% — цифры работают как замена."""
        bw, bh = 60, 7
        x, y = sx - bw // 2, sy + 22
        pygame.draw.rect(surf, (18, 20, 26), (x - 2, y - 2, bw + 4, bh + 4), border_radius=3)
        fill_col = (255, 205, 90) if ratio >= 1.0 else (150, 160, 185)
        pygame.draw.rect(surf, fill_col, (x, y, int(bw * max(0.0, min(1.0, ratio))), bh), border_radius=2)
        lbl = self.font_xs.render("ЗАМЕНА: F + 1–4" if ratio >= 1.0 else "удерживай F", True, fill_col)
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
        self.menu_skills_rect.center = (self.w // 2, 428)  # одна кнопка в ряду (шаг 30.1, п.3г)
        self.menu_settings_rect.center = (self.w // 2 - 150, 500)
        self.menu_quit_rect.center = (self.w // 2 + 150, 500)
        self.menu_codex_rect.center = (self.w // 2, 572)
        self._draw_menu_button(surf, self.menu_codex_rect, "КОДЕКС [C]", mouse_pos, (55, 62, 78), key="codex", fx=fx, focus=focus)
        hint = self.font_xs.render("Улучшения, монстры, оружие и классы — клавиша C", True, (150, 165, 190))
        surf.blit(hint, (self.w // 2 - hint.get_width() // 2, 610))
        self._draw_menu_button(surf, self.menu_start_rect, "ИГРАТЬ", mouse_pos, (195, 48, 60), primary=True, key="start", fx=fx, focus=focus)
        self._draw_menu_button(surf, self.menu_skills_rect, "ДЕРЕВО УМЕНИЙ", mouse_pos, (55, 62, 78), key="skills", fx=fx, focus=focus)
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
        """Оверлей паузы с кнопками «Настройки» и «В главное меню» (rect — pause_settings_rect, pause_menu_rect)."""
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((10, 12, 18, 175))
        surf.blit(overlay, (0, 0))
        t1 = self.font_lg.render("ПАУЗА", True, (245, 245, 250))
        t2 = self.font_sm.render("Нажмите Esc или P чтобы продолжить • R — рестарт", True, (190, 200, 220))
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, self.h // 2 - 50))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, self.h // 2 + 16))
        mouse = pygame.mouse.get_pos()
        self.pause_settings_rect.center = (self.w // 2, self.h // 2 + 84)
        self.pause_menu_rect.center = (self.w // 2, self.h // 2 + 144)
        self._draw_button(surf, self.pause_settings_rect, "НАСТРОЙКИ", mouse, (55, 62, 78))
        self._draw_button(surf, self.pause_menu_rect, "В ГЛАВНОЕ МЕНЮ", mouse, (55, 62, 78))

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
        d_label = self.font_sm.render("Режим экрана (Alt+Enter):", True, (235, 240, 250))
        d_state = self.font_sm.render(d_txt, True, (120, 200, 255))
        surf.blit(d_label, (disp_rect.x + 14, disp_rect.centery - d_label.get_height() // 2))
        surf.blit(d_state, (disp_rect.right - d_state.get_width() - 14, disp_rect.centery - d_state.get_height() // 2))

        self.settings_back_rect.center = (self.w // 2, self.h - 60)
        self._draw_button(surf, self.settings_back_rect, "НАЗАД [Esc]", mouse_pos, (55, 62, 78))

    def _paint_upgrade_card(self, surf, rect: pygame.Rect, upg, cur_lvl: int, hovered: bool, icon, syn_active: bool = False) -> None:
        """Карточка улучшения в локальных координатах rect: фон, иконка, ранг, название, описание, следующий ранг.

        Пометка «синергия: …» — сверху по центру, у обоих участников пары; ярче, когда пара уже активна.
        """
        bg = (44, 52, 72) if hovered else (28, 33, 46)
        border = (255, 215, 85) if hovered else (80, 92, 118)
        pygame.draw.rect(surf, bg, rect, border_radius=10)
        pygame.draw.rect(surf, border, rect, 2, border_radius=10)

        if icon is not None:
            surf.blit(icon, (rect.centerx - 20, rect.y + 22))
        # пометка синергии рисуется после фона: иначе фон стирает её
        for syn in SYNERGIES_BY_UPGRADE.get(upg.uid, [])[:1]:
            col = (230, 170, 255) if syn_active else (170, 140, 210)
            note = self.font_xs.render(f"синергия: {syn.name}", True, col)
            surf.blit(note, (rect.centerx - note.get_width() // 2, rect.y + 6))

        lvl_txt = self.font_xs.render(f"Ранг {cur_lvl} → {cur_lvl + 1} / {upg.max_level}", True, (130, 230, 255))
        surf.blit(lvl_txt, (rect.centerx - lvl_txt.get_width() // 2, rect.y + 72))

        name_txt = self.font_md.render(upg.name, True, (250, 250, 255))
        surf.blit(name_txt, (rect.centerx - name_txt.get_width() // 2, rect.y + 100))

        self._draw_wrapped_text(surf, upg.description, rect.x + 16, rect.y + 140, rect.w - 32, (200, 210, 225))

        # Что даёт следующий ранг (значения из тех же формул, что и в игре)
        pygame.draw.line(surf, (60, 70, 92), (rect.x + 16, rect.y + 206), (rect.right - 16, rect.y + 206))
        self._draw_wrapped_text(
            surf, rankfx.upgrade_next_rank(upg.uid, cur_lvl), rect.x + 16, rect.y + 212,
            rect.w - 32, (130, 230, 255), font=self.font_xs, line_h=15, max_lines=3,
        )


    def _paint_evolution_card(self, surf, rect: pygame.Rect, evo: EvolutionDef, hovered: bool, icon=None) -> None:
        """Карточка эволюции: золотая рамка, иконка по рецепту (шаг 30.1, п.3в — тот же бокс 40×40, что у улучшений),
        название, формула рецепта и что меняет. Раскладка по вертикали — как у карточки улучшения."""
        bg = (66, 52, 22) if hovered else (44, 35, 16)
        border = (255, 226, 110) if hovered else (226, 186, 80)
        pygame.draw.rect(surf, bg, rect, border_radius=10)
        pygame.draw.rect(surf, border, rect, 3, border_radius=10)
        tag = self.font_xs.render("ЭВОЛЮЦИЯ", True, (255, 226, 110))
        surf.blit(tag, (rect.centerx - tag.get_width() // 2, rect.y + 6))
        if icon is not None:
            surf.blit(icon, (rect.centerx - 20, rect.y + 22))
        name = self.font_md.render(evo.name, True, (255, 246, 214))
        surf.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 70))
        self._draw_wrapped_text(
            surf, "Рецепт: " + evo.formula, rect.x + 16, rect.y + 100, rect.w - 32,
            (236, 214, 150), font=self.font_xs, line_h=15, max_lines=2,
        )
        pygame.draw.line(surf, (110, 90, 46), (rect.x + 16, rect.y + 138), (rect.right - 16, rect.y + 138))
        self._draw_wrapped_text(
            surf, evo.effect, rect.x + 16, rect.y + 146, rect.w - 32, (240, 232, 210),
            font=self.font_xs, line_h=16, max_lines=6,
        )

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
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((10, 12, 20, 200))
        surf.blit(overlay, (0, 0))

        title = self.font_lg.render(f"УРОВЕНЬ {player.level}!", True, (255, 220, 90))
        sub = self.font_sm.render("Выберите одно улучшение (клик или клавиши 1, 2, 3):", True, (215, 225, 240))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 95))
        surf.blit(sub, (self.w // 2 - sub.get_width() // 2, 158))

        card_w, card_h = 250, 280
        gap = 24
        total = len(choices) * card_w + max(0, len(choices) - 1) * gap
        x0 = (self.w - total) // 2
        y0 = 215
        self.upgrade_rects = []

        for idx, upg in enumerate(choices):
            rect = pygame.Rect(x0 + idx * (card_w + gap), y0, card_w, card_h)
            self.upgrade_rects.append(rect)
            banished = player.upgrades.is_banished(upg.uid)
            hovered = rect.collidepoint(mouse_pos) and not banished
            cur_lvl = player.upgrades.get_level(upg.uid)
            syn_active = any(player.upgrades.has_synergy(s.uid) for s in SYNERGIES_BY_UPGRADE.get(upg.uid, []))
            # Статическая часть карточки — в кэшированном слое; меняется только при ранге, наведении, исключении или синергии
            key = ("upgrade_card_layer", upg.uid, card_w, card_h, cur_lvl, hovered, banished, syn_active)
            layer = _UI_CACHE.get(key)
            if layer is None:
                layer = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
                if is_evolution(upg):
                    self._paint_evolution_card(layer, pygame.Rect(0, 0, card_w, card_h), upg, hovered, icons.get(f"evo:{upg.uid}"))
                else:
                    self._paint_upgrade_card(layer, pygame.Rect(0, 0, card_w, card_h), upg, cur_lvl, hovered, icons.get(upg.uid), syn_active)
                if banished:
                    self._paint_banished(layer, pygame.Rect(0, 0, card_w, card_h))
                if len(_UI_CACHE) > 400:
                    _UI_CACHE.clear()
                _UI_CACHE[key] = layer
            surf.blit(layer, rect.topleft)
            hint_col = (110, 118, 135) if banished else (255, 210, 95)
            key_hint = self.font_xs.render(f"Клавиша [{idx + 1}]", True, hint_col)
            surf.blit(key_hint, (rect.centerx - key_hint.get_width() // 2, rect.bottom - 22))

        # Ряд подсказок клавиш: R — переброс, X — исключить, Tab — пропуск (всегда доступен)
        reroll_col = (130, 230, 255) if reroll_enabled else (110, 118, 135)
        banish_col = (255, 150, 110) if banish_left > 0 else (110, 118, 135)
        self._draw_key_row(
            surf,
            y0 + card_h + 22,
            [
                (f"[R] Переброс (осталось: {max(0, rerolls_left)})", reroll_col),
                (f"[X] Исключить (осталось: {max(0, banish_left)})", banish_col),
                ("[Tab] Пропустить", (255, 210, 95)),
            ],
        )

    def draw_monster_banner(self, surf: pygame.Surface, name: str, danger: str, time_left: float) -> None:
        """Презентация нового вида (шаг 30 V): «ВИД: ИМЯ» и строка «опасен», под баннером синергии.
        Гаснет за последние 0.4 с, как баннер синергии."""
        alpha = int(255 * min(1.0, max(0.0, time_left) / 0.4))
        title = self.font_md.render(f"НОВЫЙ ВИД: {name}", True, (255, 190, 120))
        sub = self.font_xs.render(danger, True, (225, 220, 215))
        w = max(title.get_width(), sub.get_width()) + 40
        h = title.get_height() + sub.get_height() + 16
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
        title = self.font_md.render(f"СИНЕРГИЯ: {name}", True, (240, 190, 255))
        sub = self.font_xs.render(effect, True, (215, 215, 230))
        w = max(title.get_width(), sub.get_width()) + 40
        h = title.get_height() + sub.get_height() + 16
        panel = pygame.Surface((w, h), pygame.SRCALPHA)
        panel.fill((20, 14, 30, 200))
        pygame.draw.rect(panel, (170, 110, 220), panel.get_rect(), 2, border_radius=8)
        panel.blit(title, (w // 2 - title.get_width() // 2, 6))
        panel.blit(sub, (w // 2 - sub.get_width() // 2, 6 + title.get_height() + 2))
        panel.set_alpha(alpha)
        surf.blit(panel, (self.w // 2 - w // 2, 92))

    def _paint_banished(self, surf, rect: pygame.Rect) -> None:
        """Исключённая карточка: затемнение, красно-серая перечёркивающая линия и метка «ИСКЛЮЧЕНО»."""
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        shade.fill((22, 22, 26, 215))
        surf.blit(shade, rect.topleft)
        line_col = (150, 80, 80)
        pygame.draw.line(surf, line_col, (rect.x + 6, rect.y + 6), (rect.right - 6, rect.bottom - 6), 3)
        pygame.draw.line(surf, line_col, (rect.right - 6, rect.y + 6), (rect.x + 6, rect.bottom - 6), 3)
        label = self.font_sm.render("ИСКЛЮЧЕНО", True, (230, 130, 130))
        plate = label.get_rect(center=rect.center).inflate(16, 8)
        pygame.draw.rect(surf, (18, 18, 22), plate, border_radius=6)
        pygame.draw.rect(surf, line_col, plate, 1, border_radius=6)
        surf.blit(label, label.get_rect(center=rect.center))

    def _draw_key_row(self, surf: pygame.Surface, y: int, segments: List[Tuple[str, Tuple[int, int, int]]]) -> None:
        """Подсказки клавиш в одну строку по центру экрана, каждая своим цветом."""
        rendered = [self.font_sm.render(text, True, col) for text, col in segments]
        gap = 56
        total = sum(s.get_width() for s in rendered) + gap * max(0, len(rendered) - 1)
        x = self.w // 2 - total // 2
        for s in rendered:
            surf.blit(s, (x, y))
            x += s.get_width() + gap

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
        hint: Optional[Dict[str, str]] = None,
    ) -> None:
        """Экран итогов забега (шаг 27 C): смерть или победа.

        Читает словарь телеметрии забега run (RunTelemetry.to_dict(), тот же, что сохраняется в progress.json).
        Слева — сводка и урон по источникам, справа — топ-5 и убийства по типам; внизу кнопки и версия.
        """
        overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        overlay.fill((14, 10, 14, 215))
        surf.blit(overlay, (0, 0))
        run = run or {}

        title_text = "ПОБЕДА!" if victory else "ВЫ ПОГИБЛИ"
        title_col = (255, 215, 80) if victory else (235, 65, 70)
        t1 = self.font_xl.render(title_text, True, title_col)
        sub = "Владыка повержен — арена зачищена!" if victory else f"Вы пали на уровне {level_num}"
        t2 = self.font_md.render(sub, True, (230, 230, 240))
        surf.blit(t1, (self.w // 2 - t1.get_width() // 2, 22))
        surf.blit(t2, (self.w // 2 - t2.get_width() // 2, 96))

        # подсказка по данным забега (шаг 29 D): одна строка, клик ведёт на карточку врага в Кодексе
        self.hint_rect = pygame.Rect(0, 0, 0, 0)
        if hint:
            line = f"{hint['text']}   — открыть в Кодексе"  # без «→»: в шрифте нет глифа (шаг 29 D)
            ht = self.font_hint.render(line, True, (255, 210, 120))
            hx, hy = self.w // 2 - ht.get_width() // 2, 118
            self.hint_rect = pygame.Rect(hx - 8, hy - 4, ht.get_width() + 16, ht.get_height() + 8)
            if self.hint_rect.collidepoint(mouse_pos):
                pygame.draw.rect(surf, (42, 34, 30), self.hint_rect, border_radius=6)
            surf.blit(ht, (hx, hy))

        # --- левая панель: сводка ---
        left = pygame.Rect(40, 140, 560, 500)
        self._panel(surf, left)
        x0, x1 = left.x + 18, left.right - 18
        head = self.font_md.render("ИТОГИ ЗАБЕГА", True, (235, 170, 90))
        surf.blit(head, (x0, left.y + 10))
        run_time = float(run.get("run_time", 0.0) or 0.0)
        surf.blit(self.font_sm.render(f"Уровень: {level_num}     Время: {_fmt_mmss(run_time)}", True, (200, 210, 225)), (x0, left.y + 48))
        surf.blit(self.font_sm.render(
            f"Счёт: {player.score}     Убито: {player.kills}     Уровень героя: {player.level}",
            True, (200, 210, 225)), (x0, left.y + 72))

        death = run.get("death")
        if victory or not death:
            line, col = ("Смертей в забеге не было", (120, 230, 160)) if not death else ("", (0, 0, 0))
        else:
            killer = death.get("killer") or ""
            spec = MONSTER_SPECS.get(killer)
            who = spec.name if spec is not None else (killer or str(death.get("source", "неизвестно")))
            t_death = f"{float(death.get('time', 0.0)):.1f}".replace(".", ",")  # запятая, как в HUD («17,4»)
            line = f"Погиб: {who} ({death.get('source', 'неизвестно')}), ур. {death.get('level', level_num)}, {t_death} с"
            col = (235, 110, 110)
        if line:
            surf.blit(self.font_xs.render(line, True, col), (x0, left.y + 98))
        cur = WEAPONS.get(death.get("weapon")) if death and not victory else None
        if cur is not None:
            surf.blit(self.font_xs.render(f"В руках в момент смерти: {cur.name}", True, (170, 178, 195)), (x0, left.y + 116))

        # урон по источникам: доли от суммы
        dmg = run.get("damage", {}) or {}
        surf.blit(self.font_xs.render("УРОН ПО ИСТОЧНИКАМ", True, (235, 170, 90)), (x0, left.y + 144))
        total = sum(float(dmg.get(g, 0.0)) for g in DAMAGE_GROUP_ORDER) or 1.0
        for i, g in enumerate(DAMAGE_GROUP_ORDER):
            v = float(dmg.get(g, 0.0))
            y = left.y + 166 + i * 24
            surf.blit(self.font_xs.render(GROUP_LABEL_RU[g], True, (215, 222, 235)), (x0, y + 2))
            bx, bw = x0 + 96, 280
            pygame.draw.rect(surf, (30, 34, 44), (bx, y + 4, bw, 10), border_radius=3)
            frac = v / total
            if frac > 0.0:
                pygame.draw.rect(surf, DAMAGE_GROUP_COL[g], (bx, y + 4, max(3, int(bw * frac)), 10), border_radius=3)
            vt = self.font_xs.render(f"{int(round(v))}  ({int(round(100 * frac))}%)", True, (220, 226, 240))
            surf.blit(vt, (x1 - vt.get_width(), y + 2))

        # носил / стрелял по каждому оружию
        carry = run.get("carry_time", {}) or {}
        fire = run.get("fire_time", {}) or {}
        surf.blit(self.font_xs.render("НОСИЛ / СТРЕЛЯЛ", True, (235, 170, 90)), (x0, left.y + 294))
        order = sorted(carry.keys(), key=lambda w: -float(carry[w]))[:6]
        if not order:
            surf.blit(self.font_xs.render("оружие не использовалось", True, (130, 138, 155)), (x0, left.y + 316))
        for i, wid in enumerate(order):
            spec = WEAPONS.get(wid)
            name = spec.name if spec is not None else wid
            y = left.y + 316 + i * 22
            surf.blit(self.font_xs.render(name, True, (230, 232, 240)), (x0, y))
            rt = self.font_xs.render(
                f"носил {_fmt_mmss(float(carry[wid]))}   стрелял {_fmt_mmss(float(fire.get(wid, 0.0)))}",
                True, (170, 178, 195))
            surf.blit(rt, (x1 - rt.get_width(), y))

        ver = self.font_xs.render(f"версия {VERSION}", True, (110, 118, 135))
        surf.blit(ver, (x1 - ver.get_width(), left.bottom - 22))

        # --- правая колонка: топ-5 и убийства ---
        if entries:
            panel = pygame.Rect(self.w - 345, 140, 315, 250)
            self._panel(surf, panel)
            head5 = self.font_md.render("ТОП-5 ЗАБЕГОВ", True, (235, 170, 90))
            surf.blit(head5, (panel.centerx - head5.get_width() // 2, panel.y + 12))
            for i, e in enumerate(entries[:5]):
                y = panel.y + 56 + i * 36
                is_current = e.score == player.score and e.kills == player.kills
                col = (255, 210, 80) if is_current else (220, 226, 240)
                surf.blit(self.font_sm.render(f"{i + 1}.", True, col), (panel.x + 16, y))
                surf.blit(self.font_sm.render(str(e.score), True, col), (panel.x + 55, y))
                info = self.font_xs.render(f"герой ур.{e.hero_level} • лв.{e.reached_level}", True, (150, 160, 185))
                surf.blit(info, (panel.x + 150, y + 3))

        kills_top = 402 if entries else 140  # без топ-5 блок убийств поднимается, без дыры справа
        kills_panel = pygame.Rect(self.w - 345, kills_top, 315, 238 if entries else 500)
        self._panel(surf, kills_panel)
        surf.blit(self.font_xs.render("УБИЙСТВА ПО ТИПАМ", True, (235, 170, 90)), (kills_panel.x + 16, kills_panel.y + 12))
        kills = run.get("kills", {}) or {}
        ranked = sorted(kills.items(), key=lambda kv: (-int(kv[1]), kv[0]))[:7]
        if not ranked:
            surf.blit(self.font_xs.render("убийств нет", True, (130, 138, 155)), (kills_panel.x + 16, kills_panel.y + 40))
        for i, (mtype, cnt) in enumerate(ranked):
            spec = MONSTER_SPECS.get(mtype)
            name = spec.name if spec is not None else "Неизвестный вид"  # без сырых ключей в итогах (шаг 30, часть 2)
            y = kills_panel.y + 36 + i * 22
            surf.blit(self.font_xs.render(name, True, (220, 226, 240)), (kills_panel.x + 16, y))
            ct = self.font_xs.render(str(cnt), True, (255, 210, 80))
            surf.blit(ct, (kills_panel.right - 16 - ct.get_width(), y))
        shield_kills = int(run.get("shield_homing_kills", 0) or 0)
        surf.blit(self.font_xs.render(f"щитоносцы, сбитые наводкой: {shield_kills}", True, (150, 160, 185)),
                  (kills_panel.x + 16, kills_panel.bottom - 24))

        # --- кнопки ---
        self.restart_rect.center = (self.w // 2 - 160, 676)
        self._draw_button(surf, self.restart_rect, "ЗАНОВО", mouse_pos, (195, 52, 65))
        self.gameover_menu_rect.center = (self.w // 2 + 160, 676)
        self._draw_button(surf, self.gameover_menu_rect, "В МЕНЮ", mouse_pos, (55, 62, 78))

    @staticmethod
    def _panel(surf: pygame.Surface, rect: pygame.Rect) -> None:
        """Панель в стиле главного меню: тёмная заливка, тонкая рамка, скругление."""
        pygame.draw.rect(surf, (24, 28, 40), rect, border_radius=10)
        pygame.draw.rect(surf, (60, 68, 86), rect, 2, border_radius=10)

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
            t = self.font_xs.render(line, True, (130, 230, 255))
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

        self._draw_wrapped_text(
            surf, item.description, rect.x + pad, rect.y + 42, rect.w - 2 * pad,
            (110, 110, 120) if locked else (200, 210, 225),
            font=self.font_xs, line_h=15, max_lines=3 if locked else 4,
        )

        bottom = rect.bottom - 26  # верх нижней строки
        if locked:
            req_name = SHOP_MAP[item.requires].name
            self._draw_wrapped_text(
                surf, f"Требуется: {req_name}", rect.x + pad, rect.bottom - 38, rect.w - 2 * pad,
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

    def draw_records_screen(self, surf, entries, mouse_pos) -> None:
        """Таблица рекордов: топ-10 забегов."""
        surf.fill((18, 21, 28))
        title = self.font_lg.render("ТАБЛИЦА РЕКОРДОВ", True, (255, 215, 90))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 60))

        panel = pygame.Rect((self.w - 840) // 2, 140, 840, 380)
        pygame.draw.rect(surf, (24, 28, 40), panel, border_radius=10)
        pygame.draw.rect(surf, (60, 68, 86), panel, 2, border_radius=10)

        headers = ["Место", "Счёт", "Имя", "Убийства", "Герой ур.", "Уровень", "Дата"]
        col_x = [panel.x + 24, panel.x + 100, panel.x + 190, panel.x + 390, panel.x + 500, panel.x + 610, panel.x + 700]
        for hx, label in zip(col_x, headers):
            surf.blit(self.font_sm.render(label, True, (235, 170, 90)), (hx, panel.y + 14))

        if not entries:
            t = self.font_md.render("Пока нет записей — сыграйте забег!", True, (170, 180, 200))
            surf.blit(t, (self.w // 2 - t.get_width() // 2, panel.centery))

        for i, e in enumerate(entries):
            y = panel.y + 52 + i * 32
            if i % 2 == 0:
                pygame.draw.rect(surf, (30, 35, 50), (panel.x + 10, y - 6, panel.w - 20, 28), border_radius=4)
            surf.blit(self.font_sm.render(str(i + 1), True, (230, 230, 240)), (col_x[0], y))
            surf.blit(self.font_sm.render(str(e.score), True, (255, 215, 90)), (col_x[1], y))
            surf.blit(self.font_sm.render(e.name, True, (235, 240, 250)), (col_x[2], y))
            surf.blit(self.font_sm.render(str(e.kills), True, (230, 230, 240)), (col_x[3], y))
            surf.blit(self.font_sm.render(str(e.hero_level), True, (230, 230, 240)), (col_x[4], y))
            surf.blit(self.font_sm.render(f"{e.reached_level}/5", True, (230, 230, 240)), (col_x[5], y))
            surf.blit(self.font_xs.render(e.date, True, (150, 160, 185)), (col_x[6], y))

        self.menu_quit_rect.center = (self.w // 2, self.h - 60)
        self._draw_button(surf, self.menu_quit_rect, "НАЗАД [Esc]", mouse_pos, (55, 62, 78))

    # ------------------------------------------------------------------
    # Дерево умений. Отрисовка и возврат кликов; покупка — skilltree.try_buy.
    # ------------------------------------------------------------------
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

    def _skill_center(self, node: skilltree.SkillNode) -> Tuple[int, int]:
        return (SKILL_CX + node.x * SKILL_CELL_X, SKILL_CY + node.y * SKILL_CELL_Y)

    def _skill_node_at(self, pos: Tuple[int, int]) -> Optional[str]:
        for uid, rect in self.skill_node_rects.items():
            if rect.collidepoint(pos):
                return uid
        return None

    def draw_skill_tree(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        hover_uid: Optional[str] = None,
    ) -> Optional[str]:
        """
        Экран дерева умений: узлы по сетке, панель выбранного узла и сводка бонусов.
        Клик по узлу покупает его следующий ранг (skilltree.try_buy) и выбирает узел.
        Возвращает uid кликнутого узла или None.
        """
        mouse = pygame.mouse.get_pos()
        surf.fill((16, 19, 27))

        title = self.font_md.render("ДЕРЕВО УМЕНИЙ", True, (255, 215, 90))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 14))

        self.skill_node_rects = {}
        for node in skilltree.SKILL_NODES:
            rect = pygame.Rect(0, 0, SKILL_NODE_W, SKILL_NODE_H)
            rect.center = self._skill_center(node)
            self.skill_node_rects[node.uid] = rect

        clicked: Optional[str] = None
        if self._poll_click("skill_tree"):
            clicked = self._skill_node_at(mouse)
            if clicked is not None:
                self._skill_selected = clicked
                skilltree.try_buy(save, clicked)

        hovered = hover_uid if hover_uid is not None else self._skill_node_at(mouse)

        # Соединения родитель -> потомок: линия «горит», если родитель открыт
        for node in skilltree.SKILL_NODES:
            if node.parent_uid is None:
                continue
            lit = skilltree.rank_of(save, node.parent_uid) >= skilltree.PARENT_MIN_RANK
            line_col = (120, 130, 150) if lit else (48, 52, 64)
            pygame.draw.line(
                surf,
                line_col,
                self.skill_node_rects[node.parent_uid].center,
                self.skill_node_rects[node.uid].center,
                3,
            )

        for node in skilltree.SKILL_NODES:
            self._draw_skill_node(surf, save, node, node.uid == hovered, node.uid == self._skill_selected)

        pygame.draw.rect(surf, (24, 28, 40), SKILL_PANEL, border_radius=10)
        pygame.draw.rect(surf, (60, 68, 86), SKILL_PANEL, 2, border_radius=10)
        shown = hovered or self._skill_selected or skilltree.ROOT_UID
        self._draw_skill_details(surf, save, shown)
        self._draw_bonus_summary(surf, save)
        return clicked

    def _draw_skill_node(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        node: skilltree.SkillNode,
        hovered: bool,
        selected: bool,
    ) -> None:
        rect = self.skill_node_rects[node.uid]
        status = skilltree.node_status(save, node.uid)
        rank = skilltree.rank_of(save, node.uid)
        branch_col = BRANCH_COLORS.get(node.branch, (200, 200, 210))

        if status is skilltree.NodeStatus.OWNED:
            bg, border, text_col = (58, 46, 22), (255, 210, 80), (255, 240, 200)
        elif status is skilltree.NodeStatus.AVAILABLE:
            bg, border, text_col = (30, 38, 56), branch_col, (240, 244, 250)
        else:
            bg, border, text_col = (18, 20, 27), (58, 62, 74), (110, 115, 128)
        if hovered and status is not skilltree.NodeStatus.LOCKED:
            bg = tuple(min(255, c + 14) for c in bg)

        pygame.draw.rect(surf, bg, rect, border_radius=8)
        if selected:
            pygame.draw.rect(surf, (255, 255, 255), rect, 3, border_radius=8)
        else:
            width = 3 if status is skilltree.NodeStatus.OWNED else 2
            pygame.draw.rect(surf, border, rect, width, border_radius=8)

        self._draw_wrapped_text(
            surf, node.name, rect.x + 6, rect.y + 5, rect.w - 12, text_col,
            font=self.font_xs, line_h=14, max_lines=2,
        )
        rank_col = branch_col if status is not skilltree.NodeStatus.LOCKED else (90, 95, 108)
        rank_txt = self.font_sm.render(f"{rank}/{node.max_rank}", True, rank_col)  # sm: в 13 px слеш пропадает на тусклом фоне
        surf.blit(rank_txt, (rect.right - rank_txt.get_width() - 6, rect.bottom - rank_txt.get_height() - 4))

    def _draw_skill_details(self, surf: pygame.Surface, save: "SaveManager", uid: str) -> None:
        node = skilltree.get_node(uid)
        if node is None:
            return
        panel = SKILL_PANEL
        x = panel.x + 16
        w = panel.w - 32
        branch_col = BRANCH_COLORS.get(node.branch, (200, 200, 210))
        branch_name = skilltree.BRANCH_NAMES.get(node.branch, node.branch)
        surf.blit(self.font_xs.render(f"Ветка: {branch_name}", True, branch_col), (x, panel.y + 12))
        self._draw_wrapped_text(
            surf, node.name, x, panel.y + 32, w, (250, 250, 255),
            font=self.font_md, line_h=28, max_lines=2,
        )
        self._draw_wrapped_text(
            surf, node.description, x, panel.y + 100, w, (200, 210, 225),
            font=self.font_sm, line_h=20, max_lines=4,
        )

        rank = skilltree.rank_of(save, node.uid)
        surf.blit(self.font_sm.render(f"Ранг: {rank} / {node.max_rank}", True, (235, 240, 250)), (x, panel.y + 190))

        status = skilltree.node_status(save, node.uid)
        surf.blit(
            self.font_sm.render(skilltree.status_text(save, node.uid), True, NODE_STATUS_COLORS[status]),
            (x, panel.y + 216),
        )

        cost = skilltree.next_rank_cost(save, node.uid)
        if cost is not None:
            cost_txt = self.font_sm.render(f"Цена следующего ранга: {cost} очк.", True, (255, 210, 80))
        else:
            cost_txt = self.font_sm.render("Ранг полностью куплен", True, (140, 220, 120))
        surf.blit(cost_txt, (x, panel.y + 242))

        if node.parent_uid is not None:
            parent = skilltree.get_node(node.parent_uid)
            parent_name = parent.name if parent is not None else node.parent_uid
            parent_text = f"Родительский узел: {parent_name}"
        else:
            parent_text = "Корневой узел — открывает все ветки"
        self._draw_wrapped_text(
            surf, parent_text, x, panel.y + 270, w, (160, 170, 190),
            font=self.font_xs, line_h=15, max_lines=2,
        )

        next_text = rankfx.skill_next_rank(node.uid, rank)
        if next_text:
            pygame.draw.line(surf, (60, 70, 92), (x, panel.y + 318), (x + w, panel.y + 318))
            self._draw_wrapped_text(
                surf, next_text, x, panel.y + 326, w, (130, 230, 255),
                font=self.font_xs, line_h=15, max_lines=6,
            )

    def _draw_bonus_summary(self, surf: pygame.Surface, save: "SaveManager") -> None:
        """Сводка суммарных бонусов героя по дереву (только статы, отличающиеся от базы)."""
        panel = SKILL_PANEL
        bonuses = skilltree.compute_bonuses(save)
        x = panel.x + 16
        y0 = panel.y + 318
        pygame.draw.line(surf, (60, 68, 86), (x, y0 - 8), (panel.right - 16, y0 - 8), 1)
        surf.blit(self.font_sm.render("СВОДКА БОНУСОВ", True, (235, 170, 90)), (x, y0))

        items: List[Tuple[str, str]] = []
        for stat, kind in skilltree.STAT_KINDS.items():
            base = 1.0 if kind == "mult" else 0.0
            value = bonuses.get(stat, base)
            if abs(value - base) < 1e-9:
                continue
            items.append((STAT_LABELS.get(stat, stat), _format_bonus(stat, value)))

        if not items:
            surf.blit(self.font_xs.render("Бонусов пока нет", True, (150, 160, 185)), (x, y0 + 30))
            return

        col_w = (panel.w - 32) // 2
        for i, (label, text) in enumerate(items[:20]):
            col, row = divmod(i, 10)
            cx = x + col * col_w
            cy = y0 + 30 + row * 17
            surf.blit(self.font_xs.render(label, True, (205, 212, 226)), (cx, cy))
            val = self.font_xs.render(text, True, (140, 245, 175))
            surf.blit(val, (cx + col_w - val.get_width() - 10, cy))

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
        mouse = pygame.mouse.get_pos()
        surf.fill((16, 19, 27))
        title = self.font_lg.render("КОДЕКС", True, (255, 215, 90))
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
            )

        panel = pygame.Rect(self.w // 2 - 560, 164, 1120, self.h - 164 - 100)
        panel_surf = pygame.Surface(panel.size, pygame.SRCALPHA)
        panel_surf.fill((10, 12, 18, 170))
        surf.blit(panel_surf, panel.topleft)
        pygame.draw.rect(surf, (60, 68, 86), panel, 2, border_radius=10)
        self.draw_codex_body(surf, save, tab, panel, run_seen_upgrades, run_seen_shop, icons or {}, scroll,
                             monster_sprites or {})

        self.codex_back_rect.center = (self.w // 2, self.h - 50)
        self._draw_button(surf, self.codex_back_rect, "НАЗАД [Esc]", mouse, (55, 62, 78))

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
            head = self.font_md.render(CODEX_TABS[tab], True, (235, 240, 250))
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

    def _paint_codex_card(self, surf, rect: pygame.Rect, entry, icon: pygame.Surface) -> None:
        known = entry.status != STATUS_UNKNOWN
        status_col = {
            STATUS_OPEN: (120, 225, 150),
            STATUS_SEEN: (130, 230, 255),
        }.get(entry.status, (105, 112, 128))
        pygame.draw.rect(surf, (28, 33, 46) if known else (20, 22, 29), rect, border_radius=10)
        pygame.draw.rect(surf, status_col if known else (58, 64, 78), rect, 2, border_radius=10)

        tag = self.font_xs.render(STATUS_LABEL[entry.status], True, status_col)
        surf.blit(tag, (rect.x + 10, rect.y + 6))
        surf.blit(icon, (rect.x + 10, rect.y + 24))

        text_x = rect.x + 58
        text_w = rect.w - 68
        name_col = (250, 250, 255) if known else (120, 126, 140)
        name = self.font_sm.render(self._fit_text(entry.name, self.font_sm, text_w), True, name_col)
        surf.blit(name, (text_x, rect.y + 24))
        self._draw_wrapped_text(
            surf, entry.description, text_x, rect.y + 46, text_w,
            (200, 210, 225) if known else (120, 126, 140), font=self.font_xs, line_h=14, max_lines=2,
        )
        pygame.draw.line(surf, (60, 70, 92), (rect.x + 10, rect.y + 82), (rect.right - 10, rect.y + 82))
        self._draw_wrapped_text(
            surf, entry.effect, rect.x + 10, rect.y + 86, rect.w - 20,
            (130, 230, 255) if known else (120, 126, 140), font=self.font_xs, line_h=13, max_lines=2,
        )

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
                head = self.font_sm.render(title, True, (255, 215, 90))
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

        tag = self.font_xs.render(ARSENAL_LABEL[entry.status], True, col)
        surf.blit(tag, (rect.right - 12 - tag.get_width(), rect.y + 10))
        text_w = rect.right - tx - 14 - tag.get_width() - 12
        name_col = (250, 250, 255) if is_open else (150, 156, 170)
        name = self.font_sm.render(self._fit_text(entry.name, self.font_sm, text_w), True, name_col)
        surf.blit(name, (tx, rect.y + 8))
        self._draw_wrapped_text(
            surf, entry.condition, tx, rect.y + 30, rect.right - 14 - tx,
            (130, 230, 255) if is_open else (150, 156, 170), font=self.font_xs, line_h=14, max_lines=1,
        )
        if entry.detail:
            self._draw_wrapped_text(
                surf, entry.detail, tx, rect.y + 48, rect.right - 14 - tx,
                (200, 210, 225) if is_open else (120, 126, 140), font=self.font_xs, line_h=14, max_lines=2,
            )

    def _draw_codex_arsenal(self, surf, save, panel, scroll, icons=None) -> None:
        mouse = pygame.mouse.get_pos()
        wes = codex.weapon_entries(save)
        ces = codex.class_entries(save)
        on = save.all_weapons_open
        self.codex_toggle_rect = pygame.Rect(panel.x + 12, panel.y + 12, 380, 40)
        label = "Всё оружие открыто: " + ("ВКЛ" if on else "ВЫКЛ")
        self._draw_button(surf, self.codex_toggle_rect, label, mouse, (60, 120, 80) if on else (55, 62, 78))
        hint = self.font_xs.render("клик — переключить; оружие открывается по кампании или этим переключателем",
                                   True, (150, 165, 190))
        surf.blit(hint, (self.codex_toggle_rect.right + 14, self.codex_toggle_rect.centery - hint.get_height() // 2))

        evs = codex.evolution_arsenal_entries(save)
        icons = icons or {}
        paint = lambda s, r, e: self._paint_arsenal_card(s, r, e, icons.get(ARSENAL_ICON_KEY.get(e.kind, "") + e.uid))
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

    def _bestiary_sprite(self, entry, sprites) -> pygame.Surface:
        """Спрайт записи: contain в BEST_ICON_BOX (шаг 30.1, п.3а). У боссов — оттенок профиля, как в бою."""
        cache = self._bestiary_sprites
        if entry.key not in cache:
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
        self._paint_bestiary_card(surf, rect, entry, self._bestiary_sprite(entry, sprites))
        if self.bestiary_focus and entry.key == self.bestiary_focus:
            pygame.draw.rect(surf, (255, 210, 120), rect.inflate(8, 8), 3, border_radius=10)

    def _new_icon(self, mtype: str, met: bool) -> pygame.Surface:
        """Иконка нового вида для карточки (шаг 30 K): существующий Monster.draw на холсте, ×3 где влезает в 84 px.
        Встреченный вид — цветной, неизвестный — силуэт (тот же серый фильтр, что у старых карточек)."""
        cache = self._new_icons
        if mtype not in cache:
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
        text = appears_text(levels, lambda s: self.font_xs.size(s)[0] <= avail)
        lv = self.font_xs.render(text, True, (130, 230, 255))
        surf.blit(lv, (rect.right - 12 - lv.get_width(), rect.y + 6))

    def _paint_new_bestiary_card(self, surf, rect: pygame.Rect, entry) -> None:
        """Карточка нового вида (шаг 30 K): силуэт слева, строки «опасен / контрится / роняет / цифры» справа,
        личная строка «от него умер: N раз». Строки по одной, усекаются многоточием — высота карточки не меняется."""
        met = entry.status == MET
        status_col = (120, 225, 150) if met else (105, 112, 128)
        pygame.draw.rect(surf, (28, 33, 46) if met else (20, 22, 29), rect, border_radius=10)
        pygame.draw.rect(surf, status_col if met else (58, 64, 78), rect, 2, border_radius=10)

        tag = self.font_xs.render(MET_LABEL if met else UNMET_LABEL, True, status_col)
        surf.blit(tag, (rect.x + BEST_ICON_BOX + 16, rect.y + 6))  # метка над текстом, не над иконкой (шаг 30 K)
        if met:
            self._paint_appears(surf, rect, entry.levels, rect.x + 12 + tag.get_width() + 12)

        icon = self._new_icon(entry.mtype, met)
        box = pygame.Rect(rect.x + 8, rect.y + 6, BEST_ICON_BOX, BEST_ICON_BOX)
        surf.blit(icon, icon.get_rect(center=box.center))

        text_x = rect.x + BEST_ICON_BOX + 16
        text_w = rect.right - text_x - 12
        name_col = (250, 250, 255) if met else (120, 126, 140)
        name_txt = entry.name if met else UNKNOWN_TEXT
        y_name = rect.y + 22
        death_w = 0
        if met:
            death = self.font_xs.render(deaths_line(entry.deaths), True, (255, 170, 130))
            surf.blit(death, (rect.right - 12 - death.get_width(), y_name + 4))
            death_w = death.get_width() + 10
        name = self.font_sm.render(self._fit_text(name_txt, self.font_sm, text_w - death_w), True, name_col)
        surf.blit(name, (text_x, y_name))

        y = rect.y + 42
        if not met:
            surf.blit(self.font_xs.render(UNKNOWN_TEXT, True, (120, 126, 140)), (text_x, y))
            return
        for label, text in bestiary.new_card_rows(entry.mtype, entry.kills):
            lab = self.font_xs.render(label + ": ", True, (150, 200, 255))
            surf.blit(lab, (text_x, y))
            body = self._fit_text(text, self.font_xs, text_w - lab.get_width())
            surf.blit(self.font_xs.render(body, True, (205, 212, 226)), (text_x + lab.get_width(), y))
            y += 13

    def _paint_bestiary_card(self, surf, rect: pygame.Rect, entry, sprite: pygame.Surface) -> None:
        if entry.mtype in bestiary.NEW_TYPES:
            self._paint_new_bestiary_card(surf, rect, entry)
            return
        met = entry.status == MET
        status_col = (120, 225, 150) if met else (105, 112, 128)
        pygame.draw.rect(surf, (28, 33, 46) if met else (20, 22, 29), rect, border_radius=10)
        pygame.draw.rect(surf, status_col if met else (58, 64, 78), rect, 2, border_radius=10)

        tag = self.font_xs.render(MET_LABEL if met else UNMET_LABEL, True, status_col)
        surf.blit(tag, (rect.x + 12, rect.y + 6))
        if met:
            self._paint_appears(surf, rect, entry.levels, rect.x + BEST_ICON_BOX + 16 + tag.get_width() + 12)

        img = sprite if met else self._bestiary_silhouette(entry, sprite)
        box = pygame.Rect(rect.x + 12, rect.y + 24, BEST_ICON_BOX, BEST_ICON_BOX)
        surf.blit(img, img.get_rect(center=box.center))

        text_x = rect.x + BEST_ICON_BOX + 16  # та же текстовая колонка, что у карточек новых видов
        text_w = rect.right - text_x - 12
        name_col = (250, 250, 255) if met else (120, 126, 140)
        name = self.font_sm.render(self._fit_text(entry.name, self.font_sm, text_w), True, name_col)
        surf.blit(name, (text_x, rect.y + 24))
        if met:
            self._draw_wrapped_text(surf, entry.mechanic, text_x, rect.y + 48, text_w,
                                    (200, 210, 225), font=self.font_xs, line_h=14, max_lines=3)
        else:
            surf.blit(self.font_xs.render(UNKNOWN_TEXT, True, (120, 126, 140)), (text_x, rect.y + 48))

    def _draw_codex_bestiary(self, surf, save, panel, sprites, scroll) -> None:
        es = bestiary.entries(save)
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
        mouse = pygame.mouse.get_pos()
        strip = pygame.Rect(0, self.h - 80, self.w, 80)
        pygame.draw.rect(surf, (22, 26, 36), strip)
        pygame.draw.line(surf, (60, 68, 86), (0, strip.y), (self.w, strip.y), 2)

        pts = self.font_md.render(f"Очки мастерства: {save.skill_points}", True, (255, 215, 90))
        surf.blit(pts, (24, strip.centery - pts.get_height() // 2))

        hint = self.font_xs.render("ЛКМ по узлу — купить следующий ранг", True, (170, 180, 200))
        surf.blit(hint, (self.w // 2 - hint.get_width() // 2, strip.centery - hint.get_height() // 2))

        self.skill_back_rect.center = (self.w - 130, strip.centery)
        self._draw_button(surf, self.skill_back_rect, "НАЗАД [Esc]", mouse, (55, 62, 78))

    # ------------------------------------------------------------------
    # Выбор уровня. Возвращает (level_idx, diff_idx) по клику.
    # ------------------------------------------------------------------
    def _build_level_layout(self) -> None:
        """Прямоугольники карточек и кнопок сложности (раскладка не зависит от прогресса)."""
        n_diff = len(DIFFICULTIES)
        gap_x, gap_y = 22, 16
        total_w = LEVEL_GRID_COLS * LEVEL_CARD_W + (LEVEL_GRID_COLS - 1) * gap_x
        x0 = (self.w - total_w) // 2
        btn_gap = 6
        btn_w = (LEVEL_CARD_W - 24 - btn_gap * (n_diff - 1)) // max(1, n_diff)

        self.level_card_rects = []
        self.level_diff_rects = []
        n_cls = len(CLASS_ORDER)
        cls_w = n_cls * CLASS_CARD_W + (n_cls - 1) * CLASS_CARD_GAP
        cls_x0 = (self.w - cls_w) // 2
        self.class_card_rects = [
            pygame.Rect(cls_x0 + i * (CLASS_CARD_W + CLASS_CARD_GAP), CLASS_ROW_Y, CLASS_CARD_W, CLASS_CARD_H)
            for i in range(n_cls)
        ]
        for idx in range(len(LEVELS)):
            col, row = idx % LEVEL_GRID_COLS, idx // LEVEL_GRID_COLS
            card = pygame.Rect(
                x0 + col * (LEVEL_CARD_W + gap_x),
                LEVEL_GRID_Y + row * (LEVEL_CARD_H + gap_y),
                LEVEL_CARD_W,
                LEVEL_CARD_H,
            )
            self.level_card_rects.append(card)
            for didx in range(n_diff):
                btn = pygame.Rect(card.x + 12 + didx * (btn_w + btn_gap), card.y + 186, btn_w, 26)
                self.level_diff_rects.append((btn, idx, didx))

    def class_card_at(self, pos: Tuple[int, int]) -> Optional[str]:
        """Класс под курсором (id) или None."""
        self._build_level_layout()
        for cid, rect in zip(CLASS_ORDER, self.class_card_rects):
            if rect.collidepoint(pos):
                return cid
        return None

    def _draw_class_row(self, surf: pygame.Surface, save: "SaveManager", run_class: str, mouse: Tuple[int, int]) -> None:
        """Строка карточек классов: выбранный — золотая рамка, наведённый — светлая. Текст — правило класса."""
        hovered = self.class_card_at(mouse)
        cx0 = self.class_card_rects[0].x
        surf.blit(self.font_xs.render("КЛАСС  (Tab или клик)", True, (170, 180, 200)), (cx0, CLASS_ROW_Y - 20))
        for cid, rect in zip(CLASS_ORDER, self.class_card_rects):
            spec = CHARACTER_CLASSES[cid]
            unlocked = save.class_unlocked(cid)
            selected = cid == run_class and unlocked
            hov = cid == hovered
            if not unlocked:
                bg, border = (20, 22, 30), (50, 54, 66)
            else:
                bg = (44, 52, 72) if (selected or hov) else (28, 33, 46)
                border = (255, 215, 85) if selected else ((150, 160, 182) if hov else (80, 92, 118))
            pygame.draw.rect(surf, bg, rect, border_radius=10)
            pygame.draw.rect(surf, border, rect, 2, border_radius=10)
            if unlocked:
                name_col = (255, 215, 110) if selected else (240, 240, 245)
                text_col = (170, 180, 200)
                text = spec.rule
            else:
                name_col, text_col = (120, 124, 136), (150, 140, 110)
                text = save.class_unlock_hint(cid)
            surf.blit(self.font_sm.render(spec.name, True, name_col), (rect.x + 12, rect.y + 6))
            self._draw_wrapped_text(
                surf, text, rect.x + 12, rect.y + 28, rect.w - 24, text_col,
                font=self.font_xs, line_h=15, max_lines=2,
            )

    def _level_card_at(self, pos: Tuple[int, int]) -> Optional[int]:
        for idx, card in enumerate(self.level_card_rects):
            if card.collidepoint(pos):
                return idx
        return None

    def _level_pair_at(self, save: "SaveManager", pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """Пара (level_idx, diff_idx) под курсором с учётом открытости; None — нажимать нечего."""
        n_diff = len(DIFFICULTIES)
        for btn, idx, didx in self.level_diff_rects:
            if btn.collidepoint(pos):
                return (idx, didx) if save.is_difficulty_unlocked(idx, didx, n_diff) else None
        idx = self._level_card_at(pos)
        if idx is None or not save.is_level_unlocked(idx):
            return None
        return (idx, save.highest_available_difficulty(idx, n_diff))

    def draw_level_select(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        hover: Optional[Tuple[int, int]] = None,
        run_class: str = "rifleman",
        focus: Optional[int] = None,
    ) -> Optional[Tuple[int, int]]:
        """
        Выбор уровня: карточки 1–10 с именем, звёздами и статусом, кнопки сложности.
        focus — карточка с клавиатурным фокусом (стрелки, шаг 29 C) или None.
        Клик по кнопке сложности — эта сложность; клик по карточке — лучшая доступная.
        hover — пара для подсветки от main; None — подсветка по курсору.
        Возвращает (level_idx, diff_idx) или None. Кнопка «Назад» — level_back_rect.
        """
        mouse = pygame.mouse.get_pos()
        surf.fill((16, 19, 27))

        title = self.font_lg.render("ВЫБОР УРОВНЯ", True, (255, 215, 90))
        surf.blit(title, (self.w // 2 - title.get_width() // 2, 12))
        # Подсказка и легенда сложностей — из DIFFICULTIES (шаг 29 C: хард-режимы из кода, не выдуманы)
        parts = []
        if any(not save.is_level_unlocked(i) for i in range(len(LEVELS))):
            parts.append("Пройди уровень, чтобы открыть следующий")
        legend = "  ·  ".join(
            f"{ROMAN_NUMERALS[i] if i < len(ROMAN_NUMERALS) else i + 1} {d.name}" for i, d in enumerate(DIFFICULTIES)
        )
        parts.append("Сложности: " + legend)
        hint = self.font_sm.render("   |   ".join(parts), True, (170, 180, 200))
        surf.blit(hint, (self.w // 2 - hint.get_width() // 2, 72))

        self._build_level_layout()
        self._draw_class_row(surf, save, run_class, mouse)
        clicked = self._level_pair_at(save, mouse) if self._poll_release("level_select") else None
        highlight = hover if hover is not None else self._level_pair_at(save, mouse)
        hovered_card = self._level_card_at(mouse)

        for idx, lvl in enumerate(LEVELS):
            self._draw_level_card(surf, save, idx, lvl, highlight, hovered_card, mouse, run_class, focus == idx)

        self.level_back_rect.center = (self.w // 2, self.h - 40)
        self._draw_button(surf, self.level_back_rect, "НАЗАД [Esc]", mouse, (55, 62, 78))
        return clicked

    def _level_mini_surface(self, lvl, unlocked: bool, size: Tuple[int, int]) -> pygame.Surface:
        """Миниатюра арены уровня: пол и препятствия той же темы и того же сида, что у уровня (шаг 29 C).
        Закрытый уровень — силуэт (тёмная арена, контуры препятствий). Собирается один раз на размер."""
        key = (lvl.level_num, size[0], size[1], unlocked)
        cached = self._mini_cache.get(key)
        if cached is not None:
            return cached
        aw, ah = size
        sx, sy = aw / float(lvl.arena_w), ah / float(lvl.arena_h)
        out = pygame.Surface(size)
        tiles = None
        if unlocked and self.level_assets is not None:
            tiles = assets.level_tileset(self.level_assets, lvl.level_num)
        if tiles is None:
            out.fill((30, 33, 42) if not unlocked else (40, 44, 56))
        else:
            # Сид как у уровня: тема по номеру уровня и номер (та же строка, что у генератора тайлов)
            rng = random.Random(f"{assets.theme_for_level(lvl.level_num)}-{lvl.level_num}")
            tile = max(2, round(48 * sx))
            f0 = pygame.transform.smoothscale(tiles["floor_0"], (tile, tile))
            f1 = pygame.transform.smoothscale(tiles["floor_1"], (tile, tile))
            for yy in range(0, ah, tile):
                for xx in range(0, aw, tile):
                    out.blit(f1 if rng.random() < 0.3 else f0, (xx, yy))
        for ob in lvl.obstacles:
            ow, oh = (48, 48) if ob.kind == "crate" else (64, 64)
            w, h = max(4, round(ow * sx)), max(4, round(oh * sy))  # минимум 4 px: препятствие читается в миниатюре
            rect = pygame.Rect(round(ob.x * sx), round(ob.y * sy), w, h)
            if not unlocked or tiles is None:
                pygame.draw.rect(out, (16, 18, 24), rect)
            else:
                spr = pygame.transform.smoothscale(tiles[ob.kind], (w, h))
                out.blit(spr, rect.topleft)
        self._mini_cache[key] = out
        return out

    def _draw_level_mini(self, surf: pygame.Surface, box: pygame.Rect, lvl, unlocked: bool) -> None:
        pygame.draw.rect(surf, (12, 14, 20), box, border_radius=6)
        inner = box.inflate(-8, -8)
        s = min(inner.w / float(lvl.arena_w), inner.h / float(lvl.arena_h))
        size = (max(2, round(lvl.arena_w * s)), max(2, round(lvl.arena_h * s)))
        mini = self._level_mini_surface(lvl, unlocked, size)
        surf.blit(mini, mini.get_rect(center=box.center))
        pygame.draw.rect(surf, (50, 56, 72), box, 1, border_radius=6)

    def _draw_level_card(
        self,
        surf: pygame.Surface,
        save: "SaveManager",
        idx: int,
        lvl,
        highlight: Optional[Tuple[int, int]],
        hovered_card: Optional[int],
        mouse: Tuple[int, int],
        run_class: str = "rifleman",
        focus: bool = False,
    ) -> None:
        card = self.level_card_rects[idx]
        n_diff = len(DIFFICULTIES)
        unlocked = save.is_level_unlocked(idx)
        cleared_max = save.max_cleared_difficulty(idx)
        selected = highlight is not None and highlight[0] == idx
        hovered = unlocked and hovered_card == idx
        last = getattr(save, "last_level", -1) == idx

        if not unlocked:
            bg, border = (20, 22, 30), (50, 54, 66)
        elif hovered or selected:
            bg, border = (44, 52, 72), (255, 215, 85)
        else:
            bg, border = (28, 33, 46), (80, 92, 118)
        pygame.draw.rect(surf, bg, card, border_radius=10)
        pygame.draw.rect(surf, border, card, 2, border_radius=10)
        if focus:  # клавиатурный фокус: голубая рамка снаружи карточки
            pygame.draw.rect(surf, (110, 220, 255), card.inflate(6, 6), 2, border_radius=12)

        head, _, rest = lvl.name.partition(": ")
        x = card.x + 12
        w = card.w - 24
        surf.blit(
            self.font_xs.render(head.upper(), True, (255, 215, 110) if unlocked else (100, 104, 116)),
            (x, card.y + 8),
        )
        if last:  # последний выбранный уровень (сохраняется в progress.json)
            tag = self.font_tiny.render("ПОСЛЕДНИЙ", True, (20, 24, 34))
            tag_rect = pygame.Rect(card.right - tag.get_width() - 18, card.y + 7, tag.get_width() + 10, tag.get_height() + 2)
            pygame.draw.rect(surf, (110, 200, 255), tag_rect, border_radius=4)
            surf.blit(tag, (tag_rect.x + 5, tag_rect.y + 1))
        self._draw_wrapped_text(
            surf, rest or lvl.name, x, card.y + 24, w,
            (240, 240, 245) if unlocked else (110, 114, 126),
            font=self.font_sm, line_h=20, max_lines=2,
        )
        self._draw_level_mini(surf, pygame.Rect(x, card.y + 62, w, 62), lvl, unlocked)

        if not unlocked:
            status, status_col = "ЗАКРЫТ", (120, 124, 136)
        elif cleared_max > 0:
            status, status_col = "ПРОЙДЕН", (110, 240, 155)
        else:
            status, status_col = "ДОСТУПЕН", (110, 200, 255)
        surf.blit(self.font_xs.render(status, True, status_col), (x, card.y + 128))
        stars = save.stars(idx)
        for st in range(3):
            _draw_star(surf, card.right - 20 - st * 20, card.y + 135, 8, st < stars)

        if not unlocked:
            # силуэт уже нарисован; точное условие открытия: пройти предыдущий уровень (номер = idx, 1-based)
            cond = self.font_sm.render(f"Пройди уровень {idx}", True, (235, 190, 120))
            surf.blit(cond, (card.centerx - cond.get_width() // 2, card.y + 156))
            return

        if cleared_max > 0:
            best = DIFFICULTIES[min(cleared_max, n_diff) - 1].name
            line = self.font_xs.render(f"Лучшее: {best}", True, (170, 230, 190))
            surf.blit(line, (x, card.y + 146))
        else:
            self._draw_wrapped_text(
                surf, lvl.subtitle, x, card.y + 146, w, (170, 180, 200),
                font=self.font_xs, line_h=15, max_lines=1,
            )

        # Оружие класса (выбранного на экране) и, у открытого уровня, число открытого оружия (шаг 22 E)
        cls_weapon = WEAPONS[CHARACTER_CLASSES[run_class].weapon].name if run_class in CHARACTER_CLASSES else ""
        surf.blit(
            self.font_xs.render(f"Оружие: {cls_weapon}", True, (235, 200, 120)),
            (x, card.y + 158),
        )
        n_open = sum(1 for wid in WEAPON_ORDER if save.weapon_open(wid))
        surf.blit(
            self.font_xs.render(f"{n_open} {_weapons_word(n_open)} открыто", True, (150, 200, 230)),
            (x, card.y + 170),
        )

        default = save.highest_available_difficulty(idx, n_diff)
        for btn, bidx, didx in self.level_diff_rects:
            if bidx != idx:
                continue
            ok = save.is_difficulty_unlocked(idx, didx, n_diff)
            hot = ok and btn.collidepoint(mouse)
            if ok:
                btn_bg = (70, 84, 110) if hot else (50, 60, 82)
                txt_col = (245, 245, 250)
            else:
                btn_bg, txt_col = (30, 32, 40), (90, 94, 106)
            pygame.draw.rect(surf, btn_bg, btn, border_radius=6)
            is_default = didx == default and ok
            pygame.draw.rect(
                surf, (255, 215, 85) if is_default else (80, 92, 118), btn,
                2 if is_default else 1, border_radius=6,
            )
            label = ROMAN_NUMERALS[didx] if didx < len(ROMAN_NUMERALS) else str(didx + 1)
            lbl = self.font_xs.render(label, True, txt_col)
            surf.blit(lbl, lbl.get_rect(center=btn.center))

        hint = self.font_xs.render(f"Клик по карточке: {DIFFICULTIES[default].name}", True, (150, 160, 185))
        surf.blit(hint, (card.centerx - hint.get_width() // 2, card.y + 216))

    def _draw_button(
        self,
        surf: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        mouse_pos: Tuple[int, int],
        base_color: Tuple[int, int, int],
    ) -> None:
        hovered = rect.collidepoint(mouse_pos)
        col = tuple(min(255, c + 28) for c in base_color) if hovered else base_color
        pygame.draw.rect(surf, col, rect, border_radius=8)
        pygame.draw.rect(surf, (235, 240, 250), rect, 2, border_radius=8)
        txt = self.font_md.render(label, True, (255, 255, 255))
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
