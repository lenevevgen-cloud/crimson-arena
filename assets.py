"""
Модуль assets.py — процедурная генерация ВСЕЙ графики игры (без внешних файлов).

При первом запуске создаётся папка assets/, куда сохраняются PNG — исключительно
как кеш/отладка, сама игра работает с поверхностями в памяти.

Обновления:
- монстры: 48 px (обычные), 64 px (танк), 112 px (босс); 4 кадра анимации
  на каждое из 4 направлений; тень-эллипс, тёмная обводка, блики, светящиеся
  глаза, анимация конечностей, пульсирующая аура фазы у босса;
- оружие: детальные иконки 28x28 с металлическими градиентами, стволом и
  рукоятью + вспышки выстрела для каждого ствола;
- пули: вытянутый след (капсула-трейсер);
- темы арен уровней 6-10 (лаборатория, док, пустошь, криптохрам, тронный зал):
  свои полы и препятствия, выбор через level_tileset(assets, номер_уровня).
"""
from __future__ import annotations

import math
import os
import random
from typing import Dict, List, Tuple

import pygame

ASSETS_DIR = "assets"

# ---------------------------------------------------------------------------
# Палитра
# ---------------------------------------------------------------------------
OUTLINE_COLOR = (18, 20, 26)
PLAYER_SUIT = (66, 150, 235)
PLAYER_SUIT_DARK = (40, 100, 175)
PLAYER_SKIN = (242, 204, 168)
PLAYER_VISOR = (160, 235, 255)

MONSTER_COLORS: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = {
    "zombie": ((95, 175, 85), (58, 120, 52)),
    "sprinter": ((230, 85, 65), (165, 42, 32)),
    "tank": ((130, 100, 165), (80, 58, 110)),
    "spitter": ((195, 220, 60), (130, 155, 25)),
    "bomber": ((255, 145, 35), (195, 70, 15)),
    "boss": ((170, 28, 55), (105, 14, 34)),
}

# Размеры спрайтов монстров (по требованиям: 48 / 64 / 112)
MONSTER_SIZES: Dict[str, int] = {
    "zombie": 48,
    "sprinter": 48,
    "tank": 64,
    "spitter": 48,
    "bomber": 48,
    "boss": 112,
}

EYE_COLORS: Dict[str, Tuple[int, int, int]] = {
    "zombie": (255, 70, 60),
    "sprinter": (255, 235, 110),
    "tank": (255, 95, 95),
    "spitter": (225, 255, 120),
    "bomber": (255, 240, 160),
    "boss": (255, 205, 70),
}

WEAPON_COLORS: Dict[str, Tuple[int, int, int]] = {
    "pistol": (190, 198, 210),
    "shotgun": (168, 112, 66),
    "smg": (95, 110, 130),
    "laser": (70, 185, 235),
    "grenade": (95, 135, 75),
    "minigun": (176, 178, 188),
    "plasma": (120, 95, 235),
    "missile": (212, 96, 72),
    "cryo": (96, 205, 235),
}

BULLET_COLORS: Dict[str, Tuple[int, int, int]] = {
    "pistol": (255, 225, 95),
    "shotgun": (255, 155, 50),
    "smg": (110, 235, 255),
    "laser": (60, 220, 255),
    "grenade": (235, 90, 60),
    "plasma": (150, 110, 255),
    "missile": (255, 120, 70),
    "cryo": (140, 225, 255),
    "enemy": (185, 255, 60),
}


# ---------------------------------------------------------------------------
# Базовые примитивы
# ---------------------------------------------------------------------------
def _make_surface(size: Tuple[int, int]) -> pygame.Surface:
    return pygame.Surface(size, pygame.SRCALPHA)


def _save_and_return(surf: pygame.Surface, filename: str) -> pygame.Surface:
    """Сохраняет PNG (кеш) и возвращает поверхность. Ошибка записи не критична."""
    try:
        pygame.image.save(surf, os.path.join(ASSETS_DIR, filename))
    except (pygame.error, OSError):
        pass
    return surf


def _clamp(c: int) -> int:
    return max(0, min(255, c))


