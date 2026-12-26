"""
Модуль particles.py — частицы крови, пятна на полу, вспышки выстрела,
взрывы, след от рывка, всплывающий урон и тряска экрана.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

import pygame
from typography import make_font, render_text

from juice import ArcPool, SparkPool, Trauma, flash_sprite, FLASH_BLEND_S  # искры и дуги щита: пулы без аллокаций (шаг 29 A)

MAX_PARTICLES = 600
MAX_BLOOD_DECALS = 320

# Числа урона над монстром: всплывают и гаснут за ~0.5 с. Обычный — белый, крит — красный и крупнее.
HIT_NUMBER_LIFE_S = 0.5
HIT_NORMAL_COLOR = (245, 245, 250)
HIT_CRIT_COLOR = (255, 64, 56)
# Старт числа выше HP-полоски монстра (полоска на sy - r - 10 .. sy - r - 6): низ текста ниже не опускается.
# Высота текста ~19 px (обычный, 16 pt) и ~28 px (крит, 24 pt) плюс зазор до полоски.
HIT_NUMBER_NORMAL_LIFT = 32.0
HIT_NUMBER_CRIT_LIFT = 42.0

# Тряска: амплитуда в пикселях = intensity * SHAKE_PX_PER_UNIT, но не больше SHAKE_MAX_PX.
# Тряска только смещает отрисовку сцены, логика и позиции объектов ею не затрагиваются.
SHAKE_PX_PER_UNIT = 0.4
SHAKE_MAX_PX = 6.0

# Цвета активации суперов (только визуал, урон и баланс не меняются)
SUPER_ORBITAL_COLOR = (255, 226, 130)
SUPER_SLOWMO_COLOR = (150, 220, 255)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    color: Tuple[int, int, int]
    life: float
    max_life: float
    drag: float = 4.5
    kind: str = "circle"  # circle | ring | spark | dash (след рывка: рисуется до игрока, п.7)


@dataclass
class BloodDecal:
    x: float
    y: float
    radius: float
    color: Tuple[int, int, int]


@dataclass
class FloatingText:
    x: float
    y: float
    text: str
    color: Tuple[int, int, int]
    life: float
    max_life: float
    vy: float = -45.0
    big: bool = False       # крупный шрифт (крит)
    outlined: bool = False  # тёмная обводка для читаемости над полом


# Шаг 30.1, п.7: след рывка — 3–4 затухающих силуэта кадра спрайта игрока (~0,2 с).
# Силуэт — ссылка на готовый кадр (без копии); альфа ставится на время blit и сбрасывается.
DASH_GHOST_GAP_S = 0.05     # интервал между силуэтами: за рывок 0,16 с выходит 3–4 штуки
DASH_GHOST_LIFE_S = 0.20    # жизнь силуэта
DASH_GHOST_MAX = 4          # одновременно живых силуэтов не больше четырёх
DASH_GHOST_ALPHA = 120      # альфа свежего силуэта (затухает линейно до 0)


@dataclass
class DashGhost:
    x: float
    y: float
    frame: pygame.Surface  # готовый кадр спрайта (класс и направление уже учтены)
    life: float


class ParticleSystem:
    """Управляет всеми визуальными эффектами и тряской камеры."""

    def __init__(self) -> None:
        self.particles: List[Particle] = []
        self.decals: List[BloodDecal] = []
        self.texts: List[FloatingText] = []
        self.trauma = Trauma()     # тряска мира: trauma 0..1, смещение trauma² × 14 px (шаг 29 A)
        # штамп декали в пререндеренный пол уровня: sink(x, y, радиус, вид); None — старый список декалей
        self.floor_sink: Optional[Callable[[float, float, float, str], None]] = None
        self.flashes: List[list] = []  # вспышки взрыва BLEND_ADD: [x, y, радиус, время жизни, цвет]
        self.sparks = SparkPool()  # направленные искры попадания (шаг 29 A)
        self.arcs = ArcPool()      # дуги заблокированного щитом удара (шаг 29 A)
        self._font = make_font("sm")       # единая система шрифтов (typography.py, шаг 29б)
        self._font_big = make_font("md")
        self.dash_ghosts: List[DashGhost] = []  # силуэты следа рывка (п.7)
        self._ghost_gap = 0.0

    def clear(self) -> None:
        """Очищает эффекты при смене уровня или рестарте."""
        self.particles.clear()
        self.dash_ghosts.clear()
        self._ghost_gap = 0.0
        self.decals.clear()
        self.texts.clear()
        self.sparks.clear()
        self.arcs.clear()
        self.trauma.reset()
        self.flashes.clear()

    def add_shake(self, intensity: float, duration: float = 0.25) -> None:
        self.trauma.add_intensity(intensity)  # duration — старый параметр, распад теперь по trauma

    def get_shake_offset(self) -> Tuple[int, int]:
        """Смещение мира от тряски; HUD им не пользуется (шаг 29 A)."""
        return self.trauma.offset()

    def spawn_blood(self, x: float, y: float, angle: float, count: int = 8, is_kill: bool = False) -> None:
        """Брызги крови при попадании и пятна на полу."""
        for _ in range(count):
            spread = angle + random.uniform(-0.85, 0.85)
            speed = random.uniform(70.0, 240.0 if is_kill else 170.0)
            col = (random.randint(155, 225), random.randint(15, 42), random.randint(20, 45))
            life = random.uniform(0.22, 0.48)
            self.particles.append(
                Particle(
                    x=x, y=y,
                    vx=math.cos(spread) * speed, vy=math.sin(spread) * speed,
                    radius=random.uniform(2.0, 4.5 if is_kill else 3.5),
                    color=col, life=life, max_life=life, drag=6.5,
                )
            )
        decal_count = 3 if is_kill else 1
        for _ in range(decal_count):
            # порядок вызовов random сохранён (эталон); пятно штампуется в пол, если пол уровня пререндерен
            dx = x + random.uniform(-12, 12)
            dy = y + random.uniform(-12, 12)
            rad = random.uniform(4.0, 10.0 if is_kill else 6.5)
            col = (random.randint(95, 135), 14, 20)
            if self.floor_sink is not None:
                self.floor_sink(dx, dy, rad, "blood")
            else:
                self.decals.append(BloodDecal(x=dx, y=dy, radius=rad, color=col))
        if len(self.decals) > MAX_BLOOD_DECALS:
            self.decals = self.decals[-MAX_BLOOD_DECALS:]
        if len(self.particles) > MAX_PARTICLES:
            self.particles = self.particles[-MAX_PARTICLES:]

    def spawn_death_burst(self, x: float, y: float, color: Tuple[int, int, int]) -> None:
        """Частицы смерти монстра: 8–12 штук в его цвете, живут 0.4–0.6 с, разлетаются шире."""
        for _ in range(random.randint(8, 12)):
            a = random.uniform(0, math.tau)
            spd = random.uniform(90.0, 230.0)
            life = random.uniform(0.4, 0.6)
            self.particles.append(
                Particle(
                    x=x, y=y, vx=math.cos(a) * spd, vy=math.sin(a) * spd,
                    radius=random.uniform(2.5, 4.5), color=color,
                    life=life, max_life=life, drag=4.5, kind="circle",
                )
            )
        if len(self.particles) > MAX_PARTICLES:
            self.particles = self.particles[-MAX_PARTICLES:]

    def spawn_super_burst(self, x: float, y: float, color: Tuple[int, int, int], count: int = 36) -> None:
        """Пакет частиц в цвете супера при активации: быстро разлетаются и гаснут."""
        for _ in range(count):
            a = random.uniform(0, math.tau)
            spd = random.uniform(120.0, 340.0)
            life = random.uniform(0.35, 0.6)
            self.particles.append(
                Particle(
                    x=x, y=y, vx=math.cos(a) * spd, vy=math.sin(a) * spd,
                    radius=random.uniform(2.0, 4.0), color=color,
                    life=life, max_life=life, drag=3.5, kind="circle",
                )
            )
        if len(self.particles) > MAX_PARTICLES:
            self.particles = self.particles[-MAX_PARTICLES:]

    def spawn_muzzle_flash(self, x: float, y: float, angle: float, color: Tuple[int, int, int]) -> None:
        """Вспышка и искры при выстреле (дополняет спрайт вспышки из assets.py)."""
        self.particles.append(
            Particle(
                x=x, y=y,
                vx=math.cos(angle) * 35, vy=math.sin(angle) * 35,
                radius=9.0, color=color, life=0.06, max_life=0.06, drag=1.0,
            )
        )
        for _ in range(4):
            a = angle + random.uniform(-0.45, 0.45)
            spd = random.uniform(140, 260)
            self.particles.append(
                Particle(
                    x=x, y=y,
                    vx=math.cos(a) * spd, vy=math.sin(a) * spd,
                    radius=2.2, color=(255, 240, 175), life=0.10, max_life=0.10, drag=8.0,
                )
            )

    def spawn_explosion(self, x: float, y: float, radius: float, color: Tuple[int, int, int] = (255, 135, 45)) -> None:
        """Эффект взрыва: ударная волна и огненные искры."""
        self.particles.append(
            Particle(
                x=x, y=y, vx=0.0, vy=0.0, radius=radius, color=color,
                life=0.28, max_life=0.28, drag=0.0, kind="ring",
            )
        )
        for _ in range(28):
            a = random.uniform(0, math.tau)
            spd = random.uniform(90, radius * 4.0)
            col = random.choice([(255, 225, 110), (255, 140, 40), (230, 65, 35), (90, 85, 85)])
            life = random.uniform(0.22, 0.50)
            self.particles.append(
                Particle(
                    x=x, y=y,
                    vx=math.cos(a) * spd, vy=math.sin(a) * spd,
                    radius=random.uniform(3.0, 6.5), color=col, life=life, max_life=life, drag=4.0,
                )
            )
        self.add_shake(min(18.0, radius * 0.14), 0.30)
        # воронка на полу (штамп) и вспышка BLEND_ADD ~40 мс (шаг 29 A); без random
        self.stamp(x, y, radius * 0.55, "crater")
        self.flashes.append([x, y, radius, FLASH_BLEND_S, color])

    def stamp(self, x: float, y: float, radius: float, kind: str) -> None:
        """Штамп декали (acid/crater/blood) в пол уровня, если пол пререндерен (шаг 29 A)."""
        if self.floor_sink is not None:
            self.floor_sink(x, y, radius, kind)

    def spawn_dash_trail(self, x: float, y: float, frame: "pygame.Surface | None" = None) -> None:
        """След рывка игрока: частица (как раньше) и, если передан кадр спрайта, силуэт раз в 0,05 с."""
        self.particles.append(
            Particle(x=x, y=y, vx=0.0, vy=0.0, radius=14.0, color=(110, 210, 255), life=0.20, max_life=0.20, drag=0.0,
                     kind="dash")
        )
        if frame is not None and self._ghost_gap <= 0.0 and len(self.dash_ghosts) < DASH_GHOST_MAX:
            self.dash_ghosts.append(DashGhost(x=x, y=y, frame=frame, life=DASH_GHOST_LIFE_S))
            self._ghost_gap = DASH_GHOST_GAP_S

    def spawn_damage_text(
        self, x: float, y: float, text: str, is_crit: bool = False, color: Tuple[int, int, int] | None = None
    ) -> None:
        """Всплывающий текст урона или подбора."""
        col = color if color is not None else ((255, 230, 75) if is_crit else (245, 245, 250))
        self.texts.append(
            FloatingText(x=x + random.uniform(-8, 8), y=y - 16, text=text, color=col, life=0.65, max_life=0.65)
        )

    def spawn_hit_number(self, x: float, y: float, value: int, is_crit: bool = False, radius: float = 0.0) -> None:
        """
        Число урона над монстром: белое — обычный удар, красное и крупнее — крит.
        radius — радиус монстра: число стартует над его HP-полоской, а не внутри неё.
        """
        col = HIT_CRIT_COLOR if is_crit else HIT_NORMAL_COLOR
        lift = HIT_NUMBER_CRIT_LIFT if is_crit else HIT_NUMBER_NORMAL_LIFT
        self.texts.append(
            FloatingText(
                x=x + random.uniform(-10, 10), y=y - radius - lift,
                text=f"{value}{'!' if is_crit else ''}", color=col,
                life=HIT_NUMBER_LIFE_S, max_life=HIT_NUMBER_LIFE_S, vy=-70.0,
                big=is_crit, outlined=True,
            )
        )

    def update(self, dt: float) -> None:
        """Обновляет частицы, текст и тряску."""
        self.sparks.update(dt)
        self.arcs.update(dt)
        self.trauma.update(dt)
        for fl in self.flashes:
            fl[3] -= dt
        self.flashes = [fl for fl in self.flashes if fl[3] > 0.0]
        self._ghost_gap = max(0.0, self._ghost_gap - dt)
        for g in self.dash_ghosts:
            g.life -= dt
        self.dash_ghosts = [g for g in self.dash_ghosts if g.life > 0.0]
        alive_particles: List[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0.0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            damp = max(0.0, 1.0 - p.drag * dt)
            p.vx *= damp
            p.vy *= damp
            alive_particles.append(p)
        self.particles = alive_particles
        alive_texts: List[FloatingText] = []
        for t in self.texts:
            t.life -= dt
            if t.life <= 0.0:
                continue
            t.y += t.vy * dt
            alive_texts.append(t)
        self.texts = alive_texts

    def draw_decals(self, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
        """Рисует пятна крови на полу."""
        for d in self.decals:
            sx = int(d.x - cam_x)
            sy = int(d.y - cam_y)
            pygame.draw.circle(surf, d.color, (sx, sy), int(d.radius))

    def draw_dash_under_player(self, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
        """След рывка до игрока (п.7, вариант 3): частица следа, затем силуэты поверх неё.
        Игрок рисуется после этого прохода — спрайт не бледнеет. Прочие частицы сюда не входят."""
        for p in self.particles:
            if p.kind != "dash":
                continue
            sx = int(p.x - cam_x)
            sy = int(p.y - cam_y)
            ratio = max(0.0, p.life / p.max_life)
            rad = max(1, int(p.radius * (0.4 + 0.6 * ratio)))
            pygame.draw.circle(surf, p.color, (sx, sy), rad)
        self.draw_dash_silhouettes(surf, cam_x, cam_y)

    def draw_dash_silhouettes(self, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
        """Силуэты следа рывка (п.7): готовые кадры спрайта игрока с падающей альфой, без новых поверхностей.
        Вызывается до отрисовки игрока, чтобы силуэты лежали под ним."""
        for g in self.dash_ghosts:
            fr = g.frame
            fr.set_alpha(max(1, int(DASH_GHOST_ALPHA * g.life / DASH_GHOST_LIFE_S)))
            surf.blit(fr, fr.get_rect(center=(int(g.x - cam_x), int(g.y - cam_y))))
            fr.set_alpha(255)  # кадр общий с игроком: возвращаем исходную альфу (None снимает SRCALPHA — чёрные углы)

    def draw_particles(self, surf: pygame.Surface, cam_x: float, cam_y: float) -> None:
        """Рисует активные частицы и всплывающий урон."""
        self.arcs.draw(surf, cam_x, cam_y)
        self.sparks.draw(surf, cam_x, cam_y)
        for fx, fy, frad, flife, fcol in self.flashes:
            spr = flash_sprite(int(frad * 0.9), fcol)
            surf.blit(spr, (int(fx - cam_x) - spr.get_width() // 2, int(fy - cam_y) - spr.get_height() // 2),
                      special_flags=pygame.BLEND_ADD)
        for p in self.particles:
            if p.kind == "dash":
                continue  # след рывка рисуется в draw_dash_under_player, до игрока
            sx = int(p.x - cam_x)
            sy = int(p.y - cam_y)
            ratio = max(0.0, p.life / p.max_life)
            if p.kind == "ring":
                cur_rad = max(2, int(p.radius * (1.0 - ratio * 0.75)))
                ring_surf = pygame.Surface((cur_rad * 2 + 4, cur_rad * 2 + 4), pygame.SRCALPHA)
                alpha = int(200 * ratio)
                pygame.draw.circle(ring_surf, (*p.color, alpha), (cur_rad + 2, cur_rad + 2), cur_rad, 4)
                surf.blit(ring_surf, (sx - cur_rad - 2, sy - cur_rad - 2))
            else:
                rad = max(1, int(p.radius * (0.4 + 0.6 * ratio)))
                pygame.draw.circle(surf, p.color, (sx, sy), rad)
        for t in self.texts:
            sx = int(t.x - cam_x)
            sy = int(t.y - cam_y)
            font = self._font_big if t.big else self._font
            alpha = int(255 * max(0.0, t.life / t.max_life))
            txt_surf = render_text(font, t.text, t.color)  # N3: стрелки маской ui2
            if t.outlined:
                # обводка 2 px по 8 направлениям: красное число на красной вспышке читается на любом фоне
                edge = render_text(font, t.text, (14, 12, 16))
                edge.set_alpha(alpha)
                for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, -2), (-2, 2), (2, 2)):
                    surf.blit(edge, (sx - edge.get_width() // 2 + ox, sy + oy))
            txt_surf.set_alpha(alpha)
            surf.blit(txt_surf, (sx - txt_surf.get_width() // 2, sy))
