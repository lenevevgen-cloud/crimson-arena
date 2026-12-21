"""Deterministic, primitive-drawn sprites for a top-down roguelike."""

from __future__ import annotations

import math
import random
from collections.abc import Callable

import numpy as np
import pygame

Color = tuple[int, int, int]
DrawFrame = Callable[[pygame.Surface, int, random.Random], None]
BossDrawFrame = Callable[[pygame.Surface, int, random.Random, str], None]


def _surface(size: int) -> pygame.Surface:
    image = pygame.Surface((size, size), pygame.SRCALPHA, 32)
    image.fill((0, 0, 0, 0))
    return image


def _poly(
    image: pygame.Surface,
    points: list[tuple[float, float]],
    fill: Color | tuple[int, int, int, int],
    edge: Color | tuple[int, int, int, int] | None = None,
) -> None:
    pts = [(int(x), int(y)) for x, y in points]
    pygame.draw.polygon(image, fill, pts)
    if edge is not None:
        pygame.draw.polygon(image, edge, pts, 1)


def _ell(
    image: pygame.Surface,
    rect: tuple[float, float, float, float],
    fill: Color | tuple[int, int, int, int],
    edge: Color | tuple[int, int, int, int] | None = None,
    width: int = 1,
) -> None:
    box = tuple(int(v) for v in rect)
    pygame.draw.ellipse(image, fill, box)
    if edge is not None:
        pygame.draw.ellipse(image, edge, box, width)


def _rect(
    image: pygame.Surface,
    rect: tuple[float, float, float, float],
    fill: Color | tuple[int, int, int, int],
    edge: Color | tuple[int, int, int, int] | None = None,
    width: int = 1,
) -> None:
    box = tuple(int(v) for v in rect)
    pygame.draw.rect(image, fill, box)
    if edge is not None:
        pygame.draw.rect(image, edge, box, width)


def _line(
    image: pygame.Surface,
    points: list[tuple[float, float]],
    color: Color | tuple[int, int, int, int],
    width: int = 1,
) -> None:
    pts = [(int(x), int(y)) for x, y in points]
    if len(pts) == 2:
        pygame.draw.line(image, color, pts[0], pts[1], width)
    elif len(pts) > 2:
        pygame.draw.lines(image, color, False, pts, width)


def _circle(
    image: pygame.Surface,
    center: tuple[float, float],
    radius: int,
    fill: Color | tuple[int, int, int, int],
    edge: Color | tuple[int, int, int, int] | None = None,
) -> None:
    c = (int(center[0]), int(center[1]))
    pygame.draw.circle(image, fill, c, max(1, int(radius)))
    if edge is not None:
        pygame.draw.circle(image, edge, c, max(1, int(radius)), 1)


def _arc(
    image: pygame.Surface,
    rect: tuple[float, float, float, float],
    start: float,
    end: float,
    color: Color | tuple[int, int, int, int],
    width: int = 1,
) -> None:
    pygame.draw.arc(image, color, tuple(int(v) for v in rect), start, end, width)


def _frames(size: int, count: int, draw: DrawFrame, rng: random.Random) -> list[pygame.Surface]:
    result: list[pygame.Surface] = []
    for index in range(count):
        image = _surface(size)
        draw(image, index, rng)
        result.append(image)
    return result


def _grain(
    image: pygame.Surface,
    rng: random.Random,
    color: Color,
    count: int,
    bounds: tuple[int, int, int, int],
) -> None:
    x0, y0, x1, y1 = bounds
    if count <= 0 or x1 <= x0 or y1 <= y0:
        return
    # Coordinates are sampled only from this role's local Python RNG.
    xs = np.fromiter((rng.randrange(x0, x1) for _ in range(count)), dtype=np.int16, count=count)
    ys = np.fromiter((rng.randrange(y0, y1) for _ in range(count)), dtype=np.int16, count=count)
    for x, y in zip(xs, ys):
        point = (int(x), int(y))
        if image.get_at(point).a:
            image.set_at(point, color)


def _dotted_line_effect(image: pygame.Surface, frame: int, rng: random.Random) -> None:
    glow = (229, 227, 205, 190)
    for x in range(8 + frame * 2, 116, 10):
        _rect(image, (x, 63, 5, 2), glow)
    _circle(image, (116, 64), 7 + frame, (226, 141, 114, 100), glow)


def _aim_line_effect(image: pygame.Surface, frame: int, rng: random.Random) -> None:
    pale = (220, 230, 242, 185)
    for x in range(8, 116, 12):
        _rect(image, (x, 63, 7, 2), pale)
    _line(image, [(12, 68), (116, 68)], (154, 169, 213, 95))
    _circle(image, (118, 64), 3 + frame, (230, 167, 118, 115), pale)


def _landing_ring_effect(image: pygame.Surface, frame: int, rng: random.Random) -> None:
    radius = 15 + frame * 10
    pygame.draw.circle(image, (240, 216, 165, 170), (48, 48), radius, 1)
    pygame.draw.circle(image, (208, 163, 107, 115), (48, 48), max(5, radius - 5), 1)
    for angle in range(0, 360, 45):
        rad = math.radians(angle)
        x1, y1 = 48 + math.cos(rad) * (radius - 3), 48 + math.sin(rad) * (radius - 3)
        x2, y2 = 48 + math.cos(rad) * (radius + 2), 48 + math.sin(rad) * (radius + 2)
        _line(image, [(x1, y1), (x2, y2)], (240, 216, 165, 140))


def _mirror_states(states: dict[str, list[pygame.Surface]]) -> dict[str, list[pygame.Surface]]:
    result: dict[str, list[pygame.Surface]] = {}
    for state, frames in states.items():
        result[f"{state}_right"] = frames
        result[f"{state}_left"] = [pygame.transform.flip(frame, True, False) for frame in frames]
    return result


# A. Flyer -------------------------------------------------------------------

def _flyer_shadow(image: pygame.Surface, frame: int, rng: random.Random) -> None:
    alpha = 112 + (frame % 2) * 14
    _ell(image, (9, 38, 34, 10), (48, 39, 58, alpha))
    _ell(image, (14, 40, 24, 6), (74, 60, 83, alpha))
    _ell(image, (18, 41, 15, 3), (167, 185, 207, 60))


def _flyer_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, body, light, pale, warm = (48, 38, 60), (105, 90, 130), (167, 185, 207), (229, 227, 205), (226, 141, 114)
    if state == "death":
        for j in range(3 - frame):
            x = 18 + j * 10 + frame * 3
            _poly(image, [(x, 22 + j * 3), (x + 5, 17), (x + 10, 26), (x + 3, 31)], light if j == 1 else warm, body)
            _circle(image, (x + 7, 34 + j * 2), 2, pale)
        _grain(image, rng, pale, 3, (12, 12, 40, 42))
        return

    flap = (0, 3, 0, -3)[frame % 4] if state == "flight" else (frame % 2) * 2
    if state == "dive":
        wing_y = 19 + frame * 2
        left_wing = [(23, 18), (11, wing_y - 11), (4, wing_y + 3), (13, wing_y + 10), (23, 27)]
        right_wing = [(29, 18), (40, wing_y - 11), (48, wing_y + 3), (39, wing_y + 10), (29, 27)]
    elif state == "stunned":
        left_wing = [(22, 23), (9, 25), (5, 32), (14, 34), (23, 30)]
        right_wing = [(30, 23), (43, 25), (47, 32), (38, 34), (29, 30)]
    else:
        left_wing = [(22, 18), (12, 8 + flap), (4, 10 + flap), (8, 22 + flap), (20, 29)]
        right_wing = [(30, 18), (40, 8 + flap), (48, 10 + flap), (44, 22 + flap), (32, 29)]
    alpha = 118 if state != "stunned" else 90
    _poly(image, left_wing, (*body, alpha), (*light, alpha))
    _poly(image, right_wing, (*body, alpha), (*light, alpha))
    _line(image, [(20, 20), (12, 17 + flap), (8, 12 + flap)], (*pale, 170))
    _line(image, [(32, 20), (40, 17 + flap), (44, 12 + flap)], (*pale, 170))
    _line(image, [(19, 25), (12, 25 + flap)], (*light, 180))
    _line(image, [(33, 25), (40, 25 + flap)], (*light, 180))
    _circle(image, (21, 20), 2, warm)
    _circle(image, (31, 20), 2, warm)

    if state == "dive":
        body_points = [(22, 13), (33, 16), (35, 34), (27, 45), (19, 34)]
        tail_points = [(22, 38), (17, 47), (23, 43), (27, 49), (30, 39)]
    elif state == "stunned":
        body_points = [(16, 29), (35, 28), (39, 36), (32, 43), (16, 39)]
        tail_points = [(22, 38), (18, 46), (25, 42), (29, 48), (31, 39)]
    else:
        shift = (0, 1, 0, -1)[frame % 4] if state == "flight" else 0
        body_points = [(22, 14 + shift), (30, 14 + shift), (35, 25), (31, 37), (21, 37), (17, 25)]
        tail_points = [(21, 34), (16, 45), (22, 41), (26, 48), (30, 35)]
    _poly(image, body_points, body, light)
    for y in (20, 24, 28, 32):
        _line(image, [(19, y), (33, y)], warm if y == 24 else pale, 2)
    _ell(image, (21, 14, 10, 7), light, body)
    _line(image, [(22, 17), (18, 10)], pale)
    _line(image, [(30, 17), (34, 10)], pale)
    _circle(image, (23, 18), 1, ink)
    _circle(image, (29, 18), 1, ink)
    _poly(image, tail_points, body, light)
    _poly(image, [(16, 39), (12, 43), (17, 41)], warm, light)
    _poly(image, [(31, 39), (36, 43), (31, 41)], warm, light)
    _line(image, [(21, 30), (30, 30)], light)
    _line(image, [(23, 35), (29, 35)], warm)
    if state == "stunned":
        _line(image, [(17, 17), (20, 14)], pale)
        _line(image, [(33, 14), (36, 17)], pale)
    _grain(image, rng, pale, 4, (17, 15, 35, 39))


def generate_flyer(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _flyer_frame(s, i, r, "idle"), rng),
        "flight": _frames(52, 4, lambda s, i, r: _flyer_frame(s, i, r, "flight"), rng),
        "dive": _frames(52, 2, lambda s, i, r: _flyer_frame(s, i, r, "dive"), rng),
        "stunned": _frames(52, 2, lambda s, i, r: _flyer_frame(s, i, r, "stunned"), rng),
        "death": _frames(52, 3, lambda s, i, r: _flyer_frame(s, i, r, "death"), rng),
        "shadow": _frames(52, 1, _flyer_shadow, rng),
        "dive_telegraph": _frames(128, 2, _dotted_line_effect, rng),
    }


# B. Burrower ---------------------------------------------------------------

def _burrow_marker(image: pygame.Surface, frame: int, rng: random.Random) -> None:
    ink, shell, light, sand, mint = (48, 38, 62), (115, 81, 110), (165, 121, 103), (215, 181, 140), (185, 225, 208)
    radius = 26 + frame * 2
    pygame.draw.circle(image, (*mint, 76 + frame * 22), (36, 36), radius, 1)
    pygame.draw.circle(image, (*sand, 150), (36, 36), 18 + frame, 1)
    _ell(image, (10, 25, 52, 26), shell, light)
    _ell(image, (18, 31, 36, 16), sand, shell)
    _poly(image, [(26, 37), (36, 27), (46, 37), (36, 43)], ink, mint)
    for a, b in [((9, 34), (17, 33)), ((54, 32), (63, 30)), ((15, 47), (20, 43)), ((52, 44), (58, 48))]:
        _line(image, [a, b], sand)
    _circle(image, (36, 36), 3, mint)
    _grain(image, rng, sand, 8, (8, 23, 64, 54))


def _burrower_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, shell, warm, sand, mint = (48, 38, 62), (115, 81, 110), (165, 121, 103), (215, 181, 140), (185, 225, 208)
    if state == "death":
        for j in range(3 - frame):
            y = 17 + j * 10 + frame * 2
            _ell(image, (12 + j * 2, y, 29 - j * 3, 8), warm if j % 2 else shell, sand)
            _line(image, [(18 + j * 2, y + 4), (38 - j, y + 4)], mint)
        _poly(image, [(33, 8), (43, 16), (34, 19)], sand, shell)
        _grain(image, rng, mint, 4, (10, 10, 44, 46))
        return

    emerge_count = (2, 3, 4)[frame] if state == "emerge" else 4
    if state == "retreat":
        emerge_count = 3 - frame
    yoff = 6 if state == "attack" else 0
    if state == "vulnerable":
        _ell(image, (9, 28, 34, 17), shell, warm)
        _line(image, [(15, 35), (37, 35)], sand, 2)
        _circle(image, (22, 32), 2, mint)
        _circle(image, (31, 32), 2, mint)
        for x in (13, 20, 27, 34, 41):
            _line(image, [(x, 30), (x - 2, 26)], sand)
    else:
        count = max(1, emerge_count)
        for j in range(count):
            y = 19 + j * 7 - yoff
            _ell(image, (13 + (j % 2), y, 27 - (j % 2) * 2, 9), warm if j % 2 else shell, sand)
            _line(image, [(18, y + 4), (34, y + 4)], mint if j == 0 else ink, 1)
            _arc(image, (17, y + 1, 18, 7), 0.2, 2.6, sand)
        head_y = 4 + yoff + (2 if state == "retreat" else 0)
        _poly(image, [(19, head_y + 13), (25, head_y), (34, head_y + 4), (38, head_y + 15), (30, head_y + 21)], sand, shell)
        _poly(image, [(25, head_y + 3), (31, head_y + 4), (35, head_y + 12), (27, head_y + 14)], warm, mint)
        _line(image, [(24, head_y + 7), (33, head_y + 8)], ink, 2)
        _circle(image, (23, head_y + 12), 2, mint)
        _circle(image, (32, head_y + 13), 2, mint)
        _circle(image, (23, head_y + 12), 1, ink)
        _circle(image, (32, head_y + 13), 1, ink)
        _poly(image, [(17, head_y + 17), (11, head_y + 20), (19, head_y + 20)], warm, sand)
        _poly(image, [(37, head_y + 17), (43, head_y + 19), (37, head_y + 21)], warm, sand)
        _line(image, [(26, head_y + 3), (35, head_y + 11)], mint)
        _poly(image, [(16, 43), (11, 47), (20, 45), (24, 48), (27, 43)], shell, sand)
    if state == "attack":
        _poly(image, [(29, 4), (47, 12), (35, 18), (30, 13)], sand, mint)
        _line(image, [(34, 15), (45, 20)], warm, 2)
    if state == "retreat":
        _ell(image, (7, 42, 38, 8), (48, 38, 62, 145))
    _grain(image, rng, mint, 5, (14, 7, 42, 46))


