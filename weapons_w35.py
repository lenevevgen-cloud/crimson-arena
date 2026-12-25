"""W3.5: оружие в руках героя — 6 видов (пистолет, лазер, миниган, кислотный плеватель, гранатомёт, криопушка).

Эскизы в стиле ai_art2 (жёсткие полигоны, тона ядра ui2, контур P07 1 px), холст 32×24, ствол вправо.
Якорь рукояти — точка (8, 12) холста: в ней герой держит оружие (точка кисти). Player.draw ставит
якорь в точку руки, поворачивая смещение вместе со спрайтом (GRIP_OFFSET с учётом угла прицела).
Остальные виды (дробовик, автомат, плазма, ракета) остаются прежними иконками 28×28.
"""
from typing import Dict, Tuple

import pygame

import ai2_monsters as AM

W, H = 32, 24
GRIP = (8, 12)                       # точка руки на холсте
CENTER = (W / 2.0, H / 2.0)
GRIP_OFFSET = (GRIP[0] - CENTER[0], GRIP[1] - CENTER[1])   # (-8, 0): смещение якоря от центра холста

DARK = (28, 31, 46)                  # P00 #1c1f2e (обводка и тёмная кромка)
SHADE = (98, 94, 153)                # ai_art2 #625E99 — тень корпуса (светлее прежней, чтобы не тянуть контраст вниз)
MID = (154, 169, 213)              # ai_art2 #9AA9D5 — основной тон корпуса
LIGHT = (220, 230, 242)            # ai_art2 #DCE6F2 — свет на корпусе
HI = (233, 229, 210)               # ai_art2 #E9E5D2 — блик
WARM = (177, 107, 140)               # ai_art2 #B16B8C — тёплый акцент (без orange)
WARM_LT = (233, 229, 210)            # ai_art2 #E9E5D2 — светлый край акцента
GLASS = (185, 228, 215)              # ai_art2 #B9E4D7 — свечение (без cyan)
GLASS_MID = (142, 174, 183)          # ai_art2 #8EAEB7 — средний тон свечения
FROST = (220, 230, 242)              # ai_art2 #DCE6F2 — светлая кромка криопушки
TOXIC = (185, 228, 215)              # ai_art2 #B9E4D7 — кислотный заряд (без чистого зелёного)
TOXIC_LT = (217, 229, 183)           # ai_art2 #D9E5B7


def _canvas() -> pygame.Surface:
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def _r(s, col, x, y, w, h):
    pygame.draw.rect(s, col, (x, y, w, h))


def _p(s, col, x, y):
    s.set_at((x, y), (col[0], col[1], col[2], 255))


def draw_pistol() -> pygame.Surface:
    s = _canvas()
    _r(s, SHADE, 8, 8, 16, 5)          # затвор
    _r(s, MID, 8, 9, 16, 3)
    _r(s, HI, 10, 8, 10, 1)           # блик
    _r(s, SHADE, 23, 9, 3, 2)          # ствол-кончик
    _r(s, DARK, 9, 13, 5, 2)
    _r(s, SHADE, 9, 13, 6, 7)          # рукоять
    _r(s, MID, 10, 14, 3, 5)
    _p(s, WARM, 15, 13)                   # акцент — прицельная мушка
    _r(s, DARK, 14, 15, 2, 2)               # спусковая скоба
    return s


def draw_laser() -> pygame.Surface:
    s = _canvas()
    _r(s, DARK, 4, 9, 22, 7)                # корпус
    _r(s, MID, 5, 10, 20, 5)
    _r(s, LIGHT, 6, 10, 16, 1)
    _r(s, SHADE, 2, 11, 4, 4)          # приклад
    _r(s, DARK, 24, 8, 5, 9)                # излучатель
    _r(s, GLASS_MID, 27, 10, 2, 5)               # линза
    _p(s, GLASS, 28, 12)
    _r(s, DARK, 9, 15, 3, 5)                # рукоять
    _r(s, SHADE, 10, 16, 2, 3)
    return s


def draw_minigun() -> pygame.Surface:
    s = _canvas()
    _r(s, DARK, 5, 5, 8, 14)                # корпус-барабан
    _r(s, MID, 6, 6, 6, 12)
    _r(s, HI, 7, 6, 2, 3)
    for y in (8, 12, 16):                   # три ствола
        _r(s, DARK, 12, y - 1, 16, 3)
        _r(s, LIGHT, 13, y, 14, 1)
    _r(s, SHADE, 27, 7, 3, 12)         # дульный узел
    _r(s, DARK, 28, 9, 2, 8)
    _r(s, SHADE, 8, 18, 4, 4)          # рукоять (1 px выше края холста с контуром)
    _p(s, WARM, 6, 17)
    return s