def _mix(a: Tuple[int, int, int], b: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    """Смешение двух цветов: t=0 -> a, t=1 -> b."""
    return (
        _clamp(int(a[0] + (b[0] - a[0]) * t)),
        _clamp(int(a[1] + (b[1] - a[1]) * t)),
        _clamp(int(a[2] + (b[2] - a[2]) * t)),
    )


def _draw_outlined_circle(
    surf: pygame.Surface,
    color: Tuple[int, int, int],
    center: Tuple[int, int],
    radius: int,
    outline: int = 2,
) -> None:
    """Круг с тёмной обводкой."""
    pygame.draw.circle(surf, OUTLINE_COLOR, center, radius + outline)
    pygame.draw.circle(surf, color, center, radius)


def _draw_outlined_rect(
    surf: pygame.Surface,
    color: Tuple[int, int, int],
    rect: pygame.Rect,
    outline: int = 2,
    border_radius: int = 3,
) -> None:
    outer = rect.inflate(outline * 2, outline * 2)
    pygame.draw.rect(surf, OUTLINE_COLOR, outer, border_radius=border_radius + 1)
    pygame.draw.rect(surf, color, rect, border_radius=border_radius)


def _glow_circle(surf: pygame.Surface, color: Tuple[int, int, int], center: Tuple[int, int], radius: int, alpha: int = 90) -> None:
    """Мягкое свечение глаз/ядра через полупрозрачный слой."""
    size = radius * 2 + 4
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    for i in range(3):
        r = max(1, radius - i * max(1, radius // 3))
        a = max(12, alpha // (i + 1))
        pygame.draw.circle(layer, (*color, a), (size // 2, size // 2), r)
    surf.blit(layer, (center[0] - size // 2, center[1] - size // 2))


def _metal_gradient_rect(
    surf: pygame.Surface,
    rect: pygame.Rect,
    base: Tuple[int, int, int],
    border_radius: int = 3,
) -> None:
    """Металлический градиент: светлая кромка сверху, тень снизу."""
    top = _mix(base, (255, 255, 255), 0.34)
    bottom = _mix(base, (0, 0, 0), 0.42)
    for y in range(rect.height):
        t = y / max(1, rect.height - 1)
        pygame.draw.line(surf, _mix(top, bottom, t), (rect.x, rect.y + y), (rect.x + rect.width - 1, rect.y + y))
    pygame.draw.rect(surf, OUTLINE_COLOR, rect, 1, border_radius=border_radius)


# ---------------------------------------------------------------------------
# Игрок (4 направления x 4 кадра)
# ---------------------------------------------------------------------------
def _generate_player_sprites() -> Dict[str, List[pygame.Surface]]:
    directions = ["down", "up", "left", "right"]
    result: Dict[str, List[pygame.Surface]] = {}
    size = 44
    cx, cy = size // 2, size // 2
    for d in directions:
        frames: List[pygame.Surface] = []
        for f in range(4):
            surf = _make_surface((size, size))
            step = math.sin(f * math.pi / 2) * 3.5
            if d in ("down", "up"):
                left_foot = (cx - 6, int(cy + 8 + step))
                right_foot = (cx + 6, int(cy + 8 - step))
            else:
                left_foot = (int(cx - 4 + step), cy + 10)
                right_foot = (int(cx + 4 - step), cy + 10)
            _draw_outlined_circle(surf, (45, 50, 62), left_foot, 4, 2)
            _draw_outlined_circle(surf, (45, 50, 62), right_foot, 4, 2)
            if d in ("down", "up"):
                body_rect = pygame.Rect(cx - 10, cy - 7, 20, 15)
            else:
                body_rect = pygame.Rect(cx - 8, cy - 8, 16, 16)
            _draw_outlined_rect(surf, PLAYER_SUIT_DARK, body_rect, 2, 5)
            _draw_outlined_circle(surf, PLAYER_SUIT, (cx, cy - 2), 9, 2)
            # блик на шлеме
            pygame.draw.circle(surf, (150, 205, 255), (cx - 4, cy - 6), 2)
            if d == "down":
                pygame.draw.rect(surf, PLAYER_VISOR, (cx - 5, cy - 1, 10, 4), border_radius=2)
                pygame.draw.circle(surf, PLAYER_SKIN, (cx - 10, cy + 3), 3)
                pygame.draw.circle(surf, PLAYER_SKIN, (cx + 10, cy + 3), 3)
            elif d == "up":
                pygame.draw.rect(surf, (48, 118, 195), (cx - 5, cy - 7, 10, 4), border_radius=2)
                pygame.draw.circle(surf, PLAYER_SKIN, (cx - 10, cy - 2), 3)
                pygame.draw.circle(surf, PLAYER_SKIN, (cx + 10, cy - 2), 3)
            elif d == "left":
                pygame.draw.rect(surf, PLAYER_VISOR, (cx - 8, cy - 4, 5, 4), border_radius=2)
                pygame.draw.circle(surf, PLAYER_SKIN, (cx - 7, cy + 4), 3)
            else:
                pygame.draw.rect(surf, PLAYER_VISOR, (cx + 3, cy - 4, 5, 4), border_radius=2)
                pygame.draw.circle(surf, PLAYER_SKIN, (cx + 7, cy + 4), 3)
            frames.append(_save_and_return(surf, f"player_{d}_{f}.png"))
        result[d] = frames
    return result


# ---------------------------------------------------------------------------
# Монстры: 6 типов x 4 направления x 4 кадра
# ---------------------------------------------------------------------------
DIRECTIONS: Dict[str, Tuple[int, int]] = {
    "down": (0, 1),
    "up": (0, -1),
    "left": (-1, 0),
    "right": (1, 0),
}


def _draw_shadow(surf: pygame.Surface, cx: int, cy: int, w: int, h: int) -> None:
    """Тень-эллипс под ногами — придаёт существам вес."""
    shadow = pygame.Surface((w + 8, h + 8), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 110), (4, 4, w, h))
    surf.blit(shadow, (cx - w // 2 - 4, cy - h // 2 - 4))


def _draw_eyes(
    surf: pygame.Surface,
    cx: int,
    cy: int,
    offset: Tuple[int, int],
    spread: int,
    radius: int,
    color: Tuple[int, int, int],
    vertical: int = 0,
) -> None:
    """Светящиеся глаза, смещённые в сторону взгляда."""
    dx, dy = offset
    for sign in (-1, 1):
        ex = cx + dx * 3 + (sign * spread if dx == 0 else 0)
        ey = cy + dy * 3 + vertical + (sign * spread if dy != 0 else 0)
        if dx != 0:
            ex = cx + dx * 3
            ey = cy + vertical + sign * spread
        _glow_circle(surf, color, (ex, ey), radius + 2, 110)
        pygame.draw.circle(surf, OUTLINE_COLOR, (ex, ey), radius + 1)
        pygame.draw.circle(surf, color, (ex, ey), radius)
        pygame.draw.circle(surf, (255, 255, 255), (ex - 1, ey - 1), max(1, radius // 2))


def _draw_monster(
    surf: pygame.Surface,
    mtype: str,
    direction: str,
    frame: int,
    cx: int,
    cy: int,
    size: int,
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
) -> None:
    """Рисует одно тело монстра: конечности, корпус, морда, блики."""
    phase = frame * math.tau / 4.0
    swing = math.sin(phase)          # -1..1 — фаза шага
    dx, dy = DIRECTIONS[direction]
    eye_col = EYE_COLORS[mtype]
    half = size // 2

    # --- общая тень под ногами ---
    _draw_shadow(surf, cx, cy + half - 4, int(size * 0.95), int(size * 0.32))

    if mtype == "zombie":
        # Вытянутые руки, покачивающаяся голова, наклон вперёд
        reach = 10 + swing * 2
        for sign in (-1, 1):
            ax = cx + sign * int(12 + swing * sign * 2)
            ay = cy + 6 + int(swing * sign * 3)
            hand = (ax + dx * reach, ay + dy * reach)
            pygame.draw.line(surf, OUTLINE_COLOR, (ax, ay), hand, 8)
            pygame.draw.line(surf, secondary, (ax, ay), hand, 5)
            _draw_outlined_circle(surf, _mix(secondary, (255, 255, 255), 0.15), hand, 4, 2)
        _draw_outlined_circle(surf, secondary, (cx, cy + 6), 13, 2)          # торс
        _draw_outlined_circle(surf, primary, (cx + dx * 2, cy - 2 + int(swing)), 12, 2)  # голова
        pygame.draw.circle(surf, _mix(primary, (255, 255, 255), 0.28), (cx - 5 + dx * 2, cy - 8 + int(swing)), 3)
        _draw_eyes(surf, cx + dx * 2, cy - 2 + int(swing), (dx, dy), 5, 2, eye_col, -2)
        # пасть
        mouth = (cx + dx * 8, cy + 4 + dy * 6)
        pygame.draw.ellipse(surf, (40, 12, 14), (mouth[0] - 5, mouth[1] - 3, 10, 6))
        pygame.draw.line(surf, (240, 235, 230), (mouth[0] - 3, mouth[1] - 2), (mouth[0] - 3, mouth[1] + 1), 1)
        pygame.draw.line(surf, (240, 235, 230), (mouth[0] + 3, mouth[1] - 2), (mouth[0] + 3, mouth[1] + 1), 1)

    elif mtype == "sprinter":
        # Хищный силуэт: заострённая спина, длинные лапы, когти
        for sign in (-1, 1):
            hip = (cx + sign * 8, cy + 6)
            foot = (cx + sign * (11 + int(swing * sign * 3)), cy + 17)
            pygame.draw.line(surf, OUTLINE_COLOR, hip, foot, 7)
            pygame.draw.line(surf, secondary, hip, foot, 4)
            pygame.draw.line(surf, OUTLINE_COLOR, foot, (foot[0] + sign * 5, foot[1] + 2), 4)
        pts = [
            (cx + dx * 6, cy - 16 + int(swing)),
            (cx + 15, cy + 8 - int(swing)),
            (cx, cy + 6),
            (cx - 15, cy + 8 + int(swing)),
        ]
        pygame.draw.polygon(surf, OUTLINE_COLOR, pts, 4)
        pygame.draw.polygon(surf, primary, pts)
        pygame.draw.polygon(surf, _mix(primary, (255, 255, 255), 0.22),
                            [(cx, cy - 10), (cx + 8, cy + 4), (cx - 8, cy + 4)])
        _draw_outlined_circle(surf, secondary, (cx + dx * 4, cy - 4), 9, 2)
        _draw_eyes(surf, cx + dx * 4, cy - 4, (dx, dy), 4, 2, eye_col, -1)
        mouth = (cx + dx * 10, cy + 1 + dy * 6)
        pygame.draw.polygon(surf, (35, 10, 12), [(mouth[0] - 6, mouth[1] - 3), (mouth[0] + 6, mouth[1] - 3), (mouth[0], mouth[1] + 5)])
        pygame.draw.line(surf, (250, 245, 240), (mouth[0] - 3, mouth[1] - 2), (mouth[0] - 2, mouth[1] + 2), 1)

    elif mtype == "tank":
        # Массивная броня, наплечники, визор
        leg = int(swing * 3)
        for sign in (-1, 1):
            hip = (cx + sign * 11, cy + 10)
            foot = (cx + sign * 13, cy + 24 + leg * sign)
            pygame.draw.line(surf, OUTLINE_COLOR, hip, foot, 12)
            pygame.draw.line(surf, secondary, hip, foot, 8)
        _draw_outlined_rect(surf, secondary, pygame.Rect(cx - 24, cy - 12 + int(swing), 48, 30), 3, 8)  # корпус
        for sign in (-1, 1):  # наплечники
            _draw_outlined_rect(surf, _mix(primary, (255, 255, 255), 0.12),
                                pygame.Rect(cx + sign * 22 - 8, cy - 16, 18, 16), 2, 6)
        _draw_outlined_circle(surf, primary, (cx + dx * 2, cy - 4 + int(swing)), 15, 3)
        pygame.draw.circle(surf, _mix(primary, (255, 255, 255), 0.25), (cx - 7, cy - 12), 4)  # блик
        # светящийся визор, смотрит в сторону игрока
        visor = pygame.Rect(cx - 10 + dx * 6, cy - 6 + dy * 5, 20 if dx == 0 else 12, 6)
        if dx != 0:
            visor = pygame.Rect(cx + dx * 8 - 6, cy - 6, 12, 7)
        pygame.draw.rect(surf, OUTLINE_COLOR, visor.inflate(4, 4), border_radius=3)
        _glow_circle(surf, eye_col, visor.center, 6, 120)
        pygame.draw.rect(surf, eye_col, visor, border_radius=3)
        pygame.draw.rect(surf, (255, 210, 210), (visor.x + 2, visor.y + 2, visor.w - 4, 2), border_radius=1)

    elif mtype == "spitter":
        # Ядовитые пузыри на спине, вытянутая пасть, щупальца-ноги
        for sign in (-1, 1):
            hip = (cx + sign * 9, cy + 8)
            foot = (cx + sign * (12 + int(swing * sign * 2)), cy + 18)
            pygame.draw.line(surf, OUTLINE_COLOR, hip, foot, 7)
            pygame.draw.line(surf, secondary, hip, foot, 4)
        for sign in (-1, 1):  # кислотные мешки
            sac = (cx + sign * 13, cy + 6 + int(swing * sign * 2))
            _draw_outlined_circle(surf, _mix(primary, (255, 255, 190), 0.35), sac, 8, 2)
            pygame.draw.circle(surf, (240, 255, 190), (sac[0] - 2, sac[1] - 3), 2)
        _draw_outlined_circle(surf, primary, (cx, cy - 2), 15, 2)
        pygame.draw.circle(surf, _mix(primary, (255, 255, 255), 0.3), (cx - 6, cy - 9), 4)
        _draw_eyes(surf, cx, cy - 2, (dx, dy), 5, 2, eye_col, -3)
        mouth = (cx + dx * 11, cy + 3 + dy * 8)
        pygame.draw.circle(surf, OUTLINE_COLOR, mouth, 7)
        _glow_circle(surf, (200, 255, 120), mouth, 5, 130)
        pygame.draw.circle(surf, (120, 200, 40), mouth, 5)
        pygame.draw.circle(surf, (240, 255, 200), (mouth[0] - 1, mouth[1] - 1), 2)

    elif mtype == "bomber":
        # Нестабильное ядро: пульс, предупреждающие полосы, маленькие лапы
        pulse = 2 if frame % 2 == 0 else -1
        for sign in (-1, 1):
            foot = (cx + sign * 10, cy + 16 + int(swing * sign * 2))
            pygame.draw.line(surf, OUTLINE_COLOR, (cx + sign * 6, cy + 8), foot, 6)
            pygame.draw.line(surf, secondary, (cx + sign * 6, cy + 8), foot, 3)
        _draw_outlined_circle(surf, secondary, (cx, cy), 17 + pulse, 2)
        _glow_circle(surf, primary, (cx, cy), 13, 90)
        pygame.draw.circle(surf, primary, (cx, cy), 11 + pulse)
        pygame.draw.circle(surf, (255, 235, 150), (cx, cy), 5 + pulse)
        pygame.draw.circle(surf, (255, 255, 255), (cx - 2, cy - 2), 2)
        # полосы опасности по краю
        for ang in range(0, 360, 45):
            a = math.radians(ang + frame * 11)
            x1 = int(cx + math.cos(a) * 12)
            y1 = int(cy + math.sin(a) * 12)
            x2 = int(cx + math.cos(a) * (17 + pulse))
            y2 = int(cy + math.sin(a) * (17 + pulse))
            pygame.draw.line(surf, (255, 220, 120), (x1, y1), (x2, y2), 2)
        _draw_eyes(surf, cx, cy, (dx, dy), 6, 2, eye_col, -6)

    elif mtype == "boss":
        # Гигант: рога, корона-шипы, много глаз, аура фазы
        aura_r = half + 12 + int(math.sin(phase) * 4)
        aura = pygame.Surface((aura_r * 2 + 8, aura_r * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(aura, (235, 45, 70, 60), (aura_r + 4, aura_r + 4), aura_r)
        pygame.draw.circle(aura, (255, 120, 60, 42), (aura_r + 4, aura_r + 4), aura_r - 6)
        surf.blit(aura, (cx - aura_r - 4, cy - aura_r - 4))
        # конечности
        for sign in (-1, 1):
            hip = (cx + sign * 22, cy + 16)
            foot = (cx + sign * (26 + int(swing * sign * 4)), cy + 40)
            pygame.draw.line(surf, OUTLINE_COLOR, hip, foot, 18)
            pygame.draw.line(surf, secondary, hip, foot, 12)
            _draw_outlined_circle(surf, secondary, (foot[0], foot[1] + 2), 8, 2)
        # рога
        for sign in (-1, 1):
            horn = [(cx + sign * 14, cy - 22), (cx + sign * 30, cy - 44), (cx + sign * 22, cy - 16)]
            pygame.draw.polygon(surf, OUTLINE_COLOR, horn, 3)
            pygame.draw.polygon(surf, (232, 214, 176), horn)
        # корпус
        _draw_outlined_circle(surf, secondary, (cx, cy + 8), 36, 3)
        _draw_outlined_circle(surf, primary, (cx, cy - 2 + int(swing)), 28, 3)
        pygame.draw.circle(surf, _mix(primary, (255, 255, 255), 0.22), (cx - 12, cy - 18), 8)
        # корона-шипы
        pts = [(cx - 22, cy - 24), (cx - 12, cy - 40), (cx, cy - 28), (cx + 12, cy - 40), (cx + 22, cy - 24)]
        pygame.draw.polygon(surf, OUTLINE_COLOR, [(x, y + 2) for x, y in pts], 4)
        pygame.draw.polygon(surf, (255, 190, 70), pts)
        # глаза — 6 штук, смотрят в сторону игрока
        eye_layout = [(-16, -10), (16, -10), (0, -18), (-11, 2), (11, 2), (0, -4)]
        for ex, ey in eye_layout:
            _draw_eyes(surf, cx + ex, cy + ey, (dx, dy), 0, 3, eye_col, 0)
        # пасть
        mouth = (cx + dx * 14, cy + 16 + dy * 12)
        mw, mh = (26, 12) if dx == 0 else (16, 14)
        pygame.draw.ellipse(surf, OUTLINE_COLOR, (mouth[0] - mw // 2, mouth[1] - mh // 2, mw, mh))
        pygame.draw.ellipse(surf, (60, 10, 16), (mouth[0] - mw // 2 + 2, mouth[1] - mh // 2 + 2, mw - 4, mh - 4))
        for i in range(5):
            tx = mouth[0] - mw // 2 + 4 + i * (mw - 8) // 4
            pygame.draw.polygon(surf, (245, 240, 235), [(tx - 2, mouth[1] - 3), (tx + 2, mouth[1] - 3), (tx, mouth[1] + 1)])


def _generate_monster_sprites() -> Dict[str, Dict[str, List[pygame.Surface]]]:
    """6 типов x 4 направления x 4 кадра анимации."""
    result: Dict[str, Dict[str, List[pygame.Surface]]] = {}
    for mtype, (primary, secondary) in MONSTER_COLORS.items():
        size = MONSTER_SIZES[mtype]
        pad = 64 if mtype == "boss" else 32
        total = size + pad
        cx = total // 2
        cy = total // 2 - (10 if mtype == "boss" else 4)
        dirs: Dict[str, List[pygame.Surface]] = {}
        for direction in ("down", "up", "left", "right"):
            frames: List[pygame.Surface] = []
            for f in range(4):
                surf = _make_surface((total, total))
                _draw_monster(surf, mtype, direction, f, cx, cy, size, primary, secondary)
                frames.append(_save_and_return(surf, f"monster_{mtype}_{direction}_{f}.png"))
            dirs[direction] = frames
        result[mtype] = dirs
    return result


# ---------------------------------------------------------------------------
# Оружие: иконки 28x28 + вспышки выстрела
# ---------------------------------------------------------------------------
def _generate_weapon_sprites() -> Dict[str, pygame.Surface]:
    """Детальные иконки 28x28: металлический градиент, ствол, рукоять, акцент."""
    result: Dict[str, pygame.Surface] = {}
    for wname, col in WEAPON_COLORS.items():
        surf = _make_surface((28, 28))
        cx, cy = 14, 14
        if wname == "pistol":
            _metal_gradient_rect(surf, pygame.Rect(6, 8, 16, 6), col, 2)      # ствол
            _metal_gradient_rect(surf, pygame.Rect(7, 13, 6, 9), (70, 76, 90), 2)  # рукоять
            pygame.draw.rect(surf, (255, 235, 160), (19, 10, 3, 2))
        elif wname == "shotgun":
            _metal_gradient_rect(surf, pygame.Rect(3, 9, 22, 5), col, 2)      # ствол
            _metal_gradient_rect(surf, pygame.Rect(3, 13, 18, 4), (96, 62, 38), 2)  # цевьё
            _metal_gradient_rect(surf, pygame.Rect(19, 12, 6, 8), (72, 76, 88), 2)  # рукоять
            pygame.draw.circle(surf, (235, 190, 120), (6, 11), 2)
        elif wname == "smg":
            _metal_gradient_rect(surf, pygame.Rect(5, 9, 18, 5), col, 2)
            _metal_gradient_rect(surf, pygame.Rect(9, 13, 5, 9), (58, 64, 78), 2)   # магазин
            _metal_gradient_rect(surf, pygame.Rect(20, 12, 5, 7), (58, 64, 78), 2)
            pygame.draw.rect(surf, (120, 235, 255), (6, 10, 8, 2), border_radius=1)
        elif wname == "laser":
            _metal_gradient_rect(surf, pygame.Rect(3, 10, 22, 7), col, 3)
            pygame.draw.rect(surf, (200, 250, 255), (6, 12, 15, 3), border_radius=2)
            pygame.draw.circle(surf, (235, 255, 255), (23, 13), 2)
            pygame.draw.circle(surf, (60, 220, 255), (23, 13), 4, 1)
        elif wname == "grenade":
            _metal_gradient_rect(surf, pygame.Rect(3, 10, 20, 8), col, 3)
            pygame.draw.circle(surf, OUTLINE_COLOR, (21, 14), 5)
            pygame.draw.circle(surf, (235, 90, 60), (21, 14), 3)
            _metal_gradient_rect(surf, pygame.Rect(6, 17, 7, 7), (66, 72, 84), 2)
        elif wname == "minigun":
            for i, oy in enumerate((-5, 0, 5)):                                # три ствола
                _metal_gradient_rect(surf, pygame.Rect(5, 12 + oy, 18, 4), _mix(col, (0, 0, 0), i * 0.12), 2)
            pygame.draw.circle(surf, OUTLINE_COLOR, (11, 14), 9)
            pygame.draw.circle(surf, _mix(col, (0, 0, 0), 0.2), (11, 14), 7)
            pygame.draw.circle(surf, (255, 215, 140), (11, 14), 3)
            _metal_gradient_rect(surf, pygame.Rect(4, 19, 8, 6), (70, 76, 90), 2)
        elif wname == "plasma":
            _metal_gradient_rect(surf, pygame.Rect(4, 10, 18, 8), _mix(col, (30, 30, 60), 0.35), 4)
            _glow_circle(surf, (170, 130, 255), (21, 14), 6, 150)
            pygame.draw.circle(surf, (200, 175, 255), (21, 14), 4)
            pygame.draw.circle(surf, (255, 255, 255), (20, 13), 2)
            pygame.draw.rect(surf, (120, 95, 235), (7, 12, 10, 3), border_radius=2)
        elif wname == "missile":
            _metal_gradient_rect(surf, pygame.Rect(3, 9, 16, 10), col, 3)      # контейнер
            for oy in (11, 15):
                pygame.draw.circle(surf, (255, 170, 110), (21, oy), 3)
                pygame.draw.circle(surf, (255, 235, 200), (21, oy), 1)
            pygame.draw.rect(surf, (255, 230, 140), (6, 11, 8, 2), border_radius=1)
        elif wname == "cryo":
            _metal_gradient_rect(surf, pygame.Rect(4, 10, 18, 8), _mix(col, (20, 60, 80), 0.35), 3)
            # кристаллические шипы
            for i in range(3):
                px = 8 + i * 6
                pygame.draw.polygon(surf, (210, 245, 255), [(px, 10), (px + 3, 3), (px + 6, 10)])
            pygame.draw.circle(surf, (220, 250, 255), (21, 14), 3)
            pygame.draw.rect(surf, (160, 230, 255), (7, 12, 10, 3), border_radius=2)
        result[wname] = _save_and_return(surf, f"weapon_{wname}.png")
    return result


def _generate_muzzle_flashes() -> Dict[str, pygame.Surface]:
    """Вспышка выстрела для каждого ствола (смотрит вправо, поворот при отрисовке)."""
    result: Dict[str, pygame.Surface] = {}
    for wname, col in WEAPON_COLORS.items():
        surf = _make_surface((34, 34))
        cx, cy = 8, 17
        hot = _mix(col, (255, 255, 255), 0.55)
        # вытянутый язычок пламени
        pts = [(cx - 4, cy), (cx + 12, cy - 7), (cx + 10, cy), (cx + 12, cy + 7)]
        pygame.draw.polygon(surf, (*hot, 210), pts)
        pygame.draw.polygon(surf, (*_mix(col, (255, 240, 170), 0.5), 255),
                            [(cx - 2, cy), (cx + 18, cy - 4), (cx + 15, cy), (cx + 18, cy + 4)])
        _glow_circle(surf, hot, (cx + 4, cy), 11, 120)
        for i in range(6):  # искры
            a = math.radians(-40 + i * 16)
            r = 12 + (i % 3) * 3
            pygame.draw.line(surf, (255, 235, 180), (cx + 6, cy),
                             (int(cx + 6 + math.cos(a) * r), int(cy + math.sin(a) * r)), 2)
        result[wname] = _save_and_return(surf, f"muzzle_{wname}.png")
    return result


# ---------------------------------------------------------------------------
# Пули: вытянутый след (капсула-трейсер)
# ---------------------------------------------------------------------------
def _generate_bullet_sprites() -> Dict[str, pygame.Surface]:
    result: Dict[str, pygame.Surface] = {}
    for bname, col in BULLET_COLORS.items():
        if bname == "laser":
            surf = _make_surface((34, 12))
            pygame.draw.rect(surf, OUTLINE_COLOR, (0, 2, 34, 8), border_radius=4)
            pygame.draw.rect(surf, col, (2, 3, 30, 6), border_radius=3)
            pygame.draw.rect(surf, (235, 255, 255), (6, 5, 22, 2), border_radius=1)
        elif bname in ("grenade", "missile"):
            surf = _make_surface((24, 14))
            # корпус снаряда + конус носовой части
            pygame.draw.polygon(surf, OUTLINE_COLOR, [(2, 3), (20, 3), (23, 7), (20, 11), (2, 11)])
            pygame.draw.polygon(surf, col, [(3, 4), (19, 4), (21, 7), (19, 10), (3, 10)])
            pygame.draw.polygon(surf, _mix(col, (255, 255, 255), 0.4), [(14, 4), (19, 4), (21, 7), (19, 6), (14, 6)])
            pygame.draw.rect(surf, (255, 190, 120), (1, 5, 3, 4), border_radius=1)  # хвост огня
        elif bname == "plasma":
            surf = _make_surface((28, 16))
            _glow_circle(surf, col, (14, 8), 8, 130)
            pygame.draw.circle(surf, OUTLINE_COLOR, (14, 8), 6)
            pygame.draw.circle(surf, col, (14, 8), 5)
            pygame.draw.circle(surf, (245, 235, 255), (12, 6), 2)
        elif bname == "cryo":
            surf = _make_surface((24, 14))
            pygame.draw.polygon(surf, OUTLINE_COLOR, [(2, 7), (9, 1), (17, 7), (9, 13)], 2)
            pygame.draw.polygon(surf, col, [(3, 7), (9, 2), (16, 7), (9, 12)])
            pygame.draw.line(surf, (235, 255, 255), (9, 2), (9, 12), 1)
        elif bname == "enemy":
            surf = _make_surface((18, 18))
            _glow_circle(surf, col, (9, 9), 7, 110)
            _draw_outlined_circle(surf, col, (9, 9), 5, 2)
            pygame.draw.circle(surf, (240, 255, 200), (8, 8), 2)
        else:  # pistol / shotgun / smg — капсула с хвостом
            surf = _make_surface((24, 12))
            pygame.draw.ellipse(surf, OUTLINE_COLOR, (0, 2, 24, 8))
            pygame.draw.ellipse(surf, col, (2, 3, 20, 6))
            pygame.draw.ellipse(surf, _mix(col, (255, 255, 255), 0.5), (12, 4, 8, 3))
            pygame.draw.ellipse(surf, _mix(col, (0, 0, 0), 0.35), (0, 3, 8, 4))
        result[bname] = _save_and_return(surf, f"bullet_{bname}.png")
    return result


# ---------------------------------------------------------------------------
# Тайлы, препятствия, пикапы, иконки улучшений — без изменений по контракту
# ---------------------------------------------------------------------------
def _generate_tiles_and_obstacles() -> Dict[str, pygame.Surface]:
    result: Dict[str, pygame.Surface] = {}
    for idx in range(2):
        tile = pygame.Surface((64, 64))
        base = (38, 42, 50) if idx == 0 else (42, 46, 55)
        tile.fill(base)
        pygame.draw.rect(tile, (30, 33, 40), (0, 0, 64, 64), 1)
        pygame.draw.line(tile, (48, 53, 63), (2, 2), (61, 2), 1)
        if idx == 1:
            pygame.draw.circle(tile, (32, 35, 43), (20, 44), 4)
            pygame.draw.circle(tile, (48, 52, 62), (46, 18), 2)
        result[f"floor_{idx}"] = _save_and_return(tile, f"tile_floor_{idx}.png")

    crate = _make_surface((48, 48))
    _draw_outlined_rect(crate, (125, 92, 60), pygame.Rect(3, 3, 42, 42), 2, 4)
    pygame.draw.rect(crate, (95, 68, 44), (9, 9, 30, 30), 2)
    pygame.draw.line(crate, (150, 114, 78), (9, 9), (39, 39), 3)
    pygame.draw.line(crate, (150, 114, 78), (39, 9), (9, 39), 3)
    result["crate"] = _save_and_return(crate, "obstacle_crate.png")

    pillar = _make_surface((64, 64))
    _draw_outlined_rect(pillar, (88, 96, 112), pygame.Rect(4, 4, 56, 56), 3, 6)
    pygame.draw.rect(pillar, (112, 122, 140), (10, 10, 44, 44), border_radius=4)
    pygame.draw.rect(pillar, (65, 72, 84), (18, 18, 28, 28), 2, border_radius=3)
    result["pillar"] = _save_and_return(pillar, "obstacle_pillar.png")
    return result


# ---------------------------------------------------------------------------
# Темы арен уровней 6-10. Уровни 1-5 используют базовый набор (default),
# который генерируется _generate_tiles_and_obstacles() без изменений.
# Размеры совпадают с базовым набором: полы 64x64, ящик 48x48, колонна 64x64
# (levels.py задаёт размеры препятствий, поэтому их менять нельзя).
# ---------------------------------------------------------------------------
DEFAULT_THEME = "default"

# Номер уровня (1..10, как в названии уровня) -> id темы арены
LEVEL_THEMES: Dict[int, str] = {
    1: DEFAULT_THEME,
    2: DEFAULT_THEME,
    3: DEFAULT_THEME,
    4: DEFAULT_THEME,
    5: DEFAULT_THEME,
    6: "lab",        # Уровень 6: Лаборатория
    7: "dock",       # Уровень 7: Затопленный док
    8: "wasteland",  # Уровень 8: Пустошь
    9: "crypt",      # Уровень 9: Криптохрам
    10: "throne",    # Уровень 10: Тронный зал Владыки
}

THEME_IDS: Tuple[str, ...] = ("lab", "dock", "wasteland", "crypt", "throne")


def _theme_rng(theme: str, salt: int) -> random.Random:
    """Отдельный генератор со стабильным зерном: тайлы не меняются от запуска к запуску."""
    return random.Random(f"{theme}-{salt}")


def _draw_rune(surf: pygame.Surface, cx: int, cy: int, color: Tuple[int, int, int], s: int) -> None:
    """Холодная руна: короткие штрихи со свечением."""
    _glow_circle(surf, color, (cx, cy), s + 2, 60)
    pygame.draw.line(surf, color, (cx - s, cy - s), (cx + s, cy - s), 1)
    pygame.draw.line(surf, color, (cx, cy - s), (cx, cy + s), 1)
    pygame.draw.line(surf, color, (cx - s, cy + s // 2), (cx + s, cy - s // 2), 1)
    pygame.draw.line(surf, color, (cx - s // 2, cy + s), (cx + s // 2, cy), 1)


def _tile_lab_floor(idx: int) -> pygame.Surface:
    """Лаборатория: стерильные металлические панели с швами и заклёпками."""
    surf = pygame.Surface((64, 64))
    surf.fill((92, 104, 120))
    for px in (0, 32):
        for py in (0, 32):
            pygame.draw.rect(surf, (116, 130, 146), (px + 2, py + 2, 28, 28))
            pygame.draw.rect(surf, (140, 154, 170), (px + 2, py + 2, 28, 2))   # блик сверху
            pygame.draw.rect(surf, (70, 80, 94), (px, py, 32, 32), 1)           # шов
            for rx, ry in ((px + 4, py + 4), (px + 27, py + 4), (px + 4, py + 27), (px + 27, py + 27)):
                pygame.draw.circle(surf, (58, 66, 80), (rx, ry), 1)
    if idx == 1:
        _glow_circle(surf, (70, 225, 240), (32, 32), 5, 80)
        pygame.draw.circle(surf, (70, 225, 240), (32, 32), 2)
    return surf


def _tile_dock_floor(idx: int) -> pygame.Surface:
    """Затопленный док: тёмная ржавая палуба, бирюзовые блики воды."""
    rng = _theme_rng("dock", idx)
    surf = pygame.Surface((64, 64))
    surf.fill((50, 42, 36))
    for y in range(0, 64, 16):                                   # доски
        pygame.draw.line(surf, (34, 28, 24), (0, y), (63, y))
        pygame.draw.line(surf, (62, 52, 46), (0, y + 1), (63, y + 1))
        x0 = (y // 16) * 21 % 32
        pygame.draw.line(surf, (34, 28, 24), (x0, y), (x0, y + 15))
        pygame.draw.line(surf, (34, 28, 24), (x0 + 32, y), (x0 + 32, y + 15))
    for _ in range(6):                                           # ржавые пятна
        cx, cy = rng.randint(6, 58), rng.randint(6, 58)
        r = rng.randint(2, 4)
        pygame.draw.circle(surf, (118, 60, 34), (cx, cy), r)
        pygame.draw.circle(surf, (92, 46, 28), (cx, cy), max(1, r - 2))
    for _ in range(4):                                           # заклёпки
        pygame.draw.circle(surf, (28, 30, 34), (rng.randint(4, 60), rng.randint(4, 60)), 1)
    if idx == 1:                                                 # бирюзовые отсветы воды
        for _ in range(3):
            x, y = rng.randint(4, 56), rng.randint(4, 56)
            pygame.draw.line(surf, (56, 170, 170), (x, y), (x + rng.randint(4, 7), y), 2)
    return surf


def _tile_wasteland_floor(idx: int) -> pygame.Surface:
    """Пустошь: выжженный песок, мелкая галька, трещины."""
    rng = _theme_rng("wasteland", idx)
    surf = pygame.Surface((64, 64))
    surf.fill((150, 124, 84))
    for _ in range(70):
        pygame.draw.circle(surf, rng.choice(((126, 102, 66), (172, 146, 104))),
                           (rng.randint(0, 63), rng.randint(0, 63)), 1)
    for _ in range(3):
        pygame.draw.ellipse(surf, (164, 138, 96), (rng.randint(0, 54), rng.randint(0, 58), 10, 4))
    if idx == 1:                                                 # трещины: случайный ход
        for _ in range(3):
            x, y = float(rng.randint(4, 60)), float(rng.randint(0, 20))
            for _step in range(6):
                nx = max(0.0, min(63.0, x + rng.uniform(-6, 6)))
                ny = min(63.0, y + rng.uniform(4, 9))
                pygame.draw.line(surf, (86, 64, 42), (int(x), int(y)), (int(nx), int(ny)), 1)
                x, y = nx, ny
                if y >= 63:
                    break
    return surf


def _tile_crypt_floor(idx: int) -> pygame.Surface:
    """Криптохрам: тёмные каменные блоки, на втором варианте — холодные руны."""
    surf = pygame.Surface((64, 64))
    surf.fill((56, 54, 64))
    for px in (0, 32):
        for py in (0, 32):
            pygame.draw.rect(surf, (34, 33, 40), (px, py, 32, 32), 1)
            pygame.draw.line(surf, (68, 66, 78), (px + 2, py + 2), (px + 29, py + 2), 1)
    if idx == 1:
        _draw_rune(surf, 16, 16, (120, 200, 255), 4)
        _draw_rune(surf, 48, 48, (120, 200, 255), 4)
    return surf


def _tile_throne_floor(idx: int) -> pygame.Surface:
    """Тронный зал: багровый камень с золотой окантовкой, на втором варианте — золотой ромб."""
    surf = pygame.Surface((64, 64))
    surf.fill((104, 34, 40))
    for px in (0, 32):
        for py in (0, 32):
            pygame.draw.rect(surf, (150, 110, 48), (px, py, 32, 32), 1)     # золотая окантовка
            pygame.draw.line(surf, (130, 46, 52), (px + 2, py + 2), (px + 29, py + 2), 1)
    for cx, cy in ((4, 4), (60, 4), (4, 60), (60, 60)):
        pygame.draw.circle(surf, (196, 156, 64), (cx, cy), 1)
    if idx == 1:
        pygame.draw.polygon(surf, (206, 164, 72), [(32, 18), (46, 32), (32, 46), (18, 32)], 1)
        pygame.draw.polygon(surf, (126, 40, 46), [(32, 22), (42, 32), (32, 42), (22, 32)])
    return surf


def _obstacle_lab_crate() -> pygame.Surface:
    crate = _make_surface((48, 48))
    _draw_outlined_rect(crate, (176, 188, 200), pygame.Rect(3, 3, 42, 42), 2, 4)
    pygame.draw.rect(crate, (132, 146, 160), (9, 9, 30, 30), 2)
    pygame.draw.rect(crate, (60, 180, 220), (9, 21, 30, 6))
    for pt in ((7, 7), (41, 7), (7, 41), (41, 41)):
        pygame.draw.circle(crate, (96, 110, 124), pt, 1)
    return crate


def _obstacle_lab_pillar() -> pygame.Surface:
    pillar = _make_surface((64, 64))
    _draw_outlined_rect(pillar, (214, 222, 230), pygame.Rect(4, 4, 56, 56), 3, 6)
    pygame.draw.rect(pillar, (186, 196, 208), (10, 10, 44, 44), border_radius=4)
    pygame.draw.rect(pillar, (60, 180, 220), (28, 12, 8, 40), border_radius=3)
    pygame.draw.rect(pillar, (244, 248, 252), (14, 14, 6, 36), border_radius=2)
    return pillar


def _obstacle_dock_crate() -> pygame.Surface:
    crate = _make_surface((48, 48))
    _draw_outlined_rect(crate, (136, 70, 40), pygame.Rect(3, 3, 42, 42), 2, 4)
    for y in (11, 19, 27, 35):
        pygame.draw.line(crate, (92, 46, 26), (7, y), (41, y), 2)
    for pt in ((7, 7), (41, 7), (7, 41), (41, 41)):
        pygame.draw.circle(crate, (60, 64, 70), pt, 2)
    pygame.draw.rect(crate, (60, 200, 190), (21, 21, 6, 6))
    return crate


def _obstacle_dock_pillar() -> pygame.Surface:
    """Причальная тумба: ржавое железо и бирюзовый фонарь."""
    pillar = _make_surface((64, 64))
    _glow_circle(pillar, (60, 200, 190), (32, 32), 26, 70)
    _draw_outlined_circle(pillar, (70, 76, 84), (32, 32), 24, 3)
    _draw_outlined_circle(pillar, (96, 70, 50), (32, 32), 16, 2)
    pygame.draw.circle(pillar, (60, 200, 190), (32, 32), 6)
    pygame.draw.circle(pillar, (200, 250, 245), (30, 30), 2)
    return pillar


def _obstacle_wasteland_crate() -> pygame.Surface:
    crate = _make_surface((48, 48))
    _draw_outlined_rect(crate, (104, 74, 46), pygame.Rect(3, 3, 42, 42), 2, 3)
    for y in (9, 19, 29, 39):
        pygame.draw.line(crate, (70, 50, 30), (6, y), (42, y), 2)
    pygame.draw.rect(crate, (46, 34, 24), (3, 3, 42, 42), 3, border_radius=3)   # обгоревший край
    pygame.draw.line(crate, (62, 44, 28), (9, 9), (39, 39), 3)
    return crate


def _obstacle_wasteland_pillar() -> pygame.Surface:
    """Разрушенная колонна: потрескавшийся камень и осыпь."""
    pillar = _make_surface((64, 64))
    _draw_outlined_rect(pillar, (160, 148, 128), pygame.Rect(6, 8, 52, 52), 3, 5)
    pygame.draw.lines(pillar, (100, 88, 72), False, [(20, 20), (30, 36), (26, 50)], 1)
    pygame.draw.lines(pillar, (100, 88, 72), False, [(44, 14), (38, 28)], 1)
    for pt in ((14, 58), (50, 58), (56, 50)):
        pygame.draw.circle(pillar, (140, 128, 108), pt, 2)
    return pillar


def _obstacle_crypt_crate() -> pygame.Surface:
    crate = _make_surface((48, 48))
    _draw_outlined_rect(crate, (74, 60, 72), pygame.Rect(3, 3, 42, 42), 2, 3)
    pygame.draw.rect(crate, (120, 116, 130), (3, 12, 42, 3))
    pygame.draw.rect(crate, (120, 116, 130), (3, 33, 42, 3))
    _draw_rune(crate, 24, 24, (120, 200, 255), 6)
    return crate


def _obstacle_crypt_pillar() -> pygame.Surface:
    pillar = _make_surface((64, 64))
    _draw_outlined_rect(pillar, (78, 76, 90), pygame.Rect(4, 4, 56, 56), 3, 6)
    pygame.draw.rect(pillar, (62, 60, 72), (12, 12, 40, 40), border_radius=4)
    _draw_rune(pillar, 32, 32, (120, 200, 255), 7)
    return pillar


def _obstacle_throne_crate() -> pygame.Surface:
    crate = _make_surface((48, 48))
    _draw_outlined_rect(crate, (100, 56, 48), pygame.Rect(3, 3, 42, 42), 2, 3)
    pygame.draw.rect(crate, (206, 164, 72), (3, 9, 42, 3))
    pygame.draw.rect(crate, (206, 164, 72), (3, 36, 42, 3))
    for pt in ((3, 3), (39, 3), (3, 39), (39, 39)):
        pygame.draw.rect(crate, (206, 164, 72), (pt[0], pt[1], 6, 6), border_radius=1)
    return crate


def _obstacle_throne_pillar() -> pygame.Surface:
    """Багровая мраморная колонна с золотым капителем и основанием."""
    pillar = _make_surface((64, 64))
    _draw_outlined_rect(pillar, (160, 44, 56), pygame.Rect(6, 4, 52, 56), 3, 8)
    pygame.draw.rect(pillar, (196, 70, 80), (14, 14, 8, 36), border_radius=3)
    pygame.draw.rect(pillar, (206, 164, 72), (4, 4, 56, 8), border_radius=2)
    pygame.draw.rect(pillar, (206, 164, 72), (4, 52, 56, 8), border_radius=2)
    return pillar


def _generate_theme_tiles() -> Dict[str, Dict[str, pygame.Surface]]:
    """
    Темы уровней 6-10: {theme_id: {"floor_0", "floor_1", "crate", "pillar"}}.
    Файлы: tile_floor_<theme>_<0|1>.png, obstacle_<theme>_crate.png, obstacle_<theme>_pillar.png.
    """
    builders = {
        "lab": (_tile_lab_floor, _obstacle_lab_crate, _obstacle_lab_pillar),
        "dock": (_tile_dock_floor, _obstacle_dock_crate, _obstacle_dock_pillar),
        "wasteland": (_tile_wasteland_floor, _obstacle_wasteland_crate, _obstacle_wasteland_pillar),
        "crypt": (_tile_crypt_floor, _obstacle_crypt_crate, _obstacle_crypt_pillar),
        "throne": (_tile_throne_floor, _obstacle_throne_crate, _obstacle_throne_pillar),
    }
    result: Dict[str, Dict[str, pygame.Surface]] = {}
    for theme, (floor_fn, crate_fn, pillar_fn) in builders.items():
        result[theme] = {
            "floor_0": _save_and_return(floor_fn(0), f"tile_floor_{theme}_0.png"),
            "floor_1": _save_and_return(floor_fn(1), f"tile_floor_{theme}_1.png"),
            "crate": _save_and_return(crate_fn(), f"obstacle_{theme}_crate.png"),
            "pillar": _save_and_return(pillar_fn(), f"obstacle_{theme}_pillar.png"),
        }
    return result


def theme_for_level(level_number: int) -> str:
    """Id темы по номеру уровня (1..10). Неизвестный номер -> базовая тема."""
    return LEVEL_THEMES.get(level_number, DEFAULT_THEME)


def level_tileset(assets: Dict[str, object], level_number: int) -> Dict[str, pygame.Surface]:
    """
    Набор тайлов для уровня: ключи floor_0, floor_1, crate, pillar — те же, что у assets["tiles"].
    Вызов: level_tileset(self.assets, self.level_idx + 1) — level_idx в main 0-based.
    Если в assets нет theme_tiles (старый словарь), возвращается assets["tiles"].
    """
    theme = theme_for_level(level_number)
    themed = assets.get("theme_tiles")
    if isinstance(themed, dict) and theme in themed:
        return themed[theme]  # type: ignore[return-value]
    return assets["tiles"]  # type: ignore[return-value]


def _generate_pickups() -> Dict[str, pygame.Surface]:
    result: Dict[str, pygame.Surface] = {}
    med = _make_surface((26, 26))
    _draw_outlined_rect(med, (235, 240, 245), pygame.Rect(3, 3, 20, 20), 2, 4)
    pygame.draw.rect(med, (220, 45, 55), (11, 6, 4, 14))
    pygame.draw.rect(med, (220, 45, 55), (6, 11, 14, 4))
    result["medkit"] = _save_and_return(med, "pickup_medkit.png")

    ammo = _make_surface((26, 26))
    _draw_outlined_rect(ammo, (82, 128, 72), pygame.Rect(3, 4, 20, 18), 2, 3)
    for bx in (7, 12, 17):
        pygame.draw.rect(ammo, (240, 200, 70), (bx, 8, 3, 10), border_radius=1)
    result["ammo"] = _save_and_return(ammo, "pickup_ammo.png")

    for tier, (col, rad) in (
        ("xp_small", ((75, 195, 255), 6)),
        ("xp_med", ((115, 245, 190), 8)),
        ("xp_large", ((205, 115, 255), 10)),
    ):
        xp = _make_surface((24, 24))
        cx, cy = 12, 12
        pts = [(cx, cy - rad), (cx + rad - 1, cy), (cx, cy + rad), (cx - rad + 1, cy)]
        pygame.draw.polygon(xp, OUTLINE_COLOR, pts, 4)
        pygame.draw.polygon(xp, col, pts)
        pygame.draw.polygon(xp, (235, 250, 255), [(cx, cy - rad + 3), (cx + 2, cy), (cx, cy + 2), (cx - 2, cy)])
        result[tier] = _save_and_return(xp, f"pickup_{tier}.png")
    return result


def _generate_upgrade_icons() -> Dict[str, pygame.Surface]:
    specs = {
        "damage": ((235, 75, 75), "sword"),
        "fire_rate": ((250, 175, 55), "bolts"),
        "move_speed": ((75, 210, 245), "wing"),
        "bullet_speed": ((255, 225, 90), "arrow"),
        "magnet": ((185, 95, 250), "magnet"),
        "xp_bonus": ((90, 235, 165), "star"),
        "max_hp": ((225, 65, 95), "heart"),
        "regen": ((100, 230, 115), "plus"),
        "explosion": ((255, 125, 45), "burst"),
        "crit": ((255, 235, 80), "crosshair"),
        "multishot": ((95, 185, 255), "double"),
        "dash_cd": ((130, 245, 255), "dash"),
        "armor": ((150, 165, 190), "shield"),
        "vampirism": ((190, 40, 75), "drop"),
        "pierce": ((90, 220, 255), "pierce"),
        "ammo_pickup": ((120, 185, 95), "bullets"),
        "accuracy": ((220, 220, 235), "scope"),
        "knockback": ((235, 155, 80), "wave"),
        "luck": ((245, 205, 70), "clover"),
        "berserk": ((210, 50, 40), "flame"),
    }
    result: Dict[str, pygame.Surface] = {}
    for uid, (col, symbol) in specs.items():
        surf = _make_surface((40, 40))
        _draw_outlined_rect(surf, (38, 43, 56), pygame.Rect(3, 3, 34, 34), 2, 7)
        pygame.draw.rect(surf, col, (5, 5, 30, 30), 2, border_radius=5)
        cx, cy = 20, 20
        if symbol in ("sword", "pierce"):
            pygame.draw.line(surf, col, (11, 29), (29, 11), 4)
            pygame.draw.line(surf, (245, 245, 250), (13, 21), (19, 27), 3)
        elif symbol in ("bolts", "dash"):
            pygame.draw.polygon(surf, col, [(22, 8), (13, 21), (20, 21), (17, 32), (28, 18), (21, 18)])
        elif symbol in ("heart", "drop"):
            pygame.draw.circle(surf, col, (16, 17), 5)
            pygame.draw.circle(surf, col, (24, 17), 5)
            pygame.draw.polygon(surf, col, [(11, 19), (29, 19), (20, 30)])
        elif symbol == "plus":
            pygame.draw.rect(surf, col, (17, 10, 6, 20), border_radius=2)
            pygame.draw.rect(surf, col, (10, 17, 20, 6), border_radius=2)
        elif symbol == "shield":
            pygame.draw.polygon(surf, col, [(11, 11), (29, 11), (28, 23), (20, 31), (12, 23)])
        elif symbol == "burst":
            for ang in range(0, 360, 45):
                r = math.radians(ang)
                pygame.draw.line(surf, col, (cx, cy), (int(cx + math.cos(r) * 11), int(cy + math.sin(r) * 11)), 3)
            pygame.draw.circle(surf, (255, 235, 160), (cx, cy), 5)
        elif symbol in ("crosshair", "scope"):
            pygame.draw.circle(surf, col, (cx, cy), 9, 2)
            pygame.draw.line(surf, col, (cx - 12, cy), (cx + 12, cy), 2)
            pygame.draw.line(surf, col, (cx, cy - 12), (cx, cy + 12), 2)
        elif symbol in ("double", "bullets"):
            pygame.draw.rect(surf, col, (12, 11, 5, 18), border_radius=2)
            pygame.draw.rect(surf, col, (23, 11, 5, 18), border_radius=2)
        elif symbol == "magnet":
            pygame.draw.arc(surf, col, (11, 11, 18, 18), math.pi, 2 * math.pi, 4)
            pygame.draw.line(surf, col, (11, 11), (11, 20), 4)
            pygame.draw.line(surf, col, (29, 11), (29, 20), 4)
        else:
            pts = []
            for i in range(10):
                ang = math.radians(i * 36 - 90)
                rad = 11 if i % 2 == 0 else 5
                pts.append((int(cx + math.cos(ang) * rad), int(cy + math.sin(ang) * rad)))
            pygame.draw.polygon(surf, col, pts)
        result[uid] = _save_and_return(surf, f"icon_{uid}.png")
    return result


def generate_all_assets() -> Dict[str, object]:
    """Генерирует все спрайты, сохраняет их в assets/ и возвращает словарь."""
    os.makedirs(ASSETS_DIR, exist_ok=True)
    default_tiles = _generate_tiles_and_obstacles()
    theme_tiles: Dict[str, Dict[str, pygame.Surface]] = {DEFAULT_THEME: default_tiles}
    theme_tiles.update(_generate_theme_tiles())
    return {
        "player": _generate_player_sprites(),
        "monsters": _generate_monster_sprites(),
        "weapons": _generate_weapon_sprites(),
        "muzzle": _generate_muzzle_flashes(),
        "bullets": _generate_bullet_sprites(),
        "tiles": default_tiles,
        "theme_tiles": theme_tiles,
        "pickups": _generate_pickups(),
        "icons": _generate_upgrade_icons(),
    }
