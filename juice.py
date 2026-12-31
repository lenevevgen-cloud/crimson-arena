"""Сок боя (шаг 29 A): флэш и искры попадания, дуга щита, тряска (trauma), hitstop, декали в пол,
вспышки, виньетка, фоновые объекты по биому. Все константы — что это и откуда (ТЗ шага 29 A).

Эффекты только визуальные. Единственное влияние на симуляцию — hitstop через мировой time_scale;
харнесс и эталон (tests/test_damage_regression.py) выключают его флагом VISUAL_JUICE = False (time_scale = 1.0).
Случайность — только локальные random.Random: глобальный random и np.random не трогаются (эталон 37/37)."""
from __future__ import annotations

import math
import random
from functools import lru_cache
from typing import Callable, Dict, List, Tuple

import pygame

# «visual juice off»: харнесс и эталон ставят False, тогда hitstop не замораживает мир (time_scale = 1.0)
VISUAL_JUICE = True

# Флэш попадания, с (ТЗ 0,06–0,09 с). Обычный удар 0,075; продление от повторных попаданий ограничено капом
HIT_FLASH_S = 0.075
HIT_FLASH_CAP_S = 0.09

# Направленные искры на попадание (ТЗ: 3–6 штук, жизнь 0,10–0,25 с, пул 300–600 без аллокаций в кадре)
SPARK_MIN = 3
SPARK_MAX = 6
SPARK_LIFE = (0.10, 0.25)
SPARK_SPEED = (160.0, 340.0)   # px/с; скорость разлёта искр, подобрана по глазу на скриншотах шага 29 A
SPARK_POOL = 480               # размер пула (ТЗ 300–600); при переполнении перезаписывается самая старая
SPARK_SPREAD = 0.55            # разброс направления искр, рад (≈ ±31°)
SHIELD_ARC_S = 0.12            # дуга заблокированного щитом удара: время жизни, с
SHIELD_ARC_R = 22              # радиус дуги у щитоносца, px
SHIELD_ARC_HALF = 0.9          # половина угла дуги, рад

# Тряска (trauma): trauma 0..1, распад TRAUMA_DECAY в секунду, смещение trauma² × TRAUMA_MAX_PX
TRAUMA_DECAY = 1.6             # 1/с (ТЗ ~1,6/с)
TRAUMA_MAX_PX = 14.0           # px при trauma = 1 (ТЗ ~14 px)
TRAUMA_FULL_INTENSITY = 12.0   # сила тряски из старых вызовов add_shake, при которой добавляется TRAUMA_GAIN
TRAUMA_GAIN = 0.6              # добавка trauma на «полный» удар (остальное — пропорционально силе)

# Hitstop через мировой time_scale (ТЗ: 25 мс обычное, 50 мс элитка, 90 мс босс, не чаще раза в 120 мс)
HITSTOP_S = {"normal": 0.025, "elite": 0.050, "boss": 0.090}
HITSTOP_COOLDOWN_S = 0.120

# Декали и вспышки
FLASH_BLEND_S = 0.040          # вспышка BLEND_ADD ~40 мс (ТЗ)
TRACER_LEN = 14.0              # длина трассера-линии, px (скорость пули × 1/60 ≈ 5–6 px на кадр; линия короче)

# Виньетка при HP < 30% (ТЗ): красная пульсация
VIGNETTE_HP = 0.30
VIGNETTE_PULSE_HZ = 1.2        # частота пульсации, Гц (спокойный ритм, не мигает)
VIGNETTE_MAX_ALPHA = 150       # максимальная прозрачность красной виньетки (0..255)
VIGNETTE_COLOR = (200, 22, 28) # цвет краёв при низком HP: приглушённый красный, как у вспышки урона (шаг 29 A)

# Фоновые объекты по биому (ТЗ 20–30 штук на уровень)
AMBIENT_COUNT = 24
AMBIENT_REF_AREA = 1280 * 720  # ход 39: плотность AMBIENT_COUNT — на кадр 1280×720


def ambient_count(width: int, height: int) -> int:
    """Число точек фона по площади мира (ход 39): на 1280×720 — AMBIENT_COUNT, на 2560×1440 — ×4."""
    return max(1, round(AMBIENT_COUNT * width * height / AMBIENT_REF_AREA))


