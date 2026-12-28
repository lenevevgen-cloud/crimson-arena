"""Лагерь (шаг 30.3, решение автора): экран после «Играть».

Сцена scene_ai2 — холст 1280×720 на весь кадр (рендер TS-оракула ai2_1280, без растяжения и полей).
Четыре героя (классы забега) стоят по кольцу вокруг костра: верх-лево, верх-право, низ-лево, низ-право
(порядок CLASS_ORDER). Клик по герою выбирает класс, закрытый не выбирается.
Заголовок, подписи героев и подсказка — на тёмных подложках (тексты читаются на тёмном полу).
Кнопки: «Дерево умений», «Выбор уровня», «Назад [Esc]». Весь текст — шрифтом ui2 (hud_text).
Сцена собирается один раз в загрузке (assets["camp_scene"]): база с камнями очага и слой огня.
В кадре огонь перерисовывает свою область по времени (анимация 1.6 с, шаг 30.3 пункт 4п); остальное — вывод.
"""
import hashlib
import os
import pickle
import tempfile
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


# G (ускорение run_all): база сцены — детерминированный рендер (~17 с), одинаковый в каждом процессе тестов.
# Дисковый кэш на диске (pickle), ключ — хэш исходников, от которых зависит рендер. Промах, битый файл или
# недоступный каталог — обычный рендер без кэша. Каталог: $ARENA_SCENE_CACHE или <tmp>/arena_scene_cache.
def _scene_cache_dir() -> str:
    return os.environ.get("ARENA_SCENE_CACHE") or os.path.join(tempfile.gettempdir(), "arena_scene_cache")


def _scene_cache_key() -> str:
    root = os.path.dirname(os.path.abspath(__file__))
    files = [os.path.join(root, "camp.py"), os.path.join(root, "hud_text.py")]
    for sub, ext in (("scene_ai2", ".py"), (os.path.join("ui2", "data"), ".json")):
        for dp, dn, fn in os.walk(os.path.join(root, sub)):
            dn[:] = [d for d in dn if d != "__pycache__"]
            files += [os.path.join(dp, f) for f in fn if f.endswith(ext)]
    h = hashlib.sha256()
    for f in sorted(files):
        h.update(os.path.relpath(f, root).encode("utf-8"))
        with open(f, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:20]


def _render_base_cached():
    """База сцены лагеря: из дискового кэша, иначе render_menu_surface (и запись в кэш)."""
    cache_dir = _scene_cache_dir()
    path = os.path.join(cache_dir, f"camp_base_{_scene_cache_key()}.pkl")
    try:
        with open(path, "rb") as fh:
            return pickle.load(fh)
    except Exception:  # noqa: BLE001 — нет файла, битый файл, другая версия: рендерим заново
        pass
    base = render_menu_surface(CANVAS, FIRE_HEARTH)
    try:
        os.makedirs(cache_dir, exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "wb") as fh:
            pickle.dump(base, fh, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, path)  # атомарно: два параллельных процесса не портят файл
    except OSError:
        pass
    return base


def build_camp_scene() -> CampScene:
    """Сцена лагеря: база (камни очага, без пламени) → поверхность 1:1; слой огня. Одноразово при загрузке."""
    pal = palette_rgb()
    base = _render_base_cached()
    surface = pygame.image.frombuffer(bytes(base.to_rgba(pal)), (SCENE_W, SCENE_H), "RGBA").convert()
    scene = CampScene(surface, FireLayer(base, pal))
    scene.draw_fire(0.0)  # первый кадр огня уже в поверхности
    return scene


