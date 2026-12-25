"""Лагерь (шаг 30.3, решение автора): экран после «Играть».

Сцена scene_ai2 — холст 1280×720 на весь кадр (рендер TS-оракула ai2_1280, без растяжения и полей).
Четыре героя (классы забега) стоят по кольцу вокруг костра: верх-лево, верх-право, низ-лево, низ-право
(порядок CLASS_ORDER). Клик по герою выбирает класс, закрытый не выбирается.
Заголовок, подписи героев и подсказка — на тёмных подложках (тексты читаются на тёмном полу).
Кнопки: «Дерево умений», «Выбор уровня», «Назад [Esc]». Весь текст — шрифтом ui2 (hud_text).
Сцена собирается один раз в загрузке (assets["camp_scene"]): база с камнями очага и слой огня.
В кадре огонь перерисовывает свою область по времени (анимация 1.6 с, шаг 30.3 пункт 4п); остальное — вывод.
"""
from typing import Dict, Optional, Tuple

import pygame

import hud_text as HT
from player import CHARACTER_CLASSES
from weapons import WEAPONS
from scene_ai2.animated_campfire import FIRE_REGION, FireLayer
from scene_ai2.background import CANVAS, MENU_SLOTS
from scene_ai2.scene import FIRE_HEARTH, palette_rgb, render_menu_surface

FRAME_W, FRAME_H = CANVAS["W"], CANVAS["H"]   # 1280×720
SCENE_W, SCENE_H = CANVAS["W"], CANVAS["H"]   # холст сцены = кадр
SCENE_X, SCENE_Y = 0, 0
# Углы кольца по порядку CLASS_ORDER (индекс 0..3): верх-лево 225°, верх-право 315°,
# низ-лево 135°, низ-право 45° (читается «сверху вниз, слева направо»).
CAMP_SLOT_ANGLES = (225, 315, 135, 45)
HERO_SRC = 68                        # кадр героя — холст hero_vanguard 68×68 (W1.3)
HERO_SCALE = 2                       # целое кратное: 68 → 136 (W2.5, решение автора: только ×1 или ×2, без ×1.29)
HERO_BOX = HERO_SRC * HERO_SCALE