# ---------------------------------------------------------------------------
# Тряска
# ---------------------------------------------------------------------------
class Trauma:
    """Тряска мира: trauma 0..1. Смещение — trauma² × TRAUMA_MAX_PX, случайное направление.
    Применяется только к миру; HUD рисуется без смещения (main.draw)."""

    def __init__(self, seed: int = 0x7A) -> None:
        self.t = 0.0
        self.enabled = True          # настройка «выключить тряску» (progress.json, поле screen_shake)
        self._rng = random.Random(seed)

    def reset(self) -> None:
        self.t = 0.0

    def add_intensity(self, intensity: float) -> None:
        """Старые вызовы add_shake(сила, длительность): сила переводится в trauma, длительность не нужна."""
        if intensity <= 0.0:
            return
        self.t = min(1.0, self.t + min(1.0, intensity / TRAUMA_FULL_INTENSITY) * TRAUMA_GAIN)

    def update(self, dt: float) -> None:
        if self.t > 0.0:
            self.t = max(0.0, self.t - TRAUMA_DECAY * dt)

    def offset(self) -> Tuple[int, int]:
        if not self.enabled or self.t <= 0.0:
            return 0, 0
        amp = TRAUMA_MAX_PX * self.t * self.t
        return round(self._rng.uniform(-amp, amp)), round(self._rng.uniform(-amp, amp))


# ---------------------------------------------------------------------------
# Hitstop
# ---------------------------------------------------------------------------
class Hitstop:
    """Замирание мира на несколько мс. Таймер идёт в реальном времени; world_scale() — множитель dt мира."""

    def __init__(self) -> None:
        self.left = 0.0
        self.cool = 0.0

    def reset(self) -> None:
        self.left = 0.0
        self.cool = 0.0

    def request(self, kind: str) -> bool:
        """Запускает замирание kind ('normal'|'elite'|'boss'). False — отклонено (кулдаун или флаг выключен)."""
        if not VISUAL_JUICE or self.cool > 0.0:
            return False
        self.left = max(self.left, HITSTOP_S.get(kind, HITSTOP_S["normal"]))
        self.cool = HITSTOP_COOLDOWN_S
        return True

    def update(self, real_dt: float) -> None:
        self.left = max(0.0, self.left - real_dt)
        self.cool = max(0.0, self.cool - real_dt)

    def world_scale(self) -> float:
        return 0.0 if (VISUAL_JUICE and self.left > 0.0) else 1.0


# ---------------------------------------------------------------------------
# Пул искр и дуг (без аллокаций в кадре: массивы фиксированного размера, кольцевой перезапуск)
# ---------------------------------------------------------------------------
class SparkPool:
    def __init__(self, size: int = SPARK_POOL, seed: int = 0x5A9) -> None:
        self.n = size
        self.cursor = 0
        # элемент: [x, y, vx, vy, life, max_life, color]
        self.items: List[list] = [[0.0, 0.0, 0.0, 0.0, 0.0, 1.0, (255, 255, 255)] for _ in range(size)]
        self._rng = random.Random(seed)

    def clear(self) -> None:
        for it in self.items:
            it[4] = 0.0

    def emit(self, x: float, y: float, angle: float, color: Tuple[int, int, int]) -> None:
        count = self._rng.randint(SPARK_MIN, SPARK_MAX)
        for _ in range(count):
            it = self.items[self.cursor]
            self.cursor = (self.cursor + 1) % self.n
            a = angle + self._rng.uniform(-SPARK_SPREAD, SPARK_SPREAD)
            sp = self._rng.uniform(*SPARK_SPEED)
            life = self._rng.uniform(*SPARK_LIFE)
            it[0], it[1] = x, y
            it[2], it[3] = math.cos(a) * sp, math.sin(a) * sp
            it[4], it[5] = life, life
            it[6] = color

    def update(self, dt: float) -> None:
        for it in self.items:
            if it[4] > 0.0:
                it[4] -= dt
                it[0] += it[2] * dt
                it[1] += it[3] * dt
                it[2] *= max(0.0, 1.0 - 6.0 * dt)
                it[3] *= max(0.0, 1.0 - 6.0 * dt)

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
        for it in self.items:
            if it[4] <= 0.0:
                continue
            ratio = it[4] / it[5]
            x, y = it[0] - cam_x, it[1] - cam_y
            pygame.draw.line(surf, it[6], (x, y), (x - it[2] * 0.03, y - it[3] * 0.03), 2 if ratio > 0.5 else 1)