# Ход 30, задача 1 (решение автора): при открытой панели мир лагеря (фон, герои, огонь, подписи) уменьшается
# некратно и центрируется, чтобы все герои были видны целиком левее панели. Исключение из пиксельного правила —
# только экран лагеря. UI (заголовок, кнопки, панель, подсказка) остаётся 1:1. Сдвиг ряда (ход 29) отменён.
# Правка автора (ход 30): вся сцена лагеря (кадр 1280×720) вписывается в свободную область экрана ЦЕЛИКОМ,
# одним масштабом для мира и героев, без кропа. Центр сцены — центр свободной области.
#   панель открыта: свободна левая часть (x 0..PANEL_RECT.left, вся высота) → масштаб 892/1280 ≈ 0.697,
#                   сцена 892×502, поля сверху и снизу равны (109 px);
#   панель закрыта: весь экран → масштаб 1.0 (1:1).
# Некратное масштабирование — исключение только для экрана лагеря; UI (заголовок, кнопки, панель) — 1:1.
ZOOM_ANCHOR = (FRAME_W // 2, FRAME_H // 2)     # точка сцены, которая ставится в центр вида
FULL_VIEW = (1.0, FRAME_W / 2, FRAME_H / 2)    # вид (zoom, cx, cy) без панели: 1:1 по центру экрана


def _to_screen(x: float, y: float, view=FULL_VIEW) -> Tuple[float, float]:
    """Точка сцены (1:1, кадр 1280×720) → экран при виде view = (zoom, cx, cy)."""
    zoom, cx, cy = view
    ax, ay = ZOOM_ANCHOR
    return (cx + (x - ax) * zoom, cy + (y - ay) * zoom)


def hero_feet(view=FULL_VIEW) -> Dict[int, Tuple[float, float]]:
    """Точки ног героев на экране по индексу класса (CLASS_ORDER → углы кольца), при виде view.

    Координаты слотов — из scene_ai2.background.MENU_SLOTS (дизайн), смещение холста (ox, oy).
    """
    by_angle = {slot["angleDeg"]: slot for slot in MENU_SLOTS}
    out: Dict[int, Tuple[float, float]] = {}
    for i, deg in enumerate(CAMP_SLOT_ANGLES):
        slot = by_angle[deg]
        out[i] = _to_screen(SCENE_X + slot["x"] + CANVAS["ox"], SCENE_Y + slot["y"] + CANVAS["oy"], view)
    return out


def hero_rects(class_order, view=FULL_VIEW) -> Dict[str, pygame.Rect]:
    """Прямоугольники героев на экране (кадр 1280×720) при виде view; клики и подсветка — по ним."""
    feet = hero_feet(view)
    box = int(round(HERO_BOX * view[0]))
    rects = {}
    for i, cid in enumerate(class_order):
        fx, fy = feet[i]
        rects[cid] = pygame.Rect(int(round(fx - box / 2)), int(round(fy - box)), box, box)
    return rects


def hero_at(class_order, pos, view=FULL_VIEW) -> Optional[str]:
    for cid, rect in hero_rects(class_order, view).items():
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
              selected: str, mouse, hint_cid: Optional[str] = None, fire_t: float = 0.0, view=FULL_VIEW) -> None:
    """Кадр лагеря. selected — класс забега; hint_cid — класс под курсором (подсказка открытия).

    scene — CampScene (с анимацией огня по fire_t, секунды) или pygame.Surface (кадр без анимации).
    view — (zoom, cx, cy): мир (фон, герои, подписи) рисуется в 1:1 на кадре 1280×720, затем масштабируется
    (smoothscale) и ставится так, что центр сцены — в (cx, cy); поля — тон P00. UI (заголовок, кнопки) — 1:1 поверх.
    """
    if isinstance(scene, CampScene):
        scene.draw_fire(fire_t)
        scene = scene.surface
    zoom = view[0]
    scaled = not (zoom == 1.0 and view[1] == FRAME_W / 2 and view[2] == FRAME_H / 2)
    if not scaled:
        world = surf
    else:
        world = pygame.Surface((FRAME_W, FRAME_H))
    world.blit(scene, (SCENE_X, SCENE_Y))

    rects = hero_rects(class_order, FULL_VIEW)     # мир 1:1
    hovered = hero_at(class_order, mouse, view)    # подсветка — по экранным прямоугольникам
    heroes = assets["camp_heroes"]  # W2.10: спрайты ИИ3 (68 px холст), в лагере ×2 = 136 px
    for cid in class_order:
        rect = rects[cid]
        unlocked = save.class_unlocked(cid)
        sprite = pygame.transform.scale(heroes[cid], (HERO_BOX, HERO_BOX))
        if not unlocked:
            sprite = _dark(sprite)
        if cid == selected and unlocked:
            pygame.draw.ellipse(world, ACCENT, (rect.x + 14, rect.bottom - 14, rect.w - 28, 16), 2)
        world.blit(sprite, rect.topleft)
        name = CHARACTER_CLASSES[cid].name
        if not unlocked:
            color = HT.DIM
        elif cid == selected or cid == hovered:
            color = HT.HEAD
        else:
            color = HT.TEXT
        label = HT.fit(name, "xs", color, 180)
        _plate_text(world, label, (rect.centerx, rect.bottom + 14), pad=(8, 3))

    if scaled:
        w, h = int(round(FRAME_W * zoom)), int(round(FRAME_H * zoom))
        ox, oy = _to_screen(0, 0, view)                  # левый верхний угол сцены на экране
        surf.fill(_rgb(HT.PALETTE["P00"]))              # поля вокруг уменьшенной сцены — тон палитры P00
        surf.blit(pygame.transform.smoothscale(world, (w, h)), (int(round(ox)), int(round(oy))))

    title = HT.render("ЛАГЕРЬ", "lg", HT.HEAD)
    _plate_text(surf, title, (FRAME_W // 2, 36), pad=(24, 8))  # заголовок на подложке, сверху кадра (UI 1:1)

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
# W2.6 (ревизия A, решения автора): панель описания героя — колонка справа, лагерь и костёр видны.
# Клик по герою открывает панель (класс выбирается как раньше); при открытой панели сцена лагеря вписывается в левую часть (camp_view).
# Полоски: БРОНЯ / УРОН / ПОДВИЖНОСТЬ — производные от стартовых параметров класса (CharacterClass);
# баланс не менялся; огневая мощь по стартовому оружию (FIREPOWER_BY_WEAPON).
# ---------------------------------------------------------------------------
PANEL_RECT = pygame.Rect(892, 70, 388, 560)  # N6 (концепт а): колонка справа, ширина 388 = минимум под полоски (см. проверку в test_camp)   # правая треть кадра, y 70..630 (кнопка «Выбор уровня» x<890 не закрыта)
PANEL_CLOSE = pygame.Rect(PANEL_RECT.centerx - 110, PANEL_RECT.bottom - 48, 220, 36)


def camp_view(panel_open: bool) -> Tuple[float, float, float]:
    """Вид лагеря (zoom, cx, cy): вся сцена вписана в свободную область одним масштабом, центр — в центре области.
    Панель открыта — свободна левая часть (0..PANEL_RECT.left); закрыта — весь экран."""
    free_w = PANEL_RECT.left if panel_open else FRAME_W
    zoom = min(free_w / FRAME_W, FRAME_H / FRAME_H)
    return (zoom, free_w / 2, FRAME_H / 2)


PANEL_ZOOM = camp_view(True)[0]   # масштаб сцены при открытой панели (≈0.697)
PANEL_SEGMENTS = 5
# огневая мощь по стартовому оружию (1..5): пистолет 2, автомат 3, дробовик 4
FIREPOWER_BY_WEAPON = {"pistol": 2, "smg": 3, "shotgun": 4}


def class_profile(cid: str) -> Dict[str, object]:
    """Полоски и особенности класса для панели (значения 1..5 и список строк)."""
    spec = CHARACTER_CLASSES[cid]
    armor = max(1, min(5, round(3 * spec.max_hp_mult)))
    mobility = max(1, min(5, round(3 + (spec.speed_mult - 1) * 10 + (spec.dash_charges - 1))))
    firepower = FIREPOWER_BY_WEAPON.get(spec.weapon, 2)
    feats = [f"Оружие: {WEAPONS[spec.weapon].name}", f"Рывки: {spec.dash_charges}"]
    if spec.max_hp_mult != 1.0:                       # в список — только отличия от базы
        feats.append(f"Запас HP: ×{spec.max_hp_mult:g}")
    if spec.speed_mult != 1.0:
        feats.append(f"Скорость: ×{spec.speed_mult:g}")
    if spec.drone:
        feats.append("Дрон с начала забега")
    if spec.coin_mult != 1.0:
        feats.append(f"Монеты: ×{spec.coin_mult:g}")
    return {"stats": (("БРОНЯ", armor), ("УРОН", firepower), ("ПОДВИЖНОСТЬ", mobility)),
            "features": feats, "rule": spec.rule, "name": spec.name}


def panel_close_at(pos) -> bool:
    return PANEL_CLOSE.collidepoint(pos)


def panel_contains(pos) -> bool:
    return PANEL_RECT.collidepoint(pos)


def draw_hero_panel(surf: pygame.Surface, cid: str, assets: dict, save) -> None:
    """Панель героя — колонка справа: подложка, герой ×2 (136 px), особенность, полоски, параметры."""
    pygame.draw.rect(surf, PLATE, PANEL_RECT, border_radius=6)
    pygame.draw.rect(surf, ACCENT, PANEL_RECT, 2, border_radius=6)

    prof = class_profile(cid)
    unlocked = save.class_unlocked(cid)
    px, py, pw = PANEL_RECT.x, PANEL_RECT.y, PANEL_RECT.w
    inner_x = px + 24
    inner_w = pw - 48
    title = HT.fit(prof["name"], "lg", HT.HEAD, pw - 40)
    surf.blit(title, title.get_rect(center=(PANEL_RECT.centerx, py + 34)))

    # крупный герой: спрайт ИИ3 (68 px холст) ×2 = 136 px на подложке сверху
    sprite = pygame.transform.scale(assets["camp_heroes"][cid], (HERO_BOX, HERO_BOX))
    if not unlocked:
        sprite = _dark(sprite)
    stage = pygame.Rect(0, 0, 220, 130)          # верх ниже строки заголовка (py+16..py+52)
    stage.center = (PANEL_RECT.centerx, py + 131)
    pygame.draw.rect(surf, PLATE_HOVER, stage, border_radius=4)
    pygame.draw.rect(surf, EDGE, stage, 1, border_radius=4)
    surf.blit(sprite, sprite.get_rect(center=stage.center))

    y = stage.bottom + 14
    for line in HT.wrap_lines("Особенность: " + prof["rule"], "sm", inner_w, max_lines=3):  # полный текст правила (3 строки)
        surf.blit(HT.render(line, "sm", HT.TEXT), (inner_x, y))
        y += HT.line_height("sm") + 2
    y += 12

    label_w = 150
    seg_w, seg_h, gap = 34, 14, 5
    for stat, value in prof["stats"]:
        lab = HT.render(stat, "xs", HT.HEAD if unlocked else HT.DIM)
        surf.blit(lab, (inner_x, y + (seg_h - lab.get_height()) // 2))
        sx = inner_x + label_w
        for i in range(PANEL_SEGMENTS):
            r = pygame.Rect(sx + i * (seg_w + gap), y, seg_w, seg_h)
            if i < value:
                pygame.draw.rect(surf, ACCENT if unlocked else EDGE, r, border_radius=2)
            else:
                pygame.draw.rect(surf, PLATE, r, border_radius=2)
            pygame.draw.rect(surf, EDGE, r, 1, border_radius=2)
        y += seg_h + 10
    y += 8
    surf.blit(HT.render("Параметры класса", "xs", HT.HEAD if unlocked else HT.DIM), (inner_x, y))
    y += HT.line_height("xs") + 6
    for feat in prof["features"]:
        surf.blit(HT.fit("· " + feat, "sm", HT.TEXT if unlocked else HT.DIM, inner_w), (inner_x, y))
        y += HT.line_height("sm") + 4

    if not unlocked:
        hint = HT.fit(save.class_unlock_hint(cid), "xs", HT.DIM, inner_w)
        surf.blit(hint, (inner_x, PANEL_CLOSE.y - 30))

    _button(surf, PANEL_CLOSE, "ЗАКРЫТЬ [Esc]", PANEL_CLOSE.collidepoint(pygame.mouse.get_pos()))
