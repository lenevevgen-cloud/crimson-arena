"""Иконки Кодекса (шаг 30.1, п.4): 20 улучшений — уникальные силуэты.

Категория задаёт подложку (форма и цвет по смыслу, как просили в ТЗ):
  атака   — тёплые цвета, подложка «скруглённый квадрат»;
  защита  — синие, подложка «щит»;
  утилита — жёлто-зелёные, подложка «круг».
Символ задаёт смысл и различает иконки внутри категории: ни один символ не повторяется.
Иконка 40×40 (как была у улучшений). Нет записи в UPGRADE_ICON_SPEC — KeyError (сборка падает, без буквы).
"""
import math
import os
from typing import Dict, Tuple

import pygame

BOX = 40
# W2.9 (часть 1): иконки улучшений, узлов дерева и товаров — пак ИИ3 (56 PNG, база 128×128 в icons_ai3/).
# В игре — только целые масштабы: 64 или 128 (nearest от базы 128). Дробные размеры запрещены (решение автора).
ICON_AI3_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons_ai3")
ICON_AI3_BASE = 128
ICON_AI3_SIZES = (64, 128, 256)
ICON_SIZE = 64          # размер иконки улучшения/узла/товара в кодексе и на экране выбора
_AI3_CACHE: Dict[Tuple[str, int], pygame.Surface] = {}
CENTER = (20, 20)

# uid улучшения -> (категория, символ). Категории — решение по смыслу (в upgrades.py категории нет).
UPGRADE_ICON_SPEC: Dict[str, Tuple[str, str]] = {
    "damage": ("attack", "sword"),
    "fire_rate": ("attack", "bolts"),
    "bullet_speed": ("attack", "speed_lines"),
    "explosion": ("attack", "burst"),
    "crit": ("attack", "bullseye"),
    "multishot": ("attack", "fan"),
    "pierce": ("attack", "spear"),
    "knockback": ("attack", "waves"),
    "berserk": ("attack", "flame"),
    "vampirism": ("attack", "drop"),
    "max_hp": ("defense", "heart"),
    "regen": ("defense", "cross"),
    "armor": ("defense", "shield_emblem"),
    "move_speed": ("defense", "boot"),
    "dash_cd": ("defense", "chevrons"),
    "magnet": ("utility", "magnet"),
    "xp_bonus": ("utility", "star"),
    "luck": ("utility", "clover"),
    "ammo_pack": ("utility", "crate"),
    "accuracy": ("utility", "crosshair"),
}

# Узлы дерева умений (skilltree.SKILL_NODES, 21) и товары магазина (shop.SHOP_POOL, 15) — п.4г.
# Вкладка «Улучшения» содержит 20 + 21 + 15 = 56 записей: символы уникальны на всей вкладке.
SKILL_ICON_SPEC: Dict[str, Tuple[str, str]] = {
    "core": ("utility", "orb"),
    "atk_caliber": ("attack", "bullet"),
    "atk_rapid": ("attack", "trigger"),
    "atk_precision": ("attack", "lens"),
    "atk_velocity": ("attack", "double_bullet"),
    "atk_lethal": ("attack", "claws"),
    "sur_fortress": ("defense", "tower"),
    "sur_regen": ("defense", "leaf"),
    "sur_armor": ("defense", "plate"),
    "sur_field_repair": ("defense", "wrench"),
    "sur_steel_will": ("defense", "anvil"),
    "mob_stride": ("utility", "steps"),
    "mob_reactive": ("utility", "jet"),
    "mob_extra_charge": ("utility", "battery"),
    "mob_phantom": ("utility", "ghost"),
    "mob_power_dash": ("utility", "arrow"),
    "loot_hunter": ("utility", "coin"),
    "loot_luck": ("utility", "eye"),
    "loot_stash": ("utility", "bag"),
    "loot_magnet": ("utility", "funnel"),
    "loot_elite": ("utility", "trophy"),
}
SHOP_ICON_SPEC: Dict[str, Tuple[str, str]] = {
    "grenadier_belt": ("attack", "grenade"),
    "orbital_strike": ("attack", "orbit"),
    "double_dash": ("utility", "twin_arrows"),
    "combat_drone": ("attack", "drone"),
    "titanium_skin": ("defense", "hex"),
    "time_dilation": ("utility", "hourglass"),
    "ricochet": ("attack", "bounce"),
    "homing": ("attack", "seek"),
    "chain_lightning": ("attack", "chain"),
    "ice_aura": ("defense", "snowflake"),
    "blood_harvest": ("attack", "sickle"),
    "pain_fury": ("attack", "spikes"),
    "reroll_pack": ("utility", "dice"),
    "medkit_pack": ("defense", "medkit"),
    "shield_pack": ("defense", "shield_solid"),
}
CODEX_ICON_SPEC: Dict[str, Tuple[str, str]] = {**UPGRADE_ICON_SPEC, **SKILL_ICON_SPEC, **SHOP_ICON_SPEC}