def generate_burrower(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "underground": _frames(72, 2, _burrow_marker, rng),
        "emerge": _frames(52, 3, lambda s, i, r: _burrower_frame(s, i, r, "emerge"), rng),
        "attack": _frames(52, 2, lambda s, i, r: _burrower_frame(s, i, r, "attack"), rng),
        "vulnerable": _frames(52, 2, lambda s, i, r: _burrower_frame(s, i, r, "vulnerable"), rng),
        "retreat": _frames(52, 2, lambda s, i, r: _burrower_frame(s, i, r, "retreat"), rng),
        "death": _frames(52, 3, lambda s, i, r: _burrower_frame(s, i, r, "death"), rng),
    }


# C. Shieldbearer -----------------------------------------------------------

def _shield_overlay(image: pygame.Surface, mode: int, frame: int = 0) -> None:
    ink, steel, pale, gold, coral = (51, 38, 62), (117, 98, 134), (182, 197, 209), (216, 184, 122), (228, 140, 120)
    if mode == 2:
        _poly(image, [(33, 15), (48, 18), (46, 30), (41, 35), (33, 28)], steel, pale)
        _poly(image, [(34, 31), (41, 36), (46, 30), (45, 44), (39, 49), (33, 41)], steel, gold)
        _poly(image, [(32, 22), (29, 28), (33, 34)], gold, pale)
        _line(image, [(35, 18), (44, 21)], pale)
        return
    _poly(image, [(32, 9), (46, 13), (49, 21), (47, 38), (40, 48), (32, 41), (29, 24)], steel, pale)
    _poly(image, [(34, 13), (44, 16), (46, 23), (43, 39), (39, 44), (34, 39), (32, 23)], ink, gold)
    _poly(image, [(35, 17), (42, 19), (43, 31), (38, 37), (34, 30)], steel, pale)
    _line(image, [(39, 17), (39, 40)], pale)
    _circle(image, (34, 20), 1, gold)
    _circle(image, (45, 23), 1, gold)
    _circle(image, (39, 42), 1, gold)
    _line(image, [(32, 14), (36, 12), (44, 15)], pale)
    if mode == 1:
        _line(image, [(35, 17), (39, 23), (36, 29), (42, 34), (40, 41)], coral, 2)
        _line(image, [(39, 23), (44, 21), (46, 25)], coral)
        _line(image, [(36, 29), (32, 31)], coral)
        _line(image, [(42, 34), (46, 36)], gold)
        if frame % 2:
            _circle(image, (47, 15), 2, coral)


def _shieldbearer_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, steel, pale, gold, coral = (51, 38, 62), (117, 98, 134), (182, 197, 209), (216, 184, 122), (228, 140, 120)
    if state == "death":
        for j in range(3 - frame):
            _poly(image, [(14 + j * 8, 21 + j * 4), (25 + j * 4, 15), (32 + j * 3, 27), (21 + j * 7, 35)], steel, pale)
        _shield_overlay(image, 2)
        _grain(image, rng, gold, 4, (12, 12, 48, 47))
        return
    walk = (0, 1, 0, -1)[frame % 4] if state == "walk" else 0
    _poly(image, [(16, 17), (28, 11), (37, 18), (35, 36), (28, 42), (15, 35)], steel, pale)
    _poly(image, [(18, 19), (28, 15), (33, 21), (31, 34), (23, 37), (17, 31)], ink, steel)
    _poly(image, [(21, 18), (29, 15), (33, 22), (28, 26), (20, 24)], steel, pale)
    _line(image, [(21, 23), (30, 23)], gold, 2)
    _circle(image, (23, 23), 1, coral)
    _circle(image, (29, 23), 1, coral)
    _poly(image, [(16, 20), (10, 19), (12, 27), (17, 28)], steel, pale)
    _poly(image, [(32, 19), (37, 18), (39, 26), (34, 28)], steel, pale)
    _poly(image, [(18, 29), (31, 27), (33, 35), (20, 37)], pale, steel)
    _line(image, [(22, 30), (22, 36)], steel)
    _line(image, [(27, 29), (28, 35)], steel)
    _rect(image, (19, 37, 12, 3), gold, steel)
    _circle(image, (25, 38), 2, coral)
    _poly(image, [(18, 39), (23, 39), (23, 48 + walk), (16, 47 + walk)], steel, pale)
    _poly(image, [(27, 39), (33, 38), (35, 47 - walk), (28, 48 - walk)], steel, pale)
    _rect(image, (14, 46 + walk, 10, 3), ink, pale)
    _rect(image, (29, 46 - walk, 9, 3), ink, pale)
    _poly(image, [(13, 13), (18, 10), (21, 15), (17, 20)], gold, pale)
    _line(image, [(12, 14), (9, 9)], pale)
    _line(image, [(19, 13), (23, 10)], pale)
    _line(image, [(16, 34), (11, 38)], steel, 2)
    _circle(image, (15, 35), 2, gold)
    _shield_overlay(image, 1 if state == "shield_cracked" else 0, frame)
    if state == "attack":
        _line(image, [(34, 30), (46, 25)], gold, 3)
        _poly(image, [(44, 20), (49, 23), (45, 29), (41, 25)], coral, pale)
    if state == "shield_cracked":
        _circle(image, (47, 15), 2, coral)
    _grain(image, rng, pale, 4, (14, 13, 40, 45))


def generate_shieldbearer(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    overlay = [_surface(52) for _ in range(3)]
    for mode, image in enumerate(overlay):
        _shield_overlay(image, mode)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _shieldbearer_frame(s, i, r, "idle"), rng),
        "walk": _frames(52, 4, lambda s, i, r: _shieldbearer_frame(s, i, r, "walk"), rng),
        "attack": _frames(52, 2, lambda s, i, r: _shieldbearer_frame(s, i, r, "attack"), rng),
        "shield_cracked": _frames(52, 2, lambda s, i, r: _shieldbearer_frame(s, i, r, "shield_cracked"), rng),
        "death": _frames(52, 3, lambda s, i, r: _shieldbearer_frame(s, i, r, "death"), rng),
        "shield_overlay": overlay,
    }


# D. Amplifier ---------------------------------------------------------------

def _amplifier_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, blue, teal, mint, amber = (32, 57, 75), (76, 137, 151), (121, 212, 207), (199, 242, 217), (216, 169, 110)
    if state == "death":
        for j in range(3 - frame):
            x = 14 + j * 10 + frame
            _poly(image, [(x + 7, 11 + j * 2), (x + 13, 24), (x + 7, 33), (x, 22)], teal if j == 1 else blue, mint)
        _circle(image, (27, 31), 4, amber)
        _grain(image, rng, mint, 5, (8, 8, 44, 46))
        return
    if state == "charge":
        radius = (19, 15, 11, 7)[frame]
    elif state == "pulse":
        radius = 14 + frame * 10
    else:
        radius = 17 + frame
    _poly(image, [(26, 4), (37, 15), (43, 28), (32, 45), (22, 45), (9, 28), (16, 15)], blue, mint)
    _poly(image, [(26, 7), (34, 18), (30, 27), (26, 42), (13, 27), (19, 17)], ink, teal)
    _poly(image, [(26, 7), (34, 18), (30, 27), (26, 42)], teal, mint)
    _poly(image, [(14, 18), (7, 13), (11, 25), (17, 27)], blue, mint)
    _poly(image, [(35, 18), (45, 10), (42, 27), (34, 30)], blue, mint)
    _poly(image, [(20, 39), (17, 46), (26, 42)], teal, mint)
    _poly(image, [(32, 39), (37, 46), (27, 43)], teal, mint)
    _line(image, [(20, 15), (26, 10), (32, 15)], mint)
    _line(image, [(16, 26), (24, 31), (31, 27), (38, 25)], teal)
    _line(image, [(19, 33), (26, 37), (34, 32)], blue, 2)
    _circle(image, (26, 26), max(2, radius - 10), (*mint, 100))
    _circle(image, (26, 26), 5 + (frame % 2 if state in ("idle", "pulse") else 0), teal, mint)
    _circle(image, (26, 26), 2, amber)
    _circle(image, (25, 25), 1, mint)
    for box in ((16, 16, 20, 20), (19, 19, 14, 14)):
        _arc(image, box, 0.2, 2.1, mint)
        _arc(image, box, 3.3, 5.2, amber)
    for c in ((11, 30), (41, 31), (26, 10), (26, 43)):
        _circle(image, c, 2, amber)
    _line(image, [(13, 31), (17, 29)], mint)
    _line(image, [(35, 29), (39, 31)], mint)
    _line(image, [(25, 13), (26, 18)], mint)
    if state == "charge":
        pygame.draw.circle(image, (*amber, 190), (26, 26), radius, 1)
        _circle(image, (26, 26), 7, (*teal, 140))
    elif state == "pulse":
        pygame.draw.circle(image, (*mint, 125), (26, 26), min(23, 11 + frame * 8), 1)
        pygame.draw.circle(image, (*amber, 105), (26, 26), min(19, 7 + frame * 8), 1)
    _grain(image, rng, mint, 4, (15, 13, 38, 43))


def _amplifier_radius(image: pygame.Surface, frame: int, rng: random.Random) -> None:
    center = (160, 160)
    pygame.draw.circle(image, (121, 212, 207, 42), center, 158, 1)
    pygame.draw.circle(image, (199, 242, 217, 28), center, 151, 1)
    for start, end in ((0.12, 0.78), (1.10, 1.92), (2.28, 3.12), (3.55, 4.36), (5.08, 5.83)):
        _arc(image, (8, 8, 304, 304), start, end, (216, 169, 110, 85), 1)
    for angle in range(0, 360, 45):
        rad = math.radians(angle + frame * 4)
        x1, y1 = center[0] + math.cos(rad) * 150, center[1] + math.sin(rad) * 150
        x2, y2 = center[0] + math.cos(rad) * 158, center[1] + math.sin(rad) * 158
        _line(image, [(x1, y1), (x2, y2)], (199, 242, 217, 75))


def generate_amplifier(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _amplifier_frame(s, i, r, "idle"), rng),
        "charge": _frames(52, 4, lambda s, i, r: _amplifier_frame(s, i, r, "charge"), rng),
        "pulse": _frames(52, 2, lambda s, i, r: _amplifier_frame(s, i, r, "pulse"), rng),
        "death": _frames(52, 3, lambda s, i, r: _amplifier_frame(s, i, r, "death"), rng),
        "radius_ring": _frames(320, 1, _amplifier_radius, rng),
    }


# E. Collector ---------------------------------------------------------------

def _collector_bag(image: pygame.Surface, full: bool) -> None:
    ink, hide, straw, cream, sage = (59, 41, 56), (139, 98, 85), (210, 184, 135), (241, 228, 194), (177, 212, 194)
    if full:
        _poly(image, [(8, 13), (19, 9), (26, 15), (24, 30), (16, 34), (7, 27)], cream, hide)
        _poly(image, [(9, 17), (18, 13), (22, 18), (21, 28), (15, 30), (9, 25)], straw, cream)
        _line(image, [(9, 22), (19, 18), (24, 22)], cream)
        _ell(image, (11, 22, 11, 8), cream, straw)
    else:
        _poly(image, [(9, 14), (18, 12), (23, 17), (21, 27), (14, 30), (8, 25)], straw, cream)
        _poly(image, [(11, 17), (18, 15), (20, 24), (14, 27), (10, 23)], hide, cream)
    _line(image, [(8, 14), (15, 12), (22, 15)], cream)
    _line(image, [(10, 16), (17, 20), (21, 15)], sage, 2)
    _line(image, [(17, 20), (14, 25)], cream)
    _circle(image, (17, 20), 2, sage)
    _line(image, [(10, 18), (8, 28)], straw)
    _line(image, [(19, 17), (23, 27)], straw)
    _line(image, [(12, 25), (19, 24)], cream)
    _rect(image, (13, 18, 3, 2), sage)


