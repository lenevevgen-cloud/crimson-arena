"""Hard-edged indexed artwork. Coordinates are on a 64-unit sprite grid."""

from contextlib import contextmanager
from math import cos, sin, pi, radians

import numpy as np
from PIL import Image, ImageColor, ImageDraw


# Inks 1..5 shade the glyph. The remaining three inks are the inset metal
# and 9..10 are the shared edge and deep relief of the backing plate.
RAMPS = {
    'coral': ['#a93c53', '#e2653f', '#ff8759', '#ffb58b', '#ffebdc',
              '#281a2d', '#3b2033', '#542638', '#702c43', '#2b2139'],
    'iris': ['#625e99', '#7687da', '#9dbaff', '#c7dafa', '#f2f6ff',
             '#1b1c35', '#2b2c48', '#39365d', '#48457e', '#25243c'],
    'mint': ['#468287', '#5cb89f', '#8be0bc', '#baf2d2', '#edffeb',
             '#192431', '#203543', '#294454', '#34626c', '#22253d'],
}

SCALE = 12


def begin():
    global draw, canvas, transform
    transform = (1, 0, 0, 1, 0, 0)
    canvas = Image.new('L', (64 * SCALE, 64 * SCALE))
    draw = ImageDraw.Draw(canvas)


def grid(size):
    return np.array(canvas.resize((size, size), Image.Resampling.NEAREST))


@contextmanager
def place(x, y, sx=1, sy=None, angle=0):
    global transform
    old = transform
    a, b, c, d, tx, ty = old
    t = radians(angle)
    sy = sx if sy is None else sy
    transform = ((cos(t) * a + sin(t) * c) * sx, (cos(t) * b + sin(t) * d) * sx,
                 (cos(t) * c - sin(t) * a) * sy, (cos(t) * d - sin(t) * b) * sy,
                 x * a + y * c + tx, x * b + y * d + ty)
    yield
    transform = old


def vertices(coords):
    if isinstance(coords[0], tuple):
        return coords
    return list(zip(coords[::2], coords[1::2], strict=True))


def to_grid(coords):
    a, b, c, d, tx, ty = transform
    return [(round((x * a + y * c + tx) * SCALE), round((x * b + y * d + ty) * SCALE))
            for x, y in vertices(coords)]


def p(color, *xy):
    draw.polygon(to_grid(xy), fill=int(color))


def line(color, width, *xy):
    a, b = transform[:2]
    draw.line(to_grid(xy), fill=int(color), width=round(width * SCALE * (a*a + b*b) ** .5), joint='curve')


def box(color, x, y, w, h):
    p(color, x, y, x+w, y, x+w, y+h, x, y+h)


def oval(x, y, rx, ry=None, n=16, start=0):
    ry = ry or rx
    return [(x + rx * sin(pi * 2 * (i + start) / n), y - ry * cos(pi * 2 * (i + start) / n)) for i in range(n)]


def disc(color, x, y, r, n=12):
    p(color, *oval(x, y, r, n=n))


def bevel(points, inner, shades, face=None):
    outer, inner = vertices(points), vertices(inner)
    assert len(outer) == len(shades) == len(inner)
    for i, shade in enumerate(shades):
        j = (i+1) % len(shades)
        p(shade, outer[i], outer[j], inner[j], inner[i])
    if face is not None:
        p(face, *inner)


def fan(points, middle, shades):
    points = vertices(points)
    assert len(points) == len(shades)
    for i, shade in enumerate(shades):
        p(shade, points[i], points[(i+1) % len(shades)], middle)


def ring(x, y, r, inside, shades='4332221111123345', face=None):
    bevel(oval(x, y, r, n=len(shades)), oval(x, y, inside, n=len(shades)), shades, face)


def spark(x, y, size=3, color=5):
    with place(x, y, size):
        p(color, 0, -1.2, .3, -.3, 1, 0, .3, .3, 0, 1.2, -.3, .3, -1, 0, -.3, -.3)


def rhomb(x, y, w, h, shades='3215'):
    fan((x, y-h, x+w, y, x, y+h, x-w, y), (x, y), shades)


def square(x, y, w, h, c):
    return [(x+c, y), (x+w-c, y), (x+w, y+c), (x+w, y+h-c),
            (x+w-c, y+h), (x+c, y+h), (x, y+h-c), (x, y+c)]


def bar(x, y, w, h, rim=2, cut=2, shades='54321124', face=3):
    inner = square(x+rim, y+rim, w-2*rim, h-2*rim, cut*.45)
    bevel(square(x, y, w, h, cut), inner, shades, face)


def cut_corner(x, y, w, h, c):
    return [(x+c, y), (x+w-c, y), (x+w-.45*c, y+.16*c), (x+w-.16*c, y+.45*c),
            (x+w, y+c), (x+w, y+h-c), (x+w-.16*c, y+h-.45*c), (x+w-.45*c, y+h-.16*c),
            (x+w-c, y+h), (x+c, y+h), (x+.45*c, y+h-.16*c), (x+.16*c, y+h-.45*c),
            (x, y+h-c), (x, y+c), (x+.16*c, y+.45*c), (x+.45*c, y+.16*c)]


