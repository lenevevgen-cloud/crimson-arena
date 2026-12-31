"""
Модуль main.py — точка входа, игровой цикл и переключение состояний:
MENU -> PLAYING -> PAUSED / UPGRADE -> LEVEL_CLEAR -> GAME_OVER / VICTORY.

Запуск: python main.py

Меню -> выбор уровня (LEVEL_SELECT) или дерево умений (SKILL_TREE) -> забег.

Версия мержа: структура — сборка арены, баланс и механики — контрольный проект.
Новое относительно контрольного проекта:
- процедурная музыка (music.py), 9 видов оружия, элита;
- реализованы магазинные механики, объявленные без кода: гренадерский пояс,
  боевой дрон, цепная молния, ледяная аура, кровавая жатва.
"""
from __future__ import annotations

import logging
import math
import os
import random
import sys
from dataclasses import replace
from typing import Dict, List, Optional, Tuple, Union

import pygame
import display as screen_modes  # режимы экрана (шаг 29б)
from juice import GUILLO_FLASH_S  # вспышка импульса Гильотины (шаг 29б)
from juice import ambient_count  # ход 39: точки фона по площади мира (пакетный уровень)
import juice as juice_fx  # VISUAL_JUICE читается в момент попадания: харнесс выключает его на ходу (шаг 30.1)

import skilltree
import fields as arena_fields  # ход 27: авторские поля — фон арены (коллизии не меняются)
import obstacles  # ход 28: маски препятствий (данные и отладочная отрисовка; коллизии — levels.py)
from appdir import data_path
from assets import (
    FLOOR_CLEAN_VARIANTS,
    FLOOR_VARIANTS,
    PUDDLE_VARIANTS,
    acid_puddle_surface,
    fire_puddle_surface,
    toxic_puddle_surface,
    assets_ready,
    generate_all_assets,
    level_tileset,
    theme_for_level,
)
import hud as hud_module
import bestiary
import loading  # окно загрузки при холодном старте (шаг 30.1, п.5)
from damage import (
    KIND_BLAST,
    KIND_ZONE,
    OWNER_DRONE,
    OWNER_MONSTER,
    OWNER_PLAYER,
    SOURCE_CHAIN,
    SOURCE_CONTACT,
    SOURCE_DRONE,
    SOURCE_EVOLUTION,
    SOURCE_EXPLOSION,
    SOURCE_ORBITAL,
    SOURCE_PROJECTILE,
    SOURCE_PUDDLE,
    SOURCE_WEAPON,
    Damage,
    HitFx,
)
from evolutions import (
    BASTION_AMMO,
    BASTION_DAMAGE,
    BASTION_PULSE_INTERVAL,
    BASTION_PULSES,
    BASTION_RANGE,
    BASTION_SLOW,
    BASTION_SPEED,
    GRAVE_ARM,
    GRAVE_BOSS_MULT,
    GRAVE_BOSS_WINDOW,
    GRAVE_DAMAGE,
    GRAVE_FUSE,
    GRAVE_LIFE,
    GRAVE_MAX,
    GRAVE_TRIGGER,
    GUILLO_BOSS,
    GUILLO_DAMAGE,
    GUILLO_DELAY,
    GUILLO_HALF_WIDTH,
    GUILLO_MAX,
    GUILLO_MAX_LEN,
    LAST_WORD_BOUNCES,
    LAST_WORD_DAMAGE_MULT,
    LAST_WORD_RANGE,
    LAST_WORD_STREAK,
    LAST_WORD_TARGETS,
    MEAT_BLASTS_PER_SHOT,
    MEAT_RANGE,
    MEAT_SHRAPNEL,
    MEAT_SHRAPNEL_DAMAGE,
    MEAT_SHRAPNEL_RANGE,
    MEAT_SHRAPNEL_SPEED,
    WILDFIRE_DAMAGE,
    WILDFIRE_INTERVAL,
    WILDFIRE_RANGE,
    WILDFIRE_SIDE_OFFSET,
    ZERO_COIN_MULT,
    ZERO_DURATION,
    ZERO_HITS,
    ZERO_RECAST_COOLDOWN,
    ZERO_SHATTER_DAMAGE,
    ZERO_SHATTER_MAX_PER_DASH,
    ZERO_SHATTER_RANGE,
    ZERO_SHATTER_SPLASH,
    ZERO_SHATTER_SPLASH_RANGE,
    ZERO_WINDOW,
    CORONA_ARC_S,
    CORONA_COOLDOWN,
    CORONA_HITS,
    CORONA_JUMPS,
    CORONA_RANGE,
    DOOM_FIRE_DAMAGE,
    DOOM_FIRE_R,
    DOOM_FIRE_S,
    DOOM_JUMP_FIRE_S,
    DOOM_MAX_PUDDLES,
    DOOM_JUMP_RANGE,
    DOOM_TICK,
    SPORE_RADIUS,
    corona_jump_damage,
    infect_stacks,
    spore_burst_damage,
    EvolutionDef,
    frost_slow_for,
    is_evolution,
    nearest_targets,
    offered_card,
    ready_recipes,
    segment_distance,
)
from hud import CODEX_TABS, HUD
import hud_text as HT
import coin_art  # шаг 30.3 H: спрайт монеты, дуга подбора
import camp as CP  # лагерь (шаг 30.3)
from menu_fx import MENU_ORDER, MENU_SHOT_DELAY_S, PROFILES as MENU_WEAPON_PROFILES, MenuFire  # живое меню (шаг 29 B)
# Переходы выбора уровня (шаг 29 C, ТЗ): фейд ~160 мс при входе в выбор уровня и при Esc назад.
LEVEL_FADE_S = 0.16
from levels import DIFFICULTIES, LEVELS, DiffDef, LevelRuntime
import level_map  # ход 27: правила выбора уровня (стрелки, области)
import monsters_new as MN  # шаг 30: константы Рыхлителя (приземление, маркер, 30% от взрывов)
from monsters import (
    BOSS_PROFILES,  # шаг 30, часть 3: прогрев оттенка спрайта босса при загрузке уровня
    MONSTER_SPECS,  # имена монстров для подсказки итогов (шаг 29 D)
    prewarm_boss_hue,
    CORPSE_CAP,
    Corpse,
    ELITE_AFFIX_COLORS,
    ELITE_AFFIX_XP_MULT,
    TOXIC_PUDDLE_DAMAGE,
    TOXIC_PUDDLE_R,
    TOXIC_PUDDLE_S,
    TOXIC_PUDDLE_TICK,
    Monster,
    Pickup,
    burst_color,
    roll_drops,
    separate_monsters,
    update_buffers,
)
from monsters_new import update_collectors, update_resonators  # M2: импульсы Резонатора; M4: канал Сборщика
from shop import (
    GRENADE_BELT_RADIUS,
    SHOP_POOL,
    ShopState,
    belt_damage,
    drone_damage,
    orbital_damage,
    orbital_radius,
)
import leaderboard
import music
from ru_plural import ammo_word, coins_word  # склонения подбора (шаг 30, часть 2, п.6)
import hints
from particles import SUPER_ORBITAL_COLOR, SUPER_SLOWMO_COLOR, ParticleSystem
from juice import (  # hitstop (п.3), пол, декали, фон (п.4–5), виньетка (п.6), шаг 29 A
    DEATH_MARKER_DY, HITSTOP_COOLDOWN_S, HITSTOP_S, VIGNETTE_COLOR, Ambient, Vignette, bake_floor, blit_flash_band, death_contour_sprite, death_marker_sprite, decal_sprite,
    vignette_flash_band, vignette_sprite,
)
import player as player_module
from player import (
    BERSERK_KILL_HEAL,
    BERSERK_KILL_RANGE,
    BERSERK_WEAPON_COIN_MULT,
    CHARACTER_CLASSES,
    CLASS_ORDER,
    DASH_CHARGES_MAX,
    INVENTORY_SLOTS,
    WEAPON_DROP_PRICE,
    Player,
)
from save_manager import DEFAULT_PLAYER_NAME, MAX_NAME_LEN, PROGRESS_VERSION, SaveManager, is_name_char, sanitize_name
from version import VERSION
from telemetry import GROUP_LABEL, RunTelemetry
from sound import SoundManager, DROP_TICK_LAST_S
from upgrades import UpgradeDef, UpgradeManager
from weapons import (
    layer_ok,  # слой попадания летающих/наземных (шаг 30 Z)
    ACID_PUDDLE_DAMAGE,
    ACID_PUDDLE_MAX,
    ACID_PUDDLE_R,
    ACID_PUDDLE_S,
    ACID_PUDDLE_TICK,
    WEAPON_DROP_POOL,
    WEAPONS,
    Bullet,
    circle_hit,
    make_bullet,
    reflect_bullet,
    steer_homing,
)

SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
CHEAT_COINS = 5000  # чит Alt+1: монеты в активном забеге


def cheats_enabled() -> bool:
    """Чит Alt+1 — только в разработке. Релизная сборка (PyInstaller, sys.frozen) — чит выключен (решение автора, ход 31)."""
    return not getattr(sys, "frozen", False)
DEATH_FREEZE_S = 0.6  # заморозка мира при смерти до итогов, с: маркер E2 виден на арене (шаг 30.3, 3e; на утверждении автора)
HIT_FREEZE_MONSTER_S = 1.0 / 60.0  # W3.1: замирание цели при попадании — не больше одного кадра (60 FPS), для всех типов; juice.HITSTOP_S не меняем
HITSTOP_KILL_FRAMES = 3  # hit-stop при убийстве: мир замирает на 3 кадра (игрок и таймеры не замирают)

# Комбо: каждые COMBO_STEP_KILLS убийств без перерыва дают +COMBO_STEP_BONUS к множителю очков,
# кап COMBO_MAX_MULT; после COMBO_DECAY_S секунд без убийства комбо сбрасывается.
COMBO_STEP_KILLS = 5
COMBO_STEP_BONUS = 0.25
COMBO_MAX_MULT = 3.0
COMBO_DECAY_S = 3.0
COMBO_MILESTONES = (2.0, 3.0)  # вехи, при которых вспыхивает показатель
COMBO_FLASH_S = 0.6

# Аффиксы элит: Пылающий оставляет огненную лужу, Ледяной замедляет игрока
FIRE_PUDDLE_S = 4.0            # сколько горит лужа
FIRE_PUDDLE_R = 46.0           # радиус лужи
FIRE_PUDDLE_DAMAGE = 9.0       # урон игроку в луже за тик
FIRE_PUDDLE_TICK = 0.5         # тик урона, секунд
ICE_SLOW_S = 2.0               # замедление после попадания Ледяной элиты
ICE_SLOW_FACTOR = 0.5          # скорость игрока под замедлением