def draw_acid() -> pygame.Surface:
    s = _canvas()
    _r(s, DARK, 2, 4, 7, 9)                 # резервуар (колба)
    _r(s, TOXIC, 3, 6, 5, 6)
    _p(s, TOXIC_LT, 4, 7)
    _r(s, DARK, 9, 10, 15, 6)               # трубка
    _r(s, MID, 10, 11, 13, 4)
    _r(s, LIGHT, 11, 11, 11, 1)
    _r(s, DARK, 24, 11, 5, 4)               # сопло
    _r(s, TOXIC, 25, 12, 3, 2)
    _p(s, TOXIC_LT, 29, 13)               # капля
    _r(s, SHADE, 12, 15, 4, 6)         # рукоять
    _p(s, WARM, 14, 17)
    return s


def draw_grenade() -> pygame.Surface:
    s = _canvas()
    _r(s, DARK, 6, 8, 20, 9)                # ствол-труба
    _r(s, MID, 7, 9, 18, 7)
    _r(s, HI, 8, 9, 14, 1)
    _r(s, DARK, 24, 6, 4, 13)               # дульное кольцо
    _r(s, LIGHT, 25, 7, 2, 11)
    _r(s, DARK, 25, 9, 1, 7)                # тёмная щель камеры
    _r(s, SHADE, 8, 16, 4, 6)          # рукоять
    _r(s, SHADE, 15, 16, 3, 5)         # цевьё
    _p(s, WARM, 27, 12)                   # снаряд в камере
    _p(s, WARM_LT, 28, 11)
    return s


def draw_cryo() -> pygame.Surface:
    s = _canvas()
    _r(s, DARK, 3, 5, 11, 13)               # канистра
    _r(s, MID, 4, 6, 9, 11)
    _r(s, FROST, 5, 7, 3, 9)                # ледяная кромка
    _r(s, GLASS_MID, 9, 8, 2, 6)
    _r(s, DARK, 13, 10, 13, 5)              # ствол
    _r(s, MID, 14, 11, 11, 3)
    _r(s, FROST, 15, 11, 9, 1)
    _r(s, DARK, 25, 8, 4, 9)                # дульный конус
    _r(s, GLASS_MID, 26, 10, 2, 5)
    _p(s, FROST, 28, 12)                    # кристаллы
    _r(s, SHADE, 8, 17, 4, 5)          # рукоять
    return s


BUILDERS = {
    "pistol": draw_pistol,
    "laser": draw_laser,
    "minigun": draw_minigun,
    "acid": draw_acid,
    "grenade": draw_grenade,
    "cryo": draw_cryo,
}


def build_weapon(name: str) -> pygame.Surface:
    """Оружие с контуром P07 1 px (AM._outline). Холст 32×24, ствол вправо, точка руки — GRIP."""
    base = BUILDERS[name]()
    return AM._outline(base, AM.OUTLINE)


def build_all() -> Dict[str, pygame.Surface]:
    return {name: build_weapon(name) for name in BUILDERS}


def grip_offset_rotated(deg: float, flipped: bool = False) -> Tuple[float, float]:
    """Смещение якоря от центра вращённого спрайта. pygame.transform.rotate(s, -deg) — визуально по часовой
    при положительном deg; поворот вектора экранных координат (y вниз), угол A = -deg (рад).
    flipped=True — спрайт отзеркален по вертикали (взгляд влево, |deg|>90): строка якоря становится H-1-GRIP[1]."""
    import math
    a = math.radians(-deg)
    vx, vy = GRIP_OFFSET
    if flipped:
        vy = (H - 1 - GRIP[1]) - CENTER[1]
    return (vx * math.cos(a) + vy * math.sin(a), -vx * math.sin(a) + vy * math.cos(a))


def rotate_vec(vx: float, vy: float, deg: float) -> Tuple[float, float]:
    """Поворот вектора экранных координат тем же правилом, что pygame.transform.rotate(s, -deg)."""
    import math
    a = math.radians(-deg)
    return (vx * math.cos(a) + vy * math.sin(a), -vx * math.sin(a) + vy * math.cos(a))


def native_muzzle(surf) -> Tuple[int, int]:
    """Пиксель дула: самый правый непрозрачный пиксель спрайта (на холсте 32×24, ствол вправо)."""
    best = (GRIP[0], GRIP[1])
    for y in range(surf.get_height()):
        for x in range(surf.get_width()):
            if surf.get_at((x, y)).a and x >= best[0]:
                best = (x, y)
    return best
