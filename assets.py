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
- игрок (W1.3): Vanguard из menu_v2, 68x68, см. hero_vanguard.py (ходьба, стойка, стрельба; контур P07 1 px);
- декали пола (трещины, пятна, решётки, руны, кровь) и мелкий реквизит для всех тем,
  без коллизий: запекаются в тайлы пола, файлы decal_<тема>_<вид>.png / prop_<тема>_<имя>.png;
- темы арен уровней 6-10 (лаборатория, док, пустошь, криптохрам, тронный зал):
  свои полы и препятствия, выбор через level_tileset(assets, номер_уровня).
"""
from __future__ import annotations

import functools
import math
import os
import random
import sys
from typing import Callable, Dict, List, Optional, Tuple

import pygame

from appdir import data_path
import fields as arena_fields_tint  # ход 28, задача 3: тон поля уровня для препятствий
import obstacles_ai1
from scene_ai2 import SCENE_H, SCENE_W, render_menu_scene

ASSETS_DIR = data_path("assets")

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
    "shield": ((120, 130, 150), (70, 78, 96)),
    "toxic": ((60, 190, 120), (30, 112, 68)),
    "buffer": ((240, 150, 200), (170, 70, 130)),
}

# ход 33 (решение автора, 9.2): единый множитель ×2 nearest для ВСЕХ обычных видов (ключи без «boss»).
# Боссы не масштабируются здесь (см. отчёт хода 33). MONSTER_SIZES — прежние значения, не меняется.
MONSTER_BODY_SCALE = 2

# Размеры спрайтов монстров (по требованиям: 48 / 64 / 112)
MONSTER_SIZES: Dict[str, int] = {
    "zombie": 48,
    "sprinter": 48,
    "tank": 64,
    "spitter": 48,
    "bomber": 48,
    "boss": 112,
    "shield": 56,
    "toxic": 48,
    "buffer": 48,
}

EYE_COLORS: Dict[str, Tuple[int, int, int]] = {
    "zombie": (255, 70, 60),
    "sprinter": (255, 235, 110),
    "tank": (255, 95, 95),
    "spitter": (225, 255, 120),
    "bomber": (255, 240, 160),
    "boss": (255, 205, 70),
    "shield": (255, 200, 90),
    "toxic": (170, 255, 150),
    "buffer": (255, 220, 240),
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
    "acid": (150, 255, 80),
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
    "acid": (150, 255, 80),
    "enemy": (185, 255, 60),
}


# ---------------------------------------------------------------------------
# Базовые примитивы
# ---------------------------------------------------------------------------
def _make_surface(size: Tuple[int, int]) -> pygame.Surface:
    return pygame.Surface(size, pygame.SRCALPHA)


_CACHE_WRITE_FAILURES = 0  # сколько PNG не записано на диск: видно в окне загрузки (шаг 30.1, п.5)


def _save_and_return(surf: pygame.Surface, filename: str) -> pygame.Surface:
    """Сохраняет PNG (кеш) и возвращает поверхность. Ошибка записи не критична, но счётчик растёт."""
    global _CACHE_WRITE_FAILURES
    try:
        pygame.image.save(surf, os.path.join(ASSETS_DIR, filename))
    except (pygame.error, OSError):
        _CACHE_WRITE_FAILURES += 1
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
PLAYER_SUIT_HI = (112, 182, 250)
PLAYER_SUIT_SHADE = (34, 84, 150)
PLAYER_BOOT = (45, 50, 62)
PLAYER_BOOT_HI = (84, 92, 108)
PLAYER_BELT = (52, 56, 68)
PLAYER_PACK = (96, 102, 116)
PLAYER_PACK_HI = (140, 148, 164)
PLAYER_HELMET_HI = (150, 205, 255)


def _outline_surface(src: pygame.Surface, color: Tuple[int, int, int]) -> pygame.Surface:
    """Пиксельная обводка: прозрачный пиксель с непрозрачным соседом (4-связность) становится цветом обводки."""
    w, h = src.get_size()
    out = src.copy()
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a > 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a > 0:
                    out.set_at((x, y), (*color, 255))
                    break
    return out


def _generate_player_sprites() -> Dict[str, List[pygame.Surface]]:
    """Игрок (W1.3): Vanguard из menu_v2, 8 кадров на направление (ходьба 0–3, стойка 4–5, стрельба 6–7), 68x68.
    Имена файлов: player_<направление>_<кадр>.png. Скин рядового — осветление по метрике (hero_vanguard.LIGHTEN)."""
    import hero_vanguard as HV
    raw = HV.frames_for(HV.skin_for("rifleman", None))
    result: Dict[str, List[pygame.Surface]] = {}
    for d, frames in raw.items():
        result[d] = [_save_and_return(surf, f"player_{d}_{f}.png") for f, surf in enumerate(frames)]
    return result


# Скины классов (шаг 28 C): перекраска базового кадра игрока. Рядовой — базовый синий (без перекраски).
# suit / dark / shade / hi — цвета корпуса (PLAYER_SUIT, PLAYER_SUIT_DARK, PLAYER_SUIT_SHADE, PLAYER_SUIT_HI);
# belt — акцент пояса (PLAYER_BELT), по нему класс читается с одного взгляда. Палитры подобраны так, чтобы не
# совпадать с врагами и полом арены: зомби/плевун — зелёные, танк — лавандовый, взрыватель — красный. Подбор по скриншотам.
CLASS_SKINS: Dict[str, Optional[Dict[str, Tuple[int, int, int]]]] = {
    "rifleman": None,
    "saboteur": {"suit": (196, 206, 218), "dark": (128, 138, 152), "shade": (84, 92, 106), "hi": (236, 242, 250),
                 "belt": (255, 196, 60)},   # стальной светлый, жёлтый пояс (Автомат). Зелёный сливался с зомби и плевуном
    "drummer": {"suit": (222, 92, 170), "dark": (170, 58, 128), "shade": (120, 36, 90), "hi": (250, 150, 210),
                "belt": (120, 240, 230)},   # маджента, бирюзовый пояс (Дрон). Фиолетовый сливался с танком
    "berserker": {"suit": (226, 128, 44), "dark": (170, 88, 26), "shade": (118, 58, 18), "hi": (255, 176, 96),
                  "belt": (255, 240, 140)},  # янтарный, светлый пояс (Ярость)
}


# W2.10 (шаг 3, часть «лагерь»): спрайты классов ИИ3 — classes_ai3/<cid>.png (64×64, один правый кадр).
# Холст героя — 68×68: кадр 64 кладётся со смещением (2, 4), стопы — на нижней строке холста.
# В лагере — ×2 = 136 px (целое кратное, решение W2.5). В бой не подключено: спрайты ИИ3 содержат своё оружие,
# а бой рисует оружие W3.5 по углу прицела (двойной ствол) — ждёт решения автора.
AI3_CLASS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "classes_ai3")
AI3_CAMP_CANVAS = 68
AI3_CAMP_OFFSET = (2, 4)
AI3_CLASS_IDS = ("rifleman", "saboteur", "drummer", "berserker")
AI3_CLASS_FILE = {"rifleman": "vanguard", "saboteur": "specter", "drummer": "recon", "berserker": "cerberus"}
# W2.10-B (решение автора): все четверо лицом к костру. Спрайты ИИ3 смотрят вправо; левая пара (Рядовой,
# Барабанщик) стоит слева от костра — смотрит вправо как есть; правая пара (Диверсант, Берсерк) — зеркало влево.
# Правило по слоту (слот справа от костра, x≈637 в кадре 1280×720), не по сдвигу панели. Данные классов не меняются.
AI3_CAMP_MIRRORED = ("saboteur", "berserker")


def _generate_camp_heroes() -> Dict[str, pygame.Surface]:
    """Кадры героев для лагеря (W2.10): {cid: 68×68}. Соответствие классов — решение автора:
    Рядовой → Авангард (vanguard), Диверсант → Спектр (specter), Барабанщик → Следопыт (recon), Берсерк → Цербер (cerberus).
    Левая пара смотрит вправо, правая — влево (к костру, W2.10-B); отсутствие файла — ошибка сборки, без фолбэка."""
    out: Dict[str, pygame.Surface] = {}
    for cid in AI3_CLASS_IDS:
        src = pygame.image.load(os.path.join(AI3_CLASS_DIR, AI3_CLASS_FILE[cid] + ".png")).convert_alpha()
        if src.get_size() != (64, 64):
            raise ValueError(f"{cid}: спрайт ИИ3 {src.get_size()}, ожидалось 64×64")
        if cid in AI3_CAMP_MIRRORED:
            src = pygame.transform.flip(src, True, False)  # W2.10-B: правая пара лицом к костру (влево)
        canvas = pygame.Surface((AI3_CAMP_CANVAS, AI3_CAMP_CANVAS), pygame.SRCALPHA)
        canvas.blit(src, AI3_CAMP_OFFSET)
        out[cid] = canvas
    return out


# W2.10-E (бой): тело класса ИИ3 без оружия — classes_ai3_body/<файл>.png (64×64, копия ai3_arsenal_body, weapon=false).
# Оружие в бою рисует оверлей W3.5 по углу прицела (player.draw). Ходьба — 4 кадра стоп (N1).
AI3_BODY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "classes_ai3_body")


# N1 (живой прогон, зам. 13): цикл ходьбы тела. Раньше было [canvas] * 8 — один кадр на все позиции, ноги не двигались.
# Кадр = корпус и голени (строки 0..53) без изменений + стопы (строки 54..63) сдвинуты вверх по фазе.
# (сдвиг левой, сдвиг правой стопы), px. Четыре различных кадра ходьбы; 0 — исходное тело.
AI3_FOOT_TOP = 54
# Ход 30, задача 4 (замечание автора: ноги дёргаются): 8 полушагов одного цикла — подъём стопы по синусоиде
# (левая стопа: 0→-2→0, правая: 0→-2→0 со сдвигом полцикла). Соседние кадры различны; вариант 4 кадров — отклонён.
AI3_WALK_LIFTS = ((0, 0), (-1, 0), (-2, 0), (-1, 0), (0, 0), (0, -1), (0, -2), (0, -1))


def _ai3_walk_cycle(src: pygame.Surface) -> List[pygame.Surface]:
    """8 кадров ходьбы 64×64 из одного тела ИИ3 (полушаги): стопы поднимаются попеременно."""
    frames: List[pygame.Surface] = []
    for lift_l, lift_r in AI3_WALK_LIFTS:
        f = pygame.Surface((64, 64), pygame.SRCALPHA)
        f.blit(src, (0, 0), pygame.Rect(0, 0, 64, AI3_FOOT_TOP))
        f.blit(src, (0, AI3_FOOT_TOP + lift_l), pygame.Rect(0, AI3_FOOT_TOP, 32, 10))
        f.blit(src, (32, AI3_FOOT_TOP + lift_r), pygame.Rect(32, AI3_FOOT_TOP, 32, 10))
        frames.append(f)
    return frames


def _ai3_body_frames(cid: str) -> Dict[str, List[pygame.Surface]]:
    """{направление: 8 кадров} для классов ИИ3 в бою: тело 68×68 (смещение (2, 4)), влево — зеркало, вверх/вниз — боковой кадр.
    Кадры 0..7 — ходьба (pick_frame: moving → frames[int(anim) % 8], anim — по пути); 8..11 — покой и выстрел — исходное тело."""
    src = pygame.image.load(os.path.join(AI3_BODY_DIR, AI3_CLASS_FILE[cid] + ".png")).convert_alpha()
    if src.get_size() != (64, 64):
        raise ValueError(f"{cid}: тело ИИ3 {src.get_size()}, ожидалось 64×64")
    walk = _ai3_walk_cycle(src)
    right = []
    for body in walk + [src] * 4:
        canvas = pygame.Surface((AI3_CAMP_CANVAS, AI3_CAMP_CANVAS), pygame.SRCALPHA)
        canvas.blit(body, AI3_CAMP_OFFSET)
        right.append(canvas)
    left = [pygame.transform.flip(c, True, False) for c in right]
    return {"right": right, "left": left, "up": right, "down": right}


def _generate_player_class_sprites(base: Dict[str, List[pygame.Surface]]) -> Dict[str, Dict[str, List[pygame.Surface]]]:
    """Кадры игрока по классам (W1.3): {cid: {direction: [8 кадров]}} — Vanguard с тонами класса (CLASS_SKINS).
    Рядовой — базовые кадры без копии. base не используется: кадры строятся из той же базы (hero_vanguard)."""
    import hero_vanguard as HV
    result: Dict[str, Dict[str, List[pygame.Surface]]] = {}
    for cid, skin in CLASS_SKINS.items():
        if cid in AI3_CLASS_IDS:  # W2.10-E: все четыре класса ИИ3 в бою — тело без оружия
            result[cid] = _ai3_body_frames(cid)
        elif skin is None:
            result[cid] = base
        else:
            result[cid] = HV.frames_for(HV.skin_for(cid, skin))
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

    elif mtype == "shield":
        # Щитоносец: тяжёлая пластина на стороне взгляда, стойка за ней, светлый глазок-шип
        for sign in (-1, 1):
            foot = (cx + sign * 8 + int(swing * sign * 2), cy + 19)
            pygame.draw.line(surf, OUTLINE_COLOR, (cx + sign * 6, cy + 8), foot, 7)
            pygame.draw.line(surf, secondary, (cx + sign * 6, cy + 8), foot, 4)
        _draw_outlined_circle(surf, primary, (cx, cy), 16, 2)
        pygame.draw.circle(surf, _mix(primary, (255, 255, 255), 0.25), (cx - 5, cy - 6), 4)
        _draw_eyes(surf, cx, cy, (dx, dy), 5, 2, eye_col, -3)
        plate = _mix(primary, (215, 225, 240), 0.45)
        if dx != 0:  # вид сбоку/спереди слева-справа: пластина вертикальная
            rect = pygame.Rect(0, 0, 9, 36)
            rect.center = (cx + dx * 19, cy)
        else:  # вид сверху/снизу: пластина горизонтальная
            rect = pygame.Rect(0, 0, 36, 9)
            rect.center = (cx, cy + dy * 19)
        _draw_outlined_rect(surf, plate, rect, 2, 4)
        pygame.draw.rect(surf, (235, 240, 250), rect.inflate(-4, -6), border_radius=3)
        pygame.draw.circle(surf, (255, 200, 90), rect.center, 3)  # заклёпка

    elif mtype == "toxic":
        # Отравитель: бак с кислотой на спине, капли снизу, сопло в сторону взгляда
        for sign in (-1, 1):
            hip = (cx + sign * 8, cy + 8)
            foot = (cx + sign * (10 + int(swing * sign * 2)), cy + 18)
            pygame.draw.line(surf, OUTLINE_COLOR, hip, foot, 6)
            pygame.draw.line(surf, secondary, hip, foot, 3)
        tank = (cx - dx * 10, cy - 6 - dy * 6)
        _draw_outlined_circle(surf, secondary, tank, 9, 2)
        _glow_circle(surf, (170, 255, 150), tank, 6, 120)
        pygame.draw.circle(surf, _mix(primary, (200, 255, 170), 0.5), tank, 6)
        _draw_outlined_circle(surf, primary, (cx, cy), 14, 2)
        pygame.draw.circle(surf, _mix(primary, (255, 255, 255), 0.3), (cx - 5, cy - 7), 3)
        _draw_eyes(surf, cx, cy, (dx, dy), 5, 2, eye_col, -2)
        nozzle = (cx + dx * 13, cy + 4 + dy * 9)
        pygame.draw.circle(surf, OUTLINE_COLOR, nozzle, 5)
        pygame.draw.circle(surf, (150, 255, 110), nozzle, 3)
        drip_y = cy + 17 + int(abs(swing) * 3)  # капля срывается с сопла
        pygame.draw.circle(surf, (150, 255, 110), (nozzle[0] + dx * 3, drip_y), 2)

    elif mtype == "buffer":
        # Раздуватель: раздутое розовое тело, щёки и пульсирующий мешок с «+»
        for sign in (-1, 1):
            foot = (cx + sign * 9, cy + 16 + int(swing * sign * 2))
            pygame.draw.line(surf, OUTLINE_COLOR, (cx + sign * 6, cy + 9), foot, 5)
            pygame.draw.line(surf, secondary, (cx + sign * 6, cy + 9), foot, 2)
        pulse = 1 if frame % 2 == 0 else 0
        _draw_outlined_circle(surf, primary, (cx, cy), 17 + pulse, 2)
        for sign in (-1, 1):  # щёки
            _draw_outlined_circle(surf, _mix(primary, (255, 220, 235), 0.3), (cx + sign * 13, cy + 3), 6, 1)
        pygame.draw.circle(surf, _mix(primary, (255, 255, 255), 0.35), (cx - 6, cy - 8), 4)
        _draw_eyes(surf, cx, cy, (dx, dy), 5, 2, eye_col, -4)
        sac = (cx, cy + 8)
        _glow_circle(surf, (255, 200, 235), sac, 5, 110)
        pygame.draw.circle(surf, secondary, sac, 4 + pulse)
        pygame.draw.line(surf, (255, 240, 250), (cx, cy - 22), (cx, cy - 14), 2)  # «+» — знак баффа
        pygame.draw.line(surf, (255, 240, 250), (cx - 4, cy - 18), (cx + 4, cy - 18), 2)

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
    # W1.2, срез 1: роли ai_art2 вместо процедурных спрайтов для shield/spitter/toxic/tank/buffer (ai2_monsters.py)
    from ai2_monsters import override_monster_sprites  # локальный импорт: модуль не нужен вне сборки ассетов
    override_monster_sprites(result, MONSTER_SIZES, 32)
    from ai2_monsters import override_new_type_states  # W1.2 срез 2: состояния burrower/collector/wasp
    override_new_type_states(result)
    from ai2_bosses import override_boss_sprites  # W1.2 срез 3: боссы ai_art2 по ролям уровней
    override_boss_sprites(result)
    from ai2_w12b import override_w12b_sprites  # W1.2b: bomber, resonator, холмик burrower (ок автора)
    override_w12b_sprites(result)
    from ai3_monsters import override_ai3_sprites  # ИИ3 (ход 18e): роли e3_* — последними, перекрывают ai2 (кроме холмика)
    override_ai3_sprites(result, MONSTER_SIZES)
    _scale_regular_monster_sprites(result)
    _override_resonator_cycle(result)  # ход 35, п.2: кадры sheet-06 (масштаб уже в файлах) — после общего ×2
    return result


RESONATOR_FRAMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "monster_art", "resonator")


def _override_resonator_cycle(result: Dict[str, object]) -> None:
    """Ход 35, п.2: резонатор — цикл 9 кадров (авторский лист sheet-06, нижний ряд). Файлы res_NN.png уже в игровом
    масштабе (дробный nearest, тело ~66 px; reports/step35/resonator/build_game_frames.py). Ключи «resonator_idle»
    и «_l» — одни и те же кадры: зеркала у авторского листа нет."""
    names = sorted(f for f in os.listdir(RESONATOR_FRAMES_DIR) if f.startswith("res_") and f.endswith(".png"))
    if len(names) != 9:
        raise RuntimeError(f"резонатор: ждём 9 кадров в monster_art/resonator, найдено {len(names)}")
    frames = [pygame.image.load(os.path.join(RESONATOR_FRAMES_DIR, n)).convert_alpha() for n in names]
    result["resonator_idle"] = frames
    result["resonator_idle_l"] = frames


def _scale_regular_monster_sprites(result: Dict[str, object], factor: Optional[int] = None) -> None:
    """ход 33, 9.2: обычные виды (все ключи, кроме «boss…») ×factor nearest — кадры и состояния вместе.
    Поворот/зеркало не меняются. factor=None — текущий MONSTER_BODY_SCALE (читается при вызове)."""
    k = MONSTER_BODY_SCALE if factor is None else factor
    if k == 1:
        return

    def _up(f: pygame.Surface) -> pygame.Surface:
        return pygame.transform.scale(f, (f.get_width() * k, f.get_height() * k))

    for key in list(result):
        if key.startswith("boss"):
            continue
        val = result[key]
        if isinstance(val, dict):
            result[key] = {d: [_up(f) for f in frames] for d, frames in val.items()}
        else:
            result[key] = [_up(f) for f in val]
    _scale_boss_sprites(result)


# ход 34 (решение автора, 9.2 п.4): боссы ×1.5 к текущему размеру — дробный nearest, исходные кадры не трогаются
BOSS_BODY_SCALE = 1.5


def _scale_boss_sprites(result: Dict[str, object], factor: Optional[float] = None) -> None:
    """Все ключи «boss…» (роли ИИ3, фаза II, базовый «boss») × factor, nearest. Кадры — новые поверхности."""
    k = BOSS_BODY_SCALE if factor is None else factor
    if k == 1:
        return

    def _f(f: pygame.Surface) -> pygame.Surface:
        return pygame.transform.scale(f, (max(1, round(f.get_width() * k)), max(1, round(f.get_height() * k))))

    for key in list(result):
        if not key.startswith("boss"):
            continue
        val = result[key]
        if isinstance(val, dict):
            result[key] = {d: [_f(f) for f in frames] for d, frames in val.items()}
        else:
            result[key] = [_f(f) for f in val]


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
        elif wname == "acid":
            # плевательный ствол: широкий раструб с каплями на конце
            _metal_gradient_rect(surf, pygame.Rect(3, 10, 16, 7), _mix(col, (40, 70, 40), 0.3), 2)
            pygame.draw.polygon(surf, OUTLINE_COLOR, [(17, 8), (25, 4), (25, 22), (17, 18)], 2)
            pygame.draw.polygon(surf, _mix(col, (30, 110, 30), 0.25), [(18, 9), (24, 6), (24, 20), (18, 17)])
            pygame.draw.circle(surf, (210, 255, 160), (22, 9), 2)
            pygame.draw.circle(surf, (190, 255, 120), (22, 19), 2)
        result[wname] = _save_and_return(surf, f"weapon_{wname}.png")
    # W3.5: шесть видов — эскизы weapons_w35 (ствол вправо, якорь рукояти = точка руки героя)
    from weapons_w35 import build_all as _w35_build_all
    result.update(_w35_build_all())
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
        elif bname == "acid":
            # кислотный плевок: зелёная капля с бликом
            surf = _make_surface((18, 18))
            _glow_circle(surf, col, (9, 9), 7, 100)
            pygame.draw.circle(surf, OUTLINE_COLOR, (9, 9), 6)
            pygame.draw.circle(surf, col, (9, 9), 5)
            pygame.draw.circle(surf, (230, 255, 190), (7, 7), 2)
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
def _tile_default_floor(idx: int) -> pygame.Surface:
    """
    Уровни 1-5: бетонные плиты заставы. Швы по краям тайла (тайлируется),
    оттенки плит и пыль; вариант 1 — трещины, мох и пятна.
    """
    rng = _theme_rng("default", idx)
    surf = pygame.Surface((64, 64))
    surf.fill((28, 30, 35))                                  # цвет швов
    for px in (0, 32):
        for py in (0, 32):
            shade = rng.randint(-4, 4)
            pygame.draw.rect(surf, (46 + shade, 48 + shade, 56 + shade), (px + 1, py + 1, 30, 30))
            pygame.draw.line(surf, (62 + shade, 65 + shade, 73 + shade), (px + 1, py + 1), (px + 30, py + 1))
            pygame.draw.line(surf, (34, 36, 42), (px + 1, py + 30), (px + 30, py + 30))
            for _ in range(10):                              # пыль и зернистость
                x, y = px + rng.randint(2, 29), py + rng.randint(2, 29)
                surf.set_at((x, y), rng.choice(((38, 40, 46), (60, 63, 70))))
    return surf


def _obstacle_default_crate() -> pygame.Surface:
    """Деревянный ящик заставы: три доски, крест-накрест, гвозди и тень под ящиком."""
    crate = _make_surface((48, 48))
    shadow = _make_surface((48, 48))
    pygame.draw.rect(shadow, (0, 0, 0, 110), (6, 7, 40, 40), border_radius=4)
    crate.blit(shadow, (0, 0))
    _draw_outlined_rect(crate, (120, 88, 56), pygame.Rect(3, 3, 42, 42), 2, 4)
    for i, y in enumerate((6, 18, 30)):                      # доски: светлая кромка, тёмный шов
        tone = _mix((136, 100, 66), (104, 74, 48), i * 0.25)
        pygame.draw.rect(crate, tone, (6, y, 36, 10))
        pygame.draw.line(crate, _mix(tone, (255, 255, 255), 0.25), (6, y), (41, y))
        pygame.draw.line(crate, (70, 48, 30), (6, y + 9), (41, y + 9))
    pygame.draw.line(crate, (70, 48, 30), (7, 7), (40, 40), 4)     # крест-накрест
    pygame.draw.line(crate, (160, 124, 84), (7, 7), (40, 40), 1)
    pygame.draw.line(crate, (70, 48, 30), (40, 7), (7, 40), 4)
    pygame.draw.line(crate, (160, 124, 84), (40, 7), (7, 40), 1)
    for pt in ((8, 8), (39, 8), (8, 39), (39, 39)):              # гвозди
        pygame.draw.circle(crate, (60, 62, 68), pt, 2)
        crate.set_at((pt[0] - 1, pt[1] - 1), (190, 196, 204))
    return crate


def _obstacle_default_pillar() -> pygame.Surface:
    """Каменная колонна заставы: капитель, ствол с объёмом (свет слева), трещины, основание."""
    pillar = _make_surface((64, 64))
    _draw_outlined_rect(pillar, (96, 102, 114), pygame.Rect(5, 5, 54, 54), 3, 6)
    pygame.draw.rect(pillar, (124, 130, 142), (9, 9, 46, 10), border_radius=2)     # капитель
    pygame.draw.line(pillar, (158, 164, 176), (11, 10), (53, 10))
    pygame.draw.rect(pillar, (84, 90, 100), (9, 45, 46, 10), border_radius=2)      # основание
    pygame.draw.line(pillar, (60, 64, 72), (11, 54), (53, 54))
    pygame.draw.rect(pillar, (110, 116, 128), (16, 21, 32, 24))                    # ствол
    pygame.draw.rect(pillar, (140, 146, 158), (16, 21, 5, 24))
    pygame.draw.rect(pillar, (72, 78, 88), (43, 21, 5, 24))
    pygame.draw.lines(pillar, (60, 64, 72), False, [(24, 24), (29, 31), (26, 38), (31, 43)], 1)
    pygame.draw.lines(pillar, (60, 64, 72), False, [(40, 26), (37, 33)], 1)
    pygame.draw.circle(pillar, (74, 79, 88), (36, 39), 2)
    return pillar


# ---------------------------------------------------------------------------
# Декали пола и мелкий реквизит (без коллизий). Запекаются в tile_floor_<тема>_<0|1>.png,
# поэтому рисуются существующей отрисовкой пола. Отдельные файлы — кеш:
# decal_<тема>_<вид>.png (24x24), prop_<тема>_<имя>.png (14x14).
# Цвета приглушённые: без ярких оттенков пикапов и монстров.
# ---------------------------------------------------------------------------
DECOR_THEMES: Tuple[str, ...] = ("default", "lab", "dock", "wasteland", "crypt", "throne")  # "default" = DEFAULT_THEME

DECOR_PALETTE: Dict[str, Dict[str, Tuple[int, int, int]]] = {
    "default": {"crack": (18, 19, 23), "stain": (24, 25, 30), "grate": (30, 32, 38),
                "grate_bar": (52, 56, 62), "rune": (46, 72, 88), "blood": (78, 20, 24)},
    "lab": {"crack": (52, 60, 72), "stain": (44, 52, 64), "grate": (60, 68, 82),
            "grate_bar": (128, 140, 154), "rune": (64, 120, 132), "blood": (104, 28, 32)},
    "dock": {"crack": (26, 20, 16), "stain": (22, 24, 26), "grate": (120, 128, 134),
             "grate_bar": (40, 44, 48), "rune": (60, 120, 116), "blood": (80, 20, 20)},
    "wasteland": {"crack": (30, 28, 26), "stain": (176, 160, 128), "grate": (70, 84, 104),
                  "grate_bar": (46, 56, 70), "rune": (120, 96, 60), "blood": (108, 26, 22)},
    "crypt": {"crack": (22, 20, 28), "stain": (36, 34, 44), "grate": (150, 156, 168),
              "grate_bar": (110, 116, 128), "rune": (74, 112, 140), "blood": (70, 18, 26)},
    "throne": {"crack": (60, 20, 24), "stain": (68, 22, 28), "grate": (40, 36, 40),
               "grate_bar": (70, 66, 70), "rune": (64, 60, 72), "blood": (52, 8, 14)},
}

# Мелкий реквизит по темам: имя -> (основной, светлый, тёмный) цвет
PROP_PALETTE: Dict[str, Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]]] = {
    "default": {"rubble": ((58, 60, 66), (78, 80, 88), (38, 40, 46)),
                "bone": ((200, 178, 136), (224, 206, 168), (130, 110, 78))},
    "lab": {"cable": ((50, 54, 62), (84, 90, 102), (26, 28, 32)),
            "gear": ((120, 128, 140), (156, 164, 176), (70, 76, 86))},
    "dock": {"rope": ((168, 164, 150), (196, 192, 180), (112, 108, 98)),
             "shard": ((52, 128, 132), (92, 170, 172), (30, 80, 84))},
    "wasteland": {"rock": ((96, 112, 132), (124, 140, 160), (60, 72, 88)),
                  "bottle": ((88, 150, 110), (130, 190, 150), (48, 90, 62))},
    "crypt": {"skull": ((190, 184, 170), (224, 218, 204), (118, 112, 102)),
              "bone": ((170, 164, 150), (200, 194, 180), (106, 100, 92))},
    "throne": {"urn": ((118, 116, 122), (146, 144, 150), (76, 74, 80)),
               "shard": ((58, 58, 66), (86, 86, 96), (34, 34, 40))},
}


def _decal_crack(pal: Dict[str, Tuple[int, int, int]], rng: random.Random) -> pygame.Surface:
    surf = _make_surface((24, 24))
    x, y = float(rng.randint(6, 16)), 2.0
    pts = [(x, y)]
    for _ in range(4):
        x = max(3.0, min(20.0, x + rng.uniform(-4, 4)))
        y = min(21.0, y + rng.uniform(3, 5))
        pts.append((x, y))
    pygame.draw.lines(surf, pal["crack"], False, pts, 1)
    if rng.random() < 0.6:
        bx, by = pts[2]
        pygame.draw.line(surf, pal["crack"], (int(bx), int(by)), (int(bx + rng.uniform(-5, 5)), int(by + 2)), 1)
    return surf


def _decal_stain(pal: Dict[str, Tuple[int, int, int]], rng: random.Random) -> pygame.Surface:
    surf = _make_surface((24, 24))
    w, h = rng.randint(10, 15), rng.randint(6, 9)
    x = (24 - w) // 2 + rng.randint(-2, 2)
    y = (24 - h) // 2 + rng.randint(-2, 2)
    pygame.draw.ellipse(surf, (*pal["stain"], 170), (x, y, w, h))
    pygame.draw.ellipse(surf, (*pal["stain"], 210), (x + 2, y + 2, w - 4, h - 4))
    return surf


def _decal_grate(pal: Dict[str, Tuple[int, int, int]], rng: random.Random) -> pygame.Surface:
    """Люк / решётка: рама, вертикальные прутья и поперечина."""
    surf = _make_surface((24, 24))
    rect = pygame.Rect(4, 4, 16, 16)            # меньше ящика: не путать с препятствием
    pygame.draw.rect(surf, pal["grate"], rect)
    for bx in (8, 12, 16):
        pygame.draw.line(surf, pal["grate_bar"], (bx, 5), (bx, 18))
    pygame.draw.line(surf, pal["grate_bar"], (5, 12), (18, 12))
    pygame.draw.rect(surf, pal["grate_bar"], rect, 1)
    return surf


def _decal_rune(pal: Dict[str, Tuple[int, int, int]], rng: random.Random) -> pygame.Surface:
    """Руна без свечения: приглушённые штрихи."""
    surf = _make_surface((24, 24))
    c = (*pal["rune"], 235)
    cx, cy, s = 12, 12, 5
    pygame.draw.line(surf, c, (cx - s, cy - s), (cx + s, cy - s), 1)
    pygame.draw.line(surf, c, (cx, cy - s), (cx, cy + s), 1)
    pygame.draw.line(surf, c, (cx - s, cy + s // 2), (cx + s, cy - s // 2), 1)
    pygame.draw.line(surf, c, (cx - s // 2, cy + s), (cx + s // 2, cy), 1)
    return surf


def _decal_blood(pal: Dict[str, Tuple[int, int, int]], rng: random.Random) -> pygame.Surface:
    surf = _make_surface((24, 24))
    cx, cy = rng.randint(9, 15), rng.randint(9, 15)
    for _ in range(5):
        x = cx + rng.randint(-6, 6)
        y = cy + rng.randint(-4, 4)
        pygame.draw.circle(surf, (*pal["blood"], 225), (x, y), rng.randint(1, 3))
    pygame.draw.circle(surf, (*pal["blood"], 255), (cx, cy), 3)
    return surf


DECAL_BUILDERS = {
    "crack": _decal_crack,
    "stain": _decal_stain,
    "grate": _decal_grate,
    "rune": _decal_rune,
    "blood": _decal_blood,
}


def _prop_rubble(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.circle(s, main, (4, 7), 3)
    pygame.draw.circle(s, main, (9, 6), 2)
    pygame.draw.circle(s, main, (8, 10), 2)
    pygame.draw.circle(s, hi, (3, 6), 1)
    pygame.draw.circle(s, dark, (9, 11), 1)
    return s


def _prop_bone(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.line(s, main, (4, 7), (9, 7), 3)
    for kx, ky in ((3, 5), (3, 9), (10, 5), (10, 9)):
        pygame.draw.circle(s, main, (kx, ky), 2)
    pygame.draw.line(s, hi, (5, 6), (8, 6), 1)
    return s


def _prop_cable(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.ellipse(s, main, (3, 3, 8, 8), 2)
    pygame.draw.ellipse(s, dark, (5, 5, 4, 4), 1)
    pygame.draw.line(s, hi, (10, 10), (12, 12), 1)
    return s


def _prop_gear(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.circle(s, main, (7, 7), 4)
    for rx, ry, rw, rh in ((6, 1, 2, 2), (6, 11, 2, 2), (1, 6, 2, 2), (11, 6, 2, 2)):
        pygame.draw.rect(s, main, (rx, ry, rw, rh))
    pygame.draw.circle(s, dark, (7, 7), 1)
    pygame.draw.circle(s, hi, (5, 5), 1)
    return s


def _prop_rope(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.ellipse(s, main, (2, 2, 10, 10), 2)
    pygame.draw.ellipse(s, dark, (4, 4, 6, 6), 1)
    pygame.draw.ellipse(s, hi, (5, 5, 4, 4), 1)
    return s


def _prop_shard(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.polygon(s, main, [(7, 2), (11, 8), (7, 12), (3, 8)])
    pygame.draw.line(s, hi, (7, 3), (9, 7), 1)
    pygame.draw.line(s, dark, (7, 12), (3, 8), 1)
    return s


def _prop_rock(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.polygon(s, main, [(3, 9), (4, 5), (8, 3), (11, 6), (10, 10), (6, 11)])
    pygame.draw.line(s, hi, (4, 6), (8, 4), 1)
    pygame.draw.line(s, dark, (6, 11), (10, 10), 1)
    return s


def _prop_bottle(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.rect(s, dark, (6, 2, 3, 1))
    pygame.draw.rect(s, main, (6, 3, 3, 4))
    pygame.draw.circle(s, main, (7, 9), 3)
    pygame.draw.circle(s, hi, (5, 8), 1)
    return s


def _prop_skull(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.circle(s, main, (7, 6), 4)
    pygame.draw.rect(s, main, (4, 8, 6, 3))
    pygame.draw.circle(s, dark, (5, 6), 1)
    pygame.draw.circle(s, dark, (9, 6), 1)
    pygame.draw.circle(s, hi, (5, 4), 1)
    return s


def _prop_urn(main, hi, dark) -> pygame.Surface:
    s = _make_surface((14, 14))
    pygame.draw.ellipse(s, main, (2, 5, 10, 7))
    pygame.draw.rect(s, main, (5, 2, 4, 4))
    pygame.draw.line(s, dark, (4, 9), (10, 9), 1)
    pygame.draw.circle(s, hi, (4, 7), 1)
    return s


PROP_BUILDERS = {
    "rubble": _prop_rubble, "bone": _prop_bone, "cable": _prop_cable, "gear": _prop_gear,
    "rope": _prop_rope, "shard": _prop_shard, "rock": _prop_rock, "bottle": _prop_bottle,
    "skull": _prop_skull, "urn": _prop_urn,
}


def _generate_decor() -> Dict[str, Dict[str, pygame.Surface]]:
    """Декали и реквизит для всех тем: ключи decal_<вид> и prop_<имя>, файлы по схеме темы."""
    result: Dict[str, Dict[str, pygame.Surface]] = {}
    for theme in DECOR_THEMES:
        pal = DECOR_PALETTE[theme]
        rng = _theme_rng(theme, 300)
        entry: Dict[str, pygame.Surface] = {}
        for kind, fn in DECAL_BUILDERS.items():
            entry[f"decal_{kind}"] = _save_and_return(fn(pal, rng), f"decal_{theme}_{kind}.png")
        for name, (main, hi, dark) in PROP_PALETTE[theme].items():
            spr = _outline_surface(PROP_BUILDERS[name](main, hi, dark), OUTLINE_COLOR)
            entry[f"prop_{name}"] = _save_and_return(spr, f"prop_{theme}_{name}.png")
        result[theme] = entry
    return result


def _random_flip(spr: pygame.Surface, rng: random.Random) -> pygame.Surface:
    """Поворот на 90 градусов и отражение: один и тот же декал выглядит по-разному."""
    out = pygame.transform.rotate(spr, rng.choice((0, 90, 180, 270)))
    if rng.random() < 0.5:
        out = pygame.transform.flip(out, True, False)
    return out


# Варианты пола: 0..2 — чистые (фактура + лёгкий тон), 3..7 — ровно один элемент декора.
FLOOR_VARIANTS = 8
FLOOR_CLEAN_VARIANTS = 3
# Декор по вариантам: каждый декоративный вариант получает свой вид (не одна и та же руна везде)
FLOOR_DECOR_KINDS: Tuple[str, ...] = ("crack", "stain", "grate", "rune", "prop")


def _floor_tone(tile: pygame.Surface, theme: str, idx: int) -> pygame.Surface:
    """Лёгкая вариация тона чистого тайла. Тайл остаётся бесшовным: сдвиг общий, точки редкие."""
    if idx == 1:
        tile.fill((5, 5, 5), special_flags=pygame.BLEND_RGB_ADD)
    elif idx == 2:
        tile.fill((5, 5, 5), special_flags=pygame.BLEND_RGB_SUB)
        rng = _theme_rng(theme, 450 + idx)
        for _ in range(10):
            tile.set_at((rng.randint(0, 63), rng.randint(0, 63)), (rng.randint(20, 40),) * 3)
    return tile


def _bake_floor_decor(
    tile: pygame.Surface, theme: str, idx: int, decor: Dict[str, Dict[str, pygame.Surface]]
) -> pygame.Surface:
    """Один элемент декора на тайл (idx 3..7). Элемент меньше 1/4 площади тайла, внутри края (отступ 4 px)."""
    if idx < FLOOR_CLEAN_VARIANTS:
        return tile
    kind = FLOOR_DECOR_KINDS[idx - FLOOR_CLEAN_VARIANTS]
    rng = _theme_rng(theme, 400 + idx)
    if kind == "prop":
        name = rng.choice(list(PROP_PALETTE[theme].keys()))
        tile.blit(decor[theme][f"prop_{name}"], (rng.randint(4, 36), rng.randint(4, 36)))
    else:
        spr = _random_flip(decor[theme][f"decal_{kind}"], rng)
        tile.blit(spr, (rng.randint(4, 36), rng.randint(4, 36)))
    return tile


def _make_floor_variant(
    plate_fn: Callable[[int], pygame.Surface],
    theme: str,
    idx: int,
    decor: Dict[str, Dict[str, pygame.Surface]],
) -> pygame.Surface:
    """Один вариант пола: чистая плита + тон (idx 0..2) или плита + один декор (idx 3..7)."""
    base = plate_fn(idx % FLOOR_CLEAN_VARIANTS)
    if idx < FLOOR_CLEAN_VARIANTS:
        return _floor_tone(base, theme, idx)
    return _bake_floor_decor(base, theme, idx, decor)


def _generate_tiles_and_obstacles(
    decor: Optional[Dict[str, Dict[str, pygame.Surface]]] = None,
) -> Dict[str, pygame.Surface]:
    """
    Базовая тема (уровни 1-5). Ключи словаря прежние: floor_0, floor_1, crate, pillar.
    Файлы — по схеме тем: tile_floor_default_<0|1>.png, obstacle_default_crate.png,
    obstacle_default_pillar.png. Размеры: пол 64x64, ящик 48x48, колонна 64x64.
    """
    if decor is None:
        decor = _generate_decor()
    result: Dict[str, pygame.Surface] = {}
    for idx in range(FLOOR_VARIANTS):
        floor = _make_floor_variant(_tile_default_floor, DEFAULT_THEME, idx, decor)
        result[f"floor_{idx}"] = _save_and_return(floor, f"tile_floor_default_{idx}.png")
    result["crate"] = _save_and_return(_obstacle_default_crate(), "obstacle_default_crate.png")
    result["pillar"] = _save_and_return(_obstacle_default_pillar(), "obstacle_default_pillar.png")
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
    1: "ash_outpost",   # Уровень 1: Застава (пакет ИИ1, шаг 30.3)
    2: "ash_depot",     # Уровень 2: Склад
    3: "ash_reactor",   # Уровень 3: Реакторная
    4: "ash_yard",      # Уровень 4: Кровавый двор
    5: "ash_lair",      # Уровень 5: Логово Владыки
    6: "lab",        # Уровень 6: Лаборатория
    7: "dock",       # Уровень 7: Затопленный док
    8: "wasteland",  # Уровень 8: Пустошь
    9: "crypt",      # Уровень 9: Криптохрам
    10: "throne",    # Уровень 10: Тронный зал Владыки
}

THEME_IDS: Tuple[str, ...] = ("lab", "dock", "wasteland", "crypt", "throne")

# ---------------------------------------------------------------------------
# Арт-пакет ИИ1 «Пепельная арена», фаза 1 (шаг 30.3): полы всех десяти тем.
# Файлы scene_ai1/tiles/NN-<тема>-<a|b|c>.png — 256×256 = 128×128 логических пикселей ×2.
# Игра рисует пол клетками 64×64: берём логический пиксель (2i, 2j), то есть экспорт (4i, 4j).
# Блоки 2×2 выровнены по сетке (проверено в шаге 30.3), выборка не теряет швов.
# Препятствия не меняются: в пакете нет ящиков 48×48 и колонн 64×64 (см. отчёт ИИ1).
# ---------------------------------------------------------------------------
AI1_TILE_DIR_NAME = os.path.join("scene_ai1", "tiles")
AI1_TILE_FILES: Dict[str, str] = {
    "ash_outpost": "01-ash_outpost",
    "ash_depot": "02-ash_depot",
    "ash_reactor": "03-ash_reactor",
    "ash_yard": "04-ash_yard",
    "ash_lair": "05-ash_lair",
    "lab": "06-lab",
    "dock": "07-dock",
    "wasteland": "08-wasteland",
    "crypt": "09-crypt",
    "throne": "10-throne",
}
AI1_VARIANTS: Tuple[str, ...] = ("a", "b", "c")
# Тема с фиксированным вариантом пола (решение автора): все floor_0..floor_7 — один и тот же вариант.
# Остальные темы — циклически a/b/c (floor_i = variants[i % 3]).
AI1_FIXED_VARIANT: Dict[str, str] = {"wasteland": "b"}
AI1_FLOOR_SIZE = 64


def _ai1_tiles_dir() -> str:
    """Папка тайлов ИИ1: рядом с кодом; в сборке PyInstaller — в _MEIPASS (как menu_art)."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, AI1_TILE_DIR_NAME)


