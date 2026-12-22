"""Лагерь (шаг 30.3, решение автора): экран после «Играть».

Сцена scene_ai2 — 960×640, без растяжения, по центру кадра 1280×720; поля заливаются тоном палитры #141018.
Четыре героя (классы забега) стоят вокруг костра: клик по герою выбирает класс, закрытый не выбирается.
Кнопки: «Дерево умений», «Выбор уровня», «Назад [Esc]». Весь текст — шрифтом ui2 (hud_text).
Сцена собирается один раз в загрузке (assets["camp_scene"]), в кадре — только вывод.
"""
import math
from typing import Dict, Optional, Tuple

import pygame

import hud_text as HT
from player import CHARACTER_CLASSES
from scene_ai2 import SCENE_H, SCENE_W, render_menu_scene
from scene_ai2.background import CAMP_HERO_ANGLES, CAMP_HERO_ELLIPSE, CAMPFIRE_ANCHOR

FRAME_W, FRAME_H = 1280, 720
SCENE_X = (FRAME_W - SCENE_W) // 2   # 160
SCENE_Y = (FRAME_H - SCENE_H) // 2   # 40
HERO_SCALE = 2                       # кадр игрока 44×44 → 88×88 (целое масштабирование)
HERO_BOX = 44 * HERO_SCALE

# Кнопки лагеря (кадр 1280×720): ряд внизу
BTN_Y = 640
BTN_H = 44
BTN_SKILL = pygame.Rect(FRAME_W // 2 - 250, BTN_Y, 240, BTN_H)
BTN_LEVEL = pygame.Rect(FRAME_W // 2 + 10, BTN_Y, 240, BTN_H)
BTN_BACK = pygame.Rect(24, BTN_Y, 160, BTN_H)


def _rgb(hex_: str) -> Tuple[int, int, int]:
    return int(hex_[1:3], 16), int(hex_[3:5], 16), int(hex_[5:7], 16)


MARGIN = _rgb(HT.PALETTE["P00"])       # поля кадра: тон палитры, не #000000
PLATE = _rgb(HT.PALETTE["P02"])        # фон кнопки
PLATE_HOVER = _rgb(HT.PALETTE["P03"])
EDGE = _rgb(HT.PALETTE["P04"])
ACCENT = _rgb(HT.PALETTE["P08"])


def build_camp_scene() -> pygame.Surface:
    """Сцена лагеря: render_menu_scene (RGBA 960×640) → поверхность 1:1. Одноразово при загрузке."""
    rgba = render_menu_scene()
    return pygame.image.frombuffer(bytes(rgba), (SCENE_W, SCENE_H), "RGBA").convert()


def hero_feet() -> Dict[int, Tuple[int, int]]:
    """Точки ног героев в кадре 1280×720 по индексу класса (порядок CLASS_ORDER: слева направо)."""
    cx, cy = CAMPFIRE_ANCHOR["x"], CAMPFIRE_ANCHOR["y"]
    out: Dict[int, Tuple[int, int]] = {}
    for i, deg in enumerate(CAMP_HERO_ANGLES):
        a = math.radians(deg)
        x = cx + CAMP_HERO_ELLIPSE["rx"] * math.cos(a)
        y = cy + CAMP_HERO_ELLIPSE["ry"] * math.sin(a)
        out[i] = (SCENE_X + round(x), SCENE_Y + round(y))
    return out


def hero_rects(class_order) -> Dict[str, pygame.Rect]:
    """Прямоугольники кликов по героям (кадр 1280×720)."""
    feet = hero_feet()
    rects = {}
    for i, cid in enumerate(class_order):
        fx, fy = feet[i]
        rects[cid] = pygame.Rect(fx - HERO_BOX // 2, fy - HERO_BOX, HERO_BOX, HERO_BOX)
    return rects


def hero_at(class_order, pos) -> Optional[str]:
    for cid, rect in hero_rects(class_order).items():
        if rect.collidepoint(pos):
            return cid
    return None


def button_at(pos) -> Optional[str]:
    for key, rect in (("skill", BTN_SKILL), ("level", BTN_LEVEL), ("back", BTN_BACK)):
        if rect.collidepoint(pos):
            return key
    return None


def _button(surf: pygame.Surface, rect: pygame.Rect, label: str, hovered: bool, primary: bool = False) -> None:
    pygame.draw.rect(surf, PLATE_HOVER if hovered else PLATE, rect, border_radius=4)
    pygame.draw.rect(surf, ACCENT if primary else EDGE, rect, 2, border_radius=4)
    txt = HT.fit(label, "sm", HT.HEAD, rect.w - 16)
    surf.blit(txt, txt.get_rect(center=rect.center))


def _dark(sprite: pygame.Surface) -> pygame.Surface:
    """Заблокированный класс: приглушён умножением на тон палитры (без прозрачности)."""
    s = sprite.copy()
    s.fill((96, 100, 118), special_flags=pygame.BLEND_RGB_MULT)
    return s


def draw_camp(surf: pygame.Surface, scene: pygame.Surface, assets: dict, save, class_order,
              selected: str, mouse, hint_cid: Optional[str] = None) -> None:
    """Кадр лагеря. selected — класс забега; hint_cid — класс под курсором (подсказка открытия)."""
    surf.fill(MARGIN)
    surf.blit(scene, (SCENE_X, SCENE_Y))

    title = HT.render("ЛАГЕРЬ", "lg", HT.HEAD)
    surf.blit(title, title.get_rect(center=(FRAME_W // 2, SCENE_Y // 2)))  # заголовок в полях над сценой

    rects = hero_rects(class_order)
    hovered = hero_at(class_order, mouse)
    skins = assets.get("player_classes", {})
    for cid in class_order:
        rect = rects[cid]
        unlocked = save.class_unlocked(cid)
        frames = skins.get(cid, assets["player"])
        sprite = pygame.transform.scale(frames["down"][0], (HERO_BOX, HERO_BOX))
        if not unlocked:
            sprite = _dark(sprite)
        if cid == selected and unlocked:
            pygame.draw.ellipse(surf, ACCENT, (rect.x + 14, rect.bottom - 14, rect.w - 28, 16), 2)
        surf.blit(sprite, rect.topleft)
        name = CHARACTER_CLASSES[cid].name
        if not unlocked:
            color = HT.DIM
        elif cid == selected or cid == hovered:
            color = HT.HEAD
        else:
            color = HT.TEXT
        label = HT.fit(name, "xs", color, 180)
        surf.blit(label, label.get_rect(center=(rect.centerx, rect.bottom + 14)))

    _button(surf, BTN_SKILL, "Дерево умений", button_at(mouse) == "skill")
    _button(surf, BTN_LEVEL, "Выбор уровня", button_at(mouse) == "level", primary=True)
    _button(surf, BTN_BACK, "НАЗАД [Esc]", button_at(mouse) == "back")

    if hint_cid is not None and not save.class_unlocked(hint_cid):
        text = save.class_unlock_hint(hint_cid)
    else:
        text = "Клик по герою — класс забега · Enter — выбор уровня"
    hint = HT.fit(text, "xs", HT.DIM, FRAME_W - 48)
    surf.blit(hint, hint.get_rect(center=(FRAME_W // 2, FRAME_H - 14)))
