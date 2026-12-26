"""W1.2b: внедрение эскизов bomber, resonator и холмика burrower (ок автора, 2026-12-25).

Визуальный слой: кадры перенесены из reports/step30.3/w1_2b/sketch_w12b.py без изменения пикселей
(те же функции, палитры и контур P07 1 px через ai2_monsters._outline). Логика, коллизии, телеграфы,
подземный режим и z пикировщика НЕ меняются: модуль даёт только кадры, monsters_new рисует их вместо
процедурных фигур (старый код оставлен как запасной путь, если кадра нет).

Ключи словаря спрайтов (плоский словарь, как у W1.2 среза 2):
  bomber                — {направление: [4 кадра ходьбы]}; влево — зеркало; вверх/вниз — боковой кадр
  resonator_idle        — 2 кадра (кольцо пульсирует, узлы вращаются); resonator_idle_l — зеркало
  burrower_mound        — 2 кадра холмика 72×72 (подземный режим); burrower_mound_l — зеркало
"""
import math
from typing import Dict, List

import pygame

import ai2_monsters as AM

OUTLINE = AM.OUTLINE  # P07 #f2f6ff

BOMB = dict(ink=(74, 66, 76), iron=(190, 166, 158), steel=(228, 210, 196), ember=(232, 140, 92), spark=(250, 228, 160))
RES = dict(ink=(36, 54, 74), dark=(63, 109, 138), mid=(127, 196, 214), body=(223, 231, 245), ring=(110, 220, 255))
MOUND = dict(ink=(48, 38, 62), dirt=(115, 81, 110), clay=(165, 121, 103), sand=(215, 181, 140), moss=(185, 225, 208))