def _ai1_floor_variants(theme: str) -> List[pygame.Surface]:
    """Три варианта пола темы из пакета ИИ1 в клетке 64×64 (a, b, c). Ошибка загрузки — громкая."""
    stem = AI1_TILE_FILES[theme]
    out: List[pygame.Surface] = []
    for v in AI1_VARIANTS:
        path = os.path.join(_ai1_tiles_dir(), f"{stem}-{v}.png")
        src = pygame.image.load(path)
        if src.get_size() != (256, 256):
            raise ValueError(f"тайл ИИ1 {path}: ожидается 256x256, получено {src.get_size()}")
        floor = pygame.Surface((AI1_FLOOR_SIZE, AI1_FLOOR_SIZE))
        for y in range(AI1_FLOOR_SIZE):
            for x in range(AI1_FLOOR_SIZE):
                r, g, b, _a = src.get_at((4 * x, 4 * y))
                floor.set_at((x, y), (r, g, b))
        out.append(floor)
    return out


def _theme_field_rgb(theme: str) -> Optional[Tuple[int, int, int]]:
    """Ход 28, задача 3: средняя окраска поля уровня этой темы — тон препятствий (решение автора).
    None — если поля выключены (тогда под препятствиями пол ИИ1, смешивать не с чем)."""
    if not arena_fields_tint.ENABLED:
        return None
    level = next(n for n, t in LEVEL_THEMES.items() if t == theme)
    fid = arena_fields_tint.field_for_level(level)
    return arena_fields_tint.field_mean_rgb(fid) if fid else None