class ComboMeter:
    """Счётчик комбо. Чистая логика без pygame — удобно проверять отдельно."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.count = 0          # убийств в текущем комбо
        self.timer = 0.0        # секунд до сброса (полоска затухания = timer / COMBO_DECAY_S)
        self.flash = 0.0        # секунд вспышки на вехе
        self.mult = 1.0

    def _mult_for(self, count: int) -> float:
        return min(COMBO_MAX_MULT, 1.0 + COMBO_STEP_BONUS * (count // COMBO_STEP_KILLS))

    def update(self, dt: float) -> None:
        if self.count == 0:
            return
        self.flash = max(0.0, self.flash - dt)
        self.timer -= dt
        if self.timer <= 0.0:
            self.reset()

    def register_kill(self) -> Optional[float]:
        """Учитывает убийство. Возвращает веху (2.0 или 3.0), если множитель только что её достиг."""
        self.count += 1
        self.timer = COMBO_DECAY_S
        old = self.mult
        self.mult = self._mult_for(self.count)
        for milestone in COMBO_MILESTONES:
            if old < milestone <= self.mult:
                self.flash = COMBO_FLASH_S
                return milestone
        return None

    @property
    def decay_ratio(self) -> float:
        return max(0.0, min(1.0, self.timer / COMBO_DECAY_S))

    @property
    def flash_ratio(self) -> float:
        return max(0.0, min(1.0, self.flash / COMBO_FLASH_S))

BOMBER_BLAST_RADIUS = 95.0
BOMBER_BLAST_DAMAGE = 26.0
BULLET_STEP_PX = 12.0
BEST_FILE = data_path("best_score.txt")

# Магазинные константы (дублируются из shop.py ради читаемости)
GRENADE_BELT_INTERVAL = 4.0
DRONE_FIRE_INTERVAL = 1.0
DRONE_DAMAGE = 20.0
CHAIN_LIGHTNING_RADIUS = 170.0  # допущение: в бэкапе радиуса нет
ICE_AURA_RADIUS = 140.0

STATE_MENU = "MENU"
# Пасхалка шаг 27 F: ↑↑↓↓←→←→ (коды клавиш pygame). Не публикуется в Кодексе и подсказках.
KONAMI_SEQ = [pygame.K_UP, pygame.K_UP, pygame.K_DOWN, pygame.K_DOWN,
              pygame.K_LEFT, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_RIGHT]
_log = logging.getLogger("crimson_arena")  # старт: версия игры и формат сохранения (шаг 26а)

# --- Инвентарь оружия (шаг 27 E; ТЗ шага 27, задача E п.3) ---
WEAPON_FLOOR_TTL = 20.0     # оружие на полу при полных слотах: секунды до исчезновения (таймер «20, 19, 18…»)
REPLACE_HOLD_S = 0.4        # удержание клавиши замены рядом с дропом, затем цифра 1-4 заменяет слот (ТЗ: 0,4 с)
REPLACE_KEY = pygame.K_f    # клавиша удержания замены (свободна в бою; Q/E заняты, ТЗ: без Q/E)
REPLACE_HINT_TIMES = 3      # подсказка «Слоты заняты» у дропа — при первых N отказах (шаг 27 E, сохранено)
REPLACE_RANGE = 40.0        # px сверх радиуса подбора: на таком расстоянии от дропа работает удержание
# Замена по цифре у дропа при полных слотах (шаг 30.1, п.2): клавиша 1 — «Пистолет не заменяется» (слот не меняется)
SLOT_PROMPT_TEXT = "Занять слот [2–4]"  # слот 1 (пистолет) не заменяется: решение автора, базовое оружие без fallback
SLOTS_FULL_TEXT = "Слоты заняты: жми [2–4], чтобы заменить"
REPLACED_DROP_OFFSET = 48.0  # выбитое оружие падает на 48 px по прицелу: вне радиуса подбора, сразу не подбирается
STATE_PLAYING = "PLAYING"
STATE_PAUSED = "PAUSED"
STATE_UPGRADE = "UPGRADE"

REROLLS_PER_RUN = 1   # клавиша R на экране улучшений: один переброс за забег
SYNERGY_BANNER_S = 2.0  # баннер «СИНЕРГИЯ: …» в HUD, не мешает игре
MONSTER_BANNER_S = 2.6  # баннер презентации нового вида (шаг 30 V): имя вида и строка «опасен»
UPGRADE_CHOICES = 3
STATE_LEVEL_CLEAR = "LEVEL_CLEAR"
STATE_GAME_OVER = "GAME_OVER"
STATE_VICTORY = "VICTORY"
STATE_LEVEL_SELECT = "LEVEL_SELECT"
STATE_SKILL_TREE = "SKILL_TREE"
STATE_CAMP = "CAMP"              # лагерь после «Играть»: герои у костра, класс забега, дерево, выбор уровня
STATE_NAME_ENTRY = "NAME_ENTRY"  # ввод имени для таблицы рекордов
STATE_SETTINGS = "SETTINGS"      # настройки громкости: из главного меню и из паузы
STATE_CODEX = "CODEX"            # Кодекс: оружие и классы, улучшения, бестиарий (шаг 23 B)
CODEX_SCROLL_STEP = 122          # прокрутка Кодекса за шаг: высота ряда карточек с зазором (шаг 23 C)
SETTINGS_STEP = 0.05             # шаг ползунка стрелками (5 %)
_BASE_DASH_SPEED = player_module.DASH_SPEED


class TreeUpgrades(UpgradeManager):
    """
    Улучшения забега + бонусы дерева умений.

    Player читает модификаторы через self.upgrades.*, поэтому бонусы дерева
    подмешиваются здесь, без правки player.py. Бонусы фиксируются на весь забег.
    """

    def __init__(self, bonuses: Dict[str, float]) -> None:
        super().__init__()
        self.b = bonuses

    def damage_mult(self, hp_ratio: float = 1.0) -> float:
        return super().damage_mult(hp_ratio) * self.b["damage_mult"]

    def fire_rate_mult(self) -> float:
        return super().fire_rate_mult() * self.b["fire_rate_mult"]

    def crit_chance(self) -> float:
        return min(0.75, super().crit_chance() + self.b["crit_chance_add"])

    def bullet_speed_mult(self) -> float:
        return super().bullet_speed_mult() * self.b["bullet_speed_mult"]

    def move_speed_mult(self) -> float:
        return super().move_speed_mult() * self.b["move_speed_mult"]

    def dash_cd_mult(self) -> float:
        return super().dash_cd_mult() * self.b["dash_cd_mult"]

    def damage_taken_mult(self) -> float:
        return super().damage_taken_mult() * self.b["damage_taken_mult"]

    def drop_luck_mult(self) -> float:
        return super().drop_luck_mult() * self.b["drop_luck_mult"]

    def ammo_mult(self) -> float:
        return super().ammo_mult() * self.b["ammo_mult"]

    def magnet_radius(self) -> float:
        return super().magnet_radius() + self.b["magnet_radius_add"]

    def xp_mult(self) -> float:
        return super().xp_mult() * self.b["xp_mult"]

    def regen_per_sec(self) -> float:
        return super().regen_per_sec() + self.b["regen_add"]


# Доля чистых вариантов пола при выборе по координатам (остальное — декоративные)
FLOOR_CLEAN_CHANCE_PCT = 60


def floor_variant_index(gx: int, gy: int, level_number: int) -> int:
    """Вариант пола для клетки (gx, gy) уровня: детерминированный хеш, одинаковый от запуска к запуску.

    Чистые варианты (0..2) выпадают примерно в 60% клеток, декоративные (3..7) — в 40%.
    Не используем hash(): для строк он меняется между запусками, поэтому только целочисленная смесь.
    """
    h = ((gx * 0x9E3779B1) ^ (gy * 0x85EBCA77) ^ (level_number * 0xC2B2AE3D)) & 0xFFFFFFFF
    h ^= h >> 16
    h = (h * 0x7FEB352D) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 0x846CA68B) & 0xFFFFFFFF
    h ^= h >> 16
    if h % 100 < FLOOR_CLEAN_CHANCE_PCT:
        return (h >> 8) % FLOOR_CLEAN_VARIANTS
    return FLOOR_CLEAN_VARIANTS + (h >> 8) % (FLOOR_VARIANTS - FLOOR_CLEAN_VARIANTS)


WINDOW_TITLE = "Crimson Arena — шутер на выживание"  # заголовок окна ОС (шаг 30, часть 3, п.7)


def paint_mask_walls(surf: pygame.Surface, rects) -> None:
    """Стены по маске на процедурном полу (ход 39): непроходимые прямоугольники маски — тёмный камень с рамкой.
    Временный вид до новых ИИ-фонов 2560×1440 (фаза 2, решение автора): коллизия идёт от маски, рамка — только видимость."""
    base, edge, rim = (52, 46, 50), (96, 88, 92), (24, 20, 24)
    for (x, y, w, h) in rects:
        surf.fill(base, (x, y, w, h))
        surf.fill(rim, (x, y, w, 3))
        surf.fill(rim, (x, y + h - 3, w, 3))
        surf.fill(rim, (x, y, 3, h))
        surf.fill(rim, (x + w - 3, y, 3, h))
        surf.fill(edge, (x + 3, y + 3, w - 6, 3) if w >= h else (x + 3, y + 3, 3, h - 6))  # подсветка по длинной стороне


def arena_import_floor(pack, base: Optional[pygame.Surface] = None) -> pygame.Surface:
    """Пол импортной арены (ход 31, п.2; ход 32; ход 39).
    С фоном (arena.png): схема v1 — спрайты печатаются поверх фона; схема v2 — arena.png уже содержит спрайты, печать пропускается.
    Без фона (ход 39): пол — переданный процедурный base; спрайты набора печатаются поверх."""
    if pack.background is not None:
        surf = pygame.image.load(pack.background).convert()
    else:
        assert base is not None, "пакет без arena.png: нужен процедурный пол"
        surf = base
    if pack.composed:
        return surf
    cache: dict = {}
    for pl in pack.placements:
        spr = cache.get(pl.sprite)
        if spr is None:
            spr = pygame.image.load(os.path.join(pack.folder, pl.sprite)).convert_alpha()
            cache[pl.sprite] = spr
        surf.blit(spr, (pl.x, pl.y))
    return surf


class Game:
    """Главный класс игры, связывающий все модули."""

    def __init__(self) -> None:
        # Формат микшера задаём ДО инициализации: музыка и SFX используют один буфер
        music.pre_init()  # ДО pygame.init(): 44100 Гц под саундтрек
        pygame.init()
        pygame.display.set_caption(WINDOW_TITLE)
        self.save = SaveManager()  # один экземпляр на игру; до окна — режим экрана берётся из progress.json (шаг 29б)
        self.display_mode = screen_modes.MODE_WINDOW
        self._display = None      # поверхность окна/монитора (W1.1)
        self._layout = None       # раскладка вывода: (tw, th, ox, oy) или None в окне 1:1
        self._apply_display_mode(self.save.display_mode)  # в сохранённом режиме (по умолчанию — полный экран)
        self.clock = pygame.time.Clock()
        # Окно загрузки — только при холодном старте (ассеты ещё не собраны в процессе); повторные Game() — без окна.
        self._handoff: Optional[pygame.Surface] = None  # последний кадр окна: один полупрозрачный кадр перехода в меню
        if not assets_ready():
            res = loading.run_loading(self.screen, show=self._show_logical_frame)  # зам. 1: тот же вывод, что и игра
            if not res.ok:
                raise SystemExit(1)  # ошибка показана на экране, лог записан (см. loading.py)
            self._handoff = res.handoff
        self.assets = generate_all_assets()
        self.camp_scene = self.assets["camp_scene"]  # сцена лагеря, собрана в загрузке
        hud_module.preload_ui_sprites(self.assets)  # не генерировать набор заново в первом кадре магазина
        self.sound = loading.take_prebuilt("sound", SoundManager)  # из окна загрузки, если было
        self.menu_fire = MenuFire(self.assets, self.sound, (SCREEN_W, SCREEN_H))  # живое меню (шаг 29 B)
        self._menu_pending: Optional[Tuple[float, str]] = None  # выстрел по кнопке: (время до перехода, кнопка)
        self._menu_was_open = False  # меню было открыто на прошлом кадре: ствол выбирается при каждом показе
        self._menu_focus = "start"   # фокус клавиатуры (стрелки); по умолчанию «ИГРАТЬ»
        self._menu_keyboard = False  # фокус виден только после стрелок
        self._fade_t = 0.0           # короткий фейд перехода, с
        self.music = loading.take_prebuilt("music", music.MusicManager)  # из окна загрузки, если было
        self.particles = ParticleSystem()
        self.hud = HUD(SCREEN_W, SCREEN_H)
        self.particles.trauma.enabled = self.save.screen_shake  # настройка «Тряска экрана» (шаг 29 A)
        self.hud.alt_theme = self.save.alt_theme  # альтернативная тема (шаг 27 F)
        self.hud.level_assets = self.assets      # миниатюры карточек уровней: те же тайлы, что у уровня (шаг 29 C)
        self._level_focus = 0                    # клавиатурный фокус на выборе уровня (стрелки, шаг 29 C)
        self._level_keyboard = False             # рамка фокуса видна только после стрелок
        self._fade_total = LEVEL_FADE_S          # длительность текущего фейда (для нормировки)
        self._konami_buf: List[int] = []  # последние клавиши в меню для пасхалки (шаг 27 F)
        # Класс на следующий забег: последний выбор из progress.json (неизвестный id — Рядовой)
        self.run_class = self._usable_class(self.save.last_class)
        self._camp_info: Optional[str] = None  # W2.6: открытая панель героя в лагере (класс) или None
        self.best = max(self._load_best(), self.save.best_score)
        # Громкость (ползунки 0..1 из progress.json); базовые уровни менеджеров сохраняют прежний баланс
        self._music_base = self.music.master
        self._sfx_base = self.sound.master_volume
        self.music_volume = self.save.music_volume
        self.sound_volume = self.save.sound_volume
        self._apply_volumes()
        self.settings_return = STATE_MENU          # куда вернуться по Esc из настроек
        self.settings_row = 0                      # активный ползунок: 0 — музыка, 1 — звуки
        self.codex_tab = 0                         # вкладка Кодекса (шаг 23 B)
        self.codex_scroll = 0                      # прокрутка вкладки «Улучшения» в пикселях (шаг 23 C)
        # «встречено в этом забеге» (шаг 23 C): сбрасывается при старте нового забега, не при выходе в меню
        self.run_seen_upgrades: set = set()
        self.run_seen_shop: set = set()
        self.settings_drag: Optional[int] = None   # ряд, за который тянут мышью
        self.state = STATE_MENU
        self.level_idx = 0
        self.floor_surf: Optional[pygame.Surface] = None  # пререндер пола текущего уровня (шаг 29 A)
        self.ambient: Optional[Ambient] = None            # фоновые объекты биома: 20–30 штук (шаг 29 A, п.5)
        self.vignette_t = 0.0                             # таймер пульсации красной виньетки (шаг 29 A, п.6)
        self.vignette = Vignette()                        # плавное угасание на 30% HP и вспышка урона (шаг 30, часть 3, п.6)
        self.diff_idx = 0          # сложность текущего забега (индекс в DIFFICULTIES)
        self.run_level = 0         # уровень, с которого начат текущий забег
        self.run_diff = 0
        self.tree_bonuses: Dict[str, float] = skilltree.compute_bonuses(self.save)
        self.player: Optional[Player] = None
        self.level_rt: Optional[LevelRuntime] = None
        self.monsters: List[Monster] = []
        self._hit_log: List[Tuple[float, float]] = []  # (время забега, урон) за последние DMG_WINDOW_S (шаг 29 E)
        self.corpses: List[Corpse] = []  # трупы (шаг 28 B): без хитбокса, вне self.monsters
        self.player_bullets: List[Bullet] = []
        self.telemetry = RunTelemetry()          # телеметрия забега (шаг 27 A/B): только данные
        self.contours_on = False                 # контуры смертей прошлых забегов видны до первой смерти нового забега (шаг 29 F)
        self._death_freeze_t: Optional[float] = None  # таймер заморозки перед итогами; None — мир идёт (шаг 30.3, 3e)
        self._replace_hold = 0.0                 # сколько секунд удержан F рядом с дропом (шаг 27 E)
        self._replace_pick: Optional[Pickup] = None  # дроп, который заменит слот по цифре (после удержания)
        self._replace_target: Optional[Pickup] = None  # ближайший дроп у игрока (полоска удержания рисуется у него)
        self._weapon_prompt: Optional[Pickup] = None  # дроп рядом при полных слотах: подсказка «Занять слот» (шаг 30.1)
        self._prompt_cache: Dict[str, pygame.Surface] = {}
        self._last_hit: Tuple[str, str] = ("", "")  # (mtype атакующего или "", source) последнего удара по игроку
        self._evo_pending: List[Bullet] = []  # пули эволюций, созданные во время цикла пуль (флашатся после него)
        self._evo_weapon = ""                # оружие прошлого кадра: смена сбрасывает серию Последнего слова
        self.evo_clock = 0.0                 # игровые секунды эволюций (окна попаданий, задержки)
        self.evo_mines: List[dict] = []      # мины Могильщика
        self.evo_beams: List[dict] = []      # ожидающие повторные импульсы Гильотины
        self.guillo_fx: List[dict] = []      # вспышки уже выпущенных импульсов (только вид, шаг 29б)
        self.evo_arcs: List[dict] = []       # дуги Коронного разряда (только визуал)
        self._spore_queue: List[Tuple[float, float, int, float]] = []  # взрывы спор — на следующем кадре
        self._grave_window_end = -1.0        # босс: конец окна, в котором следующие мины — 50%
        self._zero_serial = -1               # рывок, для которого ведётся бюджет разрушений
        self._dash_fx_key = None             # (игрок, dash_serial) последнего рывка со звуком (п.7)
        self._zero_budget = 0
        self.enemy_bullets: List[Bullet] = []
        self.pickups: List[Pickup] = []
        self.upgrade_choices: List[object] = []  # UpgradeDef или EvolutionDef (карточка эволюции)
        self.rerolls_left = REROLLS_PER_RUN  # переброс вариантов повышения: один раз за забег
        self.synergy_banner: Optional[Dict[str, object]] = None
        self.monster_banner: Optional[Dict[str, object]] = None  # презентация вида (шаг 30 V)
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.floor_map: List[List[int]] = []
        self.shop = ShopState()
        self.entries: list = []          # топ для экрана смерти/победы
        self.name_buf = ""               # имя, которое вводят на STATE_NAME_ENTRY
        self.pending_record: Optional[Dict[str, int]] = None  # забег, ждущий записи в таблицу
        self.pending_victory = False     # чем закончится забег после записи
        self.hitstop_frames = 0          # оставшиеся кадры замирания мира после убийства
        self.combo = ComboMeter()        # комбо-множитель очков (сбрасывается при старте уровня и забега)
        # Лужи одного движка: огонь/кислота; target — "player" (вред игроку) или "monsters" (вред врагам)
        self.puddles: List[Dict[str, Union[float, str]]] = []
        self.ice_slow_timer = 0.0        # секунд замедления от Ледяной элиты
        self._last_released = 0          # для стингера старта волны
        self.super_flash_timer = 0.0     # лёгкая вспышка экрана при активации супера
        self.super_flash_dur = 0.25
        self.super_flash_color = (255, 255, 255)
        self.super_flash_alpha = 0
        # Боевой дрон
        self.drone_x = 0.0
        self.drone_y = 0.0
        self.drone_fire_cd = 0.0
        # Гренадерский пояс
        self.belt_timer = GRENADE_BELT_INTERVAL

    # --- Рекорд ---
    def _load_best(self) -> int:
        try:
            with open(BEST_FILE, "r", encoding="utf-8") as f:
                return max(0, int(f.read().strip() or 0))
        except (OSError, ValueError):
            return 0

    def _save_best(self) -> None:
        assert self.player is not None
        if self.player.score > self.best:
            self.best = self.player.score
            try:
                with open(BEST_FILE, "w", encoding="utf-8") as f:
                    f.write(str(self.best))
            except OSError:
                pass
        self.save.update_best_score(self.player.score)

    def _diff(self) -> DiffDef:
        return DIFFICULTIES[self.diff_idx]

    def start_new_run(self, level_idx: Optional[int] = None, diff_idx: Optional[int] = None) -> None:
        """
        Запускает новый забег. Без аргументов — тот же уровень и сложность, что у прошлого забега
        (по умолчанию 1-й уровень, «Рядовой»). Из выбора уровня приходят явные значения.
        """
        if level_idx is not None:
            self.run_level = max(0, min(len(LEVELS) - 1, level_idx))
        if diff_idx is not None:
            self.run_diff = max(0, min(len(DIFFICULTIES) - 1, diff_idx))
        self.diff_idx = self.run_diff
        # Бонусы дерева фиксируются на весь забег: дерево меняется только на своём экране
        self.tree_bonuses = skilltree.compute_bonuses(self.save)
        self.rerolls_left = REROLLS_PER_RUN  # переброс на весь забег
        self.synergy_banner: Optional[Dict[str, object]] = None  # баннер синергии; новый забег без него
        self.monster_banner = None  # презентация вида; новый забег без неё
        start = LEVELS[self.run_level]
        self.run_class = self._usable_class(self.run_class)  # закрытый класс не берётся в забег
        self.player = Player(start.arena_w / 2, start.arena_h / 2)
        self.player.apply_class(self.run_class)  # статы класса до бонусов дерева
        self.player.upgrades = TreeUpgrades(self.tree_bonuses)
        self.player.max_hp += self.tree_bonuses["max_hp_add"]
        self.player.hp = self.player.max_hp
        # Скорость рывка: player.py читает DASH_SPEED из модуля при каждом вызове, поэтому
        # выставляем значение модуля на время забега (столкновения с препятствиями не меняются)
        player_module.DASH_SPEED = _BASE_DASH_SPEED * self.tree_bonuses["dash_speed_mult"]
        self.shop = ShopState()
        self.telemetry = RunTelemetry()   # телеметрия нового забега (шаг 27 A/B)
        self.contours_on = True           # контуры прошлых смертей — до первой смерти этого забега (шаг 29 F)
        self._death_freeze_t = None
        self._last_hit = ("", "")
        self._replace_hold = 0.0
        self._replace_pick = None
        self._replace_target = None
        self._weapon_prompt = None
        self.results_run: Optional[Dict[str, object]] = None  # телеметрия последнего забега для экрана итогов
        self.run_seen_upgrades = set()    # Кодекс (C): новый забег — новое «встречено»
        self.run_seen_shop = set()
        self.entries = []
        self.drone_x = self.player.x
        self.drone_y = self.player.y - 46.0
        self._load_level(self.run_level)
        self.state = STATE_PLAYING
        self.music.start_level(self.level_idx)  # синтез стемов уровня — на старте, не в бою (шаг 29 E)
        self.music.set_state("combat")

    def _load_level(self, idx: int) -> None:
        assert self.player is not None
        self.level_idx = idx
        self.level_rt = LevelRuntime(idx, self.diff_idx)  # ход 26: босс и волны — по сложности забега
        boss_profile = self.level_rt.boss_profile
        if boss_profile is not None:
            prewarm_boss_hue(self.assets["monsters"], boss_profile.hue, boss_profile.role)  # O-30-1 (ход 31): только кадры, которые бой сдвигает
        aw = self.level_rt.level_def.arena_w
        ah = self.level_rt.level_def.arena_h
        # Заряды рывка: базовые (с «Двойным рывком» из магазина) + бонус дерева
        base_charges = DASH_CHARGES_MAX if self.player.shop_rank("double_dash") > 0 else 1
        base_charges = max(base_charges, self.player.base_dash_charges)  # Диверсант: 2 заряда с классом
        self.player.max_dash_charges = base_charges + int(round(self.tree_bonuses["dash_charges_add"]))
        sx, sy = self.level_rt.start_point()  # ход 31, п.2: импортная арена — ближайшая проходимая точка по маске
        self.player.reset_for_new_level(sx, sy)
        # Лечение в начале уровня: доля макс. HP из дерева (поверх восстановления reset_for_new_level)
        self.player.heal(self.player.max_hp * self.tree_bonuses["level_start_heal_add"])
        self.monsters.clear()
        self.corpses.clear()
        self.player_bullets.clear()
        self.hitstop_frames = 0
        self.combo.reset()
        self.puddles = []
        self.evo_mines = []
        self.evo_beams = []
        self.guillo_fx = []
        self.evo_arcs = []
        self._spore_queue = []
        self.ice_slow_timer = 0.0
        self.super_flash_timer = 0.0
        self.enemy_bullets.clear()
        self.pickups.clear()
        self.particles.clear()
        self.belt_timer = GRENADE_BELT_INTERVAL
        cols = aw // 64 + 2
        rows = ah // 64 + 2
        self.floor_map = [[1 if random.random() < 0.22 else 0 for _ in range(cols)] for _ in range(rows)]
        self._bake_level_floor()
        self._update_camera()

    def _bake_level_floor(self) -> None:
        """Пол уровня пререндерится один раз (шаг 29 A): плитки по хэшу клетки; декали штампуются сюда же."""
        lvl = self.level_idx + 1
        tiles = level_tileset(self.assets, lvl)
        rows, cols = len(self.floor_map), len(self.floor_map[0])
        pack = self.level_rt.pack if self.level_rt is not None else None
        if pack is not None and pack.background is not None:
            # ход 31, п.2: импортная арена с фоном arena.png, спрайты печатаются по порядку placements (один раз)
            self.floor_surf = arena_import_floor(pack)
        else:
            self.floor_surf = bake_floor(cols, rows, 64, lambda c, r: tiles[f"floor_{floor_variant_index(c, r, lvl)}"])
            covers = pack is not None and arena_fields.covers_arena(lvl, self.level_rt.level_def.arena_w, self.level_rt.level_def.arena_h)
            if pack is None or covers:
                self._apply_level_field(lvl)  # ход 39: на импортном мире поле — только при полном покрытии (без шва)
            if pack is not None:
                # ход 39: пакет без фона — пол как на L2–L10, стены по маске, предметы набора поверх.
                # Поле покрывает арену (кладбище): живопись уже показывает кромку — плоские стены поверх не рисуются
                # (маска — только коллизия, контур совпадает с кладкой поля).
                if not covers:
                    paint_mask_walls(self.floor_surf, pack.mask_rects)
                self.floor_surf = arena_import_floor(pack, base=self.floor_surf)
        self._apply_obstacle_debug(lvl)  # ход 28: отладка масок; OBSTACLE_DEBUG = none — не рисует
        self.particles.floor_sink = self._stamp_floor
        if pack is not None and pack.background is None:  # ход 39: пакетный мир 2560×1440 — точки фона по площади арены
            aw_, ah_ = self.level_rt.level_def.arena_w, self.level_rt.level_def.arena_h
            self.ambient = Ambient(cols * 64, rows * 64, theme_for_level(lvl), lvl,
                                   count=ambient_count(aw_, ah_))
        else:
            self.ambient = Ambient(cols * 64, rows * 64, theme_for_level(lvl), lvl)  # фон биома, сид — номер уровня

    def _apply_obstacle_debug(self, lvl: int) -> None:
        """Ход 28: отладочный слой клеток масок поверх пола. По умолчанию (none) — ничего не делает;
        маски для логики не используются (препятствия — levels.py)."""
        if obstacles.OBSTACLE_DEBUG == "none" or self.floor_surf is None or self.level_rt is None:
            return
        grid = obstacles.grid_for_level(lvl, self.level_rt.level_def.arena_w, self.level_rt.level_def.arena_h)
        obstacles.draw_debug(self.floor_surf, grid, obstacles.OBSTACLE_DEBUG)

    def _apply_level_field(self, lvl: int) -> None:
        """Ход 27: авторское поле — фон арены поверх процедурного пола. Коллизии, препятствия и волны не меняются.
        Поле покрывает арену (кроп/кратный масштаб); непокрытая полоса остаётся процедурной (см. fields.py)."""
        if not arena_fields.ENABLED:  # решение автора: поля выключены до решения по правилу покоя R120
            return
        assert self.level_rt is not None and self.floor_surf is not None
        layers = arena_fields.level_field_layers(lvl, self.level_rt.level_def.arena_w, self.level_rt.level_def.arena_h)
        if layers is None:
            return
        surf, rect = layers
        self.floor_surf.blit(surf, (0, 0), area=rect)

    def _stamp_floor(self, x: float, y: float, radius: float, kind: str) -> None:
        """Штамп декали в пререндеренный пол (кровь, кислота, воронка)."""
        spr = decal_sprite(kind, max(3, int(radius)))
        self.floor_surf.blit(spr, (int(x) - spr.get_width() // 2, int(y) - spr.get_height() // 2))

    def _update_camera(self) -> None:
        assert self.player is not None and self.level_rt is not None
        aw = self.level_rt.level_def.arena_w
        ah = self.level_rt.level_def.arena_h
        target_x = self.player.x - SCREEN_W / 2
        target_y = self.player.y - SCREEN_H / 2
        self.cam_x = max(0.0, min(max(0.0, aw - SCREEN_W), target_x))
        self.cam_y = max(0.0, min(max(0.0, ah - SCREEN_H), target_y))

    def _apply_difficulty(self, m: Monster) -> None:
        """
        Сложность поверх уровня: HP и скорость. Монстры уровня уже несут hp_scale/speed_scale
        уровня, поэтому множим только на сложность. Босс создаётся LevelRuntime с масштабом 1.0,
        поэтому для него уровень применяем здесь.
        """
        assert self.level_rt is not None
        diff = self._diff()
        hp_f = diff.hp_mult
        speed_f = diff.speed_mult
        if m.mtype == "boss":
            lvl = self.level_rt.level_def
            hp_f *= lvl.hp_scale * lvl.boss_hp_mult  # ход 26: множитель босса по расписанию сложности
            speed_f *= lvl.speed_scale
        m.max_hp *= hp_f
        m.hp *= hp_f
        m.speed *= speed_f

    def _coin_value(self, base: int) -> int:
        """Монеты: бонус дерева (coin_mult) и награда сложности (reward_mult)."""
        if base <= 0:
            return 0
        cls_mult = self.player.coin_mult if self.player is not None else 1.0  # Барабанщик: +25%
        return max(1, int(round(base * self.tree_bonuses["coin_mult"] * self._diff().reward_mult * cls_mult)))

    def _spawn_minion(self, mtype: str, x: float, y: float) -> None:
        assert self.level_rt is not None
        minion = Monster(
            mtype,
            x,
            y,
            hp_scale=self.level_rt.level_def.hp_scale,
            speed_scale=self.level_rt.level_def.speed_scale,
            elite=False,  # слуги Владыки не бывают элитными
        )
        self._apply_difficulty(minion)
        self.monsters.append(minion)

    def _drain_monster_events(self, m: Monster) -> None:
        """События новых видов (шаг 30): монстр пишет их в m.events, здесь — побочные эффекты."""
        for ev in m.events:
            if ev[0] == "land":
                self._burrow_land(m, float(ev[1]), float(ev[2]))
            elif ev[0] == "dive_hit":
                self._wasp_hit(m)
            elif ev[0] == "squeal":
                self.sound.play("wasp_squeal")  # визг телеграфа веспы (шаг 30 M3)
        m.events.clear()

    def _wasp_hit(self, m: Monster) -> None:
        """Попадание пикирования Веспы (ТЗ M3): контактный урон зомби × 1.2, одиночный, толчок от веспы."""
        if self.player is None:
            return
        self.particles.spawn_death_burst(m.x, m.y, burst_color(m.mtype))
        self.particles.add_shake(8.0, 0.2)
        dx, dy = self.player.x - m.x, self.player.y - m.y
        dd = math.hypot(dx, dy) or 1.0
        push = m.spec.push_force
        dmg_scale = 1.0 + 0.22 * self.level_idx  # та же шкала, что у контакта
        self._hit_player(
            Damage(
                MN.WASP_ZOMBIE_CONTACT * MN.WASP_HIT_MULT * dmg_scale * m.dmg_mult(),
                owner=OWNER_MONSTER, source=SOURCE_CONTACT,
                kx=(dx / dd) * push, ky=(dy / dd) * push,
            ),
            shake=(8.0, 0.2),
            attacker=m.mtype,
        )

    def _burrow_land(self, m: Monster, x: float, y: float) -> None:
        """Приземление Рыхлителя (ТЗ M1): урон игроку по площади радиусом 70 px.

        Центр маркера не ближе 70 px к игроку, поэтому стоящий на месте игрок попадает краем круга,
        а тот, кто сделал шаг по ходу маркера, уходит. Урон = контактный урон танка × 0.8 (×
        множитель уровня и баффа, как у контакта).
        """
        if self.player is None:
            return
        self.particles.spawn_death_burst(x, y, burst_color(m.mtype))
        self.particles.add_shake(6.0, 0.2)
        self.sound.play("hit")
        d = math.hypot(self.player.x - x, self.player.y - y)
        if d > MN.BURROW_BLAST_R + self.player.radius:
            return
        dx, dy = self.player.x - x, self.player.y - y
        dd = d or 1.0
        push = MONSTER_SPECS["tank"].push_force  # толчок как у танка (тот же «вид» удара)
        dmg_scale = 1.0 + 0.22 * self.level_idx    # та же шкала, что у контакта (см. цикл контактного урона)
        self._hit_player(
            Damage(
                MN.BURROW_TANK_CONTACT * MN.BURROW_LAND_MULT * dmg_scale * m.dmg_mult(),
                owner=OWNER_MONSTER, source=SOURCE_EXPLOSION, kind=KIND_BLAST,
                kx=(dx / dd) * push, ky=(dy / dd) * push,
            ),
            shake=(10.0, 0.25),
            attacker=m.mtype,
        )

    def _hit_monster(self, m: Monster, dmg: Damage, fx: HitFx = HitFx()) -> bool:
        """Единая точка урона по монстру (шаг 24 B). Возвращает True, если монстр погиб."""
        if m.burrowed:
            # Рыхлитель под землёй (шаг 30 M1): обычный урон не попадает, взрыв (KIND_BLAST) — ×0.3
            if dmg.kind != KIND_BLAST:
                return False
            dmg = replace(dmg, amount=dmg.amount * MN.BURROW_BLAST_MULT)
        d = dmg.effective(m.mtype == "boss")
        if d.owner != OWNER_MONSTER:
            self.telemetry.add_damage(d.source, d.amount)  # телеметрия: урон по группам (шаг 27 B)
        killed = m.take_damage(d.amount, d.kx, d.ky, d.crit)
        if fx.blood > 0:
            bx, by = fx.blood_pos if fx.blood_pos is not None else (m.x, m.y)
            self.particles.spawn_blood(bx, by, fx.blood_angle, fx.blood, killed)
        if fx.number:
            self.particles.spawn_hit_number(
                m.x, m.y, int(m.incoming_damage(d.amount, d.kx, d.ky)), d.crit, radius=m.radius
            )
        if fx.text_color is not None:
            self.particles.spawn_damage_text(m.x, m.y, str(int(d.amount)), False, fx.text_color)
        if killed:
            self._on_monster_killed(m, lifesteal=d.lifesteal)
        return killed

    # ------------------------------------------------------------------
    # Эволюции оружия (шаг 24 D). Все удары — через _hit_monster / точку урона.
    # ------------------------------------------------------------------
    def _bastion_armed(self) -> bool:
        """Периметр Бастиона активен: миниган на полном разгоне с эволюцией."""
        p = self.player
        return p is not None and p.evolved.get("minigun") == "bastion" and p.current_weapon == "minigun" and p.spinup >= 0.99

    def _bastion_step(self, dt: float) -> None:
        """Импульс периметра каждые 0.6 с на полном разгоне; −15% скорости, пока периметр активен."""
        p = self.player
        armed = self._bastion_armed()
        p.evo_speed_mult = (1.0 - BASTION_SLOW) if armed else 1.0
        if not armed:
            p.bastion_cd = 0.0
            return
        p.bastion_cd += dt
        if p.bastion_cd < BASTION_PULSE_INTERVAL:
            return
        if p.ammo.get("minigun", 0) < BASTION_AMMO:
            p.bastion_cd = BASTION_PULSE_INTERVAL  # импульс ждёт патроны и не копится
            return
        p.bastion_cd -= BASTION_PULSE_INTERVAL
        p.ammo["minigun"] = p.ammo.get("minigun", 0) - BASTION_AMMO
        self._bastion_pulse()

    def _bastion_pulse(self) -> None:
        """Восемь снарядов по кругу, дальность BASTION_RANGE. Один монстр — один раз за импульс."""
        p = self.player
        spec = WEAPONS["minigun"]
        attack = {"ids": set(), "blasts": 0}
        for i in range(BASTION_PULSES):
            ang = math.tau * i / BASTION_PULSES
            b = make_bullet(spec, p.x, p.y, ang, spec.damage * BASTION_DAMAGE, BASTION_SPEED)
            b.life = BASTION_RANGE / BASTION_SPEED
            b.secondary = True  # без крита и вампиризма; боссам — 50% по общему правилу
            b.attack = attack
            b.base_damage = spec.damage
            self.player_bullets.append(b)

    def _update_evolutions(self, dt: float, moved: bool) -> None:
        """Шаг эволюций: серия, Бастион, Беглый огонь, мины и повторные импульсы (шаги 24-25)."""
        p = self.player
        if p is None:
            return
        self.evo_clock += dt
        if p.current_weapon != self._evo_weapon:
            self._evo_weapon = p.current_weapon
            p.last_word_streak = 0
        self._bastion_step(dt)
        self._wildfire_step(dt, moved)
        self._update_mines(dt)
        self._update_beams()
        self._update_guillo_fx(dt)
        self._update_spores(dt)

    def _wildfire_step(self, dt: float, moved: bool) -> None:
        """«Беглый огонь» стреляет на ходу по ближайшему врагу."""
        p = self.player
        if p.evolved.get("smg") != "wildfire" or p.current_weapon != "smg" or not moved:
            p.wildfire_cd = 0.0  # на месте не стреляет и не копит
            return
        p.wildfire_cd += dt
        if p.wildfire_cd < WILDFIRE_INTERVAL:
            return
        found = nearest_targets(p.x, p.y, self.monsters, WILDFIRE_RANGE, set(), 1)
        if not found:
            p.wildfire_cd = WILDFIRE_INTERVAL  # готов, ждёт цель в радиусе
            return
        p.wildfire_cd -= WILDFIRE_INTERVAL
        t = found[0]
        ang = math.atan2(t.y - p.y, t.x - p.x)
        side = p.wildfire_side
        p.wildfire_side = -side
        ox = -math.sin(ang) * WILDFIRE_SIDE_OFFSET * side
        oy = math.cos(ang) * WILDFIRE_SIDE_OFFSET * side
        spec = WEAPONS["smg"]
        bullet = make_bullet(spec, p.x + ox, p.y + oy, ang, spec.damage * WILDFIRE_DAMAGE, spec.bullet_speed)
        bullet.secondary = True  # без крита, вампиризма и цепей; боссам 50%
        bullet.base_damage = spec.damage
        self.player_bullets.append(bullet)
        self.sound.play("shoot_smg", 0.5)


    # ------------------------------------------------------------------
    # Могильщик: мины
    # ------------------------------------------------------------------
    def _explode_or_land(self, b: Bullet) -> None:
        """Конец полёта гранаты: у Могильщика — мина на месте, иначе — обычный взрыв."""
        if b.evo == "gravedigger" and not b.secondary:
            self._grave_land(b)
        else:
            self._handle_explosion(b.x, b.y, b.explosion_radius, b.damage, False, True)
            if b.evo == "doom" and not b.secondary:
                self._doom_fire(b.x, b.y, b.base_damage)

    def _grave_land(self, b: Bullet) -> None:
        """Граната упала (монстр, стена или конец полёта) — мина на этом месте, взрыва нет."""
        if len(self.evo_mines) >= GRAVE_MAX:
            self._grave_detonate(self.evo_mines.pop(0))  # седьмая детонирует старейшую
        x = max(4.0, min(self.level_rt.level_def.arena_w - 4.0, b.x))
        y = max(4.0, min(self.level_rt.level_def.arena_h - 4.0, b.y))
        self.evo_mines.append({"x": x, "y": y, "age": 0.0, "fuse": -1.0, "base": b.base_damage})
        self.particles.spawn_damage_text(b.x, b.y - 10, "МИНА", color=(255, 170, 90))

    def _update_mines(self, dt: float) -> None:
        """Мина активна через GRAVE_ARM; запал GRAVE_FUSE при враге в GRAVE_TRIGGER; жизнь GRAVE_LIFE."""
        if not self.evo_mines:
            return
        alive = [m for m in self.monsters if not m.dead]
        boom: List[dict] = []
        for mine in self.evo_mines:
            mine["age"] += dt
            if mine["fuse"] < 0.0 and mine["age"] >= GRAVE_ARM:
                if any(math.hypot(m.x - mine["x"], m.y - mine["y"]) <= GRAVE_TRIGGER for m in alive):
                    mine["fuse"] = 0.0
            if mine["fuse"] >= 0.0:
                mine["fuse"] += dt
                if mine["fuse"] >= GRAVE_FUSE:
                    boom.append(mine)
                    continue
            if mine["age"] >= GRAVE_LIFE:
                boom.append(mine)
        for mine in boom:
            self.evo_mines.remove(mine)
            self._grave_detonate(mine)

    def _grave_detonate(self, mine: dict) -> None:
        self._evo_blast(mine["x"], mine["y"], WEAPONS["grenade"].explosion_radius, GRAVE_DAMAGE * mine["base"])

    def _evo_blast(self, x: float, y: float, radius: float, amount: float) -> None:
        """Взрыв мины: полный урон в радиусе. Босс: первый удар полный, удары в окне GRAVE_BOSS_WINDOW — 50%."""
        self.particles.spawn_explosion(x, y, radius, color=(255, 170, 90))
        self.sound.play("explosion", 0.5)
        for m in list(self.monsters):
            if m.dead or not circle_hit(x, y, radius, m.x, m.y, m.radius):
                continue
            dx = m.x - x
            dy = m.y - y
            d = math.hypot(dx, dy) or 1.0
            amt = amount
            if m.mtype == "boss":
                if self.evo_clock > self._grave_window_end:
                    self._grave_window_end = self.evo_clock + GRAVE_BOSS_WINDOW
                else:
                    amt *= GRAVE_BOSS_MULT
            self._hit_monster(
                m,
                Damage(amt, source=SOURCE_EVOLUTION, kind=KIND_BLAST, kx=(dx / d) * 200.0, ky=(dy / d) * 200.0),
                HitFx(blood=6, blood_angle=math.atan2(dy, dx), number=True),
            )

    # ------------------------------------------------------------------
    # Гильотина: повторные импульсы по следу луча
    # ------------------------------------------------------------------
    def _guillotine_register(self, b: Bullet) -> None:
        """Луч выпущен: след на линии, импульс через GUILLO_DELAY. Больше GUILLO_MAX — старейший сразу."""
        b.beam_logged = True
        speed = math.hypot(b.vx, b.vy) or 1.0
        if len(self.evo_beams) >= GUILLO_MAX:
            self._guillotine_fire(self.evo_beams.pop(0))
        self.evo_beams.append({
            "x": b.x, "y": b.y, "dx": b.vx / speed, "dy": b.vy / speed,
            "len": min(speed * b.life, GUILLO_MAX_LEN), "t": self.evo_clock + GUILLO_DELAY, "base": b.base_damage,
        })

    def _update_beams(self) -> None:
        if not self.evo_beams:
            return
        due = [bm for bm in self.evo_beams if self.evo_clock >= bm["t"]]
        for bm in due:
            self.evo_beams.remove(bm)
            self._guillotine_fire(bm)

    def _update_guillo_fx(self, dt: float) -> None:
        """Вспышки импульсов гаснут за GUILLO_FLASH_S. Только вид: список не влияет на урон."""
        if not self.guillo_fx:
            return
        for fx in self.guillo_fx:
            fx["t"] += dt
        self.guillo_fx = [fx for fx in self.guillo_fx if fx["t"] < GUILLO_FLASH_S]

    def _guillotine_fire(self, bm: dict) -> None:
        """Импульс пробивает всех врагов на линии. Без крита, вампиризма и новых эффектов.
        Вид (шаг 29б): яркая вспышка по линии удара, гаснет за GUILLO_FLASH_S; новых поверхностей нет."""
        x0, y0, dx, dy, length = bm["x"], bm["y"], bm["dx"], bm["dy"], bm["len"]
        self.guillo_fx.append({"x": x0, "y": y0, "dx": dx, "dy": dy, "len": min(length, 900.0), "t": 0.0})
        self.sound.play("hit")
        self.particles.spawn_muzzle_flash(x0, y0, math.atan2(dy, dx), (120, 230, 255))
        for m in list(self.monsters):
            if m.dead:
                continue
            rx = m.x - x0
            ry = m.y - y0
            t = rx * dx + ry * dy
            if t < 0.0 or t > length or abs(rx * dy - ry * dx) > m.radius + GUILLO_HALF_WIDTH:
                continue
            amt = bm["base"] * GUILLO_DAMAGE * (GUILLO_BOSS if m.mtype == "boss" else 1.0)
            self._hit_monster(
                m,
                Damage(amt, source=SOURCE_EVOLUTION, crit=False, lifesteal=False, kx=dx * 60.0, ky=dy * 60.0),
                HitFx(blood=4, blood_angle=math.atan2(dy, dx), number=True),
            )

    # ------------------------------------------------------------------
    # Абсолютный ноль: «Хрупкость» и ледяная оболочка
    # ------------------------------------------------------------------
    def _frost_on_hit(self, m: Monster) -> None:
        """Попадание криопушки (игрока, не дрона). ZERO_HITS за ZERO_WINDOW — хрупкость."""
        if m.dead:
            return
        now = self.evo_clock
        m.frost_hits = [t for t in m.frost_hits if now - t <= ZERO_WINDOW]
        m.frost_hits.append(now)
        if len(m.frost_hits) < ZERO_HITS or m.frost_t > 0.0 or m.frost_cd > 0.0:
            return
        boss = m.mtype == "boss"
        m.frost_hits = []
        m.frost_t = ZERO_DURATION
        m.frost_slow = frost_slow_for(m.elite, boss)
        m.shell = not boss  # у боссов оболочки нет, только замедление
        self.particles.spawn_damage_text(m.x, m.y - 30, "ХРУПКОСТЬ", color=(170, 235, 255))

    def _player_frames(self) -> dict:
        """Кадры игрока с учётом скина класса (шаг 28 C); неизвестный класс — базовые кадры."""
        skins = self.assets.get("player_classes", {})
        return skins.get(self.player.char_class, self.assets["player"])

    def _update_dash_fx(self) -> None:
        """Взмах у ног (п.7): один раз на старт рывка — по смене dash_serial, а не на каждый кадр.
        play_fx берёт только свободный канал: выстрелы и взрывы этот звук не прерывает."""
        prev = self._dash_fx_key
        if prev is not None and prev[0] is self.player and prev[1] == self.player.dash_serial:
            return
        self._dash_fx_key = (self.player, self.player.dash_serial)  # ссылка, а не id: id может повториться
        if self.player.dash_timer > 0.0:
            self.sound.play_fx("dash", 0.5)

    def _evo_dash_shatter(self, x0: float, y0: float, is_dashing: bool) -> None:
        """Рывок проходит ближе ZERO_SHATTER_RANGE к цели с оболочкой — оболочка разбита.

        До ZERO_SHATTER_MAX_PER_DASH разрушений за один рывок (бюджет сбрасывается по dash_serial)."""
        p = self.player
        if p is None or not is_dashing:
            return
        if self._zero_serial != p.dash_serial:
            self._zero_serial = p.dash_serial
            self._zero_budget = 0
        for m in list(self.monsters):
            if self._zero_budget >= ZERO_SHATTER_MAX_PER_DASH:
                break
            if m.dead or not m.shell or m.frost_t <= 0.0:
                continue
            if segment_distance(m.x, m.y, x0, y0, p.x, p.y) <= ZERO_SHATTER_RANGE:
                self._zero_shatter(m)

    def _zero_shatter(self, m: Monster) -> None:
        self._zero_budget += 1
        m.shell = False
        m.frost_cd = ZERO_RECAST_COOLDOWN
        m.coin_mult = ZERO_COIN_MULT  # монеты с этой цели x2
        self.particles.spawn_damage_text(m.x, m.y - 30, "ОБОЛОЧКА РАЗБИТА", color=(170, 235, 255))
        self._hit_monster(
            m, Damage(ZERO_SHATTER_DAMAGE, source=SOURCE_EVOLUTION, secondary=True),
            HitFx(blood=5, blood_angle=0.0, number=True),
        )
        for n in list(self.monsters):
            if n is m or n.dead:
                continue
            if math.hypot(n.x - m.x, n.y - m.y) <= ZERO_SHATTER_SPLASH_RANGE:
                self._hit_monster(n, Damage(ZERO_SHATTER_SPLASH, source=SOURCE_EVOLUTION, secondary=True), HitFx(number=True))

    # ------------------------------------------------------------------
    # Третья волна (шаг 26 B): Судный день, Коронный разряд, Чёрная плесень.
    # Урон — через _hit_monster (точка урона); вторичные удары — secondary=True.
    # ------------------------------------------------------------------
    def _doom_fire(self, x: float, y: float, base: float) -> None:
        """Ракета взорвалась: горящий участок на месте взрыва (лужа огня, бьёт монстров)."""
        self.add_puddle(x, y, "fire", "monsters", DOOM_FIRE_S, DOOM_FIRE_R, DOOM_FIRE_DAMAGE * base, DOOM_TICK,
                        owner="doom", cap=DOOM_MAX_PUDDLES)

    def _doom_on_death(self, m: Monster) -> None:
        """Горящий враг погиб на участке «Судного дня»: огонь прыгает на ближайшего врага в радиусе (один прыжок)."""
        src = [
            p for p in self.puddles
            if p["owner"] == "doom" and math.hypot(m.x - float(p["x"]), m.y - float(p["y"])) < float(p["r"]) + m.radius
        ]
        if not src:
            return
        near = [t for t in self.monsters if not t.dead and t is not m and math.hypot(t.x - m.x, t.y - m.y) <= DOOM_JUMP_RANGE]
        if not near:
            return
        t = min(near, key=lambda q: math.hypot(q.x - m.x, q.y - m.y))
        dmg = max(float(p["dmg"]) for p in src)
        # прыжковый участок владеет owner="doom_jump": его смерть не запускает следующий прыжок
        self.add_puddle(t.x, t.y, "fire", "monsters", DOOM_JUMP_FIRE_S, DOOM_FIRE_R, dmg, DOOM_TICK,
                        owner="doom_jump", cap=DOOM_MAX_PUDDLES)

    def _corona_charge(self, m: Monster, base: float) -> None:
        """Попадание плазмы по врагу. Третье — разряд на ближайших врагов; после разряда — перезарядка."""
        if m.corona_cd > 0.0:
            return
        m.corona_hits += 1
        if m.corona_hits < CORONA_HITS:
            return
        m.corona_hits = 0
        m.corona_cd = CORONA_COOLDOWN
        near = sorted(
            (t for t in self.monsters if not t.dead and t is not m and math.hypot(t.x - m.x, t.y - m.y) <= CORONA_RANGE),
            key=lambda t: math.hypot(t.x - m.x, t.y - m.y),
        )[:CORONA_JUMPS]
        dmg = corona_jump_damage(base)
        for t in near:
            dx = t.x - m.x
            dy = t.y - m.y
            d = math.hypot(dx, dy) or 1.0
            self.evo_arcs.append({"x0": m.x, "y0": m.y, "x1": t.x, "y1": t.y, "t": self.evo_clock + CORONA_ARC_S})
            self._hit_monster(
                t,
                Damage(dmg, source=SOURCE_EVOLUTION, secondary=True, kx=(dx / d) * 120.0, ky=(dy / d) * 120.0),
                HitFx(text_color=(140, 200, 255)),
            )

    def _spore_infect(self, m: Monster, base: float) -> None:
        """Стак заражения (до SPORE_MAX). base — базовый урон кислоты, от которого считается взрыв спор."""
        m.infect = infect_stacks(m.infect)
        m.infect_base = base

    def _update_spores(self, dt: float) -> None:
        """Перезарядка зарядов, дуги разряда и взрывы спор погибших (взрыв — на следующем кадре после смерти)."""
        for m in self.monsters:
            if not m.dead and m.corona_cd > 0.0:
                m.corona_cd = max(0.0, m.corona_cd - dt)
        if self.evo_arcs:
            self.evo_arcs = [a for a in self.evo_arcs if a["t"] > self.evo_clock]
        if not self._spore_queue:
            return
        queue, self._spore_queue = self._spore_queue, []
        for x, y, stacks, base in queue:
            dmg = spore_burst_damage(stacks, base)
            self.particles.spawn_explosion(x, y, SPORE_RADIUS, color=(150, 255, 80))
            self.sound.play("explosion", 0.4)
            for v in list(self.monsters):
                if v.dead or math.hypot(v.x - x, v.y - y) > SPORE_RADIUS + v.radius:
                    continue
                self._spore_infect(v, base)  # стак получают все в радиусе, в том числе тот, кто погибнет от взрыва
                dx = v.x - x
                dy = v.y - y
                d = math.hypot(dx, dy) or 1.0
                self._hit_monster(
                    v,
                    Damage(dmg, source=SOURCE_EVOLUTION, secondary=True, kx=(dx / d) * 120.0, ky=(dy / d) * 120.0),
                    HitFx(blood=4, blood_angle=math.atan2(dy, dx), number=True),
                )

    def _evo_on_hit(self, b: Bullet, m: Monster, killed: bool) -> None:
        """Эффекты эволюций на попадании: серия и рикошет «Последнего слова», осколки «Мясорубки»."""
        if self.player is None or not b.evo:
            return
        if b.evo == "last_word":
            if not b.secondary:
                self.player.last_word_streak += 1
                if self.player.last_word_streak >= LAST_WORD_STREAK:
                    self.player.last_word_streak = 0
                    self.player.last_word_guaranteed = True
                    self.particles.spawn_damage_text(
                        self.player.x, self.player.y - 46, "КРИТ ГАРАНТИРОВАН", color=(255, 226, 110)
                    )
                if b.is_crit and b.attack is not None:
                    for t in nearest_targets(m.x, m.y, self.monsters, LAST_WORD_RANGE, b.attack["ids"], LAST_WORD_TARGETS):
                        self._evo_pending.append(self._evo_bullet(m.x, m.y, t, b, LAST_WORD_BOUNCES))
            elif b.bounces_left > 0 and b.attack is not None:
                for t in nearest_targets(m.x, m.y, self.monsters, LAST_WORD_RANGE, b.attack["ids"], 1):
                    self._evo_pending.append(self._evo_bullet(m.x, m.y, t, b, b.bounces_left - 1))
        elif b.evo == "meat_grinder" and not b.secondary and killed:
            self._meat_grinder_burst(m, b)
        elif b.evo == "absolute_zero" and not b.secondary and b.source != SOURCE_DRONE:
            self._frost_on_hit(m)
        elif b.evo == "corona" and not b.secondary:
            self._corona_charge(m, b.base_damage)

    def _evo_bullet(self, x: float, y: float, target: Monster, src: Bullet, bounces: int) -> Bullet:
        """Вторичная пуль «Последнего слова»: 60% некритического урона, летит в цель."""
        speed = math.hypot(src.vx, src.vy) or 780.0
        ang = math.atan2(target.y - y, target.x - x)
        return Bullet(
            x=x, y=y, vx=math.cos(ang) * speed, vy=math.sin(ang) * speed, angle=ang,
            radius=src.radius, damage=LAST_WORD_DAMAGE_MULT * src.base_damage,
            pierce_left=0, explosion_radius=0.0, knockback=0.0,
            sprite_key=src.sprite_key, color=src.color, is_crit=False,
            secondary=True, evo=src.evo, attack=src.attack, bounces_left=bounces,
            base_damage=src.base_damage, source=src.source,
        )

    def _meat_grinder_burst(self, m: Monster, b: Bullet) -> None:
        """«Мясорубка»: дробь убила вплотную — 8 осколков по кругу. До 3 взрывов за выстрел."""
        p = self.player
        if p is None or b.attack is None or b.attack["blasts"] >= MEAT_BLASTS_PER_SHOT:
            return
        if math.hypot(m.x - p.x, m.y - p.y) > MEAT_RANGE:
            return
        b.attack["blasts"] += 1
        life = MEAT_SHRAPNEL_RANGE / MEAT_SHRAPNEL_SPEED
        for i in range(MEAT_SHRAPNEL):
            ang = 2.0 * math.pi * i / MEAT_SHRAPNEL
            self._evo_pending.append(Bullet(
                x=m.x, y=m.y, vx=math.cos(ang) * MEAT_SHRAPNEL_SPEED, vy=math.sin(ang) * MEAT_SHRAPNEL_SPEED,
                angle=ang, radius=3.0, damage=MEAT_SHRAPNEL_DAMAGE * b.base_damage,
                pierce_left=0, explosion_radius=0.0, knockback=0.0,
                sprite_key=b.sprite_key, color=b.color, is_crit=False, life=life,
                secondary=True, evo="", attack=b.attack, base_damage=b.base_damage, source=b.source,
            ))
        self.particles.spawn_explosion(m.x, m.y, 36.0)
        self.sound.play("explosion", 0.5)

    def _hit_freeze_target(self, m: Monster, kind: str) -> None:
        """Замирание цели попадания: ≤1 кадр (W3.1; раньше 25/50/90 мс по типу), кулдаун 120 мс у самой цели (шаг 30.1, P0).

        Раньше хит-стоп останавливал весь мир, и все монстры вокруг стояли, пока босса бьют.
        Теперь пауза у монстра, в которого попали; остальные идут дальше. Урон не меняется."""
        if not juice_fx.VISUAL_JUICE or m.hit_cool > 0.0:
            return
        m.hit_freeze = max(m.hit_freeze, HIT_FREEZE_MONSTER_S)  # W3.1: было 25/50/90 мс по типу; теперь ≤1 кадр
        m.hit_cool = HITSTOP_COOLDOWN_S

    def _juice_on_hit(self, m: Monster, b, kx: float, ky: float) -> None:
        """Сок попадания (шаг 29 A): направленные искры от места удара (назад, к стрелку);
        если щит принял удар спереди — отдельная дуга и звон. Ничего не влияет на урон."""
        back = math.atan2(-b.vy, -b.vx)  # искры летят назад, против направления пули
        kind = "boss" if m.mtype == "boss" else ("elite" if m.elite else "normal")
        self._hit_freeze_target(m, kind)  # замирает только цель попадания (шаг 30.1, P0)
        color = (255, 90, 70) if b.is_crit else (255, 236, 170)
        self.particles.sparks.emit(b.x, b.y, back, color)
        if m.mtype == "shield":
            mult = m.directional_mult(kx, ky)
            self.telemetry.add_shield_hit(b.damage, b.damage * (1.0 - min(1.0, mult)))  # подсказка D (шаг 29)
            if mult < 1.0:
                self.particles.arcs.emit(m.x, m.y, back)   # дуга на стороне щита
                self.sound.play_fx("shield_block", 0.5)     # звон заблокированного удара

    def _death_marks_for_level(self, level_num: int) -> List[Dict[str, float]]:
        """Контуры прошлых смертей этого уровня (шаг 29 F). Чистая выборка из progress.json."""
        return [mk for mk in self.save.death_marks if mk["level"] == level_num]

    def _draw_death_contours(self, cx: float, cy: float) -> None:
        """Пунктирные контуры мест прошлых смертей; только рисование, на бой не влияет (шаг 29 F)."""
        if not self.contours_on or self.level_rt is None or self.state != STATE_PLAYING:
            return
        theme = theme_for_level(self.level_idx + 1)  # тон и α — по теме уровня (шаг 30.3, 3e)
        spr = death_contour_sprite(theme)
        half = spr.get_width() // 2
        for mk in self._death_marks_for_level(self.level_idx + 1):  # номер уровня как у смерти (reached_level)
            self.screen.blit(spr, (int(mk["x"] - cx) - half, int(mk["y"] - cy) - half))

    def _draw_death_marker_on_player(self, cx: float, cy: float, aw: int, ah: int) -> None:
        """W1.3 (решение автора, вариант А): маркер смерти E2 поверх тела героя.
        Метка накладывается только там, где непрозрачен кадр героя (маска по альфе), поэтому ящики и стены
        под ногами не перекрываются (правило 3e). Клип — прямоугольник арены. Только рисование."""
        if self._death_freeze_t is None or self.player is None or self.state != STATE_PLAYING:
            return
        frame = self.player.current_frame(self._player_frames())
        fw, fh = frame.get_width(), frame.get_height()
        fx = int(self.player.x - cx) - fw // 2
        fy = int(self.player.y - cy) - fh // 2
        spr = death_marker_sprite()
        mx = int(self.player.x - cx) - spr.get_width() // 2 - fx
        my = int(self.player.y + DEATH_MARKER_DY - cy) - spr.get_height() // 2 - fy
        layer = pygame.Surface((fw, fh), pygame.SRCALPHA)
        layer.fill((0, 0, 0, 0))
        layer.blit(spr, (mx, my))
        body = pygame.mask.from_surface(frame).to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))
        layer.blit(body, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)  # альфа метки только там, где тело
        old_clip = self.screen.get_clip()
        self.screen.set_clip(pygame.Rect(int(-cx), int(-cy), aw, ah).clip(self.screen.get_rect()))
        self.screen.blit(layer, (fx, fy))
        self.screen.set_clip(old_clip)

    def _draw_death_marker(self, cx: float, cy: float, aw: int, ah: int) -> None:
        """Наземный маркер текущей смерти E2 под ногами игрока, в заморозке до итогов (шаг 30.3, 3e).
        Рисуется сразу после пола и до рамки и препятствий: стены и ящики его перекрывают.
        Клип — прямоугольник арены: за пределами арены метка не рисуется. Только рисование."""
        if self._death_freeze_t is None or self.player is None or self.state != STATE_PLAYING:
            return
        spr = death_marker_sprite()
        x = int(self.player.x - cx) - spr.get_width() // 2
        y = int(self.player.y + DEATH_MARKER_DY - cy) - spr.get_height() // 2
        old_clip = self.screen.get_clip()
        self.screen.set_clip(pygame.Rect(int(-cx), int(-cy), aw, ah).clip(self.screen.get_rect()))
        self.screen.blit(spr, (x, y))
        self.screen.set_clip(old_clip)

    def _update_music_intensity(self) -> None:
        """Раз в кадр: интенсивность для стемов музыки (шаг 29 E). Без аллокаций: окно урона — короткий список."""
        if self.player is None:
            return
        now = self.telemetry.run_time
        while self._hit_log and now - self._hit_log[0][0] > music.DMG_WINDOW_S:
            self._hit_log.pop(0)
        dmg_window = sum(a for _t, a in self._hit_log)
        max_hp = max(1.0, float(self.player.max_hp))
        enemies = 0
        boss = False
        for m in self.monsters:
            if m.dead:
                continue
            if m.mtype == "boss":
                boss = True
            else:
                enemies += 1
        self.music.set_intensity_inputs(enemies, dmg_window / max_hp, boss, self.player.hp / max_hp)

    def _hit_player(self, dmg: Damage, shake: Tuple[float, float], attacker: str = "") -> bool:
        """Единая точка урона по игроку (шаг 24 B). Возвращает True, если урон прошёл.
        attacker — mtype монстра-стрелка, если известен (телеметрия смерти, шаг 27 A)."""
        if self.player is None:
            return False
        if self.player.take_damage(dmg.amount, dmg.kx, dmg.ky):
            self._last_hit = (attacker, dmg.source)
            self._hit_log.append((self.telemetry.run_time, float(dmg.amount)))  # окно урона за 5 с для музыки (шаг 29 E)
            self.vignette.on_damage(float(dmg.amount))  # вспышка по краям при получении урона (шаг 30, часть 3, п.6)
            self.sound.play("player_hurt")
            self.particles.add_shake(shake[0], shake[1])
            return True
        return False

    def _handle_explosion(
        self, x: float, y: float, radius: float, damage: float, hurt_player: bool, hurt_monsters: bool
    ) -> None:
        """Взрыв по площади (гранатомёт, ракеты, плазма, Взрыватель, пояс)."""
        self.particles.spawn_explosion(x, y, radius)
        self.sound.play("explosion")
        if hurt_monsters:
            for m in self.monsters:
                if m.dead:
                    continue
                if circle_hit(x, y, radius, m.x, m.y, m.radius):
                    dx = m.x - x
                    dy = m.y - y
                    d = math.hypot(dx, dy) or 1.0
                    falloff = max(0.35, 1.0 - (d / (radius + m.radius)) * 0.65)
                    self._hit_monster(
                        m,
                        Damage(damage * falloff, source=SOURCE_EXPLOSION, kind=KIND_BLAST,
                               kx=(dx / d) * 340.0, ky=(dy / d) * 340.0),
                        HitFx(blood=7, blood_angle=math.atan2(dy, dx), number=True),
                    )
        if hurt_player and self.player is not None:
            if circle_hit(x, y, radius, self.player.x, self.player.y, self.player.radius):
                dx = self.player.x - x
                dy = self.player.y - y
                d = math.hypot(dx, dy) or 1.0
                self._hit_player(
                    Damage(BOMBER_BLAST_DAMAGE, owner=OWNER_MONSTER, source=SOURCE_EXPLOSION, kind=KIND_BLAST,
                           kx=(dx / d) * 360.0, ky=(dy / d) * 360.0),
                    shake=(12.0, 0.25),
                    attacker="bomber",
                )

    def _cast_orbital(self) -> None:
        """Орбитальный удар: небесный луч в точку прицела."""
        if self.player is None or self.level_rt is None:
            return
        if not self.player.cast_orbital():
            return
        rank = self.player.shop_rank("orbital_strike")
        damage = orbital_damage(rank)
        radius = orbital_radius(rank)
        mx, my = screen_modes.mouse_pos()
        wx, wy = mx + self.cam_x, my + self.cam_y
        for m in list(self.monsters):
            if m.dead:
                continue
            d = math.hypot(m.x - wx, m.y - wy)
            if d <= radius + m.radius:
                dx = m.x - wx
                dy = m.y - wy
                dd = d or 1.0
                self._hit_monster(
                    m,
                    Damage(damage, source=SOURCE_ORBITAL, kind=KIND_ZONE,
                           kx=(dx / dd) * 340.0, ky=(dy / dd) * 340.0),
                    HitFx(number=True),
                )
        # Визуал активации: кольцо в цвете луча, пакет частиц, лёгкая вспышка, сильная тряска
        self.particles.spawn_explosion(wx, wy, radius, SUPER_ORBITAL_COLOR)
        self.particles.spawn_super_burst(wx, wy, SUPER_ORBITAL_COLOR, 44)
        self._super_flash(SUPER_ORBITAL_COLOR, 85)
        self.particles.add_shake(16.0, 0.4)  # супер: сильная тряска
        self.sound.play("explosion")

    def _super_flash(self, color: Tuple[int, int, int], alpha: int) -> None:
        """Лёгкая вспышка экрана при активации супера (затухает за super_flash_dur)."""
        self.super_flash_color = color
        self.super_flash_alpha = alpha
        self.super_flash_timer = self.super_flash_dur

    def _cast_slowmo(self) -> None:
        if self.player is None or not self.player.cast_slowmo():
            return
        self.particles.spawn_damage_text(
            self.player.x, self.player.y - 20, "ЗАМЕДЛЕНИЕ ВРЕМЕНИ", color=(150, 220, 255)
        )
        # Визуал активации: пакет частиц вокруг игрока, лёгкая холодная вспышка, сильная тряска
        self.particles.spawn_super_burst(self.player.x, self.player.y, SUPER_SLOWMO_COLOR, 36)
        self._super_flash(SUPER_SLOWMO_COLOR, 60)
        self.particles.add_shake(16.0, 0.35)  # супер: сильная тряска
        self.sound.play("level_up")

    def add_puddle(
        self,
        x: float,
        y: float,
        kind: str,
        target: str,
        life: float,
        radius: float,
        damage: float,
        period: float,
        owner: str = "",
        cap: int = 0,
    ) -> None:
        """Одна лужа на движке луж: огонь/кислота, вред игроку или монстрам.

        cap > 0 — не больше cap луж с этим owner: самая старая уходит первой.
        """
        if owner and cap > 0:
            own = [p for p in self.puddles if p["owner"] == owner]
            for old in own[: max(0, len(own) - cap + 1)]:
                self.puddles.remove(old)
        self.puddles.append(
            {
                "x": x, "y": y, "t": life, "tick": 0.0, "r": radius, "dmg": damage,
                "period": period, "kind": kind, "target": target, "owner": owner,
            }
        )

    def _update_puddles(self, dt: float) -> None:
        """Лужи живут t секунд; внутри каждые period секунд — урон цели (игроку или монстрам)."""
        alive: List[Dict[str, Union[float, str]]] = []
        snapshot = list(self.puddles)
        for pud in snapshot:
            pud["t"] -= dt
            if pud["t"] <= 0.0:
                continue
            pud["tick"] -= dt
            r = float(pud["r"])
            dmg = float(pud["dmg"])
            if pud["target"] == "player":
                if self.player is not None and pud["tick"] <= 0.0:
                    if math.hypot(self.player.x - pud["x"], self.player.y - pud["y"]) < r + self.player.radius:
                        pud["tick"] = float(pud["period"])
                        self._hit_player(
                            Damage(dmg, owner=OWNER_MONSTER, source=SOURCE_PUDDLE, kind=KIND_ZONE),
                            shake=(4.0, 0.12),
                            attacker="toxic" if pud.get("kind") == "toxic" else "",
                        )
            elif pud["tick"] <= 0.0:
                pud["tick"] = float(pud["period"])
                for m in self.monsters:
                    if m.dead or m.airborne or m.burrowed:  # лужи бьют только по земле (шаг 30 Z; под землёй — M1; летящая веспа — M3)
                        continue
                    if math.hypot(m.x - pud["x"], m.y - pud["y"]) < r + m.radius:
                        self._hit_monster(m, Damage(dmg, source=SOURCE_PUDDLE, kind=KIND_ZONE))
            alive.append(pud)
        # лужи, вытесненные капом во время обхода, не воскресают; новые (прыжок огня) — добавляются
        kept = [p for p in alive if any(p is q for q in self.puddles)]
        added = [p for p in self.puddles if not any(p is q for q in snapshot)]
        self.puddles = kept + added

    def _draw_evo_world(self, cx: float, cy: float) -> None:
        """Мины Могильщика, след луча Гильотины, периметр Бастиона, оболочки «Хрупкости»."""
        for mine in self.evo_mines:
            pos = (int(mine["x"] - cx), int(mine["y"] - cy))
            armed = mine["age"] >= GRAVE_ARM
            blink = (mine["fuse"] >= 0.0 and int(mine["fuse"] * 24) % 2 == 0) if armed else False
            col = (255, 230, 120) if blink else ((255, 120, 60) if armed else (110, 110, 120))
            pygame.draw.circle(self.screen, col, pos, 9, 0)
            pygame.draw.circle(self.screen, (25, 20, 20), pos, 9, 2)
        for bm in self.evo_beams:
            x0 = bm["x"] - cx
            y0 = bm["y"] - cy
            left = max(0.0, bm["t"] - self.evo_clock) / GUILLO_DELAY
            col = (int(70 + 120 * (1.0 - left)), int(200 + 40 * (1.0 - left)), 255)
            x1 = x0 + bm["dx"] * min(bm["len"], 900.0)
            y1 = y0 + bm["dy"] * min(bm["len"], 900.0)
            pygame.draw.line(self.screen, col, (int(x0), int(y0)), (int(x1), int(y1)), 2)
        for fx in self.guillo_fx:  # вспышка импульса: яркая линия, гаснет линейно, без новых поверхностей (шаг 29б)
            k = max(0.0, 1.0 - fx["t"] / GUILLO_FLASH_S)
            x0 = fx["x"] - cx
            y0 = fx["y"] - cy
            x1 = x0 + fx["dx"] * fx["len"]
            y1 = y0 + fx["dy"] * fx["len"]
            pygame.draw.line(self.screen, (int(255 * k), int(250 * k), 255), (int(x0), int(y0)), (int(x1), int(y1)),
                             max(1, int(8 * k)))
        if self._bastion_armed():
            p = self.player
            pulse = self.player.bastion_cd / BASTION_PULSE_INTERVAL
            r = int(BASTION_RANGE * (0.92 + 0.08 * pulse))
            pygame.draw.circle(self.screen, (255, 205, 120), (int(p.x - cx), int(p.y - cy)), r, 1)
        for arc in self.evo_arcs:
            left = max(0.0, arc["t"] - self.evo_clock) / CORONA_ARC_S
            col = (int(120 + 100 * left), int(200 + 40 * left), 255)
            pygame.draw.line(
                self.screen, col,
                (int(arc["x0"] - cx), int(arc["y0"] - cy)), (int(arc["x1"] - cx), int(arc["y1"] - cy)), 2,
            )
        for m in self.monsters:
            if m.dead:
                continue
            for i in range(m.infect):  # споры: зелёные точки над врагом, по стаку
                pygame.draw.circle(self.screen, (150, 255, 80), (int(m.x - cx) - 6 + 6 * i, int(m.y - cy) - int(m.radius) - 10), 3)
            for i in range(m.corona_hits):  # заряд плазмы: голубые точки, по попаданию
                pygame.draw.circle(self.screen, (120, 200, 255), (int(m.x - cx) - 4 + 8 * i, int(m.y - cy) - int(m.radius) - 20), 2)
            if m.shell and m.frost_t > 0.0:
                pygame.draw.circle(self.screen, (170, 235, 255), (int(m.x - cx), int(m.y - cy)), int(m.radius + 8), 2)

    def _draw_puddles(self, cx: float, cy: float) -> None:
        """Лужи: кэшированная поверхность по виду; яркость пульсирует и гаснет за последние 0.6 с."""
        if not self.puddles:
            return
        for pud in self.puddles:
            radius = int(pud["r"])
            kind = pud["kind"]
            px, py = float(pud["x"]), float(pud["y"])
            t = float(pud["t"])
            # вариант формы по позиции лужи (шаг 28 A): детерминированно, без RNG боя
            variant = (int(px) // 7 + int(py) // 13) % PUDDLE_VARIANTS
            if kind == "acid":
                surf = acid_puddle_surface(radius, variant)
            elif kind == "toxic":
                surf = toxic_puddle_surface(radius, variant)
            else:
                surf = fire_puddle_surface(radius, variant)
            fade = min(1.0, t / 0.6)
            if kind == "fire":
                pulse = 0.72 + 0.28 * math.sin(t * 7.0 + variant * 0.9)  # огонь: заметная пульсация, фаза по сиду
            else:
                pulse = 0.85 + 0.15 * math.sin(t * 9.0)
            surf.set_alpha(int(255 * fade * pulse))
            self.screen.blit(
                surf,
                (int(px - cx - surf.get_width() / 2), int(py - cy - surf.get_height() / 2)),
            )
            surf.set_alpha(255)

    def _spawn_toxic_puddle(self, x: float, y: float) -> None:
        """Кислотная лужа Отравителя: вред игроку, живёт TOXIC_PUDDLE_S секунд."""
        self.add_puddle(x, y, "toxic", "player", TOXIC_PUDDLE_S, TOXIC_PUDDLE_R, TOXIC_PUDDLE_DAMAGE, TOXIC_PUDDLE_TICK)

    def _spawn_acid_puddle(self, x: float, y: float, owner: str) -> None:
        """Кислотная лужа плевателя: бьёт монстров в радиусе, не больше ACID_PUDDLE_MAX от оружия."""
        self.add_puddle(
            x, y, "acid", "monsters", ACID_PUDDLE_S, ACID_PUDDLE_R, ACID_PUDDLE_DAMAGE, ACID_PUDDLE_TICK,
            owner=owner, cap=ACID_PUDDLE_MAX,
        )

    def _spawn_corpses(self, dead: List[Monster]) -> None:
        """Создаёт трупы для погибших монстров (шаг 28 B). Кап CORPSE_CAP: лишние — самые старые."""
        sprites = self.assets["monsters"]
        for m in dead:
            self.corpses.append(Corpse(m.x, m.y, m.sprite_frame(sprites), m.radius))
        if len(self.corpses) > CORPSE_CAP:
            del self.corpses[:len(self.corpses) - CORPSE_CAP]

    def _on_monster_killed(self, m: Monster, lifesteal: bool = True) -> None:
        """Награда, дроп и вампиризм при смерти монстра. lifesteal=False — без лечения."""
        assert self.player is not None
        if m.infect > 0:
            self._spore_queue.append((m.x, m.y, m.infect, m.infect_base))  # взрыв спор — на следующем кадре
        self._doom_on_death(m)
        if m.elite and m.affix == "fire":
            self.add_puddle(m.x, m.y, "fire", "player", FIRE_PUDDLE_S, FIRE_PUDDLE_R, FIRE_PUDDLE_DAMAGE, FIRE_PUDDLE_TICK)
        if m.mtype == "boss":
            self.save.register_boss_kill(self.level_idx)  # открывает Берсерка на уровне 7 (шаг 22 D)
        # бестиарий (D): накопитель «встречен» — тип или босс уровня пишутся при первом убийстве
        self.save.record_monster_killed(bestiary.kill_key(m.mtype, self.level_rt.level_def.level_num))
        self.save.count_kill(bestiary.kill_key(m.mtype, self.level_rt.level_def.level_num))  # счётчик убийств (шаг 30 K)
        self.telemetry.add_kill(m.mtype)  # телеметрия: убийства по типам (шаг 27 B)
        milestone = self.combo.register_kill()
        self.player.score += int(m.spec.score * (1.6 if m.elite else 1.0) * self.combo.mult)
        self.player.kills += 1
        if milestone is not None:
            self.particles.spawn_damage_text(
                m.x, m.y - 34, f"КОМБО x{milestone:.1f}!", color=(255, 210, 80)
            )
            self.sound.play("combo_milestone")
            self.particles.add_shake(4.0, 0.15)
        self.hitstop_frames = max(self.hitstop_frames, HITSTOP_KILL_FRAMES)
        self.particles.spawn_death_burst(m.x, m.y, burst_color(m.mtype))
        if m.mtype == "boss":
            self.particles.add_shake(16.0, 0.5)  # убийство босса: сильная тряска
        self.sound.play("monster_die")
        if m.elite:
            # Отдельная надпись и звук за элитного монстра
            self.particles.spawn_damage_text(m.x, m.y - 26, "ЭЛИТА ПОВЕРЖЕНА!", color=(255, 205, 70))
            self.sound.play("elite_die")
            self.particles.add_shake(6.0, 0.22)

        if lifesteal:  # вторичное убийство (шаг 24 D) лечения не даёт
            hp_ratio = self.player.hp / max(1.0, self.player.max_hp)
            vamp = self.player.upgrades.vampirism_chance(hp_ratio)
            if vamp > 0.0 and random.random() < vamp:
                self.player.heal(2.0)
                self.particles.spawn_damage_text(self.player.x, self.player.y - 12, "+2 HP", color=(110, 245, 130))

            # Берсерк: убийство на близкой дистанции даёт +HP; стакается с вампиризмом (оба срабатывают)
            if self.player.char_class == "berserker":
                dist = math.hypot(m.x - self.player.x, m.y - self.player.y)
                if dist < BERSERK_KILL_RANGE:
                    self.player.heal(BERSERK_KILL_HEAL)
                    self.particles.spawn_damage_text(self.player.x, self.player.y - 12, "+2 HP", color=(255, 120, 90))

            harvest = self.player.shop_rank("blood_harvest") * 4.0
            if harvest > 0.0:
                self.player.heal(harvest)
                self.particles.spawn_damage_text(self.player.x, self.player.y - 20, f"+{int(harvest)} HP", color=(110, 245, 130))

        self.pickups.append(
            Pickup(
                x=m.x + random.uniform(-6, 6),
                y=m.y + random.uniform(-6, 6),
                kind=m.spec.xp_tier,
                xp_amount=int(round(m.spec.xp_value * (ELITE_AFFIX_XP_MULT if m.elite and m.affix else 1.0))),
            )
        )
        drops = roll_drops(m, self.player.upgrades.drop_luck_mult(), self._weapon_drop_pool())
        for drop in drops:
            if drop.kind == "coin":
                drop.value = self._coin_value(drop.value) * m.coin_mult
            elif drop.kind.startswith("weapon:") and drop.ttl is None:
                drop.ttl = WEAPON_FLOOR_TTL  # W3.6: таймер исчезновения идёт с момента выпадения, не с подхода игрока
        elite_extra = int(round(self.tree_bonuses["elite_coin_add"]))
        if m.elite and elite_extra > 0:
            drops.append(Pickup(x=m.x, y=m.y, kind="coin", value=self._coin_value(elite_extra), radius=14.0))
        self.pickups.extend(drops)

        luck = self.player.upgrades.drop_luck_mult()
        roll = random.random()
        if roll < 0.085 * luck:
            self.pickups.append(Pickup(x=m.x + 8, y=m.y, kind="medkit"))
        elif roll < 0.19 * luck:
            self.pickups.append(Pickup(x=m.x - 8, y=m.y, kind="ammo"))

    def _drop_carried_items(self) -> None:
        """Погибший Сборщик роняет украденное на пол с таймером 20 с (шаг 30 M4).

        Вызывается при уборке мёртвых в основном цикле, чтобы покрыть любой путь смерти (взрыв, эволюции),
        а не только _on_monster_killed.
        """
        for m in self.monsters:
            if m.dead and m.nstate is not None and m.nstate.carry is not None:
                self.pickups.append(Pickup(x=m.x, y=m.y, kind=m.nstate.carry, radius=16.0, ttl=WEAPON_FLOOR_TTL))
                m.nstate.carry = None

    def _take_weapon_pickup(self, p: Pickup) -> Optional[str]:
        """Подбор оружия (шаг 27 E). Возвращает звук события (шаг 28 D): «equip» — в пустой слот,
        «dup» — дубликат конвертирован, «coin» — берсерк, «gone» — закрытое пропало (молча);
        None — слоты полные, дроп остаётся на полу и звука нет.
        Закрытое в прогрессе пропадает (как раньше). Берсерк: оружие превращается в монеты — цена × 5.
        Дубликат (тот же тип в инвентаре) конвертируется в патроны и монеты даже при полных слотах."""
        assert self.player is not None
        wid = p.weapon_id
        if not self.save.weapon_open(wid):
            return "gone"
        if self.player.char_class == "berserker":
            value = BERSERK_WEAPON_COIN_MULT * WEAPON_DROP_PRICE.get(wid, 0)
            self.player.coins += value
            self.particles.spawn_damage_text(self.player.x, self.player.y, f"Берсерк: +{value} {coins_word(value)}", color=(255, 210, 80))
            return "coin"
        name = WEAPONS[wid].name
        if wid in self.player.owned_weapons:
            ammo, coins = self.player.convert_duplicate(wid)
            self.telemetry.duplicates += 1
            self.telemetry.dup_ammo += ammo
            self.telemetry.dup_coins += coins
            self.particles.spawn_damage_text(
                self.player.x, self.player.y, f"+{ammo} {ammo_word(ammo)}, +{coins} {coins_word(coins)}", color=(255, 220, 110)
            )
            return "dup"
        if self.player.acquire_weapon(wid, ammo=p.ammo):  # ход 40: снимок с броска возвращается как есть
            self.telemetry.weapon_pickups += 1
            self.particles.spawn_damage_text(self.player.x, self.player.y, f"Оружие: {name}", color=(255, 220, 120))
            return "equip"
        return None

    def _near_floor_weapon(self) -> Optional[Pickup]:
        """Ближайший дроп оружия в зоне замены при полных слотах (шаг 30.1). None — слоты свободны или дропа нет."""
        if self.player is None or len(self.player.owned_weapons) < INVENTORY_SLOTS:
            return None
        best: Optional[Pickup] = None
        best_d = 0.0
        for p in self.pickups:
            if not p.kind.startswith("weapon:"):
                continue
            d = math.hypot(self.player.x - p.x, self.player.y - p.y)
            if d <= self.player.radius + p.radius + REPLACE_RANGE and (best is None or d < best_d):
                best, best_d = p, d
        return best

    def _floor_weapon(self, p: Pickup) -> None:
        """Оружие не взято (полные слоты): запускает таймер на полу и один раз показывает подсказку."""
        if p.ttl is None:
            p.ttl = WEAPON_FLOOR_TTL
        if not p.hinted and self.save.hint_count("replace") < REPLACE_HINT_TIMES:  # «слепой» подбор (шаг 30.1)
            p.hinted = True
            self.save.bump_hint("replace")
            self.particles.spawn_damage_text(p.x, p.y - 30, SLOTS_FULL_TEXT, color=(255, 225, 140))

    def _update_replace_hold(self, dt: float, keys) -> None:
        """Удержание F рядом с дропом на полу (шаг 27 E): после REPLACE_HOLD_S цифра 1-4 заменяет слот.
        Без удержания цифры работают как переключение."""
        assert self.player is not None
        best: Optional[Pickup] = None
        best_d = 0.0
        if keys[REPLACE_KEY]:
            for p in self.pickups:
                if p.kind.startswith("weapon:") and p.ttl is not None:
                    d = math.hypot(self.player.x - p.x, self.player.y - p.y)
                    if d <= self.player.radius + p.radius + REPLACE_RANGE and (best is None or d < best_d):
                        best, best_d = p, d
        self._replace_target = best
        if best is None:
            self._replace_hold = 0.0
            self._replace_pick = None
            return
        self._replace_hold += dt
        self._replace_pick = best if self._replace_hold >= REPLACE_HOLD_S else None

    def _replace_with_slot(self, idx: int) -> None:
        """Замена слота idx (0..3) оружием с удерживаемого дропа. Выбитое оружие падает на пол (таймер)."""
        assert self.player is not None and self._replace_pick is not None
        p = self._replace_pick
        if not any(q is p for q in self.pickups):  # дроп исчез (таймер или смена уровня) в этом же кадре
            self._replace_pick = None
            return
        new_wid = p.weapon_id
        if idx == 0:
            self.particles.spawn_damage_text(self.player.x, self.player.y - 20, "Пистолет не заменяется", color=(200, 200, 210))
            return
        old_wid = self.player.owned_weapons[idx] if 0 < idx < len(self.player.owned_weapons) else None  # ход 40: снимок выбитого
        old_ammo = None if (old_wid is None or WEAPONS[old_wid].infinite_ammo) else self.player.ammo.get(old_wid, 0)
        old = self.player.replace_slot(idx, new_wid, ammo=p.ammo)
        if old is None:
            return
        self.pickups = [q for q in self.pickups if q is not p]
        drop_x = self.player.x + math.cos(self.player.aim_angle) * REPLACED_DROP_OFFSET  # шаг 30.1: вне радиуса подбора
        drop_y = self.player.y + math.sin(self.player.aim_angle) * REPLACED_DROP_OFFSET
        self.pickups.append(Pickup(x=drop_x, y=drop_y, kind=f"weapon:{old}", radius=16.0, ttl=WEAPON_FLOOR_TTL, ammo=old_ammo))
        self.telemetry.weapon_replacements += 1
        self.sound.play("pickup")
        self.particles.spawn_damage_text(
            self.player.x, self.player.y, f"Заменено: {WEAPONS[old].name} → {WEAPONS[new_wid].name}", color=(255, 220, 120)
        )
        self._replace_hold = 0.0
        self._replace_pick = None

    def _usable_class(self, cid: str) -> str:
        """Класс, который можно взять в забег: известный и открытый; иначе рядовой."""
        if cid in CHARACTER_CLASSES and self.save.class_unlocked(cid):
            return cid
        return "rifleman"

    def _select_class(self, cid: str) -> None:
        """Выбор класса на экране выбора уровня; закрытый не выбирается. Запоминается в progress.json."""
        if cid not in CHARACTER_CLASSES or cid == self.run_class or not self.save.class_unlocked(cid):
            return
        self.run_class = cid
        self.save.set_last_class(cid)
        self.sound.play("pickup")

    def _cycle_class(self, step: int) -> None:
        """Tab / стрелки: следующий открытый класс; закрытые пропускаются."""
        if self.run_class not in CLASS_ORDER:
            return
        idx = CLASS_ORDER.index(self.run_class)
        for _ in range(len(CLASS_ORDER) - 1):
            idx = (idx + step) % len(CLASS_ORDER)
            if self.save.class_unlocked(CLASS_ORDER[idx]):
                self._select_class(CLASS_ORDER[idx])
                return

    def _weapon_drop_pool(self) -> List[str]:
        """Оружие, которое может выпасть: только открытое в прогрессе (или всё, если переключатель включён)."""
        return [wid for wid in WEAPON_DROP_POOL if self.save.weapon_open(wid)]

    def _ready_evolutions(self) -> List[EvolutionDef]:
        """Рецепты эволюций, чьи условия выполнены сейчас (оружие в забеге, предмет на ранге, лимит EVO_LIMIT)."""
        assert self.player is not None
        return ready_recipes(
            self.player.upgrades.levels, self.player.owned_weapons,
            self.player.upgrades.banished, self.player.evolved,
        )

    def _build_choices(self) -> List[object]:
        """Три карточки экрана повышения. Если рецепт готов, одна из них — карточка эволюции.

        Карточка занимает место случайной из трёх. Реролл заменяет её обычными улучшениями
        на этом экране; следующий экран повышения предлагает её снова.
        """
        assert self.player is not None
        choices: List[object] = list(self.player.upgrades.get_choices(3))
        card = offered_card(self._ready_evolutions())
        if card is not None:
            if len(choices) >= 3:
                choices[random.randrange(3)] = card
            else:
                choices.insert(random.randrange(len(choices) + 1), card)
        return choices

    def _reroll_available(self) -> List[UpgradeDef]:
        """Улучшения, которые ещё можно получить (ранг ниже максимума)."""
        assert self.player is not None
        return self.player.upgrades.available()

    def _can_reroll(self) -> bool:
        """Переброс доступен, если он не потрачен и вариантов хватает на три карточки."""
        return self.rerolls_left > 0 and self.player is not None and len(self._reroll_available()) >= UPGRADE_CHOICES

    def _reroll_upgrades(self) -> None:
        """Перебрасывает три варианта. Не тратится, если доступных улучшений меньше трёх."""
        if not self._can_reroll():
            return
        current = {u.uid for u in self.upgrade_choices}
        pool = self._reroll_available()
        fresh = [u for u in pool if u.uid not in current]
        # предпочитаем новые варианты; если новых меньше трёх — добиваем из текущих
        random.shuffle(fresh)
        if len(fresh) >= UPGRADE_CHOICES:
            self.upgrade_choices = fresh[:UPGRADE_CHOICES]
        else:
            rest = [u for u in pool if u.uid in current]
            random.shuffle(rest)
            self.upgrade_choices = (fresh + rest)[:UPGRADE_CHOICES]
        self.rerolls_left -= 1  # карточка эволюции на этом экране пропадает, на следующем вернётся
        self._mark_upgrades_seen()
        self.sound.play("pickup")
        self.particles.spawn_damage_text(
            self.player.x, self.player.y - 40, "ПЕРЕБРОС", color=(130, 230, 255)
        )

    def _results_hint(self) -> Optional[Dict[str, str]]:
        """Подсказка итогов (шаг 29 D): по данным забега; имена монстров — из спецификаций."""
        names = {k: spec.name for k, spec in MONSTER_SPECS.items()}
        return hints.pick_hint(self.results_run or {}, names)

    def _codex_to_card(self, key: str) -> None:
        """Переход из подсказки: вкладка «Бестиарий», карточка обведена (шаг 29 D)."""
        self.hud.bestiary_focus = key
        self.codex_tab = CODEX_TABS.index("Бестиарий")
        self.codex_scroll = 0
        self.state = STATE_CODEX

    def _codex_switch_tab(self, tab: int) -> None:
        """Кодекс: переход на вкладку (по кругу для Tab и стрелок); прокрутка сбрасывается."""
        self.codex_tab = tab % len(CODEX_TABS)
        self.codex_scroll = 0
        self.hud.bestiary_focus = ""  # выделение из подсказки живёт до смены вкладки (шаг 29 D)

    def _codex_scroll_by(self, delta: int) -> None:
        """Кодекс: прокрутка вкладки, зажата в пределах содержимого (максимум сообщает hud)."""
        self.codex_scroll = max(0, min(self.hud.codex_scroll_max, self.codex_scroll + delta))

    def _mark_upgrades_seen(self) -> None:
        """Кодекс (C): карточки, которые выпали в этом забеге, — «встречено»."""
        self.run_seen_upgrades.update(u.uid for u in self.upgrade_choices if not is_evolution(u))

    def _select_upgrade(self, index: int) -> None:
        assert self.player is not None
        if 0 <= index < len(self.upgrade_choices):
            chosen = self.upgrade_choices[index]
            if self.player.upgrades.is_banished(chosen.uid):
                return  # исключённая карточка перечёркнута и не выбирается
            if is_evolution(chosen):
                self.player.evolve(chosen.uid)
                self.save.record_evolution_taken(chosen.uid)  # Кодекс, раздел эволюций (шаг 26 D)
                self.particles.spawn_damage_text(
                    self.player.x, self.player.y - 40, f"ЭВОЛЮЦИЯ: {chosen.name}", color=(255, 226, 110)
                )
                self.sound.play("combo_milestone")
            else:
                self.player.apply_upgrade(chosen.uid)
                self.save.record_upgrade_taken(chosen.uid)  # накопитель Кодекса (C)
                self._announce_synergies()
            self._finish_choice()

    def _announce_synergies(self) -> None:
        """Забирает новые синергии у менеджера: баннер на 2 с и короткий стингер (один раз на синергию)."""
        assert self.player is not None
        while self.player.upgrades.new_synergies:
            syn = self.player.upgrades.new_synergies.pop(0)
            self.synergy_banner = {"name": syn.name, "effect": syn.effect, "t": SYNERGY_BANNER_S}
            self.sound.play("combo_milestone", 0.8)

    def _banish_hovered(self, mouse_pos: Tuple[int, int]) -> None:
        """X: исключает карточку под курсором до конца забега. Уровень не тратится; одно исключение за забег."""
        if self.player is None or self.state != STATE_UPGRADE:
            return
        idx = next((i for i, r in enumerate(self.hud.upgrade_rects) if r.collidepoint(mouse_pos)), None)
        if idx is None or idx >= len(self.upgrade_choices):
            self.particles.spawn_damage_text(self.player.x, self.player.y - 40, "Наведите на карточку", color=(200, 200, 210))
            return
        card = self.upgrade_choices[idx]
        uid = card.uid
        if self.player.upgrades.is_banished(uid):
            return
        if is_evolution(card):
            # X на эволюции отключает рецепт до конца забега; токен исключения не тратится
            self.player.upgrades.ban_recipe(uid)
            self.sound.play("pickup")
            self.particles.spawn_damage_text(self.player.x, self.player.y - 40, "РЕЦЕПТ ОТКЛЮЧЁН", color=(230, 110, 110))
            return
        if self.player.upgrades.banish(uid):
            self.sound.play("pickup")
            self.particles.spawn_damage_text(self.player.x, self.player.y - 40, "ИСКЛЮЧЕНО", color=(230, 110, 110))
        else:
            self.particles.spawn_damage_text(self.player.x, self.player.y - 40, "Исключение уже использовано", color=(200, 200, 210))

    def _finish_choice(self) -> None:
        """После выбора или пропуска: следующий уровень из очереди или возврат в бой."""
        assert self.player is not None
        self.player.pending_level_ups = max(0, self.player.pending_level_ups - 1)
        if self.player.pending_level_ups > 0:
            self.upgrade_choices = self._build_choices()
            self._mark_upgrades_seen()
            if not self.upgrade_choices:
                self.player.pending_level_ups = 0
                self.state = STATE_PLAYING
        else:
            self.state = STATE_PLAYING

    def _skip_upgrades(self) -> None:
        """Tab: отклонить все три варианта. Уровень уже засчитан, улучшение не выдаётся."""
        if self.player is None or self.state != STATE_UPGRADE:
            return
        self.particles.spawn_damage_text(self.player.x, self.player.y - 40, "ПРОПУСК", color=(180, 190, 210))
        self._finish_choice()

    # ------------------------------------------------------------------
    def _apply_display_mode(self, mode: int) -> bool:
        """Применяет режим экрана (W1.1). Окно 1:1 — поверхность 1280×720. Без рамки и полный экран — на весь
        монитор; кадр рисуется в логическом 1280×720 (self.screen) и выводится целым k (_present).
        Если режим не применился — окно 1:1 (не падаем)."""
        flags = screen_modes.flag_candidates(mode)[0]
        size = (SCREEN_W, SCREEN_H) if mode == screen_modes.MODE_WINDOW else screen_modes.desktop_size()
        try:
            surf = pygame.display.set_mode(size, flags)
            ok = True
        except pygame.error:
            surf = pygame.display.set_mode((SCREEN_W, SCREEN_H), 0)
            mode, ok = screen_modes.MODE_WINDOW, False
        self._display = surf
        if mode == screen_modes.MODE_WINDOW:
            self.screen = surf
            self._layout = None
        else:
            self.screen = pygame.Surface((SCREEN_W, SCREEN_H)).convert()
            self._layout = screen_modes.fit_layout(*size)
        screen_modes.set_layout(self._layout)
        self.display_mode = mode
        return ok

    def set_display_mode(self, mode: int) -> None:
        """Выбор режима экрана (Настройки или Alt+Enter): применяется сразу и запоминается в progress.json."""
        self._apply_display_mode(mode)
        self.save.set_display_mode(self.display_mode)

    def toggle_fullscreen(self) -> None:
        """Alt+Enter (шаг 29б): окно → без рамки → полный экран → окно (по кругу)."""
        self.set_display_mode(screen_modes.next_mode(self.display_mode))

    def _cheat_alt1(self) -> None:
        """Q19 (ход 31): чит выключен в релизной сборке (cheats_enabled); в разработке работает как раньше."""
        if not cheats_enabled():
            return
        self._cheat_alt1_apply()

    def _cheat_alt1_apply(self) -> None:
        """
        Чит Alt+1 (в любом состоянии): открывает все уровни в прогрессе (progress.json) и,
        если идёт забег, даёт +CHEAT_COINS монет. Монеты живут только внутри забега
        (Player.coins, новый забег начинается с нуля), в прогрессе их нет.
        """
        self.save.unlock_all_levels()
        if self.state in (STATE_PLAYING, STATE_PAUSED, STATE_UPGRADE, STATE_LEVEL_CLEAR) and self.player is not None:
            self.player.coins += CHEAT_COINS
            self.particles.spawn_damage_text(
                self.player.x, self.player.y - 40, f"+{CHEAT_COINS} {coins_word(CHEAT_COINS)} (чит)", color=(255, 210, 80)
            )

    def _finish_run(self, victory: bool, reached_level: int) -> None:
        """Конец забега. Если счёт попадает в топ-10 — сначала экран ввода имени, иначе запись сразу."""
        self._save_best()
        if not victory:
            attacker, source = self._last_hit
            self.telemetry.set_death(attacker, source, self.player.current_weapon, reached_level,
                                     x=self.player.x, y=self.player.y)  # шаг 27 A; место — для контуров (шаг 29 F)
            self.save.add_death_by(attacker)  # смерти от вида для карточки бестиария (шаг 30 K)
        self.results_run = self.telemetry.to_dict()  # снимок для экрана итогов (шаг 27 C)
        self.save.set_last_run(self.results_run)  # телеметрия забега — в progress.json (шаг 27 A)
        self.contours_on = False  # первая смерть забега: контуры прошлых забегов гаснут (шаг 29 F)
        death = self.telemetry.death
        if not victory and death is not None and "x" in death:
            self.save.add_death_mark(int(death["level"]), float(death["x"]), float(death["y"]))  # контур в progress.json (шаг 29 F)
        self.save.save()
        self.pending_record = {
            "score": self.player.score,
            "kills": self.player.kills,
            "hero_level": self.player.level,
            "reached_level": reached_level,
        }
        self.pending_victory = victory
        if leaderboard.qualifies(self.player.score, self.player.kills, self.player.level):
            self.name_buf = self.save.player_name  # последнее имя предзаполнено
            self.state = STATE_NAME_ENTRY
            self.music.set_state("silence")
        else:
            self._commit_record(DEFAULT_PLAYER_NAME)

    def _konami_feed(self, key: int) -> None:
        """Пасхалка шаг 27 F: ↑↑↓↓←→←→ в главном меню переключает альтернативную цветовую тему рамок и акцентов.
        Только косметика; нигде (ни в Кодексе, ни в подсказках) не описывается."""
        self._konami_buf = (self._konami_buf + [key])[-len(KONAMI_SEQ):]
        if self._konami_buf == KONAMI_SEQ:
            self._konami_buf = []
            self.save.alt_theme = not self.save.alt_theme
            self.save.save()
            self.hud.alt_theme = self.save.alt_theme
            self.sound.play("level_up")

    def _commit_record(self, name: str) -> None:
        """Пишет забег в таблицу лидеров под именем и открывает экран результата."""
        rec = self.pending_record or {}
        leaderboard.add_entry(
            score=rec.get("score", self.player.score),
            kills=rec.get("kills", self.player.kills),
            hero_level=rec.get("hero_level", self.player.level),
            reached_level=rec.get("reached_level", self.level_idx + 1),
            name=name,
        )
        self.entries = leaderboard.load_entries()
        self.pending_record = None
        if self.pending_victory:
            self.state = STATE_VICTORY
            self.music.play_finale("victory")  # слои глохнут кроссфейдом, тема победы (шаг 28 E)
        else:
            self.state = STATE_GAME_OVER
            self.music.play_finale("death")  # тема смерти, один проход (шаг 28 E)

    def _handle_name_key(self, ev: pygame.event.Event) -> None:
        """Клавиши экрана ввода имени: печать, Backspace, Enter — записать, Esc — записать «Без имени»."""
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key == pygame.K_ESCAPE:
            self._commit_record(DEFAULT_PLAYER_NAME)  # сохранённое имя в прогрессе не меняем
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.save.set_player_name(self.name_buf)
            self._commit_record(sanitize_name(self.name_buf))
        elif ev.key == pygame.K_BACKSPACE:
            self.name_buf = self.name_buf[:-1]
        elif not ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_META):
            for ch in ev.unicode:
                if is_name_char(ch) and len(self.name_buf) < MAX_NAME_LEN and (ch != " " or self.name_buf):
                    self.name_buf += ch

    def _apply_volumes(self) -> None:
        """Переносит ползунки (0..1) в менеджеры: громкость считается от базового уровня каждого канала."""
        self.music.set_volume(self._music_base * self.music_volume)
        self.sound.set_master_volume(self._sfx_base * self.sound_volume)

    def _set_volume_row(self, row: int, value: float) -> None:
        """Ставит громкость ряда (0 — музыка, 1 — звуки) с округлением до 1 % и сразу применяет её."""
        value = round(max(0.0, min(1.0, value)), 2)
        if row == 0:
            self.music_volume = value
        else:
            self.sound_volume = value
        self._apply_volumes()

    def _open_settings(self) -> None:
        """Открывает настройки; Esc вернёт на тот экран, с которого открыли (меню или пауза)."""
        self.settings_return = STATE_PAUSED if self.state == STATE_PAUSED else STATE_MENU
        self.settings_drag = None
        self.state = STATE_SETTINGS

    def _close_settings(self) -> None:
        """Esc / «Назад»: сохраняем громкости в progress.json и возвращаемся на прежний экран."""
        self.settings_drag = None
        self.save.set_volumes(self.music_volume, self.sound_volume)
        self.state = self.settings_return

    def _settings_row_at(self, pos: Tuple[int, int]) -> Optional[int]:
        """Ряд ползунка под курсором (с запасом по высоте и краям шкалы) или None."""
        for row in (0, 1):
            if self.hud.settings_track_rect(row).inflate(40, 28).collidepoint(pos):
                return row
        return None

    def _toggle_screen_shake(self) -> None:
        """Настройка «Тряска экрана» (шаг 29 A): действует сразу; в progress.json пишется через save_manager."""
        self.save.set_screen_shake(not self.save.screen_shake)
        self.particles.trauma.enabled = self.save.screen_shake
        self.sound.play("pickup")

    def _toggle_all_weapons(self) -> None:
        """Переключатель «Всё оружие открыто»: действует сразу, пишется в progress.json."""
        self.save.set_all_weapons_open(not self.save.all_weapons_open)
        self.sound.play("pickup")

    def _set_volume_from_x(self, row: int, x: int) -> None:
        """Клик или перетаскивание по шкале: позиция курсора задаёт громкость."""
        track = self.hud.settings_track_rect(row)
        self._set_volume_row(row, (x - track.x) / track.w)

    def _abandon_run(self) -> None:
        """Сбрасывает забег: уровень и монеты пропадают. В рекорды и результаты ничего не пишется.

        Накопители бестиария (убийства по видам, шаг 30 K) сохраняются сразу: без этого они терялись
        при выходе в меню из боя (правка шага 30, часть 2). Счёт, монеты и уровень не сохраняются.
        """
        self.save.save()
        self.player = None
        self.level_rt = None
        self.combo.reset()
        self.puddles = []
        self.evo_mines = []
        self.evo_beams = []
        self.guillo_fx = []
        self.evo_arcs = []
        self._spore_queue = []
        self.ice_slow_timer = 0.0
        self.monsters = []
        self.corpses = []
        self.player_bullets = []
        self.enemy_bullets = []
        self.pickups = []
        self.super_flash_timer = 0.0

    def _menu_rect(self, key: str) -> pygame.Rect:
        """Прямоугольник кнопки главного меню по ключу MENU_ORDER (hitbox не зависит от повреждений)."""
        return {
            "start": self.hud.menu_start_rect,
            "settings": self.hud.menu_settings_rect,
            "quit": self.hud.menu_quit_rect, "codex": self.hud.menu_codex_rect,
        }[key]

    def _menu_key_at(self, pos: Tuple[int, int]) -> Optional[str]:
        for key in MENU_ORDER:
            if self._menu_rect(key).collidepoint(pos):
                return key
        return None

    def _menu_press(self, key: str, point: Optional[Tuple[int, int]]) -> None:
        """Выстрел по кнопке. Повторный клик в окне перехода игнорируется (решение шага 29 B)."""
        if self._menu_pending is not None:
            return
        rect = self._menu_rect(key)
        self._menu_focus = key
        self.menu_fire.fire(key, rect, point if point is not None else rect.center)
        self._menu_pending = (MENU_SHOT_DELAY_S, key)

    def _menu_activate(self, key: str) -> None:
        """Действие кнопки главного меню (то, что раньше выполнялось сразу по клику)."""
        if key == "start":
            self.state = STATE_CAMP  # «Играть» → лагерь (решение автора)
        elif key == "codex":
            self.state = STATE_CODEX
        elif key == "settings":
            self._open_settings()
        elif key == "quit":
            self.music.stop_all()
            pygame.quit()
            sys.exit(0)

    def _open_weapon_ids(self) -> List[str]:
        """Стволы, которые можно показать в меню: открытые в сохранении и со спрайтом."""
        sprites = self.assets.get("weapons", {}) or {}
        return [w for w in MENU_WEAPON_PROFILES if self.save.weapon_open(w) and w in sprites]

    def _menu_tick(self, dt: float) -> None:
        """Каждый кадр: живое меню (герой, следы, дым) и отложенный переход после выстрела."""
        menu_open = self.state == STATE_MENU
        if menu_open and not self._menu_was_open:
            self.menu_fire.roll_weapon(self._open_weapon_ids())  # каждый показ меню — случайный открытый ствол
        self._menu_was_open = menu_open
        if self.state == STATE_MENU:
            self.menu_fire.update(dt, screen_modes.mouse_pos())
        if self._menu_pending is not None:
            t, key = self._menu_pending
            t -= dt
            if t <= 0.0:
                self._menu_pending = None
                self._menu_activate(key)
                if self.state != STATE_MENU:
                    self.menu_fire.reset_frost()  # меню закрыто: подмерзание не переживает переход
                self._start_fade()
            else:
                self._menu_pending = (t, key)
        if self._fade_t > 0.0:
            self._fade_t = max(0.0, self._fade_t - dt)

    def _start_fade(self, seconds: float = LEVEL_FADE_S) -> None:
        """Фейд перехода: экран из чёрного за seconds (по ТЗ ~160 мс для выбора уровня)."""
        self._fade_t = seconds
        self._fade_total = seconds

    def _present(self) -> None:
        """Вывод кадра. Короткий фейд перехода накладывается чёрным поверх экрана."""
        if self._handoff is not None:
            # переход из окна загрузки: один полупрозрачный кадр (без чёрного), дальше — обычный кадр меню
            self._handoff.set_alpha(128)
            self.screen.blit(self._handoff, (0, 0))
            self._handoff = None
        if self._fade_t > 0.0:
            shade = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            shade.fill((0, 0, 0, max(0, min(255, int(255 * self._fade_t / self._fade_total)))))
            self.screen.blit(shade, (0, 0))
        self._show_logical_frame(self.screen)

    def _show_logical_frame(self, surf: pygame.Surface) -> None:
        """Кадр 1280×720 на дисплей: полный экран / без рамки — с раскладкой (зам. 1: окно загрузки тоже)."""
        screen_modes.present_to(self._display, surf, self._layout)

    def _start_level(self, level_idx: int, diff_idx: int) -> None:
        """Старт забега с выбранного уровня; уровень запоминается в progress.json (шаг 29 C)."""
        self.save.set_last_level(level_idx)
        self.start_new_run(level_idx, diff_idx)

    def _level_move(self, dx: int, dy: int) -> None:
        """Стрелки на выборе уровня (ход 27): влево/вправо — соседний открытый уровень по лестнице;
        вверх/вниз — первый открытый уровень соседней области (тот же столбец карты). Закрытые не выбираются."""
        self._level_keyboard = True
        unlocked = self.save.is_level_unlocked
        if dy:
            target = level_map.biome_step_target(self._level_focus, dy, unlocked)
        else:
            target = level_map.level_step_target(self._level_focus, dx, len(LEVELS), unlocked)
        if target is not None:
            self._level_focus = target

    def _level_enter_focus(self) -> None:
        """Enter: если открыта панель области — её выбор (уровень и сложность); иначе фокус с лучшей доступной сложностью."""
        pick = self.hud.panel_pick(self.save)
        if pick is not None:
            self._start_level(pick[0], pick[1])
            return
        idx = self._level_focus
        if not self.save.is_level_unlocked(idx):
            return
        self._start_level(idx, self.save.highest_available_difficulty(idx, len(DIFFICULTIES)))

    def _level_back(self) -> None:
        """Назад из выбора уровня в лагерь с фейдом."""
        self._go_camp()
        self._start_fade(LEVEL_FADE_S)

    def _go_camp(self) -> None:
        """Лагерь: из дерева умений, выбора уровня и меню. Музыка меню не меняется."""
        self.state = STATE_CAMP
        self._camp_info = None

    def _open_level_select(self) -> None:
        """Выбор уровня (сложность — на карточках). Ход 29 (9.7): сразу открыта панель области первого
        доступного уровня — центр карты не пустой. Сложность — лучшая доступная."""
        self.state = STATE_LEVEL_SELECT
        first = next((i for i in range(len(LEVELS)) if self.save.is_level_unlocked(i)), 0)
        self._level_focus = first
        self._level_keyboard = False
        self.hud.reset_level_panel()
        self.hud.open_level_panel_for(self.save, first)

    def _handle_camp_event(self, ev: pygame.event.Event, pos: Tuple[int, int]) -> None:
        """Лагерь: клик по герою — класс забега (закрытый не берётся) и панель героя (W2.6);
        кнопки — переходы; Esc — меню. Пока открыта панель: Esc/Enter/клик мимо закрывают её, лагерь не трогается."""
        if self._camp_info is not None:
            # W2.6-A1: панель — колонка справа; ряд героев на месте (CP.PANEL_SHIFT = 0): клик по герою переключает панель
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                self._camp_info = None
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if CP.panel_close_at(ev.pos):
                    self._camp_info = None
                    return
                shifted = CP.hero_at(CLASS_ORDER, ev.pos, CP.PANEL_SHIFT)
                if shifted is not None:
                    self._select_class(shifted)
                    self._camp_info = shifted
                elif not CP.panel_contains(ev.pos):
                    self._camp_info = None
            return
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self._go_menu()
            elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
                self._cycle_class(-1 if ev.key == pygame.K_LEFT else 1)
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._open_level_select()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            cid = CP.hero_at(CLASS_ORDER, ev.pos)
            if cid is not None:
                self._select_class(cid)
                self._camp_info = cid
                return
            key = CP.button_at(ev.pos)
            if key == "skill":
                self.state = STATE_SKILL_TREE
                self.hud.skill_view_reset()  # ход 36: вход на дерево — вид по умолчанию
            elif key == "level":
                self._open_level_select()
            elif key == "back":
                self._go_menu()

    def _go_menu(self) -> None:
        """Переход в главное меню: возвращаем музыку меню (на экранах результата и в паузе она заглушена)."""
        self.state = STATE_MENU
        self.music.set_ducked(False)
        self.music.set_state("menu")

    def _save_on_quit(self) -> bool:
        """Сохраняет прогресс при выходе, если он изменился с последней записи (шаг 30, часть 3, п.3).
        Несохранённые счётчики бестиария записываются; после _finish_run и выхода в меню второй записи нет."""
        return self.save.save_if_changed()

    def _on_quit(self) -> None:
        """Штатный выход (закрыть окно): сохранение до выхода, затем музыка и pygame."""
        self._save_on_quit()
        self.music.stop_all()
        pygame.quit()
        sys.exit(0)

    def handle_events(self) -> None:
        mouse_pos = screen_modes.mouse_pos()
        for ev in (screen_modes.map_event(e) for e in pygame.event.get()):
            if ev.type == pygame.QUIT:
                self._on_quit()
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN and ev.mod & pygame.KMOD_ALT:
                self.toggle_fullscreen()  # Alt+Enter: в любом состоянии, дальше не передаём
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                self.toggle_fullscreen()  # F11 (W1.1): то же переключение, в любом состоянии
                continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_1 and ev.mod & pygame.KMOD_ALT:
                self._cheat_alt1()  # Alt+1: чит, в любом состоянии
                continue
            if self.state == STATE_NAME_ENTRY:
                self._handle_name_key(ev)  # клавиши ввода имени, Esc/Enter не уходят в другие экраны
                continue
            if self.state == STATE_MENU:
                if ev.type == pygame.KEYDOWN:
                    self._konami_feed(ev.key)  # пасхалка (шаг 27 F); клавиши меню не блокирует
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    key = self._menu_key_at(mouse_pos)
                    if key is not None:
                        self._menu_keyboard = False
                        self._menu_press(key, mouse_pos)  # выстрел по кнопке, переход через 0.5 с (шаг 29 B)
                elif ev.type == pygame.MOUSEMOTION:
                    self._menu_keyboard = False
                elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_UP, pygame.K_LEFT, pygame.K_DOWN, pygame.K_RIGHT):
                    step = -1 if ev.key in (pygame.K_UP, pygame.K_LEFT) else 1
                    idx = MENU_ORDER.index(self._menu_focus) if self._menu_focus in MENU_ORDER else 0
                    self._menu_focus = MENU_ORDER[(idx + step) % len(MENU_ORDER)]
                    self._menu_keyboard = True
                elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._menu_keyboard = True
                    self._menu_press(self._menu_focus, None)  # Enter — тот же выстрел, герой разворачивается к кнопке
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_c:
                    self.state = STATE_CODEX
            elif self.state == STATE_CODEX:
                # Esc — в меню из любой вкладки; Tab / стрелки / клик переключают вкладки
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    self._go_menu()
                elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_TAB, pygame.K_RIGHT):
                    self._codex_switch_tab(self.codex_tab + 1)
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_LEFT:
                    self._codex_switch_tab(self.codex_tab - 1)
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_UP:
                    self._codex_scroll_by(-CODEX_SCROLL_STEP)
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_DOWN:
                    self._codex_scroll_by(CODEX_SCROLL_STEP)
                elif ev.type == pygame.MOUSEWHEEL:
                    self._codex_scroll_by(-ev.y * CODEX_SCROLL_STEP)
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button in (4, 5):
                    self._codex_scroll_by(-CODEX_SCROLL_STEP if ev.button == 4 else CODEX_SCROLL_STEP)
                elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE) and self.codex_tab == 0:
                    self._toggle_all_weapons()  # E: переключатель «Всё оружие открыто» с клавиатуры
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if self.hud.codex_back_rect.collidepoint(ev.pos):
                        self._go_menu()
                    elif self.codex_tab == 0 and self.hud.codex_toggle_rect.collidepoint(ev.pos):
                        self._toggle_all_weapons()
                    else:
                        tab = self.hud.codex_tab_at(ev.pos)
                        if tab is not None:
                            self._codex_switch_tab(tab)
            elif self.state == STATE_LEVEL_SELECT:
                # Клики по карточкам и сложности обрабатывает hud.draw_level_select (в draw)
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    if self.hud.level_panel_open():
                        self.hud.close_level_panel()  # Esc сначала закрывает панель области, потом выходит в лагерь
                    else:
                        self._level_back()
                elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                    dx = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}.get(ev.key, 0)
                    dy = {pygame.K_UP: -1, pygame.K_DOWN: 1}.get(ev.key, 0)
                    self._level_move(dx, dy)
                elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._level_enter_focus()
                elif ev.type == pygame.MOUSEMOTION:
                    self._level_keyboard = False
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.hud.level_back_rect.collidepoint(mouse_pos):
                    self._level_back()
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    self._level_keyboard = False
            elif self.state == STATE_CAMP:
                self._handle_camp_event(ev, mouse_pos)
            elif self.state == STATE_SKILL_TREE:
                # Покупка узлов выполняется внутри hud.draw_skill_tree (в draw)
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    self._go_camp()
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.hud.skill_back_rect.collidepoint(mouse_pos):
                    self._go_camp()
                elif ev.type == pygame.MOUSEWHEEL:
                    self.hud.skill_zoom_at(mouse_pos, ev.y)  # ход 36: зум колесом над областью дерева
            elif self.state == STATE_PLAYING and self.player is not None:
                if ev.type == pygame.KEYDOWN:
                    if ev.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.state = STATE_PAUSED
                        self.music.set_ducked(True)
                    elif pygame.K_1 <= ev.key <= pygame.K_4:
                        idx = ev.key - pygame.K_1
                        if self._replace_pick is not None:
                            self._replace_with_slot(idx)  # удержан F у дропа: замена слота (шаг 27 E)
                        elif self._weapon_prompt is not None:
                            # шаг 30.1: цифра у дропа при полных слотах — замена без удержания; слот 1 — пистолет
                            self._replace_pick = self._weapon_prompt
                            self._replace_with_slot(idx)
                            self._replace_pick = None
                        else:
                            self.player.switch_weapon_slot(idx + 1)  # прямой доступ к слоту инвентаря
                    elif ev.key == pygame.K_h:
                        if self.player.use_medkit():
                            self.sound.play("pickup")
                            self.particles.spawn_damage_text(self.player.x, self.player.y, "+40% HP", color=(120, 250, 140))
                    elif ev.key == pygame.K_q:
                        self._cast_orbital()
                    elif ev.key == pygame.K_e:
                        self._cast_slowmo()
                    elif ev.key == pygame.K_SPACE:
                        keys = pygame.key.get_pressed()
                        dx = (1 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0) - (1 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0)
                        dy = (1 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0) - (1 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0)
                        if self.player.start_dash(float(dx), float(dy)):
                            self.player.invuln_timer += self.tree_bonuses["dash_iframes_add"]
                elif ev.type == pygame.MOUSEWHEEL:
                    self.player.cycle_weapon(ev.y)
            elif self.state == STATE_PAUSED:
                if ev.type == pygame.KEYDOWN:
                    if ev.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.state = STATE_PLAYING
                        self.music.set_ducked(False)
                    elif ev.key == pygame.K_r:
                        self.start_new_run()
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if self.hud.pause_continue_rect.collidepoint(mouse_pos):
                        self.state = STATE_PLAYING  # W2.7: кнопка «Продолжить игру» — как Esc/P
                        self.music.set_ducked(False)
                    elif self.hud.pause_settings_rect.collidepoint(mouse_pos):
                        self._open_settings()
                    elif self.hud.pause_menu_rect.collidepoint(mouse_pos):
                        self._abandon_run()
                        self._go_menu()
            elif self.state == STATE_SETTINGS:
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        self._close_settings()
                    elif self.settings_row == 2 and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE):
                        self._toggle_all_weapons()
                    elif self.settings_row == 3 and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE):
                        self._toggle_screen_shake()
                    elif self.settings_row == 4 and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE):
                        self.set_display_mode(screen_modes.next_mode(self.display_mode))
                    elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
                        delta = SETTINGS_STEP if ev.key == pygame.K_RIGHT else -SETTINGS_STEP
                        cur = self.music_volume if self.settings_row == 0 else self.sound_volume
                        self._set_volume_row(self.settings_row, cur + delta)
                        if self.settings_row == 1:
                            self.sound.play("pickup")  # образец громкости звуков
                    elif ev.key in (pygame.K_UP, pygame.K_DOWN):
                        self.settings_row = max(0, min(4, self.settings_row + (-1 if ev.key == pygame.K_UP else 1)))
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    if self.hud.settings_back_rect.collidepoint(ev.pos):
                        self._close_settings()
                    elif self.hud.settings_toggle_rect().collidepoint(ev.pos):
                        self.settings_row = 2
                        self._toggle_all_weapons()
                    elif self.hud.settings_shake_rect().collidepoint(ev.pos):
                        self.settings_row = 3
                        self._toggle_screen_shake()
                    elif self.hud.settings_display_rect().collidepoint(ev.pos):
                        self.settings_row = 4
                        self.set_display_mode(screen_modes.next_mode(self.display_mode))
                    else:
                        row = self._settings_row_at(ev.pos)
                        if row is not None:
                            self.settings_row = row
                            self.settings_drag = row
                            self._set_volume_from_x(row, ev.pos[0])
                            if row == 1:
                                self.sound.play("pickup")
                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                    self.settings_drag = None
                elif ev.type == pygame.MOUSEMOTION and self.settings_drag is not None:
                    self._set_volume_from_x(self.settings_drag, ev.pos[0])
            elif self.state == STATE_UPGRADE:
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_1:
                        self._select_upgrade(0)
                    elif ev.key == pygame.K_2:
                        self._select_upgrade(1)
                    elif ev.key == pygame.K_3:
                        self._select_upgrade(2)
                    elif ev.key == pygame.K_r:
                        self._reroll_upgrades()
                    elif ev.key == pygame.K_TAB:
                        self._skip_upgrades()
                    elif ev.key == pygame.K_x:
                        self._banish_hovered(mouse_pos)
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    for idx, rect in enumerate(self.hud.upgrade_rects):
                        if rect.collidepoint(mouse_pos):
                            self._select_upgrade(idx)
                            break
            elif self.state == STATE_LEVEL_CLEAR:
                if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.hud.next_level_rect.collidepoint(mouse_pos)) or (
                    ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE)
                ):
                    self._load_level(self.level_idx + 1)
                    self.state = STATE_PLAYING
                    self.music.set_state("combat")
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    for idx, rect in enumerate(self.hud.shop_rects):
                        if rect.collidepoint(mouse_pos):
                            bought_uid = SHOP_POOL[idx].uid
                            if self.shop.buy_index(idx) is not None:
                                self.save.record_shop_bought(bought_uid)  # накопитель Кодекса (C)
                                if bought_uid == "reroll_pack":
                                    self.rerolls_left += 1
                                self.sound.play("coin")
                                self.particles.spawn_damage_text(self.player.x, self.player.y, "Куплено", color=(255, 210, 80))
                            break
            elif self.state in (STATE_GAME_OVER, STATE_VICTORY):
                if (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.hud.restart_rect.collidepoint(mouse_pos)) or (
                    ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_r)
                ):
                    self.start_new_run()
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.hud.hint_rect.w > 0 and self.hud.hint_rect.collidepoint(mouse_pos):
                    hint = self._results_hint()  # подсказка → карточка врага в Кодексе (шаг 29 D)
                    if hint is not None:
                        self._codex_to_card(hint["key"])
                elif (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.hud.gameover_menu_rect.collidepoint(mouse_pos)) or (
                    ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE
                ):
                    self._go_menu()

    # ------------------------------------------------------------------
    def _update_pickup_items(self, dt: float) -> None:
        """Подбор пикапов, магнит опыта/монет, таймер дропа оружия (шаг 28 D: звуки)."""
        assert self.player is not None
        mag_rad = self.player.upgrades.magnet_radius()
        coin_rad = mag_rad + 60.0
        alive_pickups: List[Pickup] = []
        drop_tick = False  # шаг 28 D: тик таймера дропа — не больше одного за кадр
        for p in self.pickups:
            p.bob_phase += dt * 4.5
            p.spin += dt  # вращение монеты (шаг 30.3 H)
            if p.ttl is not None:
                prev_ttl = p.ttl
                p.ttl -= dt  # оружие на полу при полных слотах: таймер «20, 19, 18…» (шаг 27 E)
                if p.ttl <= 0.0:
                    continue
                # тик раз в целую секунду в последние DROP_TICK_LAST_S с (шаг 28 D)
                if p.ttl <= DROP_TICK_LAST_S and math.ceil(prev_ttl) != math.ceil(p.ttl):
                    drop_tick = True
            dx = self.player.x - p.x
            dy = self.player.y - p.y
            d = math.hypot(dx, dy) or 1.0
            if p.kind == "coin":
                # шаг 30.3 H: монета летит по дуге к игроку; старт — первое касание радиуса магнита, дальше дуга держится
                if p.pull_from is None and d < coin_rad:
                    coin_art.start_pull(p, d)
                if p.pull_from is not None:
                    p.pull_t += dt
                    p.x, p.y = coin_art.pull_point(p.pull_from, (self.player.x, self.player.y), p.pull_t, p.pull_total, p.pull_lift)
                    d = math.hypot(self.player.x - p.x, self.player.y - p.y)
            elif p.kind.startswith("xp_") and d < mag_rad:
                pull = 360.0 * (1.0 - d / mag_rad + 0.35)
                p.x += (dx / d) * pull * dt
                p.y += (dy / d) * pull * dt
                d = math.hypot(self.player.x - p.x, self.player.y - p.y)
            if d <= self.player.radius + p.radius + 4 and p.kind.startswith("weapon:"):
                got = self._take_weapon_pickup(p)
                if got is None:
                    self._floor_weapon(p)  # слоты полные: дроп остаётся на полу, звука нет (шаг 28 D)
                    alive_pickups.append(p)
                elif got == "equip":
                    self.sound.play_fx("equip")  # скрип/клац, высота ±5% (шаг 28 D)
                elif got in ("dup", "coin"):
                    self.sound.play_fx("dup_convert" if got == "dup" else "coin")
                # "gone": закрытое оружие пропадает молча
            elif d <= self.player.radius + p.radius + 4:
                if p.kind == "medkit":
                    self.sound.play_fx("medkit")
                    self.player.heal(30.0)
                    self.particles.spawn_damage_text(self.player.x, self.player.y, "+30 HP", color=(120, 250, 140))
                elif p.kind == "ammo":
                    self.sound.play_fx("ammo")
                    msg = self.player.add_ammo_pickup()
                    self.particles.spawn_damage_text(self.player.x, self.player.y, msg, color=(255, 220, 110))
                elif p.kind == "coin":
                    self.player.coins += p.value
                    self.sound.play_fx("coin")  # один звук монеты (раньше играли и pickup, и coin)
                    self.particles.spawn_damage_text(self.player.x, self.player.y, f"+{p.value} {coins_word(p.value)}", color=(255, 210, 80))
                else:
                    self.sound.play_fx("pickup")
                    self.player.gain_xp(p.xp_amount)
            else:
                alive_pickups.append(p)
        self.pickups = alive_pickups
        if drop_tick:
            self.sound.play_fx("drop_tick")

    def update(self, dt: float) -> None:
        if self.state != STATE_PLAYING or self.player is None or self.level_rt is None:
            return
        if self._death_freeze_t is not None:  # смерть: мир стоит, маркер на арене, затем итоги (шаг 30.3, 3e)
            self._death_freeze_t -= dt
            if self._death_freeze_t > 0.0:
                return
            self._death_freeze_t = None
            self._finish_run(victory=False, reached_level=self.level_idx + 1)
            return
        if self.ambient is not None:
            self.ambient.update(dt)  # фоновые объекты дрейфуют (визуально, без влияния на бой)
        self.vignette_t += dt  # время пульсации виньетки при низком HP (шаг 29 A, п.6)
        self.vignette.update(dt, self.player.hp / max(1, self.player.max_hp) if self.player is not None else 1.0)
        self._update_music_intensity()  # вход адаптивной музыки: враги, урон за 5 с, босс, HP (шаг 29 E)
        self.telemetry.run_time += dt  # телеметрия: время забега (шаг 27 A)
        self._update_replace_hold(dt, pygame.key.get_pressed())  # удержание замены у дропа (шаг 27 E)
        self._weapon_prompt = self._near_floor_weapon()  # подсказка «Занять слот» при полных слотах (шаг 30.1)
        if self.monster_banner is not None:
            self.monster_banner["t"] = float(self.monster_banner["t"]) - dt
            if float(self.monster_banner["t"]) <= 0.0:
                self.monster_banner = None
        if self.synergy_banner is not None:
            self.synergy_banner["t"] = float(self.synergy_banner["t"]) - dt
            if float(self.synergy_banner["t"]) <= 0.0:
                self.synergy_banner = None
        self.super_flash_timer = max(0.0, self.super_flash_timer - dt)
        self.combo.update(dt)
        self.ice_slow_timer = max(0.0, self.ice_slow_timer - dt)
        self._update_puddles(dt)
        keys = pygame.key.get_pressed()
        mx, my = screen_modes.mouse_pos()
        mouse_world = (mx + self.cam_x, my + self.cam_y)
        aw = self.level_rt.level_def.arena_w
        ah = self.level_rt.level_def.arena_h
        obstacles = self.level_rt.obstacle_rects
        walls = self.level_rt.wall_rects()  # ход 34: периметр маски — для всех монстров, и для летающих/подземных

        px0, py0 = self.player.x, self.player.y
        px_before, py_before = self.player.x, self.player.y
        is_dashing, _, _ = self.player.update(dt, keys, mouse_world, aw, ah, obstacles)
        self._update_evolutions(dt, math.hypot(self.player.x - px_before, self.player.y - py_before) > 0.05)
        if self.ice_slow_timer > 0.0:
            self.player.x = px0 + (self.player.x - px0) * ICE_SLOW_FACTOR
            self.player.y = py0 + (self.player.y - py0) * ICE_SLOW_FACTOR
        self._evo_dash_shatter(px0, py0, is_dashing)
        self._update_dash_fx()
        if is_dashing:
            frame = self.player.current_frame(self._player_frames())
            self.particles.spawn_dash_trail(self.player.x, self.player.y, frame)
        self.player.ensure_weapon_ready()

        time_scale = 0.35 if self.player.slowmo_timer > 0.0 else 1.0

        # Стрельба («Ярость боли» и «Фугас» применяются внутри try_shoot)
        fired_now = False
        trigger_held = bool(pygame.mouse.get_pressed()[0])  # огонь зажат (телеметрия «стрельбы», шаг 27 B)
        if trigger_held:
            new_bullets, wid, muzzle = self.player.try_shoot()
            # crit_damage_mult дерева: player.py задаёт крит x2.0 константой, докручиваем разницу
            crit_extra = self.tree_bonuses["crit_damage_mult"] / 2.0 - 1.0
            if abs(crit_extra) > 1e-9:
                for nb in new_bullets:
                    if nb.is_crit:
                        nb.damage *= 1.0 + crit_extra
            if new_bullets:
                fired_now = True
                self.player_bullets.extend(new_bullets)
                self.sound.play(f"shoot_{wid}")
                self.particles.spawn_muzzle_flash(muzzle[0], muzzle[1], self.player.aim_angle, new_bullets[0].color)
        # телеметрия: время ношения и стрельбы по текущему оружию (шаг 27 B, задача E п.7).
        # «Стрельба» = огонь зажат с этим оружием в руках (не кадры с выстрелом: те занижали время в разы)
        self.telemetry.add_time(self.player.current_weapon, dt, trigger_held)

        self._update_camera()

        # spawn_mult сложности: пока очередь волны не пуста, LevelRuntime тикает только таймер спавна,
        # поэтому ускоряем dt только в этом случае (пауза между волнами не меняется)
        # Hit-stop: после убийства мир замирает на несколько кадров. Игрок и его таймеры
        # (кулдауны, неуязвимость) уже обновлены реальным dt выше, поэтому пауза их не ускоряет
        # и не сдвигает. Эффекты продолжают идти, чтобы удар читался.
        if self.hitstop_frames > 0:
            self.hitstop_frames -= 1
            self.particles.update(dt)
            return

        spawn_dt = dt * self._diff().spawn_mult if self.level_rt.spawn_queue else dt
        n_before = len(self.monsters)
        level_cleared, boss_spawned = self.level_rt.update(
            spawn_dt, self.monsters, self.cam_x, self.cam_y, SCREEN_W, SCREEN_H, self.player.x, self.player.y,
            wave_dt=dt,  # таймеры волн 20–35 с не сжимаются множителем сложности
        )
        for new_m in self.monsters[n_before:]:
            self._apply_difficulty(new_m)
            if new_m.mtype in bestiary.NEW_TYPES:
                self.save.mark_seen(new_m.mtype)  # бестиарий (шаг 30 K): вид «встречен» при появлении в бою
        if boss_spawned:
            self.sound.play("boss_roar")
            self.particles.add_shake(10.0, 0.45)
        # Стингер старта волны: только таймерная волна (на волне с боссом звучит сирена босса)
        rel = self.level_rt.released
        if rel < self._last_released:
            self._last_released = rel  # начался новый уровень
        if rel > self._last_released:
            self._last_released = rel
            if not self.level_rt.level_def.waves[rel - 1].has_boss:
                self.sound.play("wave_start")
            present = self.level_rt.level_def.waves[rel - 1].present
            if present and not self.save.is_presented(present):
                # Презентация вида: баннер и отметка в прогрессе — один раз (шаг 30 V); волна спавнит одну фигуру
                self.save.mark_presented(present)
                self.monster_banner = {"mtype": present, "t": MONSTER_BANNER_S}
                self.sound.play("wave_start")

        # --- Динамическая музыка: напряжённый слой на волнах с танками/боссом ---
        wave = self.level_rt.level_def.waves[self.level_rt.wave_idx]
        tension = wave.has_boss or ("tank" in wave.counts) or any(m.mtype == "boss" for m in self.monsters)
        self.music.set_state("tension" if tension else "combat")

        def on_bomber_explode(bomber: Monster) -> None:
            self._handle_explosion(bomber.x, bomber.y, BOMBER_BLAST_RADIUS, 0.0, hurt_player=True, hurt_monsters=False)

        def on_boss_phase2() -> None:
            self.sound.play("boss_roar")
            self.particles.add_shake(14.0, 0.5)
            self.particles.spawn_damage_text(self.player.x, self.player.y - 30, "ФАЗА II: ЯРОСТЬ", color=(255, 120, 60))

        update_buffers(self.monsters, dt * time_scale)
        update_resonators(self.monsters, dt * time_scale)  # импульсы Резонатора (шаг 30 M2)
        update_collectors(self.monsters, self.pickups, dt * time_scale)  # канал и кража Сборщика (шаг 30 M4)
        for m in self.monsters:
            m.tick_hit(dt)  # таймер замирания цели идёт в реальном времени (шаг 30.1)
            m.update(
                dt=0.0 if m.hit_freeze > 0.0 else dt * time_scale,  # замирает только цель попадания, не мир
                px=self.player.x,
                py=self.player.y,
                player_dashing=self.player.dash_timer > 0.0,  # рывок: дальние не стреляют (шаг 30, решение)
                arena_w=aw,
                arena_h=ah,
                obstacles=obstacles,
                walls=walls,
                enemy_bullets=self.enemy_bullets,
                spawn_minion_cb=self._spawn_minion,
                on_boss_phase2_cb=on_boss_phase2,
                on_bomber_explode_cb=on_bomber_explode,
                player_vx=self.player.vx,  # маркер Рыхлителя идёт по ходу игрока (шаг 30 M1)
                player_vy=self.player.vy,
            )
            if m.events:
                self._drain_monster_events(m)
        separate_monsters(self.monsters)

        # «Ледяная аура»: замедление вокруг игрока
        if self.player.shop_rank("ice_aura") > 0:
            for m in self.monsters:
                if not m.dead and math.hypot(m.x - self.player.x, m.y - self.player.y) < ICE_AURA_RADIUS:
                    m.apply_slow(0.30, 0.4)

        # «Боевой дрон»: висит у плеча и стреляет по ближайшему монстру
        if self.player.shop_rank("combat_drone") > 0:
            rank = self.player.shop_rank("combat_drone")
            anchor_x = self.player.x - 46.0
            anchor_y = self.player.y - 46.0
            self.drone_x += (anchor_x - self.drone_x) * min(1.0, dt * 4.0)
            self.drone_y += (anchor_y - self.drone_y) * min(1.0, dt * 4.0)
            self.drone_fire_cd -= dt
            if self.drone_fire_cd <= 0.0:
                near = min(
                    (m for m in self.monsters if not m.dead and math.hypot(m.x - self.drone_x, m.y - self.drone_y) < 420.0),
                    key=lambda m: math.hypot(m.x - self.drone_x, m.y - self.drone_y),
                    default=None,
                )
                if near is not None:
                    ang = math.atan2(near.y - self.drone_y, near.x - self.drone_x)
                    self.player_bullets.append(
                        Bullet(
                            x=self.drone_x, y=self.drone_y,
                            vx=math.cos(ang) * 800.0, vy=math.sin(ang) * 800.0,
                            angle=ang, radius=4.0,
                            damage=drone_damage(rank),
                            pierce_left=1, explosion_radius=0.0, knockback=60.0,
                            sprite_key="smg", color=(110, 235, 255),
                            source=SOURCE_DRONE,
                        )
                    )
                    self.sound.play("shoot_smg")
                    self.drone_fire_cd = DRONE_FIRE_INTERVAL

        # «Гренадерский пояс»: бесплатный взрыв вокруг курсора
        belt_rank = self.player.shop_rank("grenadier_belt")
        if belt_rank > 0:
            self.belt_timer -= dt
            if self.belt_timer <= 0.0:
                self.belt_timer = GRENADE_BELT_INTERVAL
                wx, wy = mx + self.cam_x, my + self.cam_y
                self._handle_explosion(wx, wy, GRENADE_BELT_RADIUS, belt_damage(belt_rank), False, True)

        # Контактный урон: монстры кусаются сильнее на поздних уровнях
        dmg_scale = 1.0 + 0.22 * self.level_idx
        for m in self.monsters:
            if m.dead or m.spec.contact_damage <= 0.0 or m.burrowed:  # без контакта: Рыхлитель, Сборщик (шаг 30)
                continue
            if circle_hit(self.player.x, self.player.y, self.player.radius, m.x, m.y, m.radius):
                dx = self.player.x - m.x
                dy = self.player.y - m.y
                d = math.hypot(dx, dy) or 1.0
                nx, ny = dx / d, dy / d
                if self._hit_player(
                    Damage(
                        m.spec.contact_damage * dmg_scale * m.dmg_mult(),
                        owner=OWNER_MONSTER, source=SOURCE_CONTACT,
                        kx=nx * m.spec.push_force, ky=ny * m.spec.push_force,
                    ),
                    shake=(6.0, 0.16),
                    attacker=m.mtype,
                ):
                    if m.elite and m.affix == "ice":
                        if self.ice_slow_timer <= 0.0:
                            self.particles.spawn_damage_text(self.player.x, self.player.y - 30, "ЗАМЕДЛЕНИЕ", color=ELITE_AFFIX_COLORS["ice"])
                        self.ice_slow_timer = ICE_SLOW_S

        # Пули игрока: субшаги, рикошет плазмы, самонаведение ракет
        alive_pbullets: List[Bullet] = []
        for b in self.player_bullets:
            destroyed = False
            landed = False
            if b.evo == "guillotine" and not b.secondary and not b.beam_logged:
                self._guillotine_register(b)
            steer_homing(b, self.monsters, dt)
            speed = math.hypot(b.vx, b.vy)
            steps = max(1, math.ceil(speed * dt / BULLET_STEP_PX))
            sdt = dt / steps
            for _ in range(steps):
                if not b.update(sdt):
                    destroyed = True
                    landed = True
                    break
                if b.x < 0 or b.x > aw or b.y < 0 or b.y > ah:
                    if b.ricochet_left > 0:
                        b.x = max(4.0, min(aw - 4.0, b.x))
                        b.y = max(4.0, min(ah - 4.0, b.y))
                        # Отражаем только ту ось, по которой реально вышли за границу
                        if b.x <= 4.0 or b.x >= aw - 4.0:
                            b.vx = -b.vx
                        if b.y <= 4.0 or b.y >= ah - 4.0:
                            b.vy = -b.vy
                        b.ricochet_left -= 1
                        b.angle = math.atan2(b.vy, b.vx)
                        self.sound.play("hit")
                        self.particles.spawn_muzzle_flash(b.x, b.y, b.angle, b.color)
                    else:
                        destroyed = True
                        landed = True  # вылет за арену — приземление (мина Могильщика у края)
                        b.x = max(4.0, min(aw - 4.0, b.x))
                        b.y = max(4.0, min(ah - 4.0, b.y))
                        break
                hit_wall = False
                for rect in obstacles:
                    if rect.collidepoint(b.x, b.y):
                        hit_wall = True
                        if b.ricochet_left > 0 and reflect_bullet(b, rect):
                            self.sound.play("hit")
                            self.particles.spawn_muzzle_flash(b.x, b.y, b.angle, b.color)
                            break
                        if b.explosion_radius > 0:
                            self._explode_or_land(b)
                        destroyed = True
                        break
                if destroyed:
                    break
                if hit_wall:
                    continue

                removed = False
                for m in self.monsters:
                    if m.dead or id(m) in b.hit_ids or m.burrowed:  # под землёй прямой удар не проходит (M1)
                        continue
                    if not layer_ok(b, m.airborne):  # слой попадания (шаг 30 Z; оглушённая на земле веспа — наземная, M3)
                        continue
                    if b.secondary and b.attack is not None and id(m) in b.attack["ids"]:
                        continue  # вторичный удар: одна цель один раз за атаку
                    if circle_hit(b.x, b.y, b.radius, m.x, m.y, m.radius):
                        b.hit_ids.add(id(m))
                        if b.explosion_radius > 0:
                            if b.evo == "corona" and not b.secondary:
                                self._corona_charge(m, b.base_damage)  # плазма взрывается: заряд — по касанию первой цели
                            self._explode_or_land(b)
                            destroyed = True
                            removed = True
                            break
                        ln = math.hypot(b.vx, b.vy) or 1.0
                        kx = (b.vx / ln) * b.knockback
                        ky = (b.vy / ln) * b.knockback
                        self.sound.play("hit")
                        if b.evo == "black_mold" and not b.secondary:
                            self._spore_infect(m, b.base_damage)  # до удара: и смертельный выстрел даёт стак
                        killed = self._hit_monster(
                            m,
                            Damage(
                                b.damage,
                                owner=OWNER_DRONE if b.source == SOURCE_DRONE else OWNER_PLAYER,
                                source=b.source, crit=b.is_crit, secondary=b.secondary, kx=kx, ky=ky,
                            ),
                            HitFx(blood=6, blood_angle=b.angle, blood_pos=(b.x, b.y), number=True),
                        )
                        self._juice_on_hit(m, b, kx, ky)  # искры, дуга и звон щита (шаг 29 A)
                        if b.slow_factor > 0.0:
                            m.apply_slow(b.slow_factor, b.slow_duration)  # криопушка
                        if b.attack is not None:
                            b.attack["ids"].add(id(m))
                        if killed and m.mtype == "shield" and b.homing > 0.0:
                            self.telemetry.shield_homing_kills += 1  # смерть щитоносца от наводящейся пули (шаг 27 B)
                        self._evo_on_hit(b, m, killed)
                        # «Цепная молния»: дуга на 2 ближайших монстра (вторичный удар цепей не запускает)
                        chain_rank = self.player.shop_rank("chain_lightning")
                        if chain_rank > 0 and not destroyed and not b.secondary:
                            chain_dmg = b.damage * 0.35
                            targets = sorted(
                                (mm for mm in self.monsters
                                 if not mm.dead and mm is not m
                                 and math.hypot(mm.x - m.x, mm.y - m.y) < CHAIN_LIGHTNING_RADIUS),
                                key=lambda mm: math.hypot(mm.x - m.x, mm.y - m.y),
                            )[:2]
                            for target in targets:
                                self._hit_monster(
                                    target,
                                    Damage(chain_dmg, source=SOURCE_CHAIN),
                                    HitFx(text_color=(140, 200, 255)),
                                )
                        b.pierce_left -= 1
                        if b.pierce_left <= 0:
                            destroyed = True
                            removed = True
                            break
                if removed:
                    break
            if landed and b.evo == "gravedigger" and not b.secondary and b.explosion_radius > 0:
                self._grave_land(b)  # конец полёта — мина (попадания и стены дают мину через _explode_or_land)
            if destroyed and b.evo == "last_word" and not b.secondary and not b.hit_ids:
                self.player.last_word_streak = 0  # промах сбрасывает серию «Последнего слова»
            if destroyed and b.acid_puddle:
                # попадание, стена или конец полёта: лужа в точке, где снаряд пропал
                self._spawn_acid_puddle(b.x, b.y, "acid")
            if not destroyed:
                alive_pbullets.append(b)
        self.player_bullets = alive_pbullets + self._evo_pending  # пули эволюций — со следующего кадра
        self._evo_pending = []

        # Пули монстров
        alive_ebullets: List[Bullet] = []
        for b in self.enemy_bullets:
            if not b.update(dt * time_scale):
                if b.acid_puddle:  # плевок долетел до точки: лужа там, где был игрок
                    self._spawn_toxic_puddle(b.x, b.y)
                continue
            if b.x < 0 or b.x > aw or b.y < 0 or b.y > ah:
                continue
            if any(rect.collidepoint(b.x, b.y) for rect in obstacles):
                continue
            if circle_hit(b.x, b.y, b.radius, self.player.x, self.player.y, self.player.radius):
                ln = math.hypot(b.vx, b.vy) or 1.0
                self._hit_player(
                    Damage(b.damage, owner=OWNER_MONSTER, source=SOURCE_PROJECTILE,
                           kx=(b.vx / ln) * b.knockback, ky=(b.vy / ln) * b.knockback),
                    shake=(5.0, 0.14),
                    attacker=b.src,
                )
                if b.acid_puddle:
                    self._spawn_toxic_puddle(b.x, b.y)
                continue
            alive_ebullets.append(b)
        self.enemy_bullets = alive_ebullets

        # Трупы (шаг 28 B): мёртвые уходят из боя сразу, визуально остаются коротким следом
        dead_now = [m for m in self.monsters if m.dead]
        if dead_now:
            self._spawn_corpses(dead_now)
        self._drop_carried_items()
        self.monsters = [m for m in self.monsters if not m.dead]
        if self.corpses:
            self.corpses = [c for c in self.corpses if c.update(dt)]

        # Подбор пикапов и магнит опыта/монет (вынесено в _update_pickup_items, шаг 28 D)
        self._update_pickup_items(dt)

        self.particles.update(dt)

        if self.player.hp <= 0.0:
            self._death_freeze_t = DEATH_FREEZE_S  # итоги — после заморозки (шаг 30.3, 3e)
            return

        if level_cleared:
            absorbed = 0
            collected_coins = 0
            remaining: List[Pickup] = []
            for p in self.pickups:
                if p.kind.startswith("xp_"):
                    absorbed += p.xp_amount
                elif p.kind == "coin":
                    collected_coins += p.value
                else:
                    remaining.append(p)
            self.pickups = remaining
            if absorbed > 0:
                self.player.gain_xp(absorbed)
                self.particles.spawn_damage_text(self.player.x, self.player.y - 20, f"+{absorbed} XP", color=(120, 220, 255))
            if collected_coins > 0:
                self.player.coins += collected_coins
                self.particles.spawn_damage_text(self.player.x, self.player.y - 40, f"+{collected_coins} {coins_word(collected_coins)}", color=(255, 210, 80))

        if self.player.pending_level_ups > 0:
            self.upgrade_choices = self._build_choices()
            self._mark_upgrades_seen()
            if self.upgrade_choices:
                self.sound.play("level_up")
                self.state = STATE_UPGRADE
                return
            self.player.pending_level_ups = 0

        if level_cleared:
            self.save.register_clear(self.level_idx, self.diff_idx, self.player.score)
            if self.level_idx + 1 >= len(LEVELS):
                self._finish_run(victory=True, reached_level=len(LEVELS))
            else:
                self.shop.open_for(self.player, self.player.coins)
                self.state = STATE_LEVEL_CLEAR
                self.music.play_finale("level_clear")  # тема конца уровня, один проход (шаг 28 E)

    # ------------------------------------------------------------------
    def draw(self) -> None:
        mouse_pos = screen_modes.mouse_pos()
        if self.state == STATE_CAMP:
            dx = CP.PANEL_SHIFT if self._camp_info is not None else 0  # W2.6-A1: ряд героев на месте (PANEL_SHIFT = 0)
            CP.draw_camp(self.screen, self.camp_scene, self.assets, self.save, CLASS_ORDER, self.run_class,
                         mouse_pos, hint_cid=CP.hero_at(CLASS_ORDER, mouse_pos, dx),
                         fire_t=pygame.time.get_ticks() / 1000.0, hero_dx=dx)
            if self._camp_info is not None:
                CP.draw_hero_panel(self.screen, self._camp_info, self.assets, self.save)
            self._present()
            return
        if self.state == STATE_LEVEL_SELECT:
            focus = self._level_focus if self._level_keyboard else None
            pick = self.hud.draw_level_select(self.screen, self.save, None, run_class=self.run_class, focus=focus)
            self._present()
            if pick is not None:
                self._start_level(pick[0], pick[1])
            return
        if self.state == STATE_SKILL_TREE:
            self.hud.draw_skill_tree(self.screen, self.save, None, icons=self.assets["icons"])
            self.hud.draw_skill_tree_footer(self.screen, self.save)
            self._present()
            return
        if self.state == STATE_CODEX:
            self.hud.bestiary_diff_idx = self.run_diff  # ход 26: бестиарий показывает роли текущей сложности
            self.hud.draw_codex(
                self.screen, self.save, self.codex_tab,
                self.run_seen_upgrades, self.run_seen_shop, self.assets["icons"], self.codex_scroll,
                self.assets["monsters"],
            )
            self._present()
            return
        if self.state == STATE_SETTINGS:
            self.hud.draw_settings(
                self.screen, self.music_volume, self.sound_volume, self.settings_row, mouse_pos,
                all_weapons_open=self.save.all_weapons_open,
                display_mode=self.display_mode,
                screen_shake=self.save.screen_shake,
            )
            self._present()
            return
        if self.state == STATE_MENU:
            focus = self._menu_focus if self._menu_keyboard else None
            self.hud.draw_menu(self.screen, mouse_pos, fx=self.menu_fire, focus=focus)
            self._present()
            return

        assert self.player is not None and self.level_rt is not None
        shake_x, shake_y = self.particles.get_shake_offset()
        cx = self.cam_x + shake_x
        cy = self.cam_y + shake_y

        self.screen.fill((22, 25, 32))
        # пол — пререндер уровня (шаг 29 A): вырезаем видимую часть, без покадровой сборки плиток
        ix, iy = int(cx), int(cy)
        if self.floor_surf is not None:
            view = pygame.Rect(ix, iy, SCREEN_W, SCREEN_H).clip(self.floor_surf.get_rect())
            if view.w > 0 and view.h > 0:
                self.screen.blit(self.floor_surf, (view.x - ix, view.y - iy), area=view)
        if self.ambient is not None:
            self.ambient.draw(self.screen, cx, cy, pygame.Rect(ix, iy, SCREEN_W, SCREEN_H))
        tiles = level_tileset(self.assets, self.level_idx + 1)  # препятствия уровня (тайлы темы)

        aw = self.level_rt.level_def.arena_w
        ah = self.level_rt.level_def.arena_h
        self._draw_death_marker(cx, cy, aw, ah)  # маркер смерти на полу, до рамки и препятствий (шаг 30.3, 3e)
        pygame.draw.rect(self.screen, (195, 55, 65), (int(-cx), int(-cy), aw, ah), 4)

        self.particles.draw_decals(self.screen, cx, cy)

        pickups_spr = self.assets["pickups"]
        for p in self.pickups:
            bob = math.sin(p.bob_phase) * 3.0
            sx = int(p.x - cx)
            sy = int(p.y - cy + bob)
            if p.kind == "coin":
                # шаг 30.3 H: спрайт 16×16 из палитры ui2 с вращением и блеском; число на монете не пишется (см. coin_art)
                self.screen.blit(coin_art.frame(coin_art.frame_index(p.spin)), (sx - coin_art.HALF, sy - coin_art.HALF))
            elif p.kind.startswith("weapon:"):
                glow = 2 + int(abs(math.sin(p.bob_phase * 0.5)) * 2)
                pygame.draw.rect(self.screen, (255, 210, 80), (sx - 14, sy - 14, 28, 28), glow, border_radius=4)
                pygame.draw.rect(self.screen, (40, 30, 20), (sx - 12, sy - 12, 24, 24), border_radius=3)
                # ход 40: дроп — принятый значок кодекса (нативный рисунок), старый спрайт — запасной
                wspr = self.assets["icons"].get(f"wpndrop:{p.weapon_id}") or self.assets.get("weapons", {}).get(p.weapon_id)
                if wspr is not None:
                    self.screen.blit(wspr, wspr.get_rect(center=(sx, sy)))
                if p is self._replace_target and p.ttl is not None and self._replace_hold > 0.0:
                    self.hud.draw_replace_hold(self.screen, sx, sy, min(1.0, self._replace_hold / REPLACE_HOLD_S))
                # таймер оружия (N15) — ниже, после препятствий
            else:
                spr = pickups_spr[p.kind]
                self.screen.blit(spr, spr.get_rect(center=(sx, sy)))

        if self._weapon_prompt is not None and self.state == STATE_PLAYING:  # «Занять слот [2–4]» над дропом (шаг 30.1)
            wp = self._weapon_prompt
            ptxt = self._prompt_cache.get(SLOT_PROMPT_TEXT)
            if ptxt is None:
                ptxt = HT.render(SLOT_PROMPT_TEXT, "xs", HT.GOLD_LT)  # подсказка слота: шрифт ui2
                self._prompt_cache[SLOT_PROMPT_TEXT] = ptxt
            self.screen.blit(ptxt, ptxt.get_rect(center=(int(wp.x - cx), int(wp.y - cy) - 30)))

        for rect, kind in self.level_rt.obstacles:
            self.screen.blit(tiles[kind], (int(rect.x - cx), int(rect.y - cy)))
        # N15 (ход 10): таймер оружия на полу — поверх препятствий, чтобы ящик/колонна не перекрывали цифры
        for p in self.pickups:
            if p.kind.startswith("weapon:") and p.ttl is not None:
                bob = math.sin(p.bob_phase) * 3.0
                self.hud.draw_floor_timer(self.screen, int(p.x - cx), int(p.y - cy + bob), p.ttl,
                                          pygame.time.get_ticks(), total=WEAPON_FLOOR_TTL)

        self._draw_puddles(cx, cy)
        self._draw_death_contours(cx, cy)  # контуры прошлых смертей — только на арене того же уровня (шаг 29 F)
        for c in self.corpses:  # трупы под живыми монстрами (шаг 28 B)
            c.draw(self.screen, cx, cy)

        boss_ref: Optional[Monster] = None
        # порядок наложения по высоте: наземные ниже, летающие поверх (шаг 30 Z)
        for m in sorted(self.monsters, key=lambda mm: (mm.z, mm.y)):
            if m.mtype == "boss":
                boss_ref = m
            m.draw(self.screen, cx, cy, self.assets["monsters"])

        self._draw_evo_world(cx, cy)
        # скин класса (шаг 28 C): кадры по char_class; неизвестный класс — базовые
        self.particles.draw_dash_under_player(self.screen, cx, cy)  # след рывка (частица + силуэты) до игрока (п.7)
        self.player.draw(self.screen, cx, cy, self._player_frames(),
                         self.assets["weapons"], self.assets["muzzle"])
        self.hud.draw_dash_ring(self.screen, int(self.player.x - cx), int(self.player.y - cy), self.player)  # ход 30: кольцо отката
        # W1.3, решение автора (вариант А): маркер смерти поверх тела героя; препятствия не перекрывает (3e)
        self._draw_death_marker_on_player(cx, cy, aw, ah)

        # Дрон поверх арены
        if self.player.shop_rank("combat_drone") > 0:
            dx_ = int(self.drone_x - cx)
            dy_ = int(self.drone_y - cy)
            pygame.draw.circle(self.screen, (110, 235, 255), (dx_, dy_), 7)
            pygame.draw.circle(self.screen, (230, 245, 255), (dx_, dy_), 3)

        bspr = self.assets["bullets"]
        for b in self.player_bullets:
            b.draw(self.screen, cx, cy, bspr)
        for b in self.enemy_bullets:
            b.draw(self.screen, cx, cy, bspr)

        self.particles.draw_particles(self.screen, cx, cy)

        if self.super_flash_timer > 0.0 and self.state in (STATE_PLAYING, STATE_PAUSED):
            k = self.super_flash_timer / self.super_flash_dur
            flash = pygame.Surface((SCREEN_W, SCREEN_H))
            flash.fill(self.super_flash_color)
            flash.set_alpha(int(self.super_flash_alpha * k))
            self.screen.blit(flash, (0, 0))

        if self.state == STATE_PLAYING:
            mx, my = mouse_pos
            pygame.draw.circle(self.screen, (255, 230, 120), (mx, my), 9, 2)
            pygame.draw.circle(self.screen, (255, 85, 85), (mx, my), 2)

        # виньетка при HP < 30% — мировой слой, HUD рисуется поверх без неё (шаг 29 A, п.6)
        if self.player is not None:
            low_a, flash_a = self.vignette.parts(self.vignette_t, self.player.hp / max(1, self.player.max_hp))
            if low_a > 0 and low_a >= flash_a:  # низкий HP: полный спрайт, как раньше
                vig = vignette_sprite(SCREEN_W, SCREEN_H, VIGNETTE_COLOR)
                vig.set_alpha(low_a)
                self.screen.blit(vig, (0, 0))
            elif flash_a > 0:  # вспышка урона: только полоса у краёв (p99, шаг 30 часть 3)
                blit_flash_band(self.screen, vignette_flash_band(SCREEN_W, SCREEN_H, VIGNETTE_COLOR), flash_a)

        self.hud.draw_hud(
            self.screen,
            self.player,
            self.level_rt.level_def.name,
            self.level_rt.wave_idx + 1,
            self.level_rt.total_waves,
            self.assets["weapons"],
            boss_ref,
            next_wave_in=self.level_rt.next_wave_in,
            combo_mult=self.combo.mult,
            combo_count=self.combo.count,
            combo_decay=self.combo.decay_ratio,
            combo_flash=self.combo.flash_ratio,
            weapon_open=self.save.weapon_open,
            # баннер вида или синергии на экране: строка правила Берсерка скрыта (раздел 4д)
            banner_on=self.state == STATE_PLAYING and (self.monster_banner is not None or self.synergy_banner is not None),
            hud_icons=self.assets["icons"],  # ход 31, п.1: слот оружия в бою — авторский HUD-кроп
        )

        if self.monster_banner is not None and self.state == STATE_PLAYING:
            mb = str(self.monster_banner["mtype"])
            self.hud.draw_monster_banner(
                self.screen, MONSTER_SPECS[mb].name.upper(), bestiary.DANGER_TEXT.get(mb, ""),
                float(self.monster_banner["t"]),
            )
        if self.synergy_banner is not None and self.state == STATE_PLAYING:
            self.hud.draw_synergy_banner(
                self.screen, str(self.synergy_banner["name"]), str(self.synergy_banner["effect"]),
                float(self.synergy_banner["t"]),
            )

        if self.state == STATE_PAUSED:
            self.hud.draw_pause(self.screen)
        elif self.state == STATE_UPGRADE:
            self.hud.draw_upgrade_screen(
                self.screen, self.upgrade_choices, self.player, self.assets["icons"], mouse_pos,
                rerolls_left=self.rerolls_left, reroll_enabled=self._can_reroll(),
                banish_left=self.player.upgrades.banish_left,
            )
        elif self.state == STATE_LEVEL_CLEAR:
            self.run_seen_shop.update(s.uid for s in SHOP_POOL)  # Кодекс (C): магазин показан в забеге
            self.hud.draw_shop_screen(self.screen, self.player, self.shop, mouse_pos)
        elif self.state == STATE_GAME_OVER:
            self.hud.draw_game_over(self.screen, self.player, self.level_rt.level_def.level_num, False, mouse_pos, self.entries, self.results_run, self._results_hint(), record=self.save.best_score)
        elif self.state == STATE_VICTORY:
            self.hud.draw_game_over(self.screen, self.player, self.level_rt.level_def.level_num, True, mouse_pos, self.entries, self.results_run, self._results_hint(), record=self.save.best_score)
        elif self.state == STATE_NAME_ENTRY:
            self.hud.draw_name_entry(self.screen, self.name_buf, self.pending_record or {}, mouse_pos)

        self._present()

    def run(self) -> None:
        _log.info("Crimson Arena v%s (формат progress.json %s)", VERSION, PROGRESS_VERSION)  # шаг 26а
        while True:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.handle_events()
            self._menu_tick(dt)  # живое меню и отложенный переход (шаг 29 B)
            self.update(dt)
            self.draw()
            self.music.update(dt)  # кроссфейды — каждый кадр, в любом состоянии


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    Game().run()