CATEGORY_COLORS = {
    "attack": (255, 120, 80),    # тёплые
    "defense": (95, 175, 255),   # синие
    "utility": (190, 230, 90),   # жёлто-зелёные
}
CATEGORY_FILL = {
    "attack": (46, 30, 30),
    "defense": (24, 34, 52),
    "utility": (34, 44, 26),
}


def _backing(surf: pygame.Surface, cat: str) -> None:
    col = CATEGORY_COLORS[cat]
    fill = CATEGORY_FILL[cat]
    if cat == "attack":
        pygame.draw.rect(surf, fill, (3, 3, 34, 34), border_radius=7)
        pygame.draw.rect(surf, col, (3, 3, 34, 34), 2, border_radius=7)
    elif cat == "defense":
        pts = [(20, 2), (37, 8), (35, 25), (20, 38), (5, 25), (3, 8)]
        pygame.draw.polygon(surf, fill, pts)
        pygame.draw.polygon(surf, col, pts, 2)
    else:
        pygame.draw.circle(surf, fill, CENTER, 18)
        pygame.draw.circle(surf, col, CENTER, 18, 2)


def _sym(surf: pygame.Surface, sym: str, c: Tuple[int, int, int]) -> None:
    w = (235, 240, 250)
    d = pygame.draw
    if sym == "sword":
        d.line(surf, c, (11, 29), (27, 13), 4)
        d.line(surf, w, (14, 22), (18, 26), 3)
        d.line(surf, c, (22, 24), (26, 28), 3)
    elif sym == "bolts":
        d.polygon(surf, c, [(23, 8), (13, 22), (19, 22), (16, 32), (27, 17), (21, 17)])
    elif sym == "speed_lines":
        for y, x0, x1 in ((13, 10, 30), (20, 12, 32), (27, 14, 28)):
            d.line(surf, c, (x0, y), (x1, y), 3)
    elif sym == "burst":
        d.circle(surf, c, CENTER, 4)
        for k in range(8):
            a = k * math.pi / 4
            d.line(surf, c, (20 + 7 * math.cos(a), 20 + 7 * math.sin(a)), (20 + 14 * math.cos(a), 20 + 14 * math.sin(a)), 2)
    elif sym == "bullseye":
        d.circle(surf, c, CENTER, 10, 2)
        d.circle(surf, c, CENTER, 5, 2)
        d.circle(surf, c, CENTER, 2)
    elif sym == "fan":
        for ex, ey in ((28, 10), (31, 20), (28, 30)):
            d.line(surf, c, (11, 30), (ex, ey), 3)
    elif sym == "spear":
        d.line(surf, c, (8, 20), (26, 20), 3)
        d.polygon(surf, c, [(32, 20), (24, 14), (24, 26)])
        d.circle(surf, w, (9, 20), 2)
    elif sym == "waves":
        for r in (6, 11, 16):
            d.arc(surf, c, pygame.Rect(12 - r, 20 - r, 2 * r, 2 * r), -0.9, 0.9, 2)
    elif sym == "flame":
        d.polygon(surf, c, [(20, 7), (28, 18), (26, 30), (20, 33), (14, 30), (12, 20), (16, 22)])
        d.polygon(surf, w, [(20, 20), (23, 26), (20, 30), (17, 26)])
    elif sym == "drop":
        d.polygon(surf, c, [(20, 7), (29, 22), (25, 30), (15, 30), (11, 22)])
        d.circle(surf, c, (20, 24), 7)
    elif sym == "heart":
        d.circle(surf, c, (15, 17), 6)
        d.circle(surf, c, (25, 17), 6)
        d.polygon(surf, c, [(9, 19), (31, 19), (20, 31)])
    elif sym == "cross":
        d.rect(surf, c, (16, 9, 8, 22))
        d.rect(surf, c, (9, 16, 22, 8))
    elif sym == "shield_emblem":
        d.polygon(surf, c, [(20, 11), (29, 14), (28, 23), (20, 30), (12, 23), (11, 14)], 3)
        d.circle(surf, c, CENTER, 3)
    elif sym == "boot":
        d.rect(surf, c, (14, 9, 8, 16))
        d.polygon(surf, c, [(14, 25), (28, 25), (29, 30), (14, 31)])
    elif sym == "chevrons":
        d.lines(surf, c, False, [(11, 11), (19, 20), (11, 29)], 4)
        d.lines(surf, c, False, [(21, 11), (29, 20), (21, 29)], 4)
    elif sym == "magnet":
        d.rect(surf, c, (10, 9, 6, 18))
        d.rect(surf, c, (24, 9, 6, 18))
        d.rect(surf, c, (10, 23, 20, 6))
        d.rect(surf, w, (10, 9, 6, 5))
        d.rect(surf, w, (24, 9, 6, 5))
    elif sym == "star":
        pts = []
        for k in range(10):
            r = 14 if k % 2 == 0 else 6
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((20 + r * math.cos(a), 21 + r * math.sin(a)))
        d.polygon(surf, c, pts)
    elif sym == "clover":
        for x, y in ((15, 15), (25, 15), (15, 25), (25, 25)):
            d.circle(surf, c, (x, y), 5)
        d.rect(surf, c, (19, 22, 2, 12))
    elif sym == "crate":
        d.rect(surf, c, (9, 12, 22, 16), 3)
        d.line(surf, c, (9, 20), (31, 20), 2)
        d.line(surf, c, (20, 12), (20, 28), 2)
    elif sym == "crosshair":
        d.circle(surf, c, CENTER, 10, 2)
        d.line(surf, c, (20, 6), (20, 13), 2)
        d.line(surf, c, (20, 27), (20, 34), 2)
        d.line(surf, c, (6, 20), (13, 20), 2)
        d.line(surf, c, (27, 20), (34, 20), 2)
    elif sym == "orb":
        d.circle(surf, c, CENTER, 9)
        d.circle(surf, c, CENTER, 13, 2)
    elif sym == "bullet":
        d.rect(surf, c, (16, 8, 8, 14))
        d.polygon(surf, c, [(16, 22), (24, 22), (20, 32)])
    elif sym == "trigger":
        d.lines(surf, c, False, [(12, 10), (27, 10), (27, 18), (18, 18), (18, 31)], 3)
    elif sym == "lens":
        d.circle(surf, c, (18, 18), 9, 3)
        d.line(surf, c, (25, 25), (32, 32), 4)
    elif sym == "double_bullet":
        for x in (10, 23):
            d.rect(surf, c, (x, 13, 6, 12))
            d.polygon(surf, c, [(x, 25), (x + 6, 25), (x + 3, 32)])
    elif sym == "claws":
        for x0, x1 in ((12, 16), (20, 20), (28, 24)):
            d.line(surf, c, (x0, 9), (x1, 31), 3)
    elif sym == "tower":
        d.rect(surf, c, (12, 16, 16, 16))
        for x in (12, 18, 24):
            d.rect(surf, c, (x, 9, 4, 7))
    elif sym == "leaf":
        d.polygon(surf, c, [(20, 7), (31, 15), (27, 30), (14, 33), (9, 18)])
        d.line(surf, w, (14, 29), (24, 14), 2)
    elif sym == "plate":
        for y in (10, 17, 24):
            d.rect(surf, c, (9, y, 22, 5), border_radius=2)
    elif sym == "wrench":
        d.line(surf, c, (13, 29), (23, 17), 5)
        d.circle(surf, c, (26, 13), 6)
        d.rect(surf, w, (24, 9, 6, 5))
    elif sym == "anvil":
        d.polygon(surf, c, [(7, 13), (33, 13), (28, 20), (24, 20), (24, 26), (30, 31), (10, 31), (16, 26), (16, 20), (12, 20)])
    elif sym == "steps":
        for x, y in ((9, 26), (17, 20), (25, 14)):
            d.rect(surf, c, (x, y, 7, 14 - (y - 14) // 2 + 6))
    elif sym == "jet":
        d.polygon(surf, c, [(20, 6), (25, 18), (25, 28), (20, 31), (15, 28), (15, 18)])
        d.polygon(surf, c, [(15, 22), (9, 29), (15, 28)])
        d.polygon(surf, c, [(25, 22), (31, 29), (25, 28)])
        d.line(surf, w, (18, 31), (20, 36), 3)
    elif sym == "battery":
        d.rect(surf, c, (9, 12, 22, 16), 3, border_radius=2)
        d.rect(surf, c, (31, 17, 3, 6))
        d.rect(surf, c, (13, 16, 12, 10))
    elif sym == "ghost":
        d.circle(surf, c, (20, 16), 9)
        d.polygon(surf, c, [(11, 16), (29, 16), (29, 31), (25, 27), (20, 31), (15, 27), (11, 31)])
        d.circle(surf, w, (16, 16), 2)
        d.circle(surf, w, (24, 16), 2)
    elif sym == "arrow":
        d.rect(surf, c, (7, 17, 16, 6))
        d.polygon(surf, c, [(23, 9), (33, 20), (23, 31)])
    elif sym == "coin":
        d.circle(surf, c, CENTER, 11)
        d.circle(surf, w, CENTER, 6, 2)
    elif sym == "eye":
        d.lines(surf, c, True, [(6, 20), (20, 10), (34, 20), (20, 30)], 3)
        d.circle(surf, c, CENTER, 4)
    elif sym == "bag":
        d.polygon(surf, c, [(12, 15), (28, 15), (31, 33), (9, 33)])
        d.arc(surf, c, pygame.Rect(14, 6, 12, 14), 0.0, math.pi, 3)
    elif sym == "funnel":
        d.polygon(surf, c, [(7, 9), (33, 9), (23, 22), (23, 32), (17, 32), (17, 22)])
    elif sym == "trophy":
        d.polygon(surf, c, [(11, 9), (29, 9), (26, 22), (14, 22)])
        d.rect(surf, c, (18, 22, 4, 6))
        d.rect(surf, c, (13, 28, 14, 4))
    elif sym == "grenade":
        d.circle(surf, c, (20, 23), 10)
        d.rect(surf, w, (17, 9, 6, 5))
        d.line(surf, w, (23, 9), (28, 5), 2)
    elif sym == "orbit":
        d.ellipse(surf, c, pygame.Rect(6, 15, 28, 11), 2)
        d.circle(surf, c, CENTER, 6)
    elif sym == "twin_arrows":
        d.line(surf, c, (9, 14), (27, 14), 3)
        d.polygon(surf, c, [(33, 14), (26, 9), (26, 19)])
        d.line(surf, c, (13, 26), (31, 26), 3)
        d.polygon(surf, c, [(7, 26), (14, 21), (14, 31)])
    elif sym == "drone":
        d.line(surf, c, (10, 10), (30, 30), 2)
        d.line(surf, c, (30, 10), (10, 30), 2)
        for x, y in ((10, 10), (30, 10), (10, 30), (30, 30)):
            d.circle(surf, c, (x, y), 4)
        d.circle(surf, w, CENTER, 4)
    elif sym == "hex":
        d.polygon(surf, c, [(20, 7), (31, 13), (31, 27), (20, 33), (9, 27), (9, 13)], 3)
        d.polygon(surf, c, [(20, 15), (25, 18), (25, 24), (20, 27), (15, 24), (15, 18)])
    elif sym == "hourglass":
        d.polygon(surf, c, [(11, 8), (29, 8), (21, 20), (29, 32), (11, 32), (19, 20)], 3)
        d.polygon(surf, c, [(16, 27), (24, 27), (20, 22)])
    elif sym == "bounce":
        d.lines(surf, c, False, [(8, 12), (20, 29), (32, 12)], 3)
        d.circle(surf, w, (20, 29), 3)
    elif sym == "seek":
        d.line(surf, c, (6, 34), (18, 22), 3)
        d.circle(surf, c, (26, 14), 7)
        d.circle(surf, w, (26, 14), 3)
    elif sym == "chain":
        d.circle(surf, c, (12, 14), 5, 2)
        d.circle(surf, c, (28, 26), 5, 2)
        d.line(surf, c, (16, 17), (24, 23), 3)
    elif sym == "snowflake":
        for k in range(3):
            a = k * math.pi / 3
            d.line(surf, c, (20 - 13 * math.cos(a), 20 - 13 * math.sin(a)), (20 + 13 * math.cos(a), 20 + 13 * math.sin(a)), 3)
    elif sym == "sickle":
        d.lines(surf, c, False, [(9, 31), (15, 15), (31, 8)], 4)
        d.line(surf, c, (9, 31), (13, 35), 4)
    elif sym == "spikes":
        for x in (8, 16, 24):
            d.polygon(surf, c, [(x, 30), (x + 4, 14), (x + 8, 30)])
        d.rect(surf, c, (8, 30, 24, 3))
    elif sym == "dice":
        d.rect(surf, c, (9, 9, 22, 22), 3, border_radius=4)
        for x, y in ((15, 15), (25, 25), (20, 20)):
            d.circle(surf, c, (x, y), 2)
    elif sym == "medkit":
        d.rect(surf, c, (8, 12, 24, 20), border_radius=3)
        d.rect(surf, w, (18, 15, 4, 14))
        d.rect(surf, w, (14, 19, 12, 4))
    elif sym == "shield_solid":
        d.polygon(surf, c, [(20, 8), (31, 12), (30, 24), (20, 33), (10, 24), (9, 12)])
        d.line(surf, w, (20, 14), (20, 27), 2)
    else:
        raise KeyError(f"нет символа {sym!r}")


def ai3_icon(uid: str, size: int = ICON_SIZE) -> pygame.Surface:
    """Иконка пака ИИ3 по uid: база icons_ai3/<uid>.png (128×128), масштаб nearest до size (64 или 128).
    Нет файла или дробный размер — исключение (без фолбэка и без буквы-заглушки)."""
    if size not in ICON_AI3_SIZES:
        raise ValueError(f"размер иконки {size} не целое кратное пака (допустимо: {ICON_AI3_SIZES})")
    key = (uid, size)
    if key not in _AI3_CACHE:
        path = os.path.join(ICON_AI3_DIR, uid + ".png")
        base = pygame.image.load(path).convert_alpha()  # FileNotFoundError — иконки нет в паке
        if base.get_size() != (ICON_AI3_BASE, ICON_AI3_BASE):
            raise ValueError(f"{path}: размер {base.get_size()}, ожидалось {ICON_AI3_BASE}×{ICON_AI3_BASE}")
        if size == ICON_AI3_BASE:
            _AI3_CACHE[key] = base
        else:
            _AI3_CACHE[key] = pygame.transform.scale(base, (size, size))  # nearest
    return _AI3_CACHE[key]


def make_upgrade_icon(uid: str) -> pygame.Surface:
    """Иконка записи Кодекса (улучшение, узел дерева или товар магазина): пак ИИ3, 64 px.
    Прежняя процедурная иконка (категория + символ) сохранена в _backing/_sym для тестов уникальности."""
    CODEX_ICON_SPEC[uid]  # KeyError: нет записи в каталоге — ошибка сборки, без фолбэка
    return ai3_icon(uid, ICON_SIZE)


def build_upgrade_icons(uids) -> Dict[str, pygame.Surface]:
    """Иконки для всех uid улучшений; проверка уникальности символов — в тесте."""
    return {uid: make_upgrade_icon(uid) for uid in uids}


# ----------------------------------------------------------------------
# Бейджи классов (шаг 30.1, п.4в): один шаблон (шестиугольник), разные цвет и деталь.
CLASS_BADGE_SPEC: Dict[str, Tuple[Tuple[int, int, int], str]] = {
    "rifleman": ((110, 170, 255), "bullet"),
    "saboteur": ((120, 230, 150), "bolt"),
    "drummer": ((255, 170, 90), "drum"),
    "berserker": ((235, 80, 80), "claws"),
}


def _badge_detail(surf: pygame.Surface, det: str, c: Tuple[int, int, int]) -> None:
    d = pygame.draw
    if det == "bullet":
        d.rect(surf, c, (17, 12, 6, 16))
        d.polygon(surf, c, [(17, 12), (23, 12), (20, 6)])
    elif det == "bolt":
        d.polygon(surf, c, [(22, 9), (14, 22), (19, 22), (17, 31), (26, 17), (21, 17)])
    elif det == "drum":
        d.circle(surf, c, CENTER, 9, 3)
        d.circle(surf, c, CENTER, 3)
    elif det == "claws":
        for x in (14, 20, 26):
            d.line(surf, c, (x, 9), (x - 4, 31), 3)
    else:
        raise KeyError(f"нет детали {det!r}")


def make_class_badge(cid: str) -> pygame.Surface:
    col, det = CLASS_BADGE_SPEC[cid]  # KeyError: нет класса — ошибка сборки
    surf = pygame.Surface((BOX, BOX), pygame.SRCALPHA)
    hexa = [(20 + 18 * math.cos(math.pi / 3 * k + math.pi / 6), 20 + 18 * math.sin(math.pi / 3 * k + math.pi / 6)) for k in range(6)]
    pygame.draw.polygon(surf, (24, 28, 38), hexa)
    pygame.draw.polygon(surf, col, hexa, 2)
    _badge_detail(surf, det, col)
    return surf


ICON_PAD = 3  # N4 (зам. 3): поле от края коробки — контур ствола не упирается в край карточки


def make_weapon_icon(sprite: pygame.Surface, box: int = BOX) -> pygame.Surface:
    """Спрайт ствола в боксе box×box: обрезка по содержимому, поле ICON_PAD, ЦЕЛЫЙ масштаб nearest (N4).
    Раньше — smoothscale на нецелый коэффициент до самых краёв: пиксель-арт размывался, контур касался и выглядел обрезанным."""
    r = sprite.get_bounding_rect()
    src = sprite.subsurface(r).copy() if r.w > 0 and r.h > 0 else sprite
    w, h = src.get_size()
    inner = box - 2 * ICON_PAD
    k = max(1, min(inner // max(1, w), inner // max(1, h)))
    scaled = pygame.transform.scale(src, (w * k, h * k))  # nearest, целый масштаб
    out = pygame.Surface((box, box), pygame.SRCALPHA)
    out.blit(scaled, scaled.get_rect(center=(box // 2, box // 2)))
    return out