def _ai1_theme_set(theme: str) -> Dict[str, pygame.Surface]:
    """Набор темы: floor_0..floor_7 циклом по a/b/c (выбор варианта в main.py не меняется); препятствия — ИИ1 (obstacles_ai1),
    тонированные под поле уровня (ход 28, задача 3)."""
    variants = _ai1_floor_variants(theme)
    if theme in AI1_FIXED_VARIANT:
        fixed = variants[AI1_VARIANTS.index(AI1_FIXED_VARIANT[theme])]
        result: Dict[str, pygame.Surface] = {f"floor_{i}": fixed for i in range(FLOOR_VARIANTS)}
    else:
        result = {f"floor_{i}": variants[i % len(variants)] for i in range(FLOOR_VARIANTS)}
    rgb = _theme_field_rgb(theme)
    result["crate"] = obstacles_ai1.crate_surface(theme, rgb)    # 48×48
    result["pillar"] = obstacles_ai1.pillar_surface(theme, rgb)  # 64×64
    return result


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
    rng = _theme_rng("lab", idx)
    surf = pygame.Surface((64, 64))
    surf.fill((96, 108, 124))
    for px in (0, 32):
        for py in (0, 32):
            shade = rng.randint(-3, 3)
            pygame.draw.rect(surf, (112 + shade, 126 + shade, 142 + shade), (px + 2, py + 2, 28, 28))
            pygame.draw.rect(surf, (128, 142, 158), (px + 2, py + 2, 28, 1))    # слабый блик сверху
            pygame.draw.rect(surf, (90, 101, 116), (px, py, 32, 32), 1)         # мягкий шов
            for rx, ry in ((px + 4, py + 4), (px + 27, py + 27)):
                pygame.draw.circle(surf, (84, 94, 108), (rx, ry), 1)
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
    for _ in range(2):                                           # редкие ржавые пятна
        cx, cy = rng.randint(8, 56), rng.randint(8, 56)
        r = rng.randint(2, 3)
        pygame.draw.circle(surf, (84, 52, 34), (cx, cy), r)
        pygame.draw.circle(surf, (70, 42, 28), (cx, cy), max(1, r - 1))
    for _ in range(2):                                           # заклёпки
        pygame.draw.circle(surf, (40, 42, 46), (rng.randint(6, 58), rng.randint(6, 58)), 1)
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
    return surf