def _collector_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, hide, straw, cream, sage = (59, 41, 56), (139, 98, 85), (210, 184, 135), (241, 228, 194), (177, 212, 194)
    if state == "death":
        _collector_bag(image, frame == 0)
        for j in range(3 - frame):
            x = 19 + j * 8
            _poly(image, [(x, 22 + j * 3), (x + 8, 18), (x + 12, 30), (x + 4, 36)], hide, straw)
        _circle(image, (38, 20), 2, cream)
        _grain(image, rng, sage, 4, (10, 12, 45, 46))
        return
    full = state == "run_full"
    _collector_bag(image, full)
    stride = (0, 2, 0, -2)[frame % 4] if state in ("run", "run_full") else 0
    lean = 2 if state in ("run", "run_full", "steal") else 0
    _poly(image, [(19 + lean, 18), (33 + lean, 20), (39 + lean, 29), (34, 39), (20, 36), (15, 27)], hide, straw)
    _poly(image, [(22 + lean, 20), (32 + lean, 22), (34, 29), (27, 34), (19, 29)], straw, cream)
    _poly(image, [(34, 24), (43, 25), (40, 31), (33, 32)], hide, cream)
    _line(image, [(27, 24), (37, 25)], ink, 2)
    _line(image, [(29, 23), (34, 23)], cream)
    _circle(image, (31, 25), 1, sage)
    _line(image, [(37, 31), (42, 30)], ink)
    _poly(image, [(17, 23), (13, 20), (11, 28), (17, 30)], hide, straw)
    _line(image, [(17, 30), (12, 34)], cream)
    _poly(image, [(21, 34), (27, 34), (24 + stride, 44), (18 + stride, 46)], hide, straw)
    _poly(image, [(28, 34), (34, 34), (38 - stride, 43), (34 - stride, 47)], hide, straw)
    _poly(image, [(34, 31), (39, 33), (41 + stride, 42), (37 + stride, 43)], hide, cream)
    _line(image, [(19 + stride, 46), (25 + stride, 46)], ink, 2)
    _line(image, [(34 - stride, 47), (40 - stride, 47)], ink, 2)
    _line(image, [(39 + stride, 43), (44 + stride, 43)], ink, 2)
    _line(image, [(23, 36), (29, 38)], cream)
    _circle(image, (20, 18), 2, sage)
    _line(image, [(22, 16), (25, 14)], cream)
    _line(image, [(13, 31), (9, 34)], straw)
    if state == "steal":
        reach = (0, 2, 4)[frame]
        _line(image, [(39, 28), (45, 31 + reach)], cream, 2)
        _circle(image, (45, 31 + reach), 2, sage)
        _circle(image, (47, 29 + reach), 1, cream)
        _line(image, [(43, 35), (48, 36)], straw)
    if full:
        _circle(image, (16, 20), 2, sage)
        _circle(image, (20, 24), 1, cream)
    if state in ("run", "run_full"):
        _line(image, [(6, 32), (11, 30)], straw)
        _line(image, [(7, 38), (13, 36)], cream)
    _grain(image, rng, cream, 3, (17, 18, 40, 39))


def generate_collector(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    bags = [_surface(52), _surface(52)]
    _collector_bag(bags[0], False)
    _collector_bag(bags[1], True)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _collector_frame(s, i, r, "idle"), rng),
        "run": _frames(52, 4, lambda s, i, r: _collector_frame(s, i, r, "run"), rng),
        "steal": _frames(52, 3, lambda s, i, r: _collector_frame(s, i, r, "steal"), rng),
        "run_full": _frames(52, 4, lambda s, i, r: _collector_frame(s, i, r, "run_full"), rng),
        "death": _frames(52, 3, lambda s, i, r: _collector_frame(s, i, r, "death"), rng),
        "bag_overlay": bags,
    }


# F. Marksman ---------------------------------------------------------------

def _marksman_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, indigo, steel, pale, amber = (43, 44, 72), (98, 94, 153), (154, 169, 213), (220, 230, 242), (230, 167, 118)
    if state == "death":
        for j in range(3 - frame):
            _poly(image, [(13 + 10 * j, 20 + j * 4), (25 + 8 * j, 15), (30 + 8 * j, 25), (18 + 9 * j, 34)], indigo, steel)
        _line(image, [(36, 24), (47, 19)], amber, 2)
        _grain(image, rng, pale, 4, (10, 12, 47, 46))
        return
    lift = (0, 1, 0, -1)[frame % 4] if state == "walk" else 0
    _poly(image, [(17, 14), (25, 10), (31, 16), (28, 25), (20, 27), (15, 22)], indigo, steel)
    _poly(image, [(19, 17), (25, 14), (28, 19), (24, 22), (18, 21)], pale, steel)
    _line(image, [(20, 19), (23, 19)], ink, 2)
    _line(image, [(26, 19), (28, 19)], ink, 2)
    _circle(image, (21, 17), 1, amber)
    _circle(image, (27, 17), 1, amber)
    _poly(image, [(25, 20), (45, 16), (48, 18), (46, 22), (28, 25)], steel, pale)
    _poly(image, [(31, 21), (45, 18), (45, 20), (31, 23)], indigo, steel)
    _rect(image, (44, 16, 4, 3), amber, pale)
    _line(image, [(35, 17), (37, 14)], pale)
    _rect(image, (29, 23, 8, 5), indigo, steel)
    _line(image, [(31, 25), (37, 24)], pale)
    _poly(image, [(16, 20), (10, 18), (8, 22), (14, 26)], indigo, steel)
    _poly(image, [(21, 25), (28, 25), (29, 36), (21, 37)], steel, indigo)
    _poly(image, [(20, 35), (23, 36), (21 + lift, 46), (16 + lift, 47)], indigo, steel)
    _poly(image, [(25, 35), (29, 35), (32 - lift, 45), (28 - lift, 47)], indigo, steel)
    _line(image, [(15 + lift, 47), (22 + lift, 47)], ink, 2)
    _line(image, [(28 - lift, 47), (34 - lift, 47)], ink, 2)
    _poly(image, [(19, 28), (15, 33), (19, 35), (22, 30)], indigo, pale)
    _circle(image, (19, 31), 2, amber)
    _rect(image, (13, 27, 4, 8), ink, steel)
    _rect(image, (14, 28, 2, 2), amber)
    _rect(image, (14, 31, 2, 2), pale)
    _line(image, [(18, 27), (22, 29)], pale)
    _line(image, [(18, 34), (22, 37)], steel)
    if state == "aim":
        _poly(image, [(27, 20), (43, 15), (46, 17), (31, 24)], pale, steel)
        _circle(image, (25, 18), 3, amber)
    elif state == "fire":
        _poly(image, [(46, 16), (49, 14), (48, 19), (49, 22), (46, 21)], amber, pale)
        _line(image, [(43, 18), (47, 18)], pale)
    elif state == "reload":
        _rect(image, (38, 23, 7, 4), amber, pale)
        _line(image, [(38, 26), (35, 30)], pale)
    if state == "walk":
        _line(image, [(7, 37), (12, 35)], steel)
    _grain(image, rng, pale, 4, (15, 13, 45, 42))


def generate_marksman(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _marksman_frame(s, i, r, "idle"), rng),
        "walk": _frames(52, 4, lambda s, i, r: _marksman_frame(s, i, r, "walk"), rng),
        "aim": _frames(52, 2, lambda s, i, r: _marksman_frame(s, i, r, "aim"), rng),
        "fire": _frames(52, 2, lambda s, i, r: _marksman_frame(s, i, r, "fire"), rng),
        "reload": _frames(52, 2, lambda s, i, r: _marksman_frame(s, i, r, "reload"), rng),
        "death": _frames(52, 3, lambda s, i, r: _marksman_frame(s, i, r, "death"), rng),
        "aim_telegraph": _frames(128, 2, _aim_line_effect, rng),
    }


# G. Lobber -----------------------------------------------------------------

def _lobber_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, hide, gold, pale, steel = (60, 41, 60), (142, 98, 79), (208, 163, 107), (240, 216, 165), (169, 190, 195)
    if state == "death":
        for j in range(3 - frame):
            _poly(image, [(10 + j * 11, 22 + j * 2), (22 + j * 8, 13), (32 + j * 6, 26), (20 + j * 7, 37)], hide, pale)
        _circle(image, (39, 22), 2, gold)
        _grain(image, rng, steel, 4, (9, 10, 46, 46))
        return
    walk = (0, 2, 0, -2)[frame % 4] if state == "walk" else 0
    _poly(image, [(10, 20), (17, 12), (34, 11), (43, 19), (40, 34), (33, 39), (17, 38), (9, 31)], hide, pale)
    _poly(image, [(14, 22), (20, 16), (33, 16), (37, 23), (34, 32), (18, 33)], ink, gold)
    _poly(image, [(17, 14), (24, 9), (34, 14), (33, 19), (18, 20)], steel, pale)
    _line(image, [(18, 20), (25, 20)], ink, 2)
    _line(image, [(29, 20), (35, 20)], ink, 2)
    _circle(image, (21, 19), 1, pale)
    _circle(image, (32, 19), 1, pale)
    _poly(image, [(13, 14), (8, 18), (11, 25), (16, 21)], gold, pale)
    _poly(image, [(34, 14), (41, 14), (44, 22), (38, 25)], gold, pale)
    _circle(image, (12, 18), 2, pale)
    _circle(image, (40, 18), 2, pale)
    _poly(image, [(18, 25), (31, 24), (35, 34), (20, 36)], steel, hide)
    _line(image, [(21, 27), (32, 27)], pale)
    _rect(image, (11, 7, 19, 10), hide, pale)
    _rect(image, (14, 9, 14, 5), ink, gold)
    for x in (15, 20, 25):
        _rect(image, (x, 5, 4, 9), gold, pale)
        _rect(image, (x + 1, 4, 2, 3), pale)
    _line(image, [(12, 11), (7, 24)], steel, 2)
    _line(image, [(29, 26), (38, 24)], hide, 4)
    _poly(image, [(36, 21), (48, 20), (49, 24), (38, 28)], steel, pale)
    _rect(image, (45, 19, 4, 6), gold, pale)
    _line(image, [(39, 27), (34, 31)], hide, 2)
    _rect(image, (16, 36, 9, 8 + walk), hide, pale)
    _rect(image, (30, 36, 9, 8 - walk), hide, pale)
    _rect(image, (13, 43 + walk, 14, 4), ink, steel)
    _rect(image, (29, 43 - walk, 14, 4), ink, steel)
    _line(image, [(19, 37), (19, 42)], gold)
    _line(image, [(34, 37), (34, 42)], gold)
    if state == "windup":
        _line(image, [(43, 19), (48, 14)], pale, 2)
        _circle(image, (48, 14), 2, gold)
    elif state == "fire":
        _poly(image, [(47, 18), (49, 15), (48, 22), (49, 26), (47, 23)], pale, gold)
        _circle(image, (48, 14), 2, gold)
    _grain(image, rng, pale, 4, (10, 8, 48, 44))


def generate_lobber(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _lobber_frame(s, i, r, "idle"), rng),
        "walk": _frames(52, 4, lambda s, i, r: _lobber_frame(s, i, r, "walk"), rng),
        "windup": _frames(52, 2, lambda s, i, r: _lobber_frame(s, i, r, "windup"), rng),
        "fire": _frames(52, 2, lambda s, i, r: _lobber_frame(s, i, r, "fire"), rng),
        "death": _frames(52, 3, lambda s, i, r: _lobber_frame(s, i, r, "death"), rng),
        "landing_ring": _frames(96, 3, _landing_ring_effect, rng),
    }


# H. Fan shooter -------------------------------------------------------------