def plate(medal):
    begin()
    if medal:
        def edge(r, y=30.9):
            return oval(32, y, r, n=24, start=-.5)
        p(10, *edge(31.6, 32.2))
        p(9, *edge(30.6, 32.2))
        bevel(edge(30.65), edge(26.2), '443332221111222112233455')
        bevel(edge(30.7), edge(29.55), '554443332211119112334555')
        bevel(edge(26.4), edge(24.5), '991111223333333322111999', 7)
        bevel(edge(26.6), edge(25.3), '666669999999999996666666')
        bevel(edge(24.5), edge(22.3), '666677778888778887777666', 6)
        p(7, 8, 28, 22, 12, 40, 9, 50, 16, 54, 35, 34, 27, 22, 38, 11, 43)
        p(8, 10, 24, 21, 13, 31, 10, 16, 30, 10, 36)
        p(7, 19, 51, 31, 43, 54, 33, 50, 46, 39, 53)
        p(5, 8, 16, 13, 9, 21, 5, 19, 10, 13, 13, 11, 17)
        p(4, 3, 34, 6, 32, 8, 41, 5, 39)
        p(3, 46, 51, 51, 47, 54, 51, 50, 54)
        p(5, 49, 50, 51, 48, 53, 49, 51, 51)
        p(4, 57, 28, 61.5, 22, 62, 26, 58, 31)
    else:
        p(10, *cut_corner(.4, .6, 63.2, 63, 11))
        p(9, *cut_corner(1.4, 2, 61.2, 60.2, 10.5))
        p(1, 2, 50, 5, 54, 10, 58, 19, 61, 13, 62, 7, 61, 3, 57)
        p(1, 45, 61, 60, 53, 59, 59, 54, 62, 48, 62)
        outer = cut_corner(1.4, 1.3, 61.2, 58.5, 10.3)
        bevel(outer, cut_corner(5.5, 5.6, 53, 50, 6.2), '4432211122233445')
        bevel(outer, cut_corner(2.6, 2.45, 58.8, 56.2, 9.3), '5544322111134445')
        bevel(cut_corner(5.1, 5.2, 53.8, 51, 6.5), cut_corner(7, 7, 50, 47.1, 5),
              '9999122333211999', 7)
        bevel(cut_corner(5, 5, 54, 51.6, 6.6), cut_corner(6.2, 6.4, 51.6, 49.4, 5.5),
              '6666699999999666')
        bevel(cut_corner(6.7, 7, 50.6, 47.4, 5), cut_corner(8.7, 10.5, 46.6, 43.3, 4),
              '6666667777766666', 6)
        p(7, 8, 14, 11, 10, 52, 10, 55, 14, 55, 19, 26, 27, 7, 45)
        p(7, 17, 54, 34, 40, 57, 33, 57, 46, 51, 46, 32, 54)
        p(8, 8, 16, 13, 11, 25, 11, 7, 30)
        p(5, 3, 8, 6, 4, 11, 2, 24, 2, 20, 4, 11, 4, 7, 6, 5, 11, 3, 14)
        p(3, 24, 5, 35, 1.6, 52, 1.6, 48, 5)
        p(5, 27, 1, 45, 1, 41, 2.2, 25, 2.2)
        p(2, 59, 14, 62, 10, 62, 27, 59, 31)
        p(4, 59, 29, 62, 24, 62, 28, 59, 32)
        p(4, 2, 24, 5, 20, 5, 29, 2, 32)
        p(2, 2, 44, 5, 40, 5, 51, 2, 48)
        p(1, 14, 60, 22, 57, 41, 57, 39, 60)
        p(3, 38, 59, 42, 57, 48, 57, 46, 59)
        p(4, 54, 55, 57, 53, 59, 54, 57, 56)


def rgb(color):
    return ImageColor.getrgb(color)


def render(draw_glyph, tone, medal, resolution=128, glyph_only=False):
    plate(medal)
    base = grid(resolution)
    begin()
    scale = .96 if not medal else 1
    if medal and draw_glyph.__name__ in ('luck', 'pierce'):
        scale = .93
    if draw_glyph.__name__ in ('damage', 'accuracy', 'crit', 'explosion', 'fire_rate'):
        scale = .925
    with place(32 - 32 * scale, 30.3 - 31 * scale, scale):
        draw_glyph()
    ink = grid(resolution)
    mask = ink > 0
    # Use directional silhouette differences, not blurs, for the lit rim and relief.
    move = lambda a, x, y: np.roll(a, (round(y*resolution/64), round(x*resolution/64)), (0, 1))
    lit = mask & ~move(mask, 0, .92)
    dark = mask & ~move(mask, 0, -1.2)
    ink[dark] = np.maximum(ink[dark], 2) - 1
    ink[lit] = np.minimum(ink[lit] + 1, 5)
    if glyph_only:
        base[:] = 0
    else:
        base[move(mask, 1, 2.2) | move(mask, 0, 1)] = 10
        base[move(mask, 0, 1.45) | move(mask, .8, 1.45)] = 9
        base[move(mask, .7, .85)] = 10
    base[mask] = ink[mask]
    colors = [(43, 44, 72, 0)] + [(*rgb(hex_code), 255) for hex_code in RAMPS[tone]]
    return Image.fromarray(np.array(colors, dtype=np.uint8)[base])