def _tile_crypt_floor(idx: int) -> pygame.Surface:
    """Криптохрам: тёмные каменные блоки, на втором варианте — холодные руны."""
    surf = pygame.Surface((64, 64))
    surf.fill((56, 54, 64))
    for px in (0, 32):
        for py in (0, 32):
            pygame.draw.rect(surf, (34, 33, 40), (px, py, 32, 32), 1)
            pygame.draw.line(surf, (68, 66, 78), (px + 2, py + 2), (px + 29, py + 2), 1)
    return surf


def _tile_throne_floor(idx: int) -> pygame.Surface:
    """Тронный зал: багровый камень с золотой окантовкой, на втором варианте — золотой ромб."""
    surf = pygame.Surface((64, 64))
    surf.fill((104, 34, 40))
    for px in (0, 32):
        for py in (0, 32):
            pygame.draw.rect(surf, (112, 86, 46), (px, py, 32, 32), 1)     # приглушённая окантовка
            pygame.draw.line(surf, (130, 46, 52), (px + 2, py + 2), (px + 29, py + 2), 1)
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


def _generate_theme_tiles(
    decor: Optional[Dict[str, Dict[str, pygame.Surface]]] = None,
) -> Dict[str, Dict[str, pygame.Surface]]:
    """
    Темы уровней 6-10: {theme_id: {"floor_0", "floor_1", "crate", "pillar"}}.
    Файлы: tile_floor_<theme>_<0|1>.png, obstacle_<theme>_crate.png, obstacle_<theme>_pillar.png.
    """
    if decor is None:
        decor = _generate_decor()
    result: Dict[str, Dict[str, pygame.Surface]] = {}
    # шаг 30.3, ИИ1: полы и препятствия — пакет ИИ1; процедурные полы и спрайты темы больше не строятся
    for theme in ("lab", "dock", "wasteland", "crypt", "throne"):
        result[theme] = _ai1_theme_set(theme)
    return result