def _fan_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, blue, teal, pale, coral = (45, 53, 67), (79, 137, 141), (145, 210, 197), (224, 217, 176), (230, 129, 105)
    if state == "death":
        for j in range(3 - frame):
            _poly(image, [(12 + j * 9, 20 + j * 3), (23 + j * 8, 13), (33 + j * 6, 28), (21 + j * 7, 37)], blue, pale)
        _circle(image, (38, 20), 2, coral)
        _grain(image, rng, teal, 4, (9, 11, 47, 46))
        return
    walk = (0, 1, 0, -1)[frame % 4] if state == "walk" else 0
    _poly(image, [(15, 14), (27, 10), (37, 16), (39, 27), (32, 39), (18, 36), (11, 27)], blue, teal)
    _poly(image, [(20, 17), (31, 15), (35, 23), (29, 31), (17, 29)], ink, teal)
    for x, y in ((18, 17), (25, 14), (32, 17), (20, 23), (29, 22)):
        _circle(image, (x, y), 2, pale, blue)
        _circle(image, (x, y), 1, coral)
    _line(image, [(18, 13), (25, 11), (33, 14)], pale)
    for j in range(6):
        x = 18 + j * 3
        y0 = 25 + (j % 2)
        _line(image, [(x, y0), (x + (j - 2) // 2, 36)], teal if j % 2 else pale, 1)
    _poly(image, [(18, 25), (25, 24), (31, 34), (19, 34)], blue, pale)
    _poly(image, [(32, 21), (42, 17), (47, 20), (42, 25), (34, 27)], teal, pale)
    _poly(image, [(42, 18), (48, 17), (47, 22), (43, 23)], ink, coral)
    _line(image, [(38, 25), (43, 29)], blue, 2)
    _poly(image, [(13, 24), (8, 20), (7, 28), (13, 30)], blue, pale)
    _poly(image, [(18, 34), (25, 35), (23 + walk, 46), (17 + walk, 47)], blue, pale)
    _poly(image, [(29, 34), (36, 32), (40 - walk, 43), (35 - walk, 47)], blue, pale)
    _line(image, [(16 + walk, 47), (23 + walk, 47)], ink, 2)
    _line(image, [(34 - walk, 47), (42 - walk, 46)], ink, 2)
    _line(image, [(19, 30), (24, 32)], coral)
    _line(image, [(31, 30), (36, 29)], pale)
    if state == "charge":
        _circle(image, (45, 20), 2 + frame, (*coral, 110 + frame * 25))
        _line(image, [(42, 17), (47, 20)], pale, 2)
    elif state == "volley":
        for dy in (-5, -2, 1, 4, 7):
            _circle(image, (48, 18 + dy), 1, coral)
        _line(image, [(43, 18), (47, 20)], pale)
    _grain(image, rng, pale, 4, (14, 12, 42, 44))


def generate_fan_shooter(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _fan_frame(s, i, r, "idle"), rng),
        "walk": _frames(52, 4, lambda s, i, r: _fan_frame(s, i, r, "walk"), rng),
        "charge": _frames(52, 3, lambda s, i, r: _fan_frame(s, i, r, "charge"), rng),
        "volley": _frames(52, 2, lambda s, i, r: _fan_frame(s, i, r, "volley"), rng),
        "death": _frames(52, 3, lambda s, i, r: _fan_frame(s, i, r, "death"), rng),
    }


# I. Rammer -----------------------------------------------------------------

def _rammer_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, hide, coral, gold, pale = (58, 39, 58), (130, 76, 88), (195, 127, 103), (225, 185, 121), (184, 200, 186)
    if state == "death":
        for j in range(3 - frame):
            _poly(image, [(11 + j * 9, 23 + j * 3), (23 + j * 8, 15), (35 + j * 5, 29), (19 + j * 8, 38)], hide, pale)
        _grain(image, rng, gold, 4, (9, 13, 47, 46))
        return
    step = (0, 2, 0, -2)[frame % 4] if state == "walk" else 0
    lean = 4 if state in ("crouch", "dash") else 0
    head_y = 16 + (2 if state == "stunned" else 0)
    _poly(image, [(8 + lean, head_y + 6), (16 + lean, head_y - 3), (33, 12), (44, 18), (46, 28), (36, 35), (19, 32), (9, 27)], hide, pale)
    _poly(image, [(8 + lean, head_y + 7), (17 + lean, head_y), (37, 15), (45, 21), (40, 27), (21, 27), (10, 24)], coral, gold)
    _poly(image, [(12, 19), (20, 12), (29, 13), (23, 20)], gold, pale)
    _poly(image, [(23, 17), (34, 12), (39, 16), (31, 22)], gold, pale)
    _poly(image, [(14, 24), (24, 20), (33, 22), (23, 27)], hide, pale)
    _line(image, [(31, 23), (38, 23)], ink, 2)
    _circle(image, (35, 21), 1, pale)
    _line(image, [(12, 17), (20, 13), (27, 14)], pale)
    _poly(image, [(37, 20), (47, 20), (46, 27), (37, 27)], hide, gold)
    _line(image, [(37, 28), (43, 31), (46, 29)], coral, 2)
    for x, y in ((17, 29), (25, 31), (33, 31)):
        _poly(image, [(x, y), (x + 3, y - 5), (x + 6, y + 1)], coral, pale)
    _poly(image, [(20, 31), (27, 32), (26 + step, 41), (19 + step, 44)], hide, pale)
    _poly(image, [(31, 31), (37, 30), (39 - step, 40), (35 - step, 43)], hide, pale)
    _line(image, [(17 + step, 44), (26 + step, 44)], ink, 2)
    _line(image, [(34 - step, 43), (41 - step, 43)], ink, 2)
    _line(image, [(21, 35), (29, 36)], gold)
    _line(image, [(28, 14), (34, 10)], coral)
    _circle(image, (16, 28), 2, gold)
    if state == "crouch":
        _line(image, [(8, 13), (12, 16)], pale)
        _line(image, [(8, 35), (13, 33)], pale)
    elif state == "dash":
        _line(image, [(5, 18), (12, 18)], gold, 2)
        _line(image, [(4, 24), (11, 24)], pale, 2)
        _poly(image, [(8, 31), (15, 29), (11, 34)], coral)
    elif state == "stunned":
        _line(image, [(20, 8), (23, 5), (26, 8)], pale)
        _line(image, [(31, 7), (34, 4), (36, 8)], gold)
    _grain(image, rng, pale, 4, (11, 13, 45, 41))


def generate_rammer(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "idle": _frames(52, 2, lambda s, i, r: _rammer_frame(s, i, r, "idle"), rng),
        "walk": _frames(52, 4, lambda s, i, r: _rammer_frame(s, i, r, "walk"), rng),
        "crouch": _frames(52, 2, lambda s, i, r: _rammer_frame(s, i, r, "crouch"), rng),
        "dash": _frames(52, 2, lambda s, i, r: _rammer_frame(s, i, r, "dash"), rng),
        "stunned": _frames(52, 2, lambda s, i, r: _rammer_frame(s, i, r, "stunned"), rng),
        "death": _frames(52, 3, lambda s, i, r: _rammer_frame(s, i, r, "death"), rng),
    }


# J. Serpentine walker -------------------------------------------------------

def _serpentine_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, deep, teal, pale, amber = (33, 57, 68), (66, 121, 132), (131, 199, 188), (216, 233, 206), (217, 154, 104)
    if state == "death":
        for j in range(4 - frame):
            x = 7 + j * 10 + frame * (j - 1)
            y = 19 + (j % 2) * 11
            _poly(image, [(x, y), (x + 8, y - 3), (x + 12, y + 4), (x + 8, y + 11), (x + 1, y + 8)], deep, pale)
            _line(image, [(x + 3, y + 4), (x + 9, y + 4)], teal, 2)
        _grain(image, rng, amber, 4, (6, 9, 48, 47))
        return
    if state == "lunge":
        offsets = [(-3, 1), (2, -2), (7, 2), (11, 5)]
        offsets = [(x + frame * 2, y) for x, y in offsets]
    else:
        wave = (0, 1, 2, 1, 0, -1)[frame % 6]
        offsets = [(-2, wave), (1, -wave), (-1, wave), (2, -wave)]
    for j, (dx, dy) in enumerate(offsets):
        x = 6 + j * 10 + dx
        y = 23 + dy + (j % 2)
        width = 13 if j < 3 else 11
        _poly(image, [(x, y), (x + 4, y - 5), (x + width - 2, y - 3), (x + width, y + 3), (x + width - 4, y + 9), (x + 1, y + 7)], deep if j % 2 == 0 else ink, pale)
        _poly(image, [(x + 2, y + 2), (x + width - 3, y + 1), (x + width - 4, y + 5), (x + 2, y + 6)], teal, deep)
        _line(image, [(x + 2, y + 3), (x + width - 4, y + 3)], pale)
        if j < 3:
            _poly(image, [(x + 4, y - 3), (x + 7, y - 9), (x + 9, y - 2)], amber if j == 1 else teal, pale)
        if j in (1, 2):
            _poly(image, [(x + 3, y + 5), (x, y + 11), (x + 6, y + 7)], deep, teal)
    head_x = 3 + offsets[0][0]
    head_y = 21 + offsets[0][1]
    _poly(image, [(head_x, head_y), (head_x + 7, head_y - 5), (head_x + 13, head_y), (head_x + 11, head_y + 9), (head_x + 3, head_y + 10)], teal, pale)
    _line(image, [(head_x + 4, head_y + 2), (head_x + 10, head_y + 2)], ink, 2)
    _circle(image, (head_x + 5, head_y + 1), 1, amber)
    _circle(image, (head_x + 10, head_y + 1), 1, amber)
    _line(image, [(head_x + 3, head_y - 2), (head_x + 1, head_y - 7)], pale)
    _line(image, [(head_x + 8, head_y - 3), (head_x + 11, head_y - 7)], pale)
    _poly(image, [(42 + offsets[-1][0], 27 + offsets[-1][1]), (49, 23), (48, 32), (43, 35)], deep, pale)
    if state == "lunge":
        _line(image, [(9, 38), (18, 40)], amber, 2)
        _line(image, [(12, 43), (22, 44)], pale)
    _grain(image, rng, pale, 4, (7, 14, 47, 42))


def generate_serpentine_walker(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    return {
        "crawl": _frames(52, 6, lambda s, i, r: _serpentine_frame(s, i, r, "crawl"), rng),
        "lunge": _frames(52, 3, lambda s, i, r: _serpentine_frame(s, i, r, "lunge"), rng),
        "death": _frames(52, 3, lambda s, i, r: _serpentine_frame(s, i, r, "death"), rng),
    }


# Boss drawing support -------------------------------------------------------

def _boss_fx(kind: str, palette: tuple[Color, Color, Color, Color, Color]) -> dict[str, list[pygame.Surface]]:
    ink, base, bright, pale, accent = palette
    effects: dict[str, list[pygame.Surface]] = {}
    for state in ("telegraph_attack1", "telegraph_attack2", "telegraph_special"):
        image = _surface(224)
        if kind == "striker":
            if state.endswith("attack1"):
                _poly(image, [(112, 112), (194, 80), (194, 144)], (*accent, 90), (*pale, 160))
                _line(image, [(112, 112), (194, 80)], (*pale, 180))
            elif state.endswith("attack2"):
                pygame.draw.circle(image, (*bright, 105), (112, 112), 36, 1)
                pygame.draw.circle(image, (*accent, 100), (112, 112), 52, 1)
            else:
                for x in range(40, 190, 14):
                    _rect(image, (x, 105, 8, 14), (*pale, 155))
        elif kind == "swarm":
            if state.endswith("attack1"):
                for dy in (-22, 0, 22):
                    _line(image, [(112, 112), (190, 112 + dy)], (*pale, 155), 2)
            elif state.endswith("attack2"):
                _arc(image, (42, 42, 140, 140), 0.3, 2.7, (*accent, 170), 2)
                _arc(image, (42, 42, 140, 140), 3.5, 5.7, (*pale, 170), 2)
            else:
                pygame.draw.circle(image, (*bright, 130), (112, 112), 54, 1)
                pygame.draw.circle(image, (*pale, 105), (112, 112), 70, 1)
        elif kind == "guillotine":
            if state.endswith("attack1"):
                _rect(image, (105, 20, 14, 184), (*pale, 125))
                _line(image, [(99, 20), (125, 20)], (*accent, 200), 2)
            elif state.endswith("attack2"):
                _rect(image, (20, 105, 184, 14), (*pale, 125))
                _line(image, [(20, 99), (20, 125)], (*accent, 200), 2)
            else:
                for y in (58, 105, 152):
                    _rect(image, (20, y, 184, 12), (*accent, 105))
        elif kind == "bulwark":
            if state.endswith("attack1"):
                _poly(image, [(42, 72), (182, 48), (182, 166), (42, 140)], (*accent, 100), (*pale, 150))
            elif state.endswith("attack2"):
                for angle in (-38, -18, 0, 18, 38):
                    rad = math.radians(angle)
                    _line(image, [(112, 112), (112 + math.cos(rad) * 85, 112 + math.sin(rad) * 85)], (*pale, 155), 2)
            else:
                pygame.draw.circle(image, (*bright, 95), (112, 112), 70, 1)
                pygame.draw.circle(image, (*accent, 125), (112, 112), 56, 1)
        else:
            if state.endswith("attack1"):
                _arc(image, (34, 34, 156, 156), 0.15, 2.55, (*accent, 180), 3)
            elif state.endswith("attack2"):
                _line(image, [(27, 112), (197, 112)], (*pale, 170), 2)
                _line(image, [(33, 106), (190, 106)], (*bright, 90))
            else:
                for radius in (30, 50, 72):
                    pygame.draw.circle(image, (*bright, 115), (112, 112), radius, 1)
                _rect(image, (20, 104, 184, 16), (*accent, 90))
        effects[state] = [image]
    return effects


def _boss_bundle(
    kind: str,
    palette: tuple[Color, Color, Color, Color, Color],
    draw: BossDrawFrame,
    seed: int,
) -> dict[str, list[pygame.Surface]]:
    rng = random.Random(seed)
    states = {
        "idle": _frames(128, 2, lambda s, i, r: draw(s, i, r, "idle"), rng),
        "walk": _frames(128, 4, lambda s, i, r: draw(s, i, r, "walk"), rng),
        "attack1": _frames(128, 3, lambda s, i, r: draw(s, i, r, "attack1"), rng),
        "attack2": _frames(128, 3, lambda s, i, r: draw(s, i, r, "attack2"), rng),
        "special": _frames(128, 3, lambda s, i, r: draw(s, i, r, "special"), rng),
        "rage": _frames(128, 2, lambda s, i, r: draw(s, i, r, "rage"), rng),
        "death": _frames(128, 4, lambda s, i, r: draw(s, i, r, "death"), rng),
    }
    states.update(_boss_fx(kind, palette))
    return _mirror_states(states)


# Boss 1. Striker ------------------------------------------------------------

def _striker_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, hide, coral, gold, pale = (53, 38, 61), (129, 75, 87), (192, 110, 101), (224, 183, 125), (241, 221, 192)
    if state == "death":
        for j in range(max(1, 4 - frame)):
            x = 26 + j * 21
            _poly(image, [(x, 50 + (j % 2) * 13), (x + 19, 39), (x + 34, 63), (x + 17, 84)], coral if j % 2 else hide, pale)
            _line(image, [(x + 6, 59), (x + 24, 57)], gold, 2)
        _grain(image, rng, gold, 8, (18, 22, 110, 112))
        return
    walk = (0, 3, 0, -3)[frame % 4] if state == "walk" else 0
    lunging = state == "special"
    body_shift = 5 if lunging else 0
    _ell(image, (22, 105, 87, 12), (53, 38, 61, 145))
    _poly(image, [(39 + body_shift, 36), (56 + body_shift, 26), (83, 30), (98, 46), (93, 86), (78, 101), (46, 92), (32, 66)], hide, pale)
    _poly(image, [(44 + body_shift, 40), (61, 34), (85, 39), (88, 72), (74, 92), (48, 83), (39, 62)], ink, coral)
    _poly(image, [(43, 43), (33, 25), (53, 17), (67, 28), (62, 43)], coral, pale)
    for j, x in enumerate((38, 49, 61)):
        _poly(image, [(x, 27 - j * 2), (x + 6, 8 + j * 2), (x + 12, 28)], gold if j == 1 else hide, pale)
        _line(image, [(x + 5, 18), (x + 8, 27)], pale)
    _poly(image, [(50, 38), (60, 32), (75, 35), (81, 48), (68, 53), (52, 49)], gold, pale)
    _line(image, [(52, 45), (74, 43)], ink, 3)
    _rect(image, (53, 43, 5, 3), pale)
    _rect(image, (67, 42, 5, 3), pale)
    _poly(image, [(48, 49), (73, 47), (86, 75), (70, 88), (45, 76)], coral, gold)
    for y in (57, 64, 71, 78):
        _line(image, [(49, y), (74, y + 2)], pale if y == 64 else gold, 2)
    _poly(image, [(36, 43), (20, 38), (11, 51), (20, 68), (39, 64)], hide, pale)
    _poly(image, [(38, 46), (24, 47), (20, 58), (40, 62)], coral, gold)
    _circle(image, (25, 48), 3, pale)
    _poly(image, [(82, 47), (98, 41), (112, 54), (108, 73), (93, 79), (81, 67)], hide, pale)
    if state == "attack1":
        arm = [(87, 46), (101, 20 + frame * 3), (116, 12 + frame * 2), (122, 25 + frame * 3), (111, 54), (99, 65)]
        fist = [(105, 20 + frame * 2), (121, 14 + frame * 2), (124, 32 + frame * 2), (111, 40 + frame * 2)]
    elif state in ("attack2", "special"):
        arm = [(83, 54), (98, 63), (111, 79 + frame * 2), (107, 96), (91, 86), (82, 69)]
        fist = [(99, 82), (117, 77), (123, 98), (109, 108), (97, 99)]
    else:
        arm = [(84, 49), (98, 52), (107, 70), (99, 80), (86, 72)]
        fist = [(99, 65), (116, 58), (123, 68), (119, 83), (104, 84), (97, 75)]
    _poly(image, arm, coral, pale)
    _line(image, [(91, 54), (101, 72)], gold, 3)
    _poly(image, fist, coral, pale)
    for x in (103, 110, 117):
        _line(image, [(x, 67), (x + 3, 78)], gold, 2)
    _line(image, [(101, 88), (117, 84)], pale, 2)
    _poly(image, [(43, 84), (60, 90), (58, 106 + walk), (39, 112 + walk), (33, 101)], hide, pale)
    _poly(image, [(67, 87), (84, 83), (94, 103 - walk), (86, 115 - walk), (69, 107)], hide, pale)
    _poly(image, [(35, 104 + walk), (56, 104 + walk), (59, 114 + walk), (31, 118 + walk)], ink, gold)
    _poly(image, [(83, 104 - walk), (99, 102 - walk), (103, 113 - walk), (83, 119 - walk)], ink, gold)
    for x in (42, 49, 56, 74, 81, 88):
        _circle(image, (x, 97 + (x % 3)), 2, gold)
    _line(image, [(38, 76), (27, 81), (20, 76)], pale, 2)
    _line(image, [(77, 34), (87, 29), (95, 38)], gold)
    if state == "rage":
        _line(image, [(48, 55), (60, 60), (54, 72)], pale, 2)
        _line(image, [(74, 54), (82, 61), (76, 69)], pale, 2)
        _poly(image, [(35, 20), (39, 6), (44, 23)], coral, pale)
    _grain(image, rng, pale, 16, (30, 18, 112, 114))


def generate_boss_striker(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    palette = ((53, 38, 61), (129, 75, 87), (192, 110, 101), (224, 183, 125), (241, 221, 192))
    return _boss_bundle("striker", palette, _striker_frame, seed)


# Boss 2. Swarm --------------------------------------------------------------

def _swarm_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, blue, teal, pale, amber = (32, 54, 67), (60, 127, 137), (120, 198, 185), (217, 229, 183), (230, 167, 111)
    if state == "death":
        for j in range(max(1, 6 - frame)):
            angle = (j * 1.03 + frame * 0.31)
            x = 61 + math.cos(angle) * (15 + frame * 9)
            y = 62 + math.sin(angle) * (15 + frame * 9)
            _poly(image, [(x, y - 7), (x + 7, y), (x, y + 7), (x - 7, y)], blue, pale)
            _circle(image, (x, y), 2, amber)
        _poly(image, [(45, 44), (76, 43), (83, 65), (67, 82), (46, 72)], ink, teal)
        _circle(image, (64, 62), 5, amber)
        _grain(image, rng, pale, 10, (18, 14, 110, 112))
        return
    if state == "rage":
        orbit = 34
    elif state == "special":
        orbit = 43 + frame * 2
    elif state == "attack1":
        orbit = 40 + frame * 4
    elif state == "attack2":
        orbit = 39
    else:
        orbit = 43 + (frame % 2)
    _ell(image, (27, 104, 75, 12), (32, 54, 67, 125))
    _arc(image, (19, 19, 90, 90), 0.1, 2.0, (*teal, 150), 1)
    _arc(image, (19, 19, 90, 90), 2.5, 4.1, (*pale, 125), 1)
    _arc(image, (19, 19, 90, 90), 4.7, 6.0, (*amber, 135), 1)
    centers: list[tuple[float, float]] = []
    for j in range(6):
        angle = (math.tau * j / 6) + frame * 0.13 + (0.22 if state == "walk" else 0)
        radius = orbit + (j % 2) * 3
        x = 64 + math.cos(angle) * radius
        y = 62 + math.sin(angle) * radius
        centers.append((x, y))
        _line(image, [(64, 62), (x, y)], (*teal, 90))
        size = 7 + (j % 3)
        _poly(image, [(x, y - size), (x + size, y - 2), (x + size - 2, y + size), (x - size, y + 3)], blue if j % 2 else ink, pale)
        _poly(image, [(x, y - size + 2), (x + size - 2, y - 1), (x, y + 2), (x - size + 2, y)], teal, blue)
        _circle(image, (x, y), 2, amber if (state in ("attack1", "attack2") and j < 3) else pale)
        _line(image, [(x - 3, y - 4), (x - 5, y - 8)], pale)
        _line(image, [(x + 3, y + 3), (x + 6, y + 6)], teal)
        _poly(image, [(x - size + 1, y), (x - size - 3, y - 4), (x - size + 1, y + 3)], blue, pale)
    _poly(image, [(48, 45), (60, 36), (75, 42), (82, 57), (78, 75), (64, 85), (48, 77), (42, 60)], blue, pale)
    _poly(image, [(51, 48), (63, 42), (76, 48), (77, 65), (65, 79), (50, 71), (46, 59)], ink, teal)
    _poly(image, [(52, 48), (63, 43), (74, 49), (69, 59), (56, 58)], teal, pale)
    _line(image, [(53, 58), (74, 58)], pale, 2)
    _circle(image, (57, 56), 2, amber)
    _circle(image, (70, 56), 2, amber)
    _circle(image, (57, 56), 1, ink)
    _circle(image, (70, 56), 1, ink)
    _circle(image, (64, 66), 10, (*teal, 110))
    _circle(image, (64, 66), 5, pale, blue)
    _circle(image, (64, 66), 2, amber)
    _line(image, [(51, 66), (61, 72), (72, 66)], teal, 2)
    _line(image, [(53, 76), (62, 81), (72, 76)], blue, 2)
    for x, y in ((47, 50), (80, 51), (49, 73), (76, 77), (63, 37)):
        _circle(image, (x, y), 2, pale)
    _poly(image, [(59, 38), (63, 30), (68, 39)], teal, pale)
    _line(image, [(46, 61), (39, 65)], pale)
    _line(image, [(78, 62), (86, 66)], pale)
    if state == "attack1":
        for j in range(3):
            x, y = centers[j]
            _line(image, [(x + 5, y), (x + 16 + frame * 2, y - 4 + j * 4)], amber, 2)
    elif state == "attack2":
        for j in range(3):
            x, y = centers[j]
            _circle(image, (x, y), 5 + frame, (*amber, 115))
    elif state == "special":
        pygame.draw.circle(image, (*pale, 115), (64, 62), orbit, 1)
        _circle(image, (64, 62), 2, amber)
    if state == "rage":
        _arc(image, (12, 12, 104, 104), 0.4, 2.7, pale, 2)
        _arc(image, (12, 12, 104, 104), 3.7, 5.9, amber, 2)
    _grain(image, rng, pale, 12, (38, 34, 85, 87))


def generate_boss_swarm(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    palette = ((32, 54, 67), (60, 127, 137), (120, 198, 185), (217, 229, 183), (230, 167, 111))
    return _boss_bundle("swarm", palette, _swarm_frame, seed)


# Boss 3. Guillotine ---------------------------------------------------------

def _guillotine_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, violet, lilac, gold, pale = (50, 41, 67), (101, 85, 142), (163, 155, 200), (224, 199, 125), (233, 229, 210)
    if state == "death":
        for j in range(max(1, 5 - frame)):
            x = 20 + j * 18
            y = 30 + (j % 3) * 22 + frame * 3
            _poly(image, [(x, y), (x + 16, y - 8), (x + 23, y + 7), (x + 8, y + 17)], violet if j % 2 else lilac, pale)
            _line(image, [(x + 4, y + 2), (x + 16, y + 2)], gold)
        _grain(image, rng, pale, 9, (10, 8, 116, 118))
        return
    walk = (0, 2, 0, -2)[frame % 4] if state == "walk" else 0
    blade_y = 10 + frame * 8 if state == "attack1" else 17
    beam_spread = frame * 4 if state == "attack2" else 0
    _ell(image, (35, 107, 58, 11), (50, 41, 67, 125))
    _rect(image, (48, 30, 32, 73), violet, pale)
    _rect(image, (53, 35, 22, 62), ink, lilac)
    _rect(image, (57, 38, 14, 53), violet, gold)
    for y in (42, 54, 67, 80):
        _line(image, [(54, y), (74, y - 2)], lilac)
        _circle(image, (51, y), 2, gold)
        _circle(image, (76, y - 1), 2, gold)
    _poly(image, [(50, 31), (43, 25), (46, 17), (82, 17), (85, 25), (79, 31)], lilac, pale)
    _poly(image, [(43, 23), (13, 19), (9, 26), (17, 32), (48, 29)], violet, pale)
    _poly(image, [(80, 29), (109, 31), (119, 24), (114, 17), (82, 18)], violet, pale)
    _poly(image, [(16, 20), (22, 15), (27, 20), (32, 16), (38, 20), (44, 19), (43, 26), (19, 27)], lilac, gold)
    _poly(image, [(84, 19), (91, 17), (96, 21), (102, 16), (108, 20), (115, 17), (118, 25), (88, 28)], lilac, gold)
    for x in (20, 31, 41, 87, 98, 110):
        _line(image, [(x, 20), (x + 3, 26)], pale)
    _line(image, [(57, 48), (71, 48)], ink, 3)
    _circle(image, (63, 48), 3, gold)
    _circle(image, (64, 48), 1, pale)
    _poly(image, [(49, 99), (59, 97), (54 + walk, 112), (43 + walk, 119), (37, 116)], violet, pale)
    _poly(image, [(68, 98), (79, 98), (88 - walk, 112), (82 - walk, 119), (71, 112)], violet, pale)
    _poly(image, [(37 + walk, 113), (56 + walk, 112), (57 + walk, 120), (31 + walk, 122)], ink, gold)
    _poly(image, [(81 - walk, 113), (96 - walk, 112), (101 - walk, 120), (80 - walk, 122)], ink, gold)
    _rect(image, (61, 28, 6, 8), gold, pale)
    _line(image, [(59, 31), (54, 35)], pale)
    _line(image, [(68, 31), (74, 34)], pale)
    # The moving blade and emitter bars are intentionally hard-edged.
    _poly(image, [(48, blade_y + 5), (80, blade_y + 5), (77, blade_y + 20), (66, blade_y + 31), (52, blade_y + 20)], lilac, pale)
    _line(image, [(53, blade_y + 10), (74, blade_y + 10)], gold, 2)
    _line(image, [(55, blade_y + 17), (72, blade_y + 17)], pale)
    _rect(image, (44, blade_y, 40, 5), gold, pale)
    _circle(image, (48, blade_y + 3), 3, violet)
    _circle(image, (80, blade_y + 3), 3, violet)
    _poly(image, [(47, 32), (40, 46), (45, 52), (51, 42)], violet, pale)
    _poly(image, [(78, 32), (87, 46), (82, 52), (76, 42)], violet, pale)
    _line(image, [(44, 46), (51, 41)], gold)
    _line(image, [(84, 46), (78, 41)], gold)
    _poly(image, [(43, 103), (33, 114), (41, 115)], gold, pale)
    _poly(image, [(83, 103), (95, 114), (86, 115)], gold, pale)
    _line(image, [(14, 31), (8, 38), (16, 39)], lilac)
    _line(image, [(112, 31), (120, 38), (112, 39)], lilac)
    if state == "attack2":
        _rect(image, (19 - beam_spread, 60, 90 + beam_spread, 5), (*pale, 145))
        _rect(image, (20, 57, 8, 12), gold, pale)
        _rect(image, (100, 57, 8, 12), gold, pale)
    if state == "special":
        for y in (43, 62, 81):
            _line(image, [(18, y), (110, y)], (*gold, 155), 2)
    if state == "rage":
        _line(image, [(51, 44), (64, 38), (77, 44)], pale, 2)
        _line(image, [(48, 18), (64, 7), (81, 18)], gold, 2)
        _line(image, [(11, 24), (18, 14)], pale, 2)
        _line(image, [(116, 24), (109, 14)], pale, 2)
    _grain(image, rng, pale, 14, (43, 14, 84, 116))


def generate_boss_guillotine(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    palette = ((50, 41, 67), (101, 85, 142), (163, 155, 200), (224, 199, 125), (233, 229, 210))
    return _boss_bundle("guillotine", palette, _guillotine_frame, seed)


# Boss 4. Bulwark ------------------------------------------------------------

def _bulwark_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, shell, blue, gold, coral = (48, 49, 69), (88, 108, 134), (142, 174, 183), (213, 197, 142), (231, 148, 120)
    if state == "death":
        for j in range(max(1, 5 - frame)):
            x = 19 + j * 18
            y = 49 + (j % 2) * 17 + frame * 2
            _poly(image, [(x, y), (x + 17, y - 12), (x + 30, y + 2), (x + 18, y + 18)], shell if j % 2 else blue, gold)
            _line(image, [(x + 4, y + 2), (x + 22, y + 2)], coral)
        _grain(image, rng, gold, 10, (12, 22, 116, 112))
        return
    walk = (0, 2, 0, -2)[frame % 4] if state == "walk" else 0
    shove = frame * 2 if state == "attack1" else 0
    _ell(image, (25, 107, 88, 12), (48, 49, 69, 140))
    _poly(image, [(40, 46), (51, 33), (74, 31), (91, 46), (89, 84), (75, 99), (49, 91), (37, 71)], shell, blue)
    _poly(image, [(49, 45), (64, 39), (80, 48), (82, 73), (68, 90), (48, 79), (44, 61)], ink, shell)
    _poly(image, [(48, 49), (57, 44), (66, 50), (63, 61), (49, 60)], blue, gold)
    _line(image, [(49, 58), (62, 58)], ink, 3)
    _circle(image, (52, 56), 2, coral)
    _circle(image, (60, 56), 2, coral)
    _circle(image, (52, 56), 1, gold)
    _circle(image, (60, 56), 1, gold)
    _poly(image, [(38, 50), (26, 45), (19, 56), (24, 68), (40, 68)], shell, blue)
    _poly(image, [(71, 44), (83, 41), (92, 50), (87, 62), (73, 63)], shell, blue)
    _line(image, [(43, 76), (65, 81), (80, 72)], gold, 2)
    _line(image, [(47, 84), (70, 90)], blue, 2)
    _rect(image, (49, 93, 34, 7), ink, gold)
    _circle(image, (65, 96), 4, coral)
    _poly(image, [(42, 93), (55, 94), (52 + walk, 109), (39 + walk, 115), (31, 110)], shell, blue)
    _poly(image, [(70, 94), (84, 91), (94 - walk, 107), (89 - walk, 116), (73, 111)], shell, blue)
    _poly(image, [(31 + walk, 109), (54 + walk, 109), (57 + walk, 118), (27 + walk, 122)], ink, gold)
    _poly(image, [(86 - walk, 108), (102 - walk, 109), (108 - walk, 118), (84 - walk, 122)], ink, gold)
    _line(image, [(39, 107), (51, 109)], coral, 2)
    _line(image, [(79, 108), (94, 105)], coral, 2)
    # The front shell is one composable mass with bevels, rivets and segmented rim.
    _poly(image, [(67 + shove, 30), (94 + shove, 24), (115 + shove, 41), (119 + shove, 74), (104 + shove, 99), (75 + shove, 92), (63 + shove, 69)], shell, blue)
    _poly(image, [(73 + shove, 35), (94 + shove, 30), (110 + shove, 44), (112 + shove, 71), (101 + shove, 91), (78 + shove, 84), (69 + shove, 65)], ink, gold)
    _poly(image, [(79 + shove, 39), (98 + shove, 35), (105 + shove, 49), (99 + shove, 77), (81 + shove, 81), (73 + shove, 61)], shell, blue)
    _line(image, [(78 + shove, 42), (96 + shove, 38), (107 + shove, 47)], blue, 3)
    _line(image, [(74 + shove, 69), (101 + shove, 78), (111 + shove, 68)], gold, 2)
    for x, y in ((76, 42), (92, 37), (107, 47), (111, 69), (100, 86), (80, 80)):
        _circle(image, (x + shove, y), 3, gold)
        _circle(image, (x + shove, y), 1, coral)
    for j in range(3):
        _poly(image, [(68 + j * 15 + shove, 32), (75 + j * 14 + shove, 21 - j), (80 + j * 13 + shove, 37)], blue, gold)
    _poly(image, [(88 + shove, 28), (94 + shove, 13), (101 + shove, 31)], blue, gold)
    _poly(image, [(112 + shove, 45), (124 + shove, 39), (119 + shove, 54)], blue, gold)
    _poly(image, [(112 + shove, 72), (124 + shove, 83), (108 + shove, 87)], blue, gold)
    _line(image, [(82 + shove, 47), (96 + shove, 44)], coral, 2)
    _line(image, [(86 + shove, 54), (103 + shove, 51)], blue)
    _line(image, [(83 + shove, 61), (101 + shove, 59)], blue)
    _line(image, [(82 + shove, 68), (99 + shove, 66)], coral)
    _poly(image, [(63, 46), (55, 36), (63, 31), (71, 41)], shell, gold)
    _line(image, [(60, 40), (69, 46)], blue, 2)
    if state == "attack2":
        for angle in (-35, -18, 0, 18, 35):
            rad = math.radians(angle)
            _line(image, [(103, 63), (103 + math.cos(rad) * 22, 63 + math.sin(rad) * 22)], (*coral, 180), 2)
    if state == "special":
        _arc(image, (31, 24, 94, 94), 0.2, 2.6, (*blue, 180), 2)
        _arc(image, (24, 18, 100, 100), 3.2, 5.7, (*gold, 160), 2)
    if state == "rage":
        _line(image, [(77, 45), (91, 53), (83, 66), (102, 74)], coral, 3)
        _line(image, [(105, 36), (117, 31)], gold, 2)
    _grain(image, rng, gold, 14, (38, 28, 118, 113))


def generate_boss_bulwark(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    palette = ((48, 49, 69), (88, 108, 134), (142, 174, 183), (213, 197, 142), (231, 148, 120))
    return _boss_bundle("bulwark", palette, _bulwark_frame, seed)


# Boss 5. Final --------------------------------------------------------------

def _final_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    ink, violet, rose, gold, mint = (41, 37, 61), (99, 80, 127), (177, 107, 140), (226, 180, 116), (185, 228, 215)
    if state == "death":
        for j in range(max(1, 7 - frame)):
            angle = j * 0.91 + frame * 0.32
            radius = 17 + frame * 9
            x = 64 + math.cos(angle) * radius
            y = 61 + math.sin(angle) * radius
            _poly(image, [(x, y - 8), (x + 7, y - 2), (x + 5, y + 8), (x - 5, y + 6), (x - 8, y - 2)], rose if j % 2 else violet, mint)
            _circle(image, (x, y), 2, gold)
        _circle(image, (64, 63), max(3, 12 - frame * 2), (*mint, 130))
        _grain(image, rng, gold, 10, (12, 8, 116, 116))
        return
    walk = (0, 2, 0, -2)[frame % 4] if state == "walk" else 0
    halo = 48 + frame * 3 if state == "special" else 43
    if state == "rage":
        halo = 50
    _ell(image, (30, 107, 67, 12), (41, 37, 61, 145))
    for start, end in ((0.2, 1.45), (1.9, 3.2), (3.75, 4.65), (5.05, 6.05)):
        _arc(image, (64 - halo, 15, halo * 2, halo * 2), start, end, violet, 2)
    for j, angle in enumerate((-2.7, -2.0, -1.3, -0.3, 0.55, 1.2, 2.1, 2.8)):
        a = angle + (frame * 0.04 if state == "idle" else 0)
        x = 64 + math.cos(a) * halo
        y = 48 + math.sin(a) * (halo * 0.65)
        _poly(image, [(x, y - 7), (x + 7, y - 2), (x + 4, y + 6), (x - 5, y + 4)], rose if j % 2 else violet, mint)
        _circle(image, (x, y), 2, gold if j % 2 else mint)
    _poly(image, [(49, 37), (58, 28), (73, 29), (82, 40), (79, 59), (66, 67), (48, 58)], rose, mint)
    _poly(image, [(53, 38), (63, 32), (75, 38), (76, 53), (65, 62), (51, 54)], ink, violet)
    _poly(image, [(55, 39), (63, 34), (71, 39), (67, 47), (54, 47)], violet, mint)
    _line(image, [(54, 45), (62, 45)], ink, 2)
    _line(image, [(68, 44), (75, 43)], ink, 2)
    _circle(image, (58, 43), 2, mint)
    _circle(image, (72, 42), 2, gold)
    _poly(image, [(62, 47), (69, 48), (67, 58), (64, 57)], rose, mint)
    _circle(image, (65, 76), 18, (*rose, 100), mint)
    _circle(image, (65, 76), 12, violet, gold)
    _circle(image, (65, 76), 6, mint, rose)
    _circle(image, (65, 76), 2, gold)
    for y in (65, 70, 81, 86):
        _line(image, [(54, y), (76, y + (1 if y % 2 else -1))], rose if y % 2 else gold, 2)
    _poly(image, [(45, 45), (34, 39), (26, 47), (33, 58), (48, 56)], violet, mint)
    _poly(image, [(78, 43), (88, 37), (97, 43), (92, 57), (79, 57)], violet, mint)
    _circle(image, (39, 47), 3, gold)
    _circle(image, (87, 45), 3, gold)
    if state == "attack1":
        left_arm = [(46, 49), (34, 46), (19, 34 + frame * 4), (11, 27 + frame * 3), (18, 21 + frame * 3), (39, 38), (52, 43)]
    else:
        left_arm = [(46, 49), (34, 46), (25, 58), (29, 70), (43, 66)]
    _poly(image, left_arm, rose, mint)
    _line(image, [(34, 47), (27, 59)], gold, 3)
    _poly(image, [(11, 25), (5, 20), (9, 10), (17, 19), (23, 25), (16, 33)], rose, mint)
    _line(image, [(11, 20), (17, 26)], gold, 2)
    if state == "attack2":
        right_upper = [(79, 46), (91, 41), (104, 31), (115, 28), (120, 36), (108, 47), (93, 56), (82, 59)]
    else:
        right_upper = [(79, 46), (91, 41), (105, 46), (111, 57), (100, 64), (83, 59)]
    _poly(image, right_upper, rose, mint)
    _line(image, [(91, 44), (104, 51)], gold, 3)
    _poly(image, [(112, 29), (122, 23), (125, 31), (120, 39), (111, 38)], violet, mint)
    _poly(image, [(50, 57), (40, 67), (35, 82), (43, 89), (53, 73)], violet, mint)
    _line(image, [(44, 68), (38, 80)], gold, 2)
    _poly(image, [(77, 58), (88, 66), (97, 81), (90, 89), (78, 75)], violet, mint)
    _line(image, [(85, 68), (94, 80)], gold, 2)
    _poly(image, [(41, 81), (33, 87), (30, 96), (38, 100), (47, 89)], rose, mint)
    _line(image, [(34, 91), (41, 89)], mint, 2)
    _poly(image, [(90, 80), (100, 85), (103, 94), (96, 100), (89, 90)], rose, mint)
    _line(image, [(95, 90), (101, 92)], mint, 2)
    _poly(image, [(50, 88), (61, 91), (58, 108 + walk), (43, 115 + walk), (37, 108)], violet, mint)
    _poly(image, [(68, 91), (80, 87), (90, 103 - walk), (85, 115 - walk), (70, 108)], violet, mint)
    _poly(image, [(38, 106 + walk), (59, 105 + walk), (61, 115 + walk), (34, 120 + walk)], ink, gold)
    _poly(image, [(81, 105 - walk), (96, 104 - walk), (102, 115 - walk), (81, 121 - walk)], ink, gold)
    _line(image, [(51, 96), (61, 101), (69, 96), (79, 99)], mint, 2)
    _circle(image, (49, 72), 3, gold)
    _circle(image, (80, 72), 3, mint)
    _line(image, [(42, 43), (35, 34), (28, 36)], mint)
    _line(image, [(84, 40), (92, 31), (100, 34)], mint)
    if state == "special":
        pygame.draw.circle(image, (*gold, 95), (65, 65), 28 + frame * 10, 1)
        pygame.draw.circle(image, (*mint, 100), (65, 65), 40 + frame * 8, 1)
    if state == "rage":
        _line(image, [(54, 74), (64, 68), (75, 76)], mint, 3)
        _line(image, [(23, 16), (15, 5)], gold, 2)
        _line(image, [(106, 17), (117, 9)], mint, 2)
        _arc(image, (13, 5, 102, 93), 0.4, 2.4, gold, 2)
    _grain(image, rng, mint, 16, (27, 18, 103, 112))


def generate_boss_final(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    palette = ((41, 37, 61), (99, 80, 127), (177, 107, 140), (226, 180, 116), (185, 228, 215))
    return _boss_bundle("final", palette, _final_frame, seed)


GENERATORS: dict[str, Callable[..., dict[str, list[pygame.Surface]]]] = {
    "flyer": generate_flyer,
    "burrower": generate_burrower,
    "shieldbearer": generate_shieldbearer,
    "amplifier": generate_amplifier,
    "collector": generate_collector,
    "marksman": generate_marksman,
    "lobber": generate_lobber,
    "fan_shooter": generate_fan_shooter,
    "rammer": generate_rammer,
    "serpentine_walker": generate_serpentine_walker,
    "boss_striker": generate_boss_striker,
    "boss_swarm": generate_boss_swarm,
    "boss_guillotine": generate_boss_guillotine,
    "boss_bulwark": generate_boss_bulwark,
    "boss_final": generate_boss_final,
}




# ---------------------------------------------------------------------------
# Шаг 30.3, пилот направлений: виды «вниз» (down, фронт) и «вверх» (up, тыл).
# Игра берёт кадры по направлению и анимационному циклу, поэтому здесь только цикл walk (4 кадра).
# Вид right — существующий walk из генератора; left — зеркало right. Существующие функции не меняются.
# ---------------------------------------------------------------------------

def _lobber_view(image: pygame.Surface, frame: int, rng: random.Random, view: str) -> None:
    ink, hide, gold, pale, steel = (60, 41, 60), (142, 98, 79), (208, 163, 107), (240, 216, 165), (169, 190, 195)
    walk = (0, 2, 0, -2)[frame % 4]
    if view == "down":
        # фронт: шлем и визор по центру, две глазные точки, ствол смотрит на зрителя
        _poly(image, [(12, 20), (18, 12), (34, 12), (40, 20), (38, 34), (26, 38), (14, 34)], hide, pale)
        _poly(image, [(19, 22), (26, 20), (33, 22), (31, 33), (26, 35), (21, 33)], ink, gold)
        _rect(image, (17, 7, 18, 9), hide, pale)
        _rect(image, (19, 9, 14, 5), ink, gold)
        _circle(image, (22, 11), 1, pale)
        _circle(image, (30, 11), 1, pale)
        _circle(image, (22, 19), 1, pale)
        _circle(image, (30, 19), 1, pale)
        _poly(image, [(23, 22), (29, 22), (29, 30), (23, 30)], steel, pale)
        _circle(image, (26, 31), 2, gold)
        _circle(image, (14, 27), 2, pale)
        _circle(image, (38, 27), 2, pale)
        _rect(image, (13, 26, 3, 6), gold, pale)
        _rect(image, (36, 26, 3, 6), gold, pale)
    else:
        # тыл: большой ранец, ряд патронных колпачков, ствол смотрит назад-вверх, лица нет
        _poly(image, [(12, 20), (18, 12), (34, 12), (40, 20), (38, 34), (26, 38), (14, 34)], hide, pale)
        _rect(image, (15, 13, 22, 18), hide, pale)
        _line(image, [(15, 22), (37, 22)], gold, 2)
        _line(image, [(15, 27), (37, 27)], gold, 1)
        for x in (18, 24, 30):
            _rect(image, (x, 9, 4, 6), gold, pale)
            _rect(image, (x + 1, 8, 2, 2), pale)
        _rect(image, (17, 9, 18, 7), hide, pale)
        _line(image, [(26, 14), (26, 6)], steel, 3)
        _circle(image, (26, 5), 2, gold)
        _rect(image, (11, 22, 4, 8), gold, pale)
        _rect(image, (37, 22, 4, 8), gold, pale)
    _rect(image, (16, 36, 9, 8 + walk), hide, pale)
    _rect(image, (30, 36, 9, 8 - walk), hide, pale)
    _rect(image, (13, 43 + walk, 14, 4), ink, steel)
    _rect(image, (29, 43 - walk, 14, 4), ink, steel)
    _grain(image, rng, pale, 4, (10, 8, 48, 44))


def generate_lobber_views(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    """Walk-циклы lobber по направлениям: right (канон), left (зеркало), down и up (пилот)."""
    base = generate_lobber(seed)["walk"]
    out: dict[str, list[pygame.Surface]] = {"right": base, "left": [pygame.transform.flip(f, True, False) for f in base]}
    for view, offset in (("down", 7), ("up", 11)):
        rng = random.Random(seed * 1000 + offset)
        out[view] = _frames(52, 4, lambda s, i, r, v=view: _lobber_view(s, i, r, v), rng)
    return out


def _striker_view(image: pygame.Surface, frame: int, rng: random.Random, view: str) -> None:
    ink, hide, coral, gold, pale = (53, 38, 61), (129, 75, 87), (192, 110, 101), (224, 183, 125), (241, 221, 192)
    walk = (0, 3, 0, -3)[frame % 4]
    _ell(image, (24, 108, 80, 12), (53, 38, 61, 145))
    if view == "down":
        # фронт: корона и лицо, кулаки на уровне пояса, живот в центре
        _poly(image, [(40, 40), (52, 30), (76, 30), (88, 40), (90, 80), (78, 98), (50, 98), (38, 80)], hide, pale)
        _poly(image, [(48, 42), (64, 38), (80, 42), (82, 70), (72, 90), (56, 90), (46, 70)], ink, coral)
        _poly(image, [(50, 34), (64, 26), (78, 34), (76, 46), (52, 46)], coral, pale)
        for j, x in enumerate((52, 60, 68, 76)):
            _poly(image, [(x, 28), (x + 4, 12 + (j % 2) * 4), (x + 8, 28)], gold if j % 2 else hide, pale)
        _rect(image, (54, 39, 5, 3), pale)
        _rect(image, (69, 39, 5, 3), pale)
        _line(image, [(56, 45), (72, 45)], ink, 3)
        _poly(image, [(38, 44), (24, 48), (18, 64), (26, 80), (40, 74)], hide, pale)
        _poly(image, [(90, 44), (104, 48), (110, 64), (102, 80), (88, 74)], hide, pale)
        _circle(image, (24, 84), 6, coral)
        _circle(image, (104, 84), 6, coral)
        for x in (56, 64, 72):
            _circle(image, (x, 60 + (x % 2) * 4), 2, gold)
    else:
        # тыл: пластина со шипами по спине, корона сзади без лица, руки опущены
        _poly(image, [(40, 38), (56, 30), (72, 30), (88, 38), (92, 82), (78, 100), (50, 100), (36, 82)], hide, pale)
        for y in (44, 56, 68, 80):
            _poly(image, [(58, y), (64, y - 6), (70, y)], gold, pale)
        _poly(image, [(50, 34), (64, 18), (78, 34)], coral, pale)
        _rect(image, (52, 34, 24, 12), coral, pale)
        _line(image, [(52, 40), (76, 40)], ink, 3)
        _poly(image, [(38, 46), (26, 52), (20, 68), (28, 82), (40, 76)], hide, pale)
        _poly(image, [(90, 46), (102, 52), (108, 68), (100, 82), (88, 76)], hide, pale)
        _circle(image, (24, 86), 6, coral)
        _circle(image, (104, 86), 6, coral)
        _circle(image, (64, 66), 8, gold)
        _circle(image, (64, 66), 4, coral)
    _poly(image, [(52, 84), (64, 86), (60, 104 + walk), (48, 110 + walk), (44, 98)], hide, pale)
    _poly(image, [(76, 84), (88, 86), (82, 104 - walk), (72, 110 - walk), (68, 98)], hide, pale)
    _poly(image, [(46, 104 + walk), (60, 104 + walk), (62, 114 + walk), (44, 118 + walk)], ink, gold)
    _poly(image, [(70, 104 - walk), (84, 104 - walk), (86, 114 - walk), (68, 118 - walk)], ink, gold)
    _poly(image, [(48, 80), (80, 80), (84, 88), (44, 88)], gold, pale)
    _grain(image, rng, pale, 10, (30, 18, 112, 114))


def generate_boss_striker_views(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    """Walk-циклы boss_striker по направлениям: right (канон), left (зеркало), down и up (пилот)."""
    base = generate_boss_striker(seed)["walk_right"]
    out: dict[str, list[pygame.Surface]] = {"right": base, "left": [pygame.transform.flip(f, True, False) for f in base]}
    for view, offset in (("down", 7), ("up", 11)):
        rng = random.Random(seed * 1000 + offset)
        out[view] = _frames(128, 4, lambda s, i, r, v=view: _striker_view(s, i, r, v), rng)
    return out


# ---------------------------------------------------------------------------
# Шаг 30.3, вторая пара пилота: shieldbearer (ходячая + щит) и boss_final (босс).
# Щит: три состояния по доле HP (intact / cracked / broken) для видов down и up — оверлей поверх тела.
# ---------------------------------------------------------------------------

def _shield_overlay_view(image: pygame.Surface, mode: int, view: str) -> None:
    """Оверлей щита для вида down (щит спереди) и up (щит на спине). mode: 0 intact, 1 cracked, 2 broken."""
    ink, steel, pale, gold, coral = (51, 38, 62), (117, 98, 134), (182, 197, 209), (216, 184, 122), (228, 140, 120)
    if view == "down":
        if mode == 2:
            _poly(image, [(12, 12), (24, 10), (26, 24), (16, 26)], steel, pale)
            _poly(image, [(30, 14), (40, 14), (38, 26), (30, 24)], steel, pale)
            _poly(image, [(20, 34), (30, 32), (27, 44), (21, 42)], steel, pale)
            return
        _poly(image, [(14, 10), (38, 10), (40, 28), (33, 42), (26, 46), (19, 42), (12, 28)], steel, pale)
        _poly(image, [(17, 13), (35, 13), (37, 27), (31, 39), (26, 42), (21, 39), (15, 27)], ink, gold)
        _poly(image, [(19, 16), (33, 16), (34, 25), (26, 33), (18, 25)], steel, pale)
        _line(image, [(26, 14), (26, 42)], pale)
        _circle(image, (19, 13), 1, gold)
        _circle(image, (33, 13), 1, gold)
        if mode == 1:
            _line(image, [(24, 16), (28, 24), (23, 31), (29, 38)], coral, 2)
            _line(image, [(28, 24), (34, 22)], coral)
    else:
        if mode == 2:
            _poly(image, [(14, 14), (26, 12), (25, 26), (15, 28)], steel, pale)
            _poly(image, [(30, 16), (40, 14), (38, 28), (29, 26)], steel, pale)
            return
        _poly(image, [(13, 10), (39, 10), (41, 30), (34, 44), (26, 47), (18, 44), (11, 30)], steel, pale)
        _poly(image, [(16, 13), (36, 13), (38, 29), (32, 41), (26, 44), (20, 41), (14, 29)], ink, gold)
        _line(image, [(26, 13), (26, 44)], gold, 2)
        _line(image, [(18, 22), (34, 22)], pale)
        _line(image, [(18, 33), (34, 33)], gold)
        if mode == 1:
            _line(image, [(22, 16), (26, 26), (21, 34), (27, 41)], coral, 2)


def _shieldbearer_view(image: pygame.Surface, frame: int, rng: random.Random, view: str) -> None:
    ink, steel, pale, gold, coral = (51, 38, 62), (117, 98, 134), (182, 197, 209), (216, 184, 122), (228, 140, 120)
    walk = (0, 1, 0, -1)[frame % 4]
    if view == "down":
        _poly(image, [(19, 11), (33, 11), (35, 22), (26, 27), (17, 22)], steel, pale)
        _line(image, [(21, 20), (31, 20)], gold, 2)
        _circle(image, (23, 18), 1, coral)
        _circle(image, (29, 18), 1, coral)
        _poly(image, [(18, 27), (34, 27), (36, 40), (16, 40)], ink, steel)
        _poly(image, [(14, 28), (8, 36), (10, 44), (16, 42)], steel, pale)
        _poly(image, [(38, 28), (44, 36), (42, 44), (36, 42)], steel, pale)
        _circle(image, (11, 44), 2, coral)
        _circle(image, (41, 44), 2, coral)
    else:
        _poly(image, [(19, 11), (33, 11), (35, 22), (26, 25), (17, 22)], steel, pale)
        _line(image, [(20, 15), (32, 15)], gold, 2)
        _poly(image, [(18, 27), (34, 27), (36, 40), (16, 40)], ink, steel)
        _line(image, [(26, 27), (26, 40)], steel)
        _poly(image, [(14, 28), (8, 36), (10, 44), (16, 42)], steel, pale)
        _poly(image, [(38, 28), (44, 36), (42, 44), (36, 42)], steel, pale)
        _circle(image, (11, 44), 2, gold)
        _circle(image, (41, 44), 2, gold)
    _rect(image, (18, 39, 6, 8 + walk), steel, pale)
    _rect(image, (28, 39, 6, 8 - walk), steel, pale)
    _rect(image, (16, 44 + walk, 10, 3), ink, pale)
    _rect(image, (26, 44 - walk, 10, 3), ink, pale)
    _grain(image, rng, pale, 4, (14, 13, 40, 45))


def generate_shieldbearer_views(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    """Виды shieldbearer: right (канон), left (зеркало), down/up — тело walk + оверлей щита по 3 состояниям."""
    base = generate_shieldbearer(seed)["walk"]
    out: dict[str, list[pygame.Surface]] = {"right": base, "left": [pygame.transform.flip(f, True, False) for f in base]}
    for view, offset in (("down", 7), ("up", 11)):
        rng = random.Random(seed * 1000 + offset)
        out[view] = _frames(52, 4, lambda s, i, r, v=view: _shieldbearer_view(s, i, r, v), rng)
        out[f"shield_overlay_{view}"] = [_surface(52) for _ in range(3)]
        for mode, img in enumerate(out[f"shield_overlay_{view}"]):
            _shield_overlay_view(img, mode, view)
    return out


def _final_view(image: pygame.Surface, frame: int, rng: random.Random, view: str) -> None:
    ink, violet, rose, gold, mint = (41, 37, 61), (99, 80, 127), (177, 107, 140), (226, 180, 116), (185, 228, 215)
    walk = (0, 2, 0, -2)[frame % 4]
    halo = 43
    _ell(image, (30, 107, 67, 12), (41, 37, 61, 145))
    for start, end in ((0.2, 1.45), (1.9, 3.2), (3.75, 4.65), (5.05, 6.05)):
        _arc(image, (64 - halo, 15, halo * 2, halo * 2), start, end, violet, 2)
    for j, angle in enumerate((-2.7, -2.0, -1.3, -0.3, 0.55, 1.2, 2.1, 2.8)):
        x = 64 + math.cos(angle) * halo
        y = 48 + math.sin(angle) * (halo * 0.65)
        _poly(image, [(x, y - 7), (x + 7, y - 2), (x + 4, y + 6), (x - 5, y + 4)], rose if j % 2 else violet, mint)
        _circle(image, (x, y), 2, gold if j % 2 else mint)
    if view == "down":
        _poly(image, [(53, 38), (63, 32), (75, 38), (76, 53), (65, 62), (51, 54)], ink, violet)
        _poly(image, [(55, 39), (63, 34), (71, 39), (67, 47), (54, 47)], violet, mint)
        _circle(image, (58, 43), 2, mint)
        _circle(image, (72, 42), 2, gold)
        _line(image, [(59, 52), (69, 52)], rose, 2)
        _poly(image, [(40, 50), (88, 50), (96, 62), (32, 62)], rose, mint)
        _circle(image, (64, 76), 12, violet, gold)
        _circle(image, (64, 76), 4, mint)
        _poly(image, [(40, 52), (28, 62), (26, 80), (36, 84), (44, 68)], violet, mint)
        _poly(image, [(88, 52), (100, 62), (102, 80), (92, 84), (84, 68)], violet, mint)
    else:
        _poly(image, [(44, 50), (64, 46), (84, 50), (90, 88), (64, 96), (38, 88)], violet, mint)
        _line(image, [(64, 50), (64, 92)], gold, 2)
        _poly(image, [(53, 38), (63, 32), (75, 38), (76, 53), (65, 62), (51, 54)], ink, violet)
        for y in (56, 66, 76, 86):
            _circle(image, (64, y), 3, gold if (y // 10) % 2 else mint)
        _poly(image, [(40, 52), (28, 62), (26, 80), (36, 84), (44, 68)], violet, mint)
        _poly(image, [(88, 52), (100, 62), (102, 80), (92, 84), (84, 68)], violet, mint)
    _poly(image, [(50, 88), (61, 91), (58, 108 + walk), (43, 115 + walk), (37, 108)], violet, mint)
    _poly(image, [(68, 91), (80, 87), (90, 103 - walk), (85, 115 - walk), (70, 108)], violet, mint)
    _poly(image, [(38, 106 + walk), (59, 105 + walk), (61, 115 + walk), (34, 120 + walk)], ink, gold)
    _poly(image, [(81, 105 - walk), (96, 104 - walk), (102, 115 - walk), (81, 121 - walk)], ink, gold)
    _grain(image, rng, mint, 16, (27, 18, 103, 112))


def generate_boss_final_views(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    """Виды boss_final: right (канон), left (зеркало), down/up — walk-цикл. Hue применяется поверх, как раньше."""
    base = generate_boss_final(seed)["walk_right"]
    out: dict[str, list[pygame.Surface]] = {"right": base, "left": [pygame.transform.flip(f, True, False) for f in base]}
    for view, offset in (("down", 7), ("up", 11)):
        rng = random.Random(seed * 1000 + offset)
        out[view] = _frames(128, 4, lambda s, i, r, v=view: _final_view(s, i, r, v), rng)
    return out


# ---------------------------------------------------------------------------
# Шаг 30.3, направления: serpentine_walker (crawl 6), marksman (walk 4), rammer (walk 4). Вид down — фронт, up — тыл.
# Тот же контракт, что у пилота: right — канон, left — зеркало, down/up — новые кадры той же длины.
# ---------------------------------------------------------------------------

def _serpentine_view(image: pygame.Surface, frame: int, rng: random.Random, view: str) -> None:
    ink, deep, teal, pale, amber = (33, 57, 68), (66, 121, 132), (131, 199, 188), (216, 233, 206), (217, 154, 104)
    wave = (0, 2, 0, -2, 0, 2)[frame % 6]
    if view == "down":
        # фронт: широкая голова сверху, пасть и два янтарных огня спереди (телеграф), сегменты сужаются вниз
        _poly(image, [(17, 7), (35, 7), (38, 13), (33, 19), (19, 19), (14, 13)], teal, pale)
        _line(image, [(18, 12), (34, 12)], ink, 2)
        _circle(image, (21, 12), 1, amber)
        _circle(image, (31, 12), 1, amber)
        _poly(image, [(22, 17), (30, 17), (27, 20), (25, 20)], ink, amber)
        _line(image, [(19, 9), (25, 9)], pale)
        for j, (w, cy) in enumerate(((16, 25), (13, 31), (10, 37), (7, 42))):
            x = 26 + (wave if j % 2 == 0 else -wave) // 2
            _poly(image, [(x - w // 2, cy), (x - w // 2 + 2, cy - 4), (x + w // 2 - 2, cy - 4), (x + w // 2, cy),
                          (x + w // 2 - 2, cy + 4), (x - w // 2 + 2, cy + 4)], deep if j % 2 else teal, pale)
            _line(image, [(x - w // 2 + 3, cy), (x + w // 2 - 3, cy)], pale)
    else:
        # тыл: хвостовые сегменты уходят вверх, головы не видно, светлая линия по хребту
        for j in range(4):
            y = 40 - j * 8
            x = 25 + ((j % 2) * 2 - 1) * (wave if j % 2 == 0 else -wave)
            _poly(image, [(x - 9, y), (x, y - 4), (x + 9, y), (x + 8, y + 5), (x - 8, y + 5)], deep if j % 2 else teal, pale)
            _line(image, [(x - 4, y + 1), (x + 4, y + 1)], amber if j == 1 else pale)
        _poly(image, [(19, 8), (25, 5), (31, 8), (25, 12)], teal, pale)
        _circle(image, (25, 9), 1, amber)
    _grain(image, rng, pale, 3, (8, 8, 44, 44))


def generate_serpentine_views(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    base = generate_serpentine_walker(seed)["crawl"]
    out: dict[str, list[pygame.Surface]] = {"right": base, "left": [pygame.transform.flip(f, True, False) for f in base]}
    for view, offset in (("down", 7), ("up", 11)):
        rng = random.Random(seed * 1000 + offset)
        out[view] = _frames(52, len(base), lambda s, i, r, v=view: _serpentine_view(s, i, r, v), rng)
    return out


def _marksman_view(image: pygame.Surface, frame: int, rng: random.Random, view: str) -> None:
    ink, indigo, steel, pale, amber = (43, 44, 72), (98, 94, 153), (154, 169, 213), (220, 230, 242), (230, 167, 118)
    lift = (0, 1, 0, -1)[frame % 4]
    if view == "down":
        # фронт: капюшон-клюв по центру, винтовка направлена на зрителя (короткий ствол и прицел)
        _poly(image, [(18, 12), (26, 9), (34, 13), (32, 24), (26, 27), (19, 24)], indigo, steel)
        _poly(image, [(21, 16), (26, 14), (31, 17), (28, 22), (23, 22)], pale, steel)
        _line(image, [(22, 18), (24, 18)], ink, 2)
        _line(image, [(28, 18), (30, 18)], ink, 2)
        _circle(image, (23, 17), 1, amber)
        _circle(image, (29, 17), 1, amber)
        _poly(image, [(19, 26), (31, 26), (32, 36), (18, 36)], steel, indigo)
        _rect(image, (22, 24, 6, 4), steel, pale)
        _circle(image, (25, 26), 2, amber)
        _poly(image, [(20, 35), (24, 36), (22 + lift, 46), (18 + lift, 47)], indigo, steel)
        _poly(image, [(27, 35), (31, 36), (30 - lift, 46), (26 - lift, 47)], indigo, steel)
        _line(image, [(17 + lift, 47), (24 + lift, 47)], ink, 2)
        _line(image, [(26 - lift, 47), (33 - lift, 47)], ink, 2)
    else:
        # тыл: капюшон без лица, приклад винтовки за спиной, антенна с маячком
        _poly(image, [(18, 12), (26, 9), (34, 13), (32, 24), (26, 27), (19, 24)], indigo, steel)
        _line(image, [(26, 10), (26, 6)], steel, 2)
        _circle(image, (26, 5), 2, amber)
        _poly(image, [(20, 22), (32, 22), (33, 34), (19, 34)], indigo, steel)
        _rect(image, (22, 13, 8, 5), steel, pale)
        _line(image, [(16, 20), (12, 14)], steel, 2)
        _poly(image, [(20, 34), (24, 35), (22 + lift, 46), (18 + lift, 47)], indigo, steel)
        _poly(image, [(27, 34), (31, 35), (30 - lift, 46), (26 - lift, 47)], indigo, steel)
        _line(image, [(17 + lift, 47), (24 + lift, 47)], ink, 2)
        _line(image, [(26 - lift, 47), (33 - lift, 47)], ink, 2)
    _grain(image, rng, pale, 3, (12, 12, 40, 40))


def generate_marksman_views(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    base = generate_marksman(seed)["walk"]
    out: dict[str, list[pygame.Surface]] = {"right": base, "left": [pygame.transform.flip(f, True, False) for f in base]}
    for view, offset in (("down", 7), ("up", 11)):
        rng = random.Random(seed * 1000 + offset)
        out[view] = _frames(52, len(base), lambda s, i, r, v=view: _marksman_view(s, i, r, v), rng)
    return out


def _rammer_view(image: pygame.Surface, frame: int, rng: random.Random, view: str) -> None:
    ink, hide, coral, gold, pale = (58, 39, 58), (130, 76, 88), (195, 127, 103), (225, 185, 121), (184, 200, 186)
    step = (0, 2, 0, -2)[frame % 4]
    if view == "down":
        # фронт: низкая голова с рогами, широкие плечи, две лапы-таранa внизу
        _poly(image, [(12, 18), (20, 12), (32, 12), (40, 18), (38, 30), (26, 34), (14, 30)], hide, pale)
        _poly(image, [(16, 20), (22, 16), (30, 16), (36, 20), (33, 27), (25, 29), (18, 27)], coral, gold)
        _poly(image, [(18, 14), (14, 6), (22, 12)], gold, pale)
        _poly(image, [(34, 14), (38, 6), (30, 12)], gold, pale)
        _line(image, [(20, 22), (32, 22)], ink, 2)
        _circle(image, (21, 24), 1, pale)
        _circle(image, (31, 24), 1, pale)
        _poly(image, [(17, 32), (23, 33), (22 + step, 42), (16 + step, 44)], hide, pale)
        _poly(image, [(29, 33), (35, 32), (36 - step, 42), (30 - step, 44)], hide, pale)
        _line(image, [(15 + step, 44), (22 + step, 44)], ink, 2)
        _line(image, [(30 - step, 44), (37 - step, 44)], ink, 2)
    else:
        # тыл: пластины со шипами вдоль спины, без лица, таран сзади виден как круглый блок
        _poly(image, [(12, 18), (20, 12), (32, 12), (40, 18), (38, 30), (26, 34), (14, 30)], hide, pale)
        for x in (18, 25, 32):
            _poly(image, [(x - 3, 16), (x, 9), (x + 3, 16)], coral, pale)
        _line(image, [(16, 22), (36, 22)], gold, 2)
        _poly(image, [(19, 30), (25, 31), (24 + step, 42), (18 + step, 44)], hide, pale)
        _poly(image, [(29, 31), (35, 30), (36 - step, 42), (30 - step, 44)], hide, pale)
        _line(image, [(16 + step, 44), (23 + step, 44)], ink, 2)
        _line(image, [(31 - step, 44), (38 - step, 44)], ink, 2)
    _grain(image, rng, pale, 3, (10, 10, 42, 42))


def generate_rammer_views(seed: int = 0) -> dict[str, list[pygame.Surface]]:
    base = generate_rammer(seed)["walk"]
    out: dict[str, list[pygame.Surface]] = {"right": base, "left": [pygame.transform.flip(f, True, False) for f in base]}
    for view, offset in (("down", 7), ("up", 11)):
        rng = random.Random(seed * 1000 + offset)
        out[view] = _frames(52, len(base), lambda s, i, r, v=view: _rammer_view(s, i, r, v), rng)
    return out
