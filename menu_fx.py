"""Живое главное меню (шаг 29 B): герой целится в курсор и стреляет по кнопкам.

Что здесь:
- герой слева внизу, целится в курсор; по фону бродят приглушённые силуэты монстров;
- клик по кнопке = выстрел из ствола, выбранного при показе меню (случайно из открытых, menu_v2 — спрайты v2);
- повреждения кнопки — отдельные слои (дыры, копоть, оверлей); текст рисуется поверх, hitbox не меняется;
- следы по стволу (10 профилей ниже), дымок — один генератор с параметрами по стволу;
- повреждения живут только в памяти сессии: в progress.json не пишутся.

Механика боя не затрагивается: модуль работает только в главном меню.
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

import pygame

import menu_v2 as MV2  # спрайты v2 для меню (герой, призраки)

# ----------------------------------------------------------------------
# Константы (что это и откуда)
# ----------------------------------------------------------------------
MENU_ORDER: Tuple[str, ...] = ("start", "settings", "codex", "quit")  # «Дерево умений» — в лагере; ВЫХОД — последний
# Порядок кнопок для клавиатуры (стрелки): как на экране сверху вниз (hud.draw_menu)

MENU_HERO_POS: Tuple[int, int] = (230, 560)
# Место героя: левый нижний угол, вне панели управления и кнопок (макет hud.draw_menu, шаг 28 B)

MENU_HERO_SCALE = 2          # кадр героя крупнее, чем в бою: в меню он главный «персонаж» экрана
MENU_AIM_TURN = 12.0         # скорость поворота к курсору, 1/с (сглаживание)
MENU_RECOIL_PX = 6.0         # отдача героя при выстреле, px (ТЗ шага 29 B: лёгкая)
MENU_RECOIL_DECAY = 14.0     # скорость возврата отдачи, 1/с

MENU_GHOST_COUNT = 4         # силуэты-монстры на фоне меню (спрайты v2, menu_v2)
MENU_GHOST_ALPHA = 58        # прозрачность силуэтов: приглушены, не спорят с кнопками
MENU_GHOST_SCALE = 2         # масштаб силуэта

MENU_SHOT_DELAY_S = 0.5      # переход через ~0.5 с после выстрела (ТЗ)
MENU_FADE_S = 0.15           # короткий фейд перехода (ТЗ: «не длиннее»)
MENU_SOUND_VOLUME = 0.55     # громкость выстрела против музыки меню (ТЗ: приглушён, читается)

MENU_FLASH_S = 0.04          # вспышка у дула, 40 мс (ТЗ)
MENU_FLASH_R = 16            # радиус вспышки у дула, px
MENU_FRAGMENT_S = 1.2        # время жизни падающего фрагмента кнопки (ракета)
MENU_FROST_S = 2.0           # кнопка холоднее на 2 с от последнего выстрела криоствола (ТЗ); клики работают как обычно
MENU_PUFF_CAP = 120          # предел клубов дыма на экране: самые старые уходят первыми
MENU_PUFF_LIFE = (0.4, 0.6)  # время жизни клуба, с (ТЗ: 0,4–0,6 с)
MENU_SCAR_ALPHA = 92         # прозрачность следа лазера на фоне: виден, но текст читается

BUTTON_RADIUS = 8            # скругление кнопки, как в hud._draw_menu_button

# ----------------------------------------------------------------------
# Профили стволов: цвет дыма, число клубов, размер, искры (ТЗ шага 29 B, п.3–4)
# smoke: (цвет RGB, число клубов, радиус min/max, подъём/дрейф px/с)
# ----------------------------------------------------------------------
PROFILES: Dict[str, Dict[str, object]] = {
    "pistol":   {"smoke": ((150, 150, 158), 3, (3, 6), 18.0), "spark": None},
    "shotgun":  {"smoke": ((130, 130, 138), 7, (5, 9), 24.0), "spark": None},
    "smg":      {"smoke": ((140, 140, 146), 4, (3, 6), 20.0), "spark": None},
    "minigun":  {"smoke": ((120, 120, 128), 5, (4, 7), 22.0), "spark": None},
    "laser":    {"smoke": ((255, 150, 90), 3, (3, 5), 26.0), "spark": (255, 190, 120)},
    "grenade":  {"smoke": ((70, 64, 58), 9, (8, 14), 16.0), "spark": (255, 170, 80)},
    "missile":  {"smoke": ((58, 54, 54), 11, (10, 17), 14.0), "spark": (255, 150, 60)},
    "plasma":   {"smoke": ((170, 96, 235), 5, (5, 9), 22.0), "spark": (210, 120, 255)},
    "cryo":     {"smoke": ((215, 238, 255), 6, (6, 10), 12.0), "spark": (235, 250, 255)},
    "acid":     {"smoke": ((96, 210, 116), 6, (5, 9), 20.0), "spark": (150, 255, 150)},
}

# Размер и число дырок по стволу (локальные константы следа; «что и откуда»: ТЗ шага 29 B, п.3)
SMG_BURST = 4                # очередь ПП: 3–4 дырки (ТЗ), здесь верхний предел
SHOTGUN_PELLETS = 5          # дробовик: 5 дырок конусом (ТЗ)
SHOTGUN_SPREAD_PX = 14.0     # шаг между дырками конуса, px: при 9 px дырки сливались в одно пятно (замер по скриншоту)
SHOTGUN_FAN_S = 6.0          # веер (выбран в шаге 29 C по сравнению 9 / 14 / веер): шаг растёт от центра, S·(|k|+k²/2) px
SHOTGUN_HOLE_R = 3.8         # радиус дырки дробовика, px
MINIGUN_STEP_PX = 9.0        # миниган: интервал дырок по пути курсора, px
MINIGUN_CLUSTER = (6, 8)     # миниган на месте: гроздь 6–8 дырок (ТЗ)
SMG_STEP_S = 0.035           # интервал между пулями очереди, с (очередь ~0,15 с)

# Вспышка и трассер нужны только в меню; цвета взяты из вспышек в бою (sound/particles) — визуально.
FLASH_COLOR = (255, 230, 170)

# Силуэты. spitter и sprinter — спрайты v2 (menu_v2, ai_art2). zombie и tank — старые силуэты
# (решение автора: v2-пара уйдёт внешнему ИИ отдельным промтом, новых спрайтов без ритуала нет).
GHOST_TYPES: Tuple[str, ...] = ("zombie", "spitter", "tank", "sprinter")


# ----------------------------------------------------------------------
# Вспомогательная геометрия
# ----------------------------------------------------------------------
def _shotgun_offset(i: int) -> float:
    """Смещение дырки дробовика перпендикулярно траектории (px); i — номер дырки 0..SHOTGUN_PELLETS-1."""
    k = i - (SHOTGUN_PELLETS - 1) / 2.0  # 0 — центр прицела
    if SHOTGUN_FAN_S > 0.0:
        return math.copysign(SHOTGUN_FAN_S * (abs(k) + 0.5 * k * k), k) if k else 0.0
    return k * SHOTGUN_SPREAD_PX


def _ragged_circle(rng: random.Random, x: float, y: float, r: float, n: int = 14, jitter: float = 0.28) -> List[Tuple[float, float]]:
    """Круг с рваным краем: радиус по точкам случайно меняется (jitter), точки по окружности."""
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        rr = r * (1.0 + rng.uniform(-jitter, jitter))
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    return pts


def _clip_t(rect: pygame.Rect, p: Tuple[float, float], d: Tuple[float, float]) -> Optional[Tuple[float, float]]:
    """Liang–Barsky: диапазон t, при котором p + t·d внутри rect; None, если линия мимо."""
    x0, y0 = p
    dx, dy = d
    t0, t1 = -1e9, 1e9
    for pk, qk in ((-dx, x0 - rect.left), (dx, rect.right - x0), (-dy, y0 - rect.top), (dy, rect.bottom - y0)):
        if abs(pk) < 1e-9:
            if qk < 0:
                return None
        else:
            r = qk / pk
            if pk < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
    if t0 > t1:
        return None
    return t0, t1


def _lerp_color(a: Tuple[int, int, int], b: Tuple[int, int, int], k: float) -> Tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))  # type: ignore[return-value]


# ----------------------------------------------------------------------
# Слои кнопки: дыры (BLEND_RGBA_MIN по белой основе), копоть, оверлей (рамки, иней, искры)
# ----------------------------------------------------------------------
from weapons_w35 import BUILDERS as _W35_BUILDERS, GRIP as _GRIP, CENTER as _CENTER, H as _WH, rotate_vec, native_muzzle  # W2.1
_W35_WEAPONS = frozenset(_W35_BUILDERS)

class ButtonLayers:
    """Повреждения одной кнопки. Дыры — прозрачные пиксели в слое holes; сквозь них виден фон меню."""

    def __init__(self, size: Tuple[int, int]) -> None:
        self.size = size
        self.holes = pygame.Surface(size, pygame.SRCALPHA)
        self.holes.fill((255, 255, 255, 255))  # белая основа: min-смешивание её не меняет
        self.scorch = pygame.Surface(size, pygame.SRCALPHA)
        self.overlay = pygame.Surface(size, pygame.SRCALPHA)
        self.version = 0
        self.frost_t = 0.0
        self._key: Optional[tuple] = None
        self._cache: Optional[pygame.Surface] = None

    # --- операции следа (координаты локальные, от левого верхнего угла кнопки) ---
    def hole(self, rng: random.Random, x: float, y: float, r: float, rim=(40, 28, 22)) -> None:
        pygame.draw.circle(self.scorch, rim + (170,), (int(x), int(y)), int(r + 3))  # обугленный край
        pygame.draw.polygon(self.holes, (0, 0, 0, 0), _ragged_circle(rng, x, y, r))
        self.version += 1

    def soot(self, rng: random.Random, x: float, y: float, r: float, alpha: int = 110) -> None:
        for _ in range(3):
            pygame.draw.circle(self.scorch, (14, 12, 10, alpha), (int(x + rng.uniform(-r, r) * 0.4), int(y + rng.uniform(-r, r) * 0.4)), int(r * rng.uniform(0.5, 0.9)))
        self.version += 1

    def dent(self, x: float, y: float, r: float) -> None:
        for k in range(4):  # вмятина: концентрические тёмные кольца, внешние бледнее
            rr = int(r * (1.0 - k * 0.2))
            pygame.draw.circle(self.scorch, (30, 24, 20, 50 + k * 22), (int(x), int(y)), max(2, rr), 3)
        self.version += 1

    def line_cut(self, p1: Tuple[float, float], p2: Tuple[float, float], width: int) -> None:
        pygame.draw.line(self.scorch, (60, 34, 18, 210), p1, p2, width + 4)  # прожжённый край
        pygame.draw.line(self.holes, (0, 0, 0, 0), p1, p2, width)
        self.version += 1

    def wedge_cut(self, pts: Sequence[Tuple[float, float]]) -> None:
        pygame.draw.polygon(self.holes, (0, 0, 0, 0), pts)
        pygame.draw.lines(self.scorch, (40, 26, 18, 230), True, pts, 2)  # обугленная кромка
        self.version += 1

    def bite(self, rng: random.Random, x: float, y: float, r: float) -> None:
        pygame.draw.polygon(self.holes, (0, 0, 0, 0), _ragged_circle(rng, x, y, r, n=9, jitter=0.4))
        pygame.draw.circle(self.overlay, (110, 255, 130, 210), (int(x), int(y)), int(r + 1), 2)  # зелёный ободок
        self.version += 1

    def melt(self, rng: random.Random, x: float, y: float, r: float) -> None:
        pygame.draw.polygon(self.holes, (0, 0, 0, 0), _ragged_circle(rng, x, y, r, n=18, jitter=0.12))
        # стекающий край: вытянутые капли вниз
        for k in range(3):
            dx = (k - 1) * r * 0.45
            pygame.draw.ellipse(self.holes, (0, 0, 0, 0), (int(x + dx - r * 0.2), int(y), int(r * 0.4), int(r * (0.8 + 0.5 * (k % 2)))))
        pygame.draw.circle(self.overlay, (205, 110, 255, 200), (int(x), int(y)), int(r + 2), 2)  # фиолетовый ободок
        self.version += 1

    def frost(self, rng: random.Random, x: float, y: float, r: float) -> None:
        for _ in range(12):  # морозный узор: ветки от центра
            a = rng.uniform(0.0, 2.0 * math.pi)
            length = rng.uniform(r * 0.35, r)
            x1, y1 = x + math.cos(a) * length, y + math.sin(a) * length
            pygame.draw.line(self.overlay, (225, 242, 255, 150), (x, y), (x1, y1), 1)
            b = a + rng.uniform(-0.5, 0.5)
            pygame.draw.line(self.overlay, (225, 242, 255, 110), (x + math.cos(b) * length * 0.5, y + math.sin(b) * length * 0.5), (x1, y1), 1)
        self.version += 1

    def sparks(self, rng: random.Random, color: Tuple[int, int, int], x: float, y: float, spread: float, n: int) -> None:
        for _ in range(n):
            px = x + rng.uniform(-spread, spread)
            py = y + rng.uniform(-spread, spread)
            pygame.draw.circle(self.overlay, color + (220,), (int(px), int(py)), rng.choice((1, 1, 2)))
        self.version += 1

    # --- сборка картинки кнопки ---
    def compose(self, fill: Tuple[int, int, int], primary: bool) -> pygame.Surface:
        w, h = self.size
        base = pygame.Surface(self.size, pygame.SRCALPHA)
        pygame.draw.rect(base, fill + (255,), (0, 0, w, h), border_radius=BUTTON_RADIUS)
        edge = (235, 240, 250) if primary else (150, 160, 182)
        pygame.draw.rect(base, edge, (0, 0, w, h), 2, border_radius=BUTTON_RADIUS)
        base.blit(self.holes, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)  # дыры: прозрачность в слоях
        base.blit(self.scorch, (0, 0))
        base.blit(self.overlay, (0, 0))
        return base


# ----------------------------------------------------------------------
# Менеджер меню
# ----------------------------------------------------------------------
class MenuFire:
    """Герой, силуэты, следы кнопок, дымок и фрагменты. Состояние живёт в памяти сессии."""

    def __init__(self, assets: Dict[str, object], sound, screen_size: Tuple[int, int]) -> None:
        self.assets = assets
        self.sound = sound
        self.screen_w, self.screen_h = screen_size
        self.layers: Dict[str, ButtonLayers] = {}
        self.aim = 0.0
        self.recoil = 0.0
        self.flash_t = 0.0
        self.puffs: List[dict] = []
        self.fragments: List[dict] = []
        self.pending: List[Tuple[float, str, Tuple[float, float], Tuple[float, float]]] = []  # (t, key, p, d)
        self.shots = 0
        self._rects: Dict[str, pygame.Rect] = {}  # прямоугольники кнопок по ключу (запоминаются при выстреле)
        self.frost_key = None
        self.hero_weapon = "pistol"
        self._pick_rng = random.Random()  # выбор ствола при показе меню: свой генератор, глобальный random не трогаем
        self.bg_scars = pygame.Surface(screen_size, pygame.SRCALPHA)  # след лазера на фоне: до перезапуска
        self._rng = random.Random(29)
        self._ghosts = self._make_ghosts()
        self._hero_frames = self._make_hero()
        self._flash_surf = self._make_flash()

    # --- подготовка ---
    def _make_ghosts(self) -> List[dict]:
        # Конструктор Monster тянет глобальный random/np.random; состояние сохраняется и возвращается,
        # иначе боевой RNG харнесса (эталон 37/37) уходит в другую последовательность (найдено шагом 29 B).
        import numpy as np
        py_state = random.getstate()
        np_state = np.random.get_state()
        try:
            return self._make_ghosts_inner()
        finally:
            random.setstate(py_state)
            np.random.set_state(np_state)

    def _make_ghosts_inner(self) -> List[dict]:
        out = []
        try:
            from monsters import Monster
        except Exception:  # pragma: no cover
            Monster = None
        sprites = self.assets.get("monsters")
        for i in range(MENU_GHOST_COUNT):
            mt = GHOST_TYPES[i % len(GHOST_TYPES)]
            if mt in MV2.GHOST_SOURCE:
                frame = MV2.ghost_surface(mt)  # v2: spitter, sprinter
            else:
                if Monster is None or sprites is None:
                    continue
                frame = Monster(mt, 0.0, 0.0, elite=False).sprite_frame(sprites)  # старый силуэт: zombie, tank
            if frame is None:
                continue
            frame = pygame.transform.scale(frame, (frame.get_width() * MENU_GHOST_SCALE, frame.get_height() * MENU_GHOST_SCALE))
            frame.set_alpha(MENU_GHOST_ALPHA)
            out.append({
                "img": frame,
                "x": self._rng.uniform(0, self.screen_w),
                "y": self._rng.uniform(self.screen_h * 0.15, self.screen_h * 0.9),
                "vx": self._rng.choice((-1, 1)) * self._rng.uniform(14.0, 26.0),
            })
        return out

    def _make_hero(self) -> Dict[str, pygame.Surface]:
        """Герой меню: v2 Vanguard 64×64 (menu_v2). Слева — зеркало, масштаб MENU_HERO_SCALE."""
        f = MV2.hero_bare_surface()  # W2.1: без встроенной винтовки; оружие — W3.5 в точке кисти
        right = pygame.transform.scale(f, (f.get_width() * MENU_HERO_SCALE, f.get_height() * MENU_HERO_SCALE))
        left = pygame.transform.flip(right, True, False)
        return {"right": right, "left": left}

    @staticmethod
    def _make_flash() -> pygame.Surface:
        s = pygame.Surface((MENU_FLASH_R * 2, MENU_FLASH_R * 2), pygame.SRCALPHA)
        for k in range(MENU_FLASH_R, 0, -2):
            a = int(255 * (1.0 - k / MENU_FLASH_R))
            pygame.draw.circle(s, FLASH_COLOR + (a,), (MENU_FLASH_R, MENU_FLASH_R), k)
        return s

    def layers_for(self, key: str, size: Tuple[int, int]) -> ButtonLayers:
        lay = self.layers.get(key)
        if lay is None or lay.size != size:
            lay = ButtonLayers(size)
            self.layers[key] = lay
        return lay

    # --- выбор ствола ---
    def roll_weapon(self, open_ids: Sequence[str]) -> None:
        """Каждый показ меню: случайный ствол из открытых (open_ids). Пусто — пистолет.
        Оружие последней смерти не используется: выбор не зависит от забегов и сохранения."""
        ids = [w for w in open_ids if w in PROFILES]
        self.hero_weapon = self._pick_rng.choice(ids) if ids else "pistol"

    # --- выстрел ---
    def hero_pos(self) -> Tuple[float, float]:
        return (MENU_HERO_POS[0], MENU_HERO_POS[1])

    def fire(self, key: str, rect: pygame.Rect, point: Tuple[int, int]) -> None:
        """Выстрел по кнопке key в точке point (экран). Звук, отдача, вспышка, след; переход — в main."""
        wid = self.hero_weapon
        prof = PROFILES.get(wid, PROFILES["pistol"])
        self._rects[key] = rect
        hx, hy = self.hero_pos()
        px, py = float(point[0]), float(point[1])
        dx, dy = px - hx, py - hy
        dist = math.hypot(dx, dy) or 1.0
        d = (dx / dist, dy / dist)
        self.aim = math.atan2(d[1], d[0])
        self.recoil = MENU_RECOIL_PX
        self.flash_t = MENU_FLASH_S
        self.shots += 1
        self._rng = random.Random(29 * 1009 + self.shots * 7919 + sum(map(ord, wid)))
        self.sound.play_fx(f"shoot_{wid}", MENU_SOUND_VOLUME)
        if wid == "acid":
            self.sound.play_fx("hiss", MENU_SOUND_VOLUME)  # шипение кислоты (ТЗ: шипящий звук)
        # дым у точки попадания
        self._puff_burst(px, py, prof)
        # след: локально по кнопке
        lay = self.layers_for(key, rect.size)
        lp = (px - rect.left, py - rect.top)
        self._mark(wid, key, rect, lay, lp, (px, py), d)

    def _mark(self, wid: str, key: str, rect: pygame.Rect, lay: ButtonLayers, lp, p, d) -> None:
        rng = self._rng
        x, y = lp
        if wid == "pistol":
            lay.hole(rng, x, y, rng.uniform(5.0, 6.5))
        elif wid == "shotgun":
            nx, ny = -d[1], d[0]
            for i in range(SHOTGUN_PELLETS):
                off = _shotgun_offset(i)
                lay.hole(rng, x + nx * off + rng.uniform(-2, 2), y + ny * off + rng.uniform(-2, 2), SHOTGUN_HOLE_R)
        elif wid == "smg":
            for i in range(SMG_BURST):
                t = i * SMG_STEP_S
                px, py = x + rng.uniform(-7, 7), y + rng.uniform(-5, 5)
                self.pending.append((t, key, (px + rect.left, py + rect.top), d, "smg", px, py))
        elif wid == "minigun":
            clip = _clip_t(rect, p, d)
            if clip is not None:
                t0 = clip[0]
                ex, ey = p[0] + d[0] * t0 - rect.left, p[1] + d[1] * t0 - rect.top
                length = math.hypot(x - ex, y - ey)
                steps = max(1, int(length / MINIGUN_STEP_PX))
                for i in range(steps + 1):
                    k = i / steps
                    lay.hole(rng, ex + (x - ex) * k, ey + (y - ey) * k, 3.2)
            for _ in range(rng.randint(*MINIGUN_CLUSTER)):
                lay.hole(rng, x + rng.uniform(-10, 10), y + rng.uniform(-8, 8), 3.4)
        elif wid == "laser":
            clip = _clip_t(rect, p, d)
            if clip is not None:
                t0, t1 = clip
                a = (p[0] + d[0] * t0 - rect.left, p[1] + d[1] * t0 - rect.top)
                b = (p[0] + d[0] * t1 - rect.left, p[1] + d[1] * t1 - rect.top)
                lay.line_cut(a, b, 5)
                # след на фоне меню: тонкая прожжённая линия через весь экран (без перезапуска не исчезает)
                s0 = (p[0] + d[0] * -2000, p[1] + d[1] * -2000)
                s1 = (p[0] + d[0] * 2000, p[1] + d[1] * 2000)
                pygame.draw.line(self.bg_scars, (255, 120, 60, MENU_SCAR_ALPHA), s0, s1, 2)
                pygame.draw.line(self.bg_scars, (40, 20, 14, MENU_SCAR_ALPHA // 2), s0, s1, 5)
        elif wid == "grenade":
            lay.dent(x, y, 26)
            lay.soot(rng, x, y, 24)
            lay.hole(rng, x, y, 12.0)
            for _ in range(3):
                lay.soot(rng, x + rng.uniform(-18, 18), y + rng.uniform(-10, 10), 9, 90)
        elif wid == "missile":
            self._missile(key, rect, lay, lp, d)
        elif wid == "plasma":
            lay.melt(rng, x, y, 10.0)
            lay.sparks(rng, (210, 120, 255), x, y, 16, 10)
        elif wid == "cryo":
            lay.frost(rng, x, y, 60.0)
            lay.frost_t = MENU_FROST_S
            self.frost_key = key
            lay.sparks(rng, (235, 250, 255), x, y, 36, 14)  # снежная пыльца
        elif wid == "acid":
            # разъеденные кромки: укусы у ближайшего края и по всему контуру
            edge_pts = [
                (rng.uniform(4, rect.w - 4), 4.0), (rng.uniform(4, rect.w - 4), rect.h - 4.0),
                (4.0, rng.uniform(4, rect.h - 4)), (rect.w - 4.0, rng.uniform(4, rect.h - 4)),
            ]
            edge_pts.sort(key=lambda q: math.hypot(q[0] - x, q[1] - y))
            for ex, ey in edge_pts[:3]:
                lay.bite(rng, ex, ey, rng.uniform(4.0, 6.0))
            lay.bite(rng, x, y, 6.0)
        self._puff_burst(p[0], p[1], PROFILES[wid], light=True)

    def _missile(self, key: str, rect: pygame.Rect, lay: ButtonLayers, lp, d) -> None:
        """Ракета: отломанный неровный клин кнопки; фрагмент падает с вращением и исчезает."""
        rng = self._rng
        x, y = lp
        nx, ny = -d[1], d[0]
        reach = 48.0
        pts = [
            (x - d[0] * 8 + nx * 16, y - d[1] * 8 + ny * 16),
            (x + d[0] * reach + nx * (22 + rng.uniform(-4, 4)), y + d[1] * reach + ny * (22 + rng.uniform(-4, 4))),
            (x + d[0] * (reach + 8) + rng.uniform(-3, 3), y + d[1] * (reach + 8) + rng.uniform(-3, 3)),
            (x + d[0] * reach - nx * (22 + rng.uniform(-4, 4)), y + d[1] * reach - ny * (22 + rng.uniform(-4, 4))),
            (x - d[0] * 8 - nx * 16, y - d[1] * 8 - ny * 16),
        ]
        # фрагмент: кусок текущей картинки кнопки внутри клина
        base = lay._cache
        if base is not None:
            frag = base.copy()
            mask = pygame.Surface(lay.size, pygame.SRCALPHA)
            pygame.draw.polygon(mask, (255, 255, 255, 255), pts)
            frag.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            xs = [q[0] for q in pts]
            ys = [q[1] for q in pts]
            box = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 2, int(max(ys) - min(ys)) + 2)
            box = box.clip(pygame.Rect(0, 0, lay.size[0], lay.size[1]))  # пересечение с кнопкой
            piece = frag.subsurface(box).copy() if box.w > 0 and box.h > 0 else None
            if piece is not None:
                self.fragments.append({
                    "img": piece, "x": rect.left + box.centerx, "y": rect.top + box.centery,
                    "vy": 0.0, "vx": rng.uniform(-30, 30), "rot": 0.0, "spin": rng.choice((-1, 1)) * rng.uniform(180, 300),
                    "t": 0.0,
                })
        lay.wedge_cut(pts)
        lay.soot(rng, x + d[0] * reach * 0.6, y + d[1] * reach * 0.6, 14, 120)
        self._puff_burst(rect.left + x, rect.top + y, PROFILES["missile"])

    def _puff_burst(self, x: float, y: float, prof: dict, light: bool = False) -> None:
        smoke = prof.get("smoke")
        if not smoke:
            return
        color, count, (rmin, rmax), rise = smoke
        n = max(1, count // 2) if light else count
        for _ in range(n):
            life = self._rng.uniform(*MENU_PUFF_LIFE)
            self.puffs.append({
                "x": x + self._rng.uniform(-6, 6), "y": y + self._rng.uniform(-4, 4),
                "vx": self._rng.uniform(-12, 12), "vy": -rise * self._rng.uniform(0.6, 1.2),
                "r0": rmin * self._rng.uniform(0.7, 1.0), "r1": rmax * self._rng.uniform(0.9, 1.3),
                "age": 0.0, "life": life, "color": color,
            })
        while len(self.puffs) > MENU_PUFF_CAP:
            self.puffs.pop(0)

    # --- обновление ---
    def update(self, dt: float, mouse_pos: Tuple[int, int]) -> None:
        # прицел: плавно к курсору
        hx, hy = self.hero_pos()
        target = math.atan2(mouse_pos[1] - hy, mouse_pos[0] - hx)
        diff = (target - self.aim + math.pi) % (2 * math.pi) - math.pi
        self.aim += diff * min(1.0, dt * MENU_AIM_TURN)
        self.recoil = max(0.0, self.recoil - self.recoil * min(1.0, dt * MENU_RECOIL_DECAY) - dt * 2.0)
        self.flash_t = max(0.0, self.flash_t - dt)
        # очередь ПП: пули по таймеру
        if self.pending:
            rest = []
            for item in self.pending:
                t, key, pt, d, tag, px, py = item
                t -= dt
                if t <= 0.0:
                    rect = self._rect_of(key)
                    if rect is not None:
                        lay = self.layers_for(key, rect.size)
                        lay.hole(self._rng, px, py, 3.6)
                else:
                    rest.append((t, key, pt, d, tag, px, py))
            self.pending = rest
        # дым
        for p in self.puffs:
            p["age"] += dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
        self.puffs = [p for p in self.puffs if p["age"] < p["life"]]
        # фрагменты: падение с вращением, исчезновение
        for f in self.fragments:
            f["t"] += dt
            f["vy"] += 900.0 * dt
            f["y"] += f["vy"] * dt
            f["x"] += f["vx"] * dt
            f["rot"] += f["spin"] * dt
        self.fragments = [f for f in self.fragments if f["t"] < MENU_FRAGMENT_S]
        # иней и холод
        for lay in self.layers.values():
            if lay.frost_t > 0.0:
                lay.frost_t = max(0.0, lay.frost_t - dt)
                if lay.frost_t == 0.0:
                    lay.version += 1
        # силуэты
        for g in self._ghosts:
            g["x"] += g["vx"] * dt
            if g["x"] < -80:
                g["x"] = self.screen_w + 60
            elif g["x"] > self.screen_w + 80:
                g["x"] = -60

    def reset_frost(self) -> None:
        """Меню закрывается (переход): подмерзание снимается, чтобы при возврате кнопки были обычными."""
        for lay in self.layers.values():
            if lay.frost_t > 0.0:
                lay.frost_t = 0.0
                lay.version += 1
        self.frost_key = None

    def _rect_of(self, key: str) -> Optional[pygame.Rect]:
        return self._rects.get(key)

    # --- отрисовка ---
    def draw_under(self, surf: pygame.Surface) -> None:
        """Силуэты и след лазера на фоне: вызывается после затемнения фона, до заголовка и кнопок."""
        for g in self._ghosts:
            img = g["img"]
            surf.blit(img, img.get_rect(center=(int(g["x"]), int(g["y"]))))
        surf.blit(self.bg_scars, (0, 0))

    def draw_button(self, surf: pygame.Surface, key: str, rect: pygame.Rect, label: str, font,
                    hovered: bool, primary: bool, base_color: Tuple[int, int, int],
                    focused: bool, accent: Tuple[int, int, int], text_color: Tuple[int, int, int]) -> None:
        """Кнопка: слои повреждений композитятся, пересборка только при изменении; текст — поверх."""
        lay = self.layers_for(key, rect.size)
        frost = lay.frost_t > 0.0
        fill = tuple(min(255, c + 24) for c in base_color) if hovered else base_color
        if frost:
            fill = _lerp_color(fill, (80, 150, 225), 0.8)  # холод: голубоватая кнопка (0.55 давало сиреневый, замер)
        k = (fill, lay.version, int(lay.frost_t * 10), primary)
        if lay._key != k or lay._cache is None:
            lay._cache = lay.compose(fill, primary)
            lay._key = k
        surf.blit(lay._cache, rect.topleft)
        if hovered:
            pygame.draw.rect(surf, accent, rect, 3, border_radius=BUTTON_RADIUS)
            pygame.draw.rect(surf, accent, (rect.x + 6, rect.y + 9, 5, rect.h - 18), border_radius=2)
        elif focused:
            pygame.draw.rect(surf, accent, rect, 2, border_radius=BUTTON_RADIUS)
        shift = 8 if hovered else 0
        shadow = font.render(label, True, (0, 0, 0))
        txt = font.render(label, True, text_color)
        cx = rect.centerx - txt.get_width() // 2 + shift
        cy = rect.centery - txt.get_height() // 2
        surf.blit(shadow, (cx + 1, cy + 1))  # тень: надпись читается и поверх дыр
        surf.blit(txt, (cx, cy))

    def _draw_w35_in_hand(self, surf: pygame.Surface, wspr: pygame.Surface, cx: float, cy: float,
                          side: str, ca: float, sa: float) -> None:
        """W2.1: оружие W3.5 — якорь рукояти в точке кисти героя меню; поворот, зеркало и масштаб — как в бою;
        масштаб = масштаб модели (MENU_HERO_SCALE). Вспышка — у кончика ствола."""
        S = MENU_HERO_SCALE
        hdx = (MV2.HAND_GRIP[0] + 0.5 - 32) * S
        hdy = (MV2.HAND_GRIP[1] + 0.5 - 32) * S
        if side == "left":
            hdx = -hdx
        hx, hy = cx + hdx, cy + hdy
        deg = math.degrees(math.atan2(sa, ca))
        flipped = abs(deg) > 90
        src = pygame.transform.flip(wspr, False, True) if flipped else wspr
        rot = pygame.transform.rotate(src, -deg)
        gy = (_GRIP[1] if not flipped else (_WH - 1 - _GRIP[1]))
        mx_native, my_native = native_muzzle(wspr)
        if flipped:
            my_native = _WH - 1 - my_native
        gv = rotate_vec(_GRIP[0] - _CENTER[0], gy - _CENTER[1], deg)
        tv = rotate_vec(mx_native - _CENTER[0], my_native - _CENTER[1], deg)
        big = pygame.transform.scale(rot, (int(rot.get_width() * S), int(rot.get_height() * S)))
        ccx = hx - gv[0] * S
        ccy = hy - gv[1] * S
        surf.blit(big, big.get_rect(center=(int(round(ccx)), int(round(ccy)))))
        if self.flash_t > 0.0:
            tipx = hx + (tv[0] - gv[0]) * S
            tipy = hy + (tv[1] - gv[1]) * S
            surf.blit(self._flash_surf, (int(tipx) - MENU_FLASH_R, int(tipy) - MENU_FLASH_R), special_flags=pygame.BLEND_ADD)

    def draw_over(self, surf: pygame.Surface) -> None:
        """Герой, вспышка у дула, дым, падающие фрагменты — поверх кнопок."""
        hx, hy = self.hero_pos()
        ca, sa = math.cos(self.aim), math.sin(self.aim)
        ox, oy = -ca * self.recoil, -sa * self.recoil  # отдача назад от цели
        cx, cy = hx + ox, hy + oy
        side = "right" if ca >= 0 else "left"
        frame = self._hero_frames.get(side) or self._hero_frames.get("right")
        if frame is not None:
            surf.blit(frame, frame.get_rect(center=(int(cx), int(cy))))
        wspr = self.assets.get("weapons", {}).get(self.hero_weapon)
        if wspr is not None and self.hero_weapon in _W35_WEAPONS:
            self._draw_w35_in_hand(surf, wspr, cx, cy, side, ca, sa)
        elif wspr is not None:
            big = pygame.transform.scale(wspr, (int(wspr.get_width() * 1.6), int(wspr.get_height() * 1.6)))
            if side == "left":
                big = pygame.transform.flip(big, False, True)
            rot = pygame.transform.rotate(big, -math.degrees(self.aim) if side == "right" else -math.degrees(self.aim) + 180)
            gx, gy = cx + ca * 24, cy + sa * 24
            surf.blit(rot, rot.get_rect(center=(int(gx), int(gy))))
            if self.flash_t > 0.0:
                fx, fy = gx + ca * 14, gy + sa * 14
                surf.blit(self._flash_surf, (int(fx) - MENU_FLASH_R, int(fy) - MENU_FLASH_R), special_flags=pygame.BLEND_ADD)
        for p in self.puffs:
            k = p["age"] / p["life"]
            r = int(p["r0"] + (p["r1"] - p["r0"]) * k)
            a = int(110 * (1.0 - k))
            if r < 1 or a < 3:
                continue
            s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, tuple(p["color"]) + (a,), (r, r), r)
            surf.blit(s, (int(p["x"]) - r, int(p["y"]) - r))
        for f in self.fragments:
            img = f["img"]
            rot = pygame.transform.rotate(img, f["rot"])
            rot.set_alpha(int(255 * max(0.0, 1.0 - f["t"] / MENU_FRAGMENT_S)))
            surf.blit(rot, rot.get_rect(center=(int(f["x"]), int(f["y"]))))