class ArcPool:
    """Дуги заблокированного щитом удара: короткие, на стороне щита."""

    def __init__(self, size: int = 16) -> None:
        self.items: List[list] = []   # [x, y, angle, life]
        self.size = size

    def clear(self) -> None:
        self.items.clear()

    def emit(self, x: float, y: float, angle: float) -> None:
        if len(self.items) >= self.size:
            self.items.pop(0)
        self.items.append([x, y, angle, SHIELD_ARC_S])

    def update(self, dt: float) -> None:
        for it in self.items:
            it[3] -= dt
        self.items = [it for it in self.items if it[3] > 0.0]

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
        for x, y, ang, life in self.items:
            ratio = max(0.0, life / SHIELD_ARC_S)
            rect = pygame.Rect(0, 0, SHIELD_ARC_R * 2, SHIELD_ARC_R * 2)
            rect.center = (int(x - cam_x), int(y - cam_y))
            col = (int(170 + 85 * ratio), int(215 + 40 * ratio), 255)
            pygame.draw.arc(surf, col, rect, ang - SHIELD_ARC_HALF, ang + SHIELD_ARC_HALF, 3)


# ---------------------------------------------------------------------------
# Кэшированные спрайты: радиальные градиенты, декали, вспышки, виньетки
# ---------------------------------------------------------------------------
@lru_cache(maxsize=256)
def radial_blob(radius: int, color: Tuple[int, int, int], alpha: int) -> pygame.Surface:
    """Радиальный градиент: центр непрозрачнее края. Кэшируется по (радиус, цвет, альфа)."""
    r = max(1, int(radius))
    surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
    steps = max(2, min(r, 10))
    for i in range(steps, 0, -1):
        k = i / steps
        pygame.draw.circle(surf, (*color, int(alpha * (1.0 - k * 0.6))), (r, r), max(1, int(r * k)))
    return surf