def _surf(n: int) -> pygame.Surface:
    s = pygame.Surface((n, n), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def _bomber_frame(f: int, walk: bool = True) -> pygame.Surface:
    s = _surf(52)
    c = BOMB
    # W1.2b-фикс (п.7/11): 4 различных кадра цикла — широкий контакт / переход (левая) / узкий контакт / переход (правая).
    # Прежняя формула (lift 0,1,0,-1) давала кадры 0 и 2 с одинаковыми пикселями (хэш совпадал).
    lf, rf = [((15, 46), (37, 46)), ((24, 44), (33, 46)), ((20, 46), (32, 46)), ((24, 46), (33, 44))][f % 4] if walk else ((19, 46), (33, 46))
    for foot in (lf, rf):
        pygame.draw.line(s, c["ink"], (26, 36), foot, 5)
        pygame.draw.ellipse(s, c["ink"], (foot[0] - 4, foot[1] - 2, 9, 5))
    pygame.draw.ellipse(s, c["ink"], (9, 12, 34, 34))
    pygame.draw.ellipse(s, c["iron"], (10, 13, 32, 32))
    pygame.draw.ellipse(s, c["steel"], (17, 15, 18, 16))
    pygame.draw.polygon(s, c["iron"], [(12, 30), (26, 26), (40, 30), (26, 42)])
    pygame.draw.rect(s, c["ink"], (11, 27, 30, 4))
    for x in (15, 25, 35):
        pygame.draw.rect(s, c["steel"], (x, 28, 2, 2))
    pygame.draw.rect(s, c["spark"], (19, 20, 4, 4))
    pygame.draw.rect(s, c["spark"], (29, 20, 4, 4))
    pygame.draw.rect(s, c["ink"], (21, 21, 2, 2))
    pygame.draw.rect(s, c["ink"], (31, 21, 2, 2))
    pygame.draw.line(s, c["ink"], (18, 18), (23, 20), 2)
    pygame.draw.line(s, c["ink"], (34, 18), (29, 20), 2)
    pygame.draw.polygon(s, c["ink"], [(20, 34), (32, 34), (26, 38)])
    pygame.draw.line(s, c["ink"], (26, 12), (30, 5), 3)
    pygame.draw.line(s, c["steel"], (26, 12), (30, 5), 1)
    if f % 2 == 0:
        pygame.draw.circle(s, c["ember"], (31, 4), 4)
        pygame.draw.circle(s, c["spark"], (31, 4), 2)
    else:
        pygame.draw.circle(s, c["ember"], (31, 4), 2)
    return s


def _resonator_frame(f: int) -> pygame.Surface:
    s = _surf(52)
    c = RES
    cx, cy = 26, 26
    r = 14 + f * 2
    pygame.draw.circle(s, c["ring"], (cx, cy), r, 1)
    body = [(cx, cy - 13), (cx + 12, cy), (cx, cy + 13), (cx - 12, cy)]
    pygame.draw.polygon(s, c["ink"], body)
    pygame.draw.polygon(s, c["dark"], [(cx - 10, cy), (cx, cy - 11), (cx, cy + 11)])
    pygame.draw.polygon(s, c["body"], [(cx + 9, cy - 1), (cx, cy - 11), (cx, cy + 1)])
    pygame.draw.polygon(s, c["mid"], [(cx + 7, cy + 2), (cx, cy + 1), (cx, cy + 11)])
    pygame.draw.line(s, c["body"], (cx, cy - 13), (cx, cy + 13), 1)
    for k in range(3):
        a = (k * 120 + f * 40) * math.pi / 180.0
        nx, ny = cx + int(r * math.cos(a)), cy + int(r * math.sin(a))
        pygame.draw.circle(s, c["ring"], (nx, ny), 2)
    return s


def _mound_frame(f: int) -> pygame.Surface:
    s = pygame.Surface((72, 72), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    c = MOUND
    rim = 2 + f
    pygame.draw.ellipse(s, c["ink"], (12, 30, 48, 24))
    pygame.draw.ellipse(s, c["dirt"], (13, 31, 46, 22))
    pygame.draw.polygon(s, c["clay"], [(16, 46), (36, 30), (56, 46), (36, 52)])
    pygame.draw.ellipse(s, c["sand"], (24, 26, 24, 14))
    pygame.draw.ellipse(s, c["moss"], (26, 28, 6, 3))
    for (x, y, rr) in ((18, 44, 3), (52, 42, 2), (34, 52, 2), (46, 50, 3)):
        pygame.draw.circle(s, c["clay"], (x, y), rr)
        pygame.draw.circle(s, c["ink"], (x, y), rr, 1)
    pygame.draw.ellipse(s, c["ink"], (30 - rim, 18 - rim // 2, 12 + 2 * rim, 8 + rim), 1)
    return s


def _outlined(img: pygame.Surface) -> pygame.Surface:
    canvas = pygame.Surface(img.get_size(), pygame.SRCALPHA)
    canvas.fill((0, 0, 0, 0))
    canvas.blit(img, (0, 0))
    return AM._outline(canvas, OUTLINE)


PAD_BOMBER = 2  # поле под искру запала и контур: холст 52 → 56, пиксели не меняются (правило поля ≥2 px, ai2 PAD2)


def _padded(img: pygame.Surface, pad: int) -> pygame.Surface:
    w, h = img.get_size()
    canvas = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    canvas.fill((0, 0, 0, 0))
    canvas.blit(img, (pad, pad))
    return canvas


def build_bomber() -> Dict[str, List[pygame.Surface]]:
    walk = [_outlined(_padded(_bomber_frame(f, True), PAD_BOMBER)) for f in range(4)]
    left = [pygame.transform.flip(s, True, False) for s in walk]
    return {"right": walk, "left": left, "up": walk, "down": walk}


def build_resonator() -> List[pygame.Surface]:
    return [_outlined(_resonator_frame(f)) for f in range(2)]


def build_mound() -> List[pygame.Surface]:
    return [_outlined(_mound_frame(f)) for f in range(2)]


def override_w12b_sprites(result: dict) -> None:
    """Подменяет записи словаря спрайтов (assets._generate_monster_sprites) для bomber и кадров resonator/burrower."""
    result["bomber"] = build_bomber()
    res = build_resonator()
    result["resonator_idle"] = res
    result["resonator_idle_l"] = [pygame.transform.flip(s, True, False) for s in res]
    mound = build_mound()
    result["burrower_mound"] = mound
    result["burrower_mound_l"] = [pygame.transform.flip(s, True, False) for s in mound]