def _generate_ash_tiles() -> Dict[str, Dict[str, pygame.Surface]]:
    """Темы уровней 1–5 (пепельные): полы и препятствия — пакет ИИ1 (шаг 30.3)."""
    return {
        theme: _ai1_theme_set(theme)
        for theme in ("ash_outpost", "ash_depot", "ash_reactor", "ash_yard", "ash_lair")
    }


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


def _shade_icon(src: pygame.Surface) -> pygame.Surface:
    """Объём иконки эволюции (шаг 30.1, п.3в, правка по ревью): светлая кромка сверху-слева, тень снизу-справа
    внутри объекта и светлый контур по внешнему краю. Состав и размер не меняются. Читает исходный кадр, пишет копию."""
    w, h = src.get_size()
    out = src.copy()

    def a(x: int, y: int) -> int:
        return src.get_at((x, y)).a if 0 <= x < w and 0 <= y < h else 0

    for y in range(h):
        for x in range(w):
            c = src.get_at((x, y))
            if c.a == 0:
                continue
            open_tl = a(x - 1, y - 1) == 0 or a(x - 1, y) == 0 or a(x, y - 1) == 0
            open_br = a(x + 1, y + 1) == 0 or a(x + 1, y) == 0 or a(x, y + 1) == 0
            r, g, b = c.r, c.g, c.b
            if open_tl and not open_br:
                r, g, b = min(255, r + 40), min(255, g + 40), min(255, b + 40)  # блик сверху-слева
            elif open_br and not open_tl:
                r, g, b = max(0, r - 45), max(0, g - 45), max(0, b - 45)  # тень снизу-справа
            if open_tl or open_br:  # внешний край объекта: светлая кромка
                r, g, b = min(255, r + 70), min(255, g + 70), min(255, b + 70)
            out.set_at((x, y), (r, g, b, c.a))
    return out