@lru_cache(maxsize=128)
def decal_sprite(kind: str, radius: int) -> pygame.Surface:
    """Декаль для штампа в пол: 'blood' — тёмное пятно; 'acid' — разъедание с зелёным ободком;
    'crater' — воронка: тёмный центр и копоть по краю. Кэшируется."""
    r = max(3, int(radius))
    size = r * 2 + 4
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = (size // 2, size // 2)
    if kind == "acid":
        surf.blit(radial_blob(r, (70, 150, 40), 170), (2, 2))
        pygame.draw.circle(surf, (120, 230, 70, 200), c, r, 2)
    elif kind == "crater":
        surf.blit(radial_blob(r, (18, 16, 16), 210), (2, 2))
        pygame.draw.circle(surf, (60, 52, 46, 170), c, r, 3)
    else:
        surf.blit(radial_blob(r, (120, 14, 18), 200), (2, 2))
    return surf


def stamp_decal(floor: pygame.Surface, x: float, y: float, radius: float, kind: str) -> None:
    """Штампует декаль в пререндеренный пол уровня (шаг 29 A: декали не рисуются каждый кадр)."""
    spr = decal_sprite(kind, int(radius))
    floor.blit(spr, (int(x) - spr.get_width() // 2, int(y) - spr.get_height() // 2))


@lru_cache(maxsize=64)
def flash_sprite(radius: int, color: Tuple[int, int, int]) -> pygame.Surface:
    """Вспышка для BLEND_ADD (взрыв): кэш по радиусу и цвету."""
    return radial_blob(max(2, int(radius)), color, 255)


_VIGNETTE_CACHE: Dict[Tuple[int, int, Tuple[int, int, int]], pygame.Surface] = {}


# Высота полёта (шаг 30 Z): z — высота тела над землёй, пиксели. Тень — эллипс на (x, y), не двигается с z.
FLY_Z_DEFAULT = 42.0          # высота полёта по умолчанию, из ТЗ шага 30 (Веспа: z ~ 42)
SHADOW_ALPHA = 95             # прозрачность тени летящего существа (0..255): читается на тёмном полу
SHADOW_ASPECT = 0.55          # отношение высоты тени к ширине (эллипс, сплюснутый)


@lru_cache(maxsize=32)
def shadow_sprite(rx: int) -> pygame.Surface:
    """Тень летящего: эллипс rx × rx·SHADOW_ASPECT; кэш по радиусу (шаг 30 Z)."""
    rx = max(3, int(rx))
    ry = max(2, int(rx * SHADOW_ASPECT))
    surf = pygame.Surface((rx * 2 + 2, ry * 2 + 2), pygame.SRCALPHA)
    pygame.draw.ellipse(surf, (0, 0, 0, SHADOW_ALPHA), (1, 1, rx * 2, ry * 2))
    return surf


# Контуры смертей прошлых забегов (шаг 29 F; шаг 30.3, 3e): пунктирный круг — ориентир места, не хитбокс.
# Тон — из ядра ui2 (P07 на всех полах после ИИ1, шаг 30.3; P00 — прежний вариант lab/wasteland, снят), α — из замера reports/step30.3/ai1_int/recheck_3e.py:
# старт 120/255, шаг 0.05, потолок 0.75; стандарт контуров 2:1 композитно, маркер смерти ≥3:1 (двухуровневое правило, решение автора).
# Оранжевый и cyan сюда не входят.
DEATH_CONTOUR_R = 30          # радиус контура, px (≈ ширина монстра на экране), без изменений
DEATH_CONTOUR_ARCS = 16       # дуг в пунктире (3e: было 8), геометрия дуги та же: 0.6 слота
DEATH_CONTOUR_STYLE: Dict[str, Tuple[Tuple[int, int, int], int]] = {
    # тема: (цвет ядра, α 0..255)
    "default": ((242, 246, 255), 120),    # P07, тёмный пол
    "crypt": ((242, 246, 255), 120),      # P07, тёмный пол
    "dock": ((242, 246, 255), 120),       # P07, тёмный пол
    "throne": ((242, 246, 255), 120),     # P07, тёмный пол
    "lab": ((242, 246, 255), 120),        # P07, пол ИИ1 (шаг 30.3): 2.70 ≤ E2 3.84; решение автора (вариант B)
    "wasteland": ((242, 246, 255), 120),  # P07, пол ИИ1 (шаг 30.3): 3.23 ≤ E2 5.19; решение автора (вариант B)
}
# Маркер текущей смерти (3e, вариант E2): заливка mix(orangeLight,P06,0.35), обводка 1 px P01.
DEATH_MARKER_FILL = (235, 186, 146)
DEATH_MARKER_OUTLINE = (28, 31, 46)   # P01 #1c1f2e
DEATH_MARKER_RX = 16          # наземная метка под ногами: эллипс, а не круг на игроке (3e, ответ автора)
DEATH_MARKER_RY = 7
DEATH_MARKER_DY = 12          # центр эллипса ниже центра спрайта игрока (ступни)


@lru_cache(maxsize=8)
def death_contour_sprite(theme: str = "default") -> pygame.Surface:
    """Пунктирный круг из DEATH_CONTOUR_ARCS дуг с зазорами; один спрайт на тему (шаг 29 F, 3e)."""
    color, alpha = DEATH_CONTOUR_STYLE.get(theme, DEATH_CONTOUR_STYLE["default"])
    r = DEATH_CONTOUR_R
    size = 2 * r + 8
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    rect = pygame.Rect(4, 4, 2 * r, 2 * r)
    col = (*color, alpha)
    step = math.tau / DEATH_CONTOUR_ARCS
    for i in range(DEATH_CONTOUR_ARCS):
        a0 = i * step
        pygame.draw.arc(surf, col, rect, a0, a0 + step * 0.6, 2)
    return surf


@lru_cache(maxsize=1)
def death_marker_sprite() -> pygame.Surface:
    """Маркер текущей смерти (E2) на полу: заливка эллипса и обводка 1 px P01; один спрайт на игру (шаг 30.3, 3e)."""
    w = 2 * DEATH_MARKER_RX + 4
    h = 2 * DEATH_MARKER_RY + 4
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    rect = pygame.Rect(2, 2, 2 * DEATH_MARKER_RX, 2 * DEATH_MARKER_RY)
    pygame.draw.ellipse(surf, (*DEATH_MARKER_FILL, 255), rect)
    pygame.draw.ellipse(surf, (*DEATH_MARKER_OUTLINE, 255), rect, 1)
    return surf


def vignette_sprite(w: int, h: int, color: Tuple[int, int, int]) -> pygame.Surface:
    """Виньетка: края окрашены в color, центр прозрачен. Кэш по размеру экрана и цвету (шаг 29 A)."""
    key = (w, h, color)
    cached = _VIGNETTE_CACHE.get(key)
    if cached is not None:
        return cached
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    steps = 24
    for i in range(steps):
        k = i / steps
        inset = int(min(w, h) * 0.5 * k * 0.9)
        alpha = int(255 * (1.0 - k) ** 2.2)
        # толщина кольца = шаг смещения: кольца не перекрываются, альфа не суммируется по полю (шаг 29 A)
        ring = max(1, int(min(w, h) * 0.5 * 0.9 / steps))
        pygame.draw.rect(surf, (*color, alpha), (inset, inset, w - 2 * inset, h - 2 * inset), ring)
    _VIGNETTE_CACHE[key] = surf
    return surf


VIGNETTE_FADE_S = 0.3         # плавное появление/угасание виньетки на границе 30% HP, с (шаг 30, часть 3, п.6)
VIGNETTE_FLASH_S = 0.12       # вспышка по краям при получении урона, с: 0,1–0,15 (шаг 30, часть 3, п.6)
VIGNETTE_FLASH_ALPHA = 170    # пик вспышки урона (0..255); гаснет линейно за VIGNETTE_FLASH_S
GUILLO_FLASH_S = 0.12         # вспышка импульса Гильотины по линии удара, с (шаг 29б; только вид, без влияния на урон)


FLASH_BAND_FRAC = 0.12  # толщина полосы вспышки: доля меньшей стороны экрана (шаг 30, часть 3, п.6, p99)
_FLASH_BAND_CACHE: Dict[Tuple[int, int, Tuple[int, int, int]], Tuple[pygame.Surface, int]] = {}


def vignette_flash_band(w: int, h: int, color: Tuple[int, int, int]) -> Tuple[pygame.Surface, int]:
    """Спрайт вспышки урона: кольцо только у краёв, толщиной FLASH_BAND_FRAC от меньшей стороны, кешируется.

    Полный спрайт виньетки (vignette_sprite) блитится на весь экран; вспышка видна на ~16% кадров боя, и её полный
    blit сдвигал p99 (~0,7 мс на кадр). Полоса блитится четырьмя прямоугольниками: ~1/3 площади экрана."""
    key = (w, h, color)
    hit = _FLASH_BAND_CACHE.get(key)
    if hit is not None:
        return hit
    band = max(8, int(min(w, h) * FLASH_BAND_FRAC))
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    steps = 12
    ring = max(1, band // steps)
    for i in range(steps):
        k = i / steps
        inset = int(band * k)
        alpha = int(255 * (1.0 - k) ** 2.2)
        pygame.draw.rect(surf, (*color, alpha), (inset, inset, w - 2 * inset, h - 2 * inset), ring)
    res = (surf, band)
    _FLASH_BAND_CACHE[key] = res
    return res


def blit_flash_band(dst: pygame.Surface, band: Tuple[pygame.Surface, int], alpha: int) -> None:
    """Четыре полосы по краям (без центра): площадь блита — ~1/3 экрана, новых поверхностей нет."""
    surf, t = band
    w, h = surf.get_size()
    surf.set_alpha(alpha)
    dst.blit(surf, (0, 0), area=pygame.Rect(0, 0, w, t))            # верх
    dst.blit(surf, (0, h - t), area=pygame.Rect(0, h - t, w, t))    # низ
    dst.blit(surf, (0, t), area=pygame.Rect(0, t, t, h - 2 * t))    # лево
    dst.blit(surf, (w - t, t), area=pygame.Rect(w - t, t, t, h - 2 * t))  # право


def vignette_alpha(hp_frac: float, t: float) -> int:
    """Прозрачность красной виньетки: 0 при HP ≥ 30%, иначе пульсация VIGNETTE_PULSE_HZ."""
    if hp_frac >= VIGNETTE_HP:
        return 0
    depth = (VIGNETTE_HP - max(0.0, hp_frac)) / VIGNETTE_HP   # 0..1, чем ниже HP, тем сильнее
    pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * VIGNETTE_PULSE_HZ * t)
    return int(VIGNETTE_MAX_ALPHA * (0.35 + 0.65 * depth) * (0.4 + 0.6 * pulse))


class Vignette:
    """Состояние виньетки (шаг 30, часть 3, п.6): плавное угасание на границе 30% HP и вспышка при уроне.

    fade — 0..1, стремится к 1 при HP < 30% и к 0 выше; меняется за VIGNETTE_FADE_S (линейно).
    flash_t — оставшееся время вспышки; перезапускается каждым уроном (не суммируется).
    Спрайт не создаётся здесь: рисуется кэшированный vignette_sprite с нужной прозрачностью.
    """

    def __init__(self) -> None:
        self.fade = 0.0
        self.flash_t = 0.0

    def on_damage(self, amount: float) -> None:
        """Событие урона по игроку: вспышка перезапускается; урон 0 её не даёт."""
        if amount > 0.0:
            self.flash_t = VIGNETTE_FLASH_S

    def update(self, dt: float, hp_frac: float) -> None:
        target = 1.0 if hp_frac < VIGNETTE_HP else 0.0
        step = dt / VIGNETTE_FADE_S
        if self.fade < target:
            self.fade = min(target, self.fade + step)
        elif self.fade > target:
            self.fade = max(target, self.fade - step)
        self.flash_t = max(0.0, self.flash_t - dt)

    def parts(self, t: float, hp_frac: float) -> Tuple[int, int]:
        """(прозрачность низкого HP с плавным fade, прозрачность вспышки урона)."""
        low = 0.0
        if self.fade > 0.0:
            depth = min(1.0, max(0.0, (VIGNETTE_HP - max(0.0, hp_frac)) / VIGNETTE_HP))
            pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * VIGNETTE_PULSE_HZ * t)
            low = VIGNETTE_MAX_ALPHA * (0.35 + 0.65 * depth) * (0.4 + 0.6 * pulse) * self.fade
        flash = VIGNETTE_FLASH_ALPHA * (self.flash_t / VIGNETTE_FLASH_S) if self.flash_t > 0.0 else 0.0
        return int(low), int(flash)

    def alpha(self, t: float, hp_frac: float) -> int:
        """Итоговая прозрачность: максимум из пульсации низкого HP (с плавным fade) и вспышки урона."""
        return max(self.parts(t, hp_frac))


# ---------------------------------------------------------------------------
# Пол: пререндер раз на уровень
# ---------------------------------------------------------------------------
def bake_floor(cols: int, rows: int, tile: int, tile_at: Callable[[int, int], pygame.Surface]) -> pygame.Surface:
    """Пререндер всего пола уровня: tile_at(c, r) — плитка клетки (вариант по хэшу, см. main)."""
    out = pygame.Surface((cols * tile, rows * tile))
    for r in range(rows):
        for c in range(cols):
            out.blit(tile_at(c, r), (c * tile, r * tile))
    return out


# ---------------------------------------------------------------------------
# Фоновые объекты по биому: медленный дрейф, 20–30 штук на уровень
# ---------------------------------------------------------------------------
AMBIENT_STYLE = {
    "default": ((205, 185, 150), 1.6),  # пыль
    "lab": ((120, 230, 255), 1.4),       # искорки
    "dock": ((160, 200, 230), 2.2),      # брызги / капли
    "wasteland": ((210, 170, 110), 1.8), # пепел
}


class Ambient:
    def __init__(self, width: int, height: int, theme: str, seed: int, count: int = AMBIENT_COUNT) -> None:
        rng = random.Random(f"ambient-{theme}-{seed}")
        self.color, self.r = AMBIENT_STYLE.get(theme, AMBIENT_STYLE["default"])
        self.w, self.h = width, height
        # элемент: [x, y, phase, speed]; count — число точек (ход 39: по площади мира, см. ambient_count)
        self.items = [
            [rng.uniform(0, width), rng.uniform(0, height), rng.uniform(0, math.tau), rng.uniform(8.0, 18.0)]
            for _ in range(count)
        ]
        self.t = 0.0

    def update(self, dt: float) -> None:
        self.t += dt
        for it in self.items:
            it[1] -= it[3] * dt
            if it[1] < -10:
                it[1] += self.h + 20
            it[0] += math.sin(self.t * 0.6 + it[2]) * 6.0 * dt

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float, view: pygame.Rect) -> None:
        for x, y, _ph, _sp in self.items:
            if view.collidepoint(x, y):
                pygame.draw.circle(surf, self.color, (int(x - cam_x), int(y - cam_y)), max(1, int(self.r)))