# Кнопки лагеря (кадр 1280×720): ряд внизу
BTN_Y = 640
BTN_H = 44
BTN_SKILL = pygame.Rect(FRAME_W // 2 - 250, BTN_Y, 240, BTN_H)
BTN_LEVEL = pygame.Rect(FRAME_W // 2 + 10, BTN_Y, 240, BTN_H)
BTN_BACK = pygame.Rect(24, BTN_Y, 160, BTN_H)


def _rgb(hex_: str) -> Tuple[int, int, int]:
    return int(hex_[1:3], 16), int(hex_[3:5], 16), int(hex_[5:7], 16)


PLATE = _rgb(HT.PALETTE["P02"])        # фон кнопки
PLATE_HOVER = _rgb(HT.PALETTE["P03"])
EDGE = _rgb(HT.PALETTE["P04"])
ACCENT = _rgb(HT.PALETTE["P08"])


class CampScene:
    """Сцена лагеря: поверхность кадра 1280×720 и слой огня поверх базы с камнями.

    surface — текущий кадр фона; draw_fire(t) перерисовывает область огня для момента t (секунды).
    """

    def __init__(self, surface: pygame.Surface, fire: FireLayer) -> None:
        self.surface = surface
        self.fire = fire
        x0, y0, w, h = FIRE_REGION
        self._fire_pos = (x0 + CANVAS["ox"], y0 + CANVAS["oy"])   # позиция области на холсте (пиксели кадра)
        self._fire_size = (w, h)

    def get_size(self):
        return self.surface.get_size()

    def draw_fire(self, t: float) -> None:
        rgba = self.fire.patch(t)
        patch = pygame.image.frombuffer(bytes(rgba), self._fire_size, "RGBA")
        self.surface.blit(patch, self._fire_pos)


def build_camp_scene() -> CampScene:
    """Сцена лагеря: база (камни очага, без пламени) → поверхность 1:1; слой огня. Одноразово при загрузке."""
    pal = palette_rgb()
    base = render_menu_surface(CANVAS, FIRE_HEARTH)
    surface = pygame.image.frombuffer(bytes(base.to_rgba(pal)), (SCENE_W, SCENE_H), "RGBA").convert()
    scene = CampScene(surface, FireLayer(base, pal))
    scene.draw_fire(0.0)  # первый кадр огня уже в поверхности
    return scene


def hero_feet() -> Dict[int, Tuple[int, int]]:
    """Точки ног героев в кадре 1280×720 по индексу класса (CLASS_ORDER → углы кольца).

    Координаты слотов — из scene_ai2.background.MENU_SLOTS (дизайн), смещение холста (ox, oy).
    """
    by_angle = {slot["angleDeg"]: slot for slot in MENU_SLOTS}
    out: Dict[int, Tuple[int, int]] = {}
    for i, deg in enumerate(CAMP_SLOT_ANGLES):
        slot = by_angle[deg]
        out[i] = (SCENE_X + slot["x"] + CANVAS["ox"], SCENE_Y + slot["y"] + CANVAS["oy"])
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


def _plate_text(surf: pygame.Surface, txt: pygame.Surface, center, pad=(12, 6)) -> None:
    """Текст на тёмной подложке (непрозрачной, тон палитры): читается на тёмном полу сцены."""
    r = txt.get_rect(center=center)
    box = r.inflate(pad[0] * 2, pad[1] * 2)
    pygame.draw.rect(surf, PLATE, box, border_radius=4)
    pygame.draw.rect(surf, EDGE, box, 1, border_radius=4)
    surf.blit(txt, r)


def _dark(sprite: pygame.Surface) -> pygame.Surface:
    """Заблокированный класс: приглушён умножением на тон палитры (без прозрачности)."""
    s = sprite.copy()
    s.fill((96, 100, 118), special_flags=pygame.BLEND_RGB_MULT)
    return s


def draw_camp(surf: pygame.Surface, scene, assets: dict, save, class_order,
              selected: str, mouse, hint_cid: Optional[str] = None, fire_t: float = 0.0) -> None:
    """Кадр лагеря. selected — класс забега; hint_cid — класс под курсором (подсказка открытия).

    scene — CampScene (с анимацией огня по fire_t, секунды) или pygame.Surface (кадр без анимации).
    """
    if isinstance(scene, CampScene):
        scene.draw_fire(fire_t)
        scene = scene.surface
    surf.blit(scene, (SCENE_X, SCENE_Y))

    title = HT.render("ЛАГЕРЬ", "lg", HT.HEAD)
    _plate_text(surf, title, (FRAME_W // 2, 36), pad=(24, 8))  # заголовок на подложке, сверху кадра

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
        _plate_text(surf, label, (rect.centerx, rect.bottom + 14), pad=(8, 3))

    _button(surf, BTN_SKILL, "Дерево умений", button_at(mouse) == "skill")
    _button(surf, BTN_LEVEL, "Выбор уровня", button_at(mouse) == "level", primary=True)
    _button(surf, BTN_BACK, "НАЗАД [Esc]", button_at(mouse) == "back")

    if hint_cid is not None and not save.class_unlocked(hint_cid):
        text = save.class_unlock_hint(hint_cid)
    else:
        text = "Клик по герою — класс забега · Enter — выбор уровня"
    hint = HT.fit(text, "xs", HT.DIM, FRAME_W - 48)
    _plate_text(surf, hint, (FRAME_W // 2, FRAME_H - 14), pad=(12, 3))


# ---------------------------------------------------------------------------
# W2.6: панель описания героя (клик по герою в лагере).
# Крупный герой (HERO_BOX, целое кратное), полоски ARMOR / FIREPOWER / MOBILITY,
# особенности класса. Значения полосок — производные от стартовых параметров класса
# (CharacterClass), баланс не меняется; таблица огневой мощи — по стартовому оружию.
# ---------------------------------------------------------------------------
PANEL_RECT = pygame.Rect(260, 70, 760, 540)
PANEL_CLOSE = pygame.Rect(FRAME_W // 2 - 110, PANEL_RECT.bottom - 60, 220, 40)
PANEL_SEGMENTS = 5
PANEL_STAT_TITLES = ("ARMOR", "FIREPOWER", "MOBILITY")
# огневая мощь по стартовому оружию (1..5): пистолет 2, автомат 3, дробовик 4
FIREPOWER_BY_WEAPON = {"pistol": 2, "smg": 3, "shotgun": 4}


def class_profile(cid: str) -> Dict[str, object]:
    """Полоски и особенности класса для панели (значения 1..5 и список строк)."""
    spec = CHARACTER_CLASSES[cid]
    armor = max(1, min(5, round(3 * spec.max_hp_mult)))
    mobility = max(1, min(5, round(3 + (spec.speed_mult - 1) * 10 + (spec.dash_charges - 1))))
    firepower = FIREPOWER_BY_WEAPON.get(spec.weapon, 2)
    feats = [f"Оружие: {WEAPONS[spec.weapon].name}",
             f"Рывки: {spec.dash_charges}",
             f"Запас HP: x{spec.max_hp_mult:g}" if spec.max_hp_mult != 1.0 else "Запас HP: базовый",
             f"Скорость: x{spec.speed_mult:g}" if spec.speed_mult != 1.0 else "Скорость: базовая"]
    if spec.drone:
        feats.append("Дрон с начала забега")
    if spec.coin_mult != 1.0:
        feats.append(f"Монеты: x{spec.coin_mult:g}")
    return {"stats": (("ARMOR", armor), ("FIREPOWER", firepower), ("MOBILITY", mobility)),
            "features": feats, "rule": spec.rule.replace("×", "x"), "name": spec.name}


def panel_close_at(pos) -> bool:
    return PANEL_CLOSE.collidepoint(pos)


def panel_contains(pos) -> bool:
    return PANEL_RECT.collidepoint(pos)


def draw_hero_panel(surf: pygame.Surface, cid: str, assets: dict, save) -> None:
    """Панель героя поверх лагеря: затемнение палитрой (α 170), карточка, герой ×2, полоски, особенности."""
    dim = pygame.Surface((FRAME_W, FRAME_H), pygame.SRCALPHA)
    dim.fill((*_rgb(HT.PALETTE["P00"]), 170))
    surf.blit(dim, (0, 0))
    pygame.draw.rect(surf, PLATE, PANEL_RECT, border_radius=6)
    pygame.draw.rect(surf, ACCENT, PANEL_RECT, 2, border_radius=6)

    prof = class_profile(cid)
    unlocked = save.class_unlocked(cid)
    title = HT.fit(prof["name"], "lg", HT.HEAD, PANEL_RECT.w - 40)
    surf.blit(title, title.get_rect(center=(PANEL_RECT.centerx, PANEL_RECT.y + 34)))

    # крупный герой: кадр ×2 (136 px) на подложке слева
    skins = assets.get("player_classes", {})
    frames = skins.get(cid, assets["player"])
    sprite = pygame.transform.scale(frames["down"][0], (HERO_BOX, HERO_BOX))
    if not unlocked:
        sprite = _dark(sprite)
    stage = pygame.Rect(PANEL_RECT.x + 40, PANEL_RECT.y + 80, 200, 220)
    pygame.draw.rect(surf, PLATE_HOVER, stage, border_radius=4)
    pygame.draw.rect(surf, EDGE, stage, 1, border_radius=4)
    surf.blit(sprite, sprite.get_rect(center=stage.center))

    # правая колонка: особенность, полоски, параметры
    x0 = PANEL_RECT.x + 280
    colw = PANEL_RECT.right - 40 - x0
    y = PANEL_RECT.y + 80
    rule_lines = HT.wrap_lines("Особенность: " + prof["rule"], "sm", colw, max_lines=2)
    for line in rule_lines:
        t = HT.render(line, "sm", HT.TEXT)
        surf.blit(t, (x0, y))
        y += HT.line_height("sm") + 2
    y += 14
    label_w = 150
    seg_w, seg_h, gap = 40, 16, 6
    for stat, value in prof["stats"]:
        lab = HT.render(stat, "xs", HT.HEAD if unlocked else HT.DIM)
        surf.blit(lab, (x0, y + (seg_h - lab.get_height()) // 2))
        sx = x0 + label_w
        for i in range(PANEL_SEGMENTS):
            r = pygame.Rect(sx + i * (seg_w + gap), y, seg_w, seg_h)
            if i < value:
                pygame.draw.rect(surf, ACCENT if unlocked else EDGE, r, border_radius=2)
            else:
                pygame.draw.rect(surf, PLATE, r, border_radius=2)
            pygame.draw.rect(surf, EDGE, r, 1, border_radius=2)
        y += seg_h + 18
    y += 10
    head = HT.render("Параметры класса", "xs", HT.HEAD if unlocked else HT.DIM)
    surf.blit(head, (x0, y))
    y += HT.line_height("xs") + 6
    for feat in prof["features"]:
        t = HT.fit("· " + feat, "sm", HT.TEXT if unlocked else HT.DIM, colw)
        surf.blit(t, (x0, y))
        y += HT.line_height("sm") + 4

    if not unlocked:
        hint = HT.fit(save.class_unlock_hint(cid), "xs", HT.DIM, colw)
        surf.blit(hint, (x0, PANEL_RECT.bottom - 110))

    _button(surf, PANEL_CLOSE, "ЗАКРЫТЬ [Esc]", PANEL_CLOSE.collidepoint(pygame.mouse.get_pos()))