EVOLUTION_ART_SIZE = 48  # ход 37: иконка эволюции 48×48 (вырезка магенты, nearest из 512)


def _evolution_art_path(uid: str) -> str:
    """Путь к спрайту эволюции: папка evolution_art рядом с кодом; в сборке PyInstaller — в _MEIPASS."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "evolution_art", f"evo_{uid}.png")


def _generate_evolution_icons(icons: Dict[str, pygame.Surface]) -> Dict[str, pygame.Surface]:
    """Иконка каждой эволюции (ход 37): спрайт 48×48 из evolution_art/evo_<uid>.png (магента вырезана, nearest из 512).
    Ключи: "evo:<uid>" — ×1 (48 px), "evo2:<uid>" — ×2 (96 px, целое кратное, nearest, без размытия).
    Нет спрайта — ошибка сборки (FileNotFoundError), без фолбэка. Аргумент `icons` принят для совместимости
    с вызовом; иконки предметов здесь не склеиваются (ход 37: иконка эволюции — сам спрайт)."""
    from evolutions import EVOLUTIONS  # локально: evolutions не тянет assets, цикла нет

    out: Dict[str, pygame.Surface] = {}
    for evo in EVOLUTIONS:
        art = pygame.image.load(_evolution_art_path(evo.uid))
        assert art.get_size() == (EVOLUTION_ART_SIZE, EVOLUTION_ART_SIZE), (evo.uid, art.get_size())
        out[f"evo:{evo.uid}"] = art
        out[f"evo2:{evo.uid}"] = pygame.transform.scale(art, (EVOLUTION_ART_SIZE * 2, EVOLUTION_ART_SIZE * 2))
    return out


def _generate_upgrade_icons() -> Dict[str, pygame.Surface]:
    """Иконки Кодекса (шаг 30.1, п.4а/г): улучшения, узлы дерева, товары магазина — см. codex_icons.py."""
    import codex_icons  # локально: модуль без зависимостей от assets
    return codex_icons.build_upgrade_icons(codex_icons.CODEX_ICON_SPEC.keys())


# ---------------------------------------------------------------------------
# Фон главного меню 1280x720: багровое зарево за силуэтом разрушенной арены,
# редкие искры, виньетка. Детерминировано: фиксированное зерно, только pygame.
# Градиенты считаются в 320x180 и растягиваются (плавно и быстро).
# ---------------------------------------------------------------------------
MENU_BG_SIZE = (1280, 720)


def _jagged_top_shape(surf: pygame.Surface, color: Tuple[int, int, int], x: int, w: int, top: int, rng: random.Random) -> None:
    """Силуэт руины: прямоугольник с зазубренной верхней кромкой."""
    h_bottom = surf.get_height()
    steps = max(2, w // 12)
    pts = [(x, h_bottom)]
    for i in range(steps + 1):
        px = x + int(i * w / steps)
        py = top + rng.randint(-12, 12)
        pts.append((px, py))
    pts.append((x + w, h_bottom))
    pygame.draw.polygon(surf, color, pts)


MENU_ILLUSTRATION_NAME = "menu_bg_illustration.png"


def _menu_art_path() -> str:
    """Путь к иллюстрации фона меню: папка menu_art рядом с кодом; в сборке PyInstaller — в _MEIPASS."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "menu_art", MENU_ILLUSTRATION_NAME)


def _generate_camp_scene():
    """Сцена лагеря: scene_ai2 на холсте 1280×720 (TS-оракул ai2_1280), рендер ~17 с — один раз в загрузке. Модуль camp — рядом с HUD."""
    import camp  # локально: camp тянет scene_ai2 и hud_text
    return camp.build_camp_scene()


def _generate_menu_background() -> pygame.Surface:
    """Фон главного меню: иллюстрация menu_art/menu_bg_illustration.png (внешний ИИ), кадр 1280×720.

    Исключение из правила детерминизма: это готовый бинарный актив, а не процедурный рендер
    (отмечено в отчёте шага 30.3). Масштаб — по высоте кадра (887 -> 720), без сглаживания
    (pygame.transform.scale, ближайший сосед); по ширине лишнее обрезается поровну слева и справа
    (1440 -> 1280). Пропорции не искажаются. Оверлей меню и персонажи рисуются поверх.
    Сцена scene_ai2 больше не используется для фона; модуль не удалён.
    """
    W, H = MENU_BG_SIZE
    src = pygame.image.load(_menu_art_path()).convert()
    sw, sh = src.get_size()
    new_w = max(W, (sw * H + sh // 2) // sh)  # округление до ближайшего целого ширины
    scaled = pygame.transform.scale(src, (new_w, H))
    x0 = (new_w - W) // 2
    bg = pygame.Surface((W, H))
    bg.blit(scaled, (-x0, 0))
    return _save_and_return(bg, "menu_background.png")


# ---------------------------------------------------------------------------
# Оформление магазина. hud.draw_shop_screen пока рисует прямоугольниками;
# эти спрайты нужны для оформления на шаге «магазин» (см. отчёт).
# ---------------------------------------------------------------------------
SHOP_FRAME_BORDER = 12  # ширина рамки для 9-slice (углы и края), px


def _generate_shop_panel() -> pygame.Surface:
    """Фон окна магазина: тайлируемая металлическая панель 256x256 (пластины 64x64, заклёпки)."""
    rng = random.Random("shop-panel")
    surf = pygame.Surface((256, 256))
    surf.fill((22, 25, 34))
    for cx in range(0, 256, 64):
        for cy in range(0, 256, 64):
            pygame.draw.rect(surf, (28, 32, 42), (cx + 2, cy + 2, 60, 60))
            pygame.draw.line(surf, (42, 47, 60), (cx + 2, cy + 2), (cx + 61, cy + 2))     # фаска сверху
            pygame.draw.line(surf, (42, 47, 60), (cx + 2, cy + 2), (cx + 2, cy + 61))     # фаска слева
            pygame.draw.line(surf, (16, 18, 24), (cx + 2, cy + 61), (cx + 61, cy + 61))   # тень снизу
            pygame.draw.line(surf, (16, 18, 24), (cx + 61, cy + 2), (cx + 61, cy + 61))   # тень справа
            for rx, ry in ((cx + 7, cy + 7), (cx + 56, cy + 7), (cx + 7, cy + 56), (cx + 56, cy + 56)):
                pygame.draw.circle(surf, (56, 62, 78), (rx, ry), 2)
                surf.set_at((rx - 1, ry - 1), (96, 104, 122))
    for _ in range(260):                                     # зернистость
        surf.set_at((rng.randint(0, 255), rng.randint(0, 255)), rng.choice(((18, 20, 27), (36, 41, 54))))
    return _save_and_return(surf, "shop_panel.png")


def _generate_shop_frame() -> pygame.Surface:
    """
    Рамка карточки магазина 96x96 для 9-slice: рамка шириной SHOP_FRAME_BORDER (12 px),
    центр прозрачный. Металлическая фаска, золотая внутренняя линия.
    """
    size = 96
    b = SHOP_FRAME_BORDER
    surf = _make_surface((size, size))
    pygame.draw.rect(surf, OUTLINE_COLOR, (0, 0, size, size), border_radius=6)
    pygame.draw.rect(surf, (74, 82, 100), (2, 2, size - 4, size - 4), border_radius=5)
    pygame.draw.line(surf, (128, 138, 158), (4, 3), (size - 5, 3))                    # свет сверху
    pygame.draw.line(surf, (128, 138, 158), (3, 4), (3, size - 5))                    # свет слева
    pygame.draw.line(surf, (40, 46, 60), (4, size - 4), (size - 5, size - 4))         # тень снизу
    pygame.draw.line(surf, (40, 46, 60), (size - 4, 4), (size - 4, size - 5))         # тень справа
    pygame.draw.rect(surf, (206, 164, 72), (b - 4, b - 4, size - 2 * (b - 4), size - 2 * (b - 4)), 1, border_radius=2)
    surf.fill((0, 0, 0, 0), (b, b, size - 2 * b, size - 2 * b))                       # прозрачный центр
    return _save_and_return(surf, "shop_frame.png")


_ALL_ASSETS: Optional[Dict[str, object]] = None  # результат генерации на процесс (шаг 29б)


def generate_all_assets() -> Dict[str, object]:
    """Генерирует все спрайты, сохраняет их в assets/ и возвращает словарь.

    Генерация детерминирована и занимает ~0.7 с. Результат кешируется на процесс (шаг 29б): каждый
    вызов возвращает копию поверхностей с теми же пикселями, так что объекты между экземплярами Game
    не разделяются. Игра создаёт один Game на процесс, поэтому для игрока разницы нет; тесты (сотни
    вызовов Game()) перестают платить за генерацию каждый раз.
    """
    global _ALL_ASSETS
    if _ALL_ASSETS is None:
        _ALL_ASSETS = _build_all_assets()
    return _copy_tree(_ALL_ASSETS, {})


def store_built_assets(result: Dict[str, object]) -> None:
    """Окно загрузки отдаёт готовый результат пошаговой сборки: дальше generate_all_assets берёт его из кеша."""
    global _ALL_ASSETS
    _ALL_ASSETS = result


def _copy_tree(obj: object, memo: Dict[int, object]) -> object:
    """Копия дерева словарей/списков/кортежей с поверхностями; общие ссылки сохраняются через memo."""
    key = id(obj)
    if key in memo:
        return memo[key]
    if isinstance(obj, pygame.Surface):
        out: object = obj.copy()
    elif isinstance(obj, dict):
        out = {}
        memo[key] = out
        for k, v in obj.items():
            out[k] = _copy_tree(v, memo)  # type: ignore[index]
        return out
    elif isinstance(obj, list):
        out = []
        memo[key] = out
        out.extend(_copy_tree(v, memo) for v in obj)  # type: ignore[union-attr]
        return out
    elif isinstance(obj, tuple):
        out = tuple(_copy_tree(v, memo) for v in obj)
    else:
        return obj  # числа, строки и прочее неизменяемое
    memo[key] = out
    return out


class AssetBuild:
    """Пошаговая сборка ассетов (шаг 30.1, п.5): крупная группа — отдельный шаг прогресса.

    Окно загрузки вызывает run_next() между кадрами окна, поэтому прогресс отражает фактические шаги,
    а не таймер. Фолбэки записываются в notes и видны в окне (не молча): запасной шрифт, PNG-кеш не записан.
    Ошибка шага не глотается: исключение уходит наверх с именем шага (см. loading.run_loading).
    """

    def __init__(self) -> None:
        try:
            os.makedirs(ASSETS_DIR, exist_ok=True)
        except OSError:
            pass  # кеш PNG не нужен для работы: без папки файлы просто не пишутся
        self.parts: Dict[str, object] = {}
        self.notes: List[str] = []
        self._steps: List[Tuple[str, Callable[[], None]]] = self._make_steps()
        self.index = 0

    @property
    def total(self) -> int:
        return len(self._steps)

    def label(self, i: int) -> str:
        return self._steps[i][0]

    def add_step(self, label: str, fn: Callable[[], None]) -> None:
        """Дополнительный шаг окна загрузки (звуки и музыка, см. loading.default_build); только до запуска."""
        if self.index:
            raise RuntimeError("шаг можно добавить только до начала сборки")
        self._steps.append((label, fn))

    def done(self) -> bool:
        return self.index >= len(self._steps)

    def run_next(self) -> str:
        """Выполняет очередной шаг и возвращает его название. Ошибка шага — исключение с этим названием."""
        label, fn = self._steps[self.index]
        before = _CACHE_WRITE_FAILURES
        try:
            fn()
        except Exception as exc:  # имя шага — в сообщении: окно загрузки покажет, где упало
            raise AssetStepError(label, exc) from exc
        if _CACHE_WRITE_FAILURES > before:
            self.notes.append(f"PNG-кеш не записан ({_CACHE_WRITE_FAILURES - before} шт.): работаем без кеша на диске")
        self.index += 1
        return label

    def result(self) -> Dict[str, object]:
        if not self.done():
            raise RuntimeError("сборка ассетов не завершена")
        p = self.parts
        return {
            "player": p["player"],
            "player_classes": p["player_classes"],  # шаг 28 C: скины классов
            "camp_heroes": p["camp_heroes"],        # W2.10: спрайты ИИ3 для лагеря (68 px холст)
            "monsters": p["monsters"],
            "weapons": p["weapons"],
            "muzzle": p["muzzle"],
            "bullets": p["bullets"],
            "tiles": p["tiles"],
            "theme_tiles": p["theme_tiles"],
            "pickups": p["pickups"],
            "icons": p["icons"],
            "menu_background": p["menu_background"],  # 1280x720
            "camp_scene": p["camp_scene"],            # 1280x720, лагерь (шаг 30.3), холст = кадр
            "shop_panel": p["shop_panel"],            # 256x256, тайлируется
            "shop_frame": p["shop_frame"],            # 96x96, 9-slice, border=SHOP_FRAME_BORDER
        }

    def _make_steps(self) -> List[Tuple[str, Callable[[], None]]]:
        p = self.parts

        def stats() -> None:
            # Таблицы характеристик: пустая таблица — ошибка загрузки, а не пустой выбор в меню
            import shop as _shop
            import skilltree as _skill
            import upgrades as _upg
            import weapons as _wpn
            counts = {"оружие": len(_wpn.WEAPONS), "улучшения": len(_upg.UPGRADE_POOL),
                      "узлы дерева": len(_skill.SKILL_NODES), "товары магазина": len(_shop.SHOP_POOL)}
            empty = [k for k, v in counts.items() if v <= 0]
            if empty:
                raise ValueError("пустые таблицы: " + ", ".join(empty))

        def fonts() -> None:
            import typography as _typo
            if pygame.font.match_font(_typo.FACE) is None:
                self.notes.append(f"шрифт «{_typo.FACE}» не найден: запасной системный шрифт")

        def tiles() -> None:
            p["decor"] = _generate_decor()
            p["tiles"] = _generate_tiles_and_obstacles(p["decor"])
            p["theme_tiles"] = {DEFAULT_THEME: p["tiles"]}
            p["theme_tiles"].update(_generate_theme_tiles(p["decor"]))
            p["theme_tiles"].update(_generate_ash_tiles())  # шаг 30.3, ИИ1: уровни 1–5

        def player() -> None:
            p["player"] = _generate_player_sprites()  # базовые кадры: один раз, классы — перекраской
            p["player_classes"] = _generate_player_class_sprites(p["player"])
            p["camp_heroes"] = _generate_camp_heroes()  # W2.10

        def monsters() -> None:
            p["monsters"] = _generate_monster_sprites()

        def weapons() -> None:
            p["weapons"] = _generate_weapon_sprites()
            p["muzzle"] = _generate_muzzle_flashes()
            p["bullets"] = _generate_bullet_sprites()

        def icons() -> None:
            import codex_icons  # шаг 30.1, п.4: иконки Кодекса, бейджи классов, спрайты стволов
            ic = _generate_upgrade_icons()
            ic.update(_generate_evolution_icons(ic))  # шаг 30.1, п.3в
            import weapon_sheet  # ход 31, п.1: кропы авторского листа weapon_art/weapons_sheet.png
            art = weapon_sheet.load_weapon_art()
            for wid, spr in p["weapons"].items():
                a = art.get(wid)
                if a and a.get("codex") is not None:
                    ic[f"wpn:{wid}"] = weapon_sheet.times(a["codex"], weapon_sheet.CODEX_SCALE)        # карточка Кодекса (открыто), ×2
                    ic[f"wpnsil:{wid}"] = weapon_sheet.times(a["silhouette"], weapon_sheet.CODEX_SCALE)  # закрытое оружие, ×2
                    ic[f"wpnlist:{wid}"] = a["list"]                                    # строка списка, шаг 2 px
                    ic[f"wpnhud:{wid}"] = a["hud"]                                      # слот оружия в бою, шаг 1 px
                    ic[f"wpndrop:{wid}"] = a["codex"]                                   # ход 40: дроп на полу — нативный кодексный рисунок, без масштаба
                else:
                    ic[f"wpn:{wid}"] = codex_icons.make_weapon_icon(spr)  # фолбэк: листа нет
            for cid in AI3_CLASS_IDS:  # ход 30, п.2: значок = кадр класса из генератора (как в бою)
                ic[f"cls:{cid}"] = codex_icons.make_class_icon(p["player_classes"][cid]["down"][8])
            p["icons"] = ic

        def items() -> None:
            p["pickups"] = _generate_pickups()
            p["shop_panel"] = _generate_shop_panel()
            p["shop_frame"] = _generate_shop_frame()

        def menu_bg() -> None:
            p["menu_background"] = _generate_menu_background()

        def camp_scene() -> None:
            p["camp_scene"] = _generate_camp_scene()

        return [
            ("Сборка таблиц характеристик…", stats),
            ("Проверка шрифтов…", fonts),
            ("Сборка тайлов и декора…", tiles),
            ("Сборка спрайтов игрока и классов…", player),
            ("Сборка спрайтов врагов…", monsters),
            ("Сборка оружия и снарядов…", weapons),
            ("Сборка иконок Кодекса…", icons),
            ("Сборка предметов и магазина…", items),
            ("Сборка фона главного меню…", menu_bg),
            ("Сборка сцены лагеря…", camp_scene),
        ]


class AssetStepError(RuntimeError):
    """Шаг сборки ассетов упал: step — название шага для окна загрузки и лога."""

    def __init__(self, step: str, cause: BaseException) -> None:
        super().__init__(f"{step} {type(cause).__name__}: {cause}")
        self.step = step
        self.cause = cause


def assets_ready() -> bool:
    """Ассеты уже собраны в этом процессе (холодного старта нет). Окно загрузки показывается только если False."""
    return _ALL_ASSETS is not None


def _build_all_assets() -> Dict[str, object]:
    """Полная сборка без окна (тесты и служебные вызовы); см. AssetBuild для пошагового режима."""
    build = AssetBuild()
    while not build.done():
        build.run_next()
    return build.result()


@functools.lru_cache(maxsize=64)
def elite_aura_surface(color: Tuple[int, int, int], radius: int) -> pygame.Surface:
    """Аура элиты в цвете аффикса. Кэшируется по (цвет, радиус): на кадр не создаётся новых поверхностей."""
    size = radius * 2 + 10
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    for k, alpha in ((0, 34), (1, 56)):
        pygame.draw.circle(surf, (*color, alpha), (c, c), radius + 4 - k * 2)
    pygame.draw.circle(surf, (*color, 230), (c, c), radius, 3)
    return surf




# Лужи (шаг 28 A): процедурная клякса с неровным контуром. Вариант формы (сид) — от 0 до PUDDLE_VARIANTS-1,
# выбирается по позиции лужи в main.py (детерминированно, без random: боевой RNG не трогаем, эталон не сдвигается).
# Кэш ограничен: тип × радиус × вариант, поверхность создаётся один раз.
PUDDLE_VARIANTS = 8
PUDDLE_EDGE_POINTS = 28   # точек контура; больше — ровнее край, дороже генерация (один раз на вариант)
PUDDLE_EDGE_JITTER = 0.28 # доля радиуса, на которую контур вдавливается по сиду (0.28 → от 72% до 100% радиуса)


def fire_puddle_surface(radius: int, variant: int = 0) -> pygame.Surface:
    """Огненная лужа от Пылающей элиты: кэш по (радиус, вариант); яркость пульсирует в main.py."""
    return _puddle_surface("fire", radius, variant)


def acid_puddle_surface(radius: int, variant: int = 0) -> pygame.Surface:
    """Кислотная лужа (Отравитель и кислотный плеватель): та же схема, что у огненной."""
    return _puddle_surface("acid", radius, variant)


def toxic_puddle_surface(radius: int, variant: int = 0) -> pygame.Surface:
    """Токсичная лужа Отравителя: тёмная болотная, отдельный вид от кислотной лужи оружия."""
    return _puddle_surface("toxic", radius, variant)


_PUDDLE_CACHE: Dict[Tuple[str, int, int], pygame.Surface] = {}


def _puddle_surface(kind: str, radius: int, variant: int = 0) -> pygame.Surface:
    variant = variant % PUDDLE_VARIANTS
    key = (kind, radius, variant)
    cached = _PUDDLE_CACHE.get(key)
    if cached is not None:
        return cached
    size = radius * 2 + 6
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    # Контур: один набор радиусов по сиду, слои — те же радиусы с небольшим сдвигом (органичнее, чем три круга)
    rng = random.Random(f"puddle-{kind}-{radius}-{variant}")  # локальный генератор: боевой RNG не трогается
    edge = [1.0 - PUDDLE_EDGE_JITTER * rng.random() for _ in range(PUDDLE_EDGE_POINTS)]
    mid = [min(1.0, max(0.5, e * (0.92 + 0.12 * rng.random()))) for e in edge]
    core = [min(1.0, max(0.3, e * (0.85 + 0.2 * rng.random()))) for e in edge]

    def blob(layer: List[float], scale: float, color: Tuple[int, int, int, int]) -> None:
        pts = []
        for i, k in enumerate(layer):
            ang = 2.0 * math.pi * i / PUDDLE_EDGE_POINTS
            r = radius * scale * k
            pts.append((c + r * math.cos(ang), c + r * math.sin(ang)))
        pygame.draw.polygon(surf, color, pts)

    if kind == "acid":
        # кислотная лужа игрока (плеватель): яркий жёлто-зелёный
        blob(edge, 1.0, (150, 210, 20, 130))
        blob(mid, 0.7, (205, 255, 40, 175))
        blob(core, 0.36, (250, 255, 170, 205))
    elif kind == "toxic":
        # токсичная лужа Отравителя: тёмная болотная, читается отдельно от кислоты
        blob(edge, 1.0, (20, 30, 18, 150))
        blob(mid, 0.7, (45, 62, 34, 185))
        blob(core, 0.36, (78, 96, 52, 200))
    else:
        blob(edge, 1.0, (210, 70, 20, 120))
        blob(mid, 0.7, (255, 140, 40, 170))
        blob(core, 0.38, (255, 225, 110, 200))
    _PUDDLE_CACHE[key] = surf
    return surf
