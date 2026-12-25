"""Layout primitives shared by the two review sheets and game screens."""

from functools import lru_cache
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'public' / 'AI_ART3_ICONS'
GROUPS = json.loads((ROOT / 'src' / 'catalog.json').read_text(encoding='utf-8'))
ITEMS = {item['uid']: item for group in GROUPS for item in group['items']}

LIGHT = '#f2f6ff'
ICE = '#dce6f2'
FAINT = '#9aa9d5'
VIOLET = '#625e99'
MINT = '#96e6c8'
CORAL = '#ff926b'


@lru_cache(maxsize=64)
def font(name, size, weight=500):
    face = ImageFont.truetype(str(ROOT / 'art' / 'fonts' / f'{name}.ttf'), size)
    if name in ('GolosText', 'PixelifySans'):
        face.set_variation_by_axes([weight])
    return face


def cut(x, y, w, h, c):
    a, b, d, e = c if isinstance(c, tuple) else (c, c, c, c)
    return [(x+a, y), (x+w-b, y), (x+w, y+b), (x+w, y+h-d), (x+w-d, y+h),
            (x+e, y+h), (x, y+h-e), (x, y+a)]


class Page:
    def __init__(self, w, h, bg):
        self.im = Image.new('RGB', (w, h), bg)
        self.d = ImageDraw.Draw(self.im)

    def text(self, x, y, content, size=18, color=ICE, face='GolosText', weight=500, align='m'):
        f = font(face, size, weight)
        self.d.text((x, y), content, fill=color, anchor=align+'m', font=f)

    def box(self, x, y, w, h, color):
        self.d.rectangle((x, y, x+w-1, y+h-1), fill=color)

    def shape(self, coords, color):
        self.d.polygon(coords, fill=color)

    def stroke(self, coords, color, width=1):
        self.d.line(coords, color, width)

    def bevel(self, outer, inner, sides, face):
        self.shape(outer, sides[0])
        for i, color in enumerate(sides):
            j = (i + 1) % len(outer)
            self.shape([outer[i], outer[j], inner[j], inner[i]], color)
        self.shape(inner, face)

    def diamond(self, x, y, r, color):
        self.shape([(x, y-r), (x+r, y), (x, y+r), (x-r, y)], color)

    def paste(self, img, x, y, size):
        resized = img.resize((size, size), Image.Resampling.NEAREST if size >= 128 else Image.Resampling.LANCZOS)
        self.im.paste(resized, (x - size//2, y - size//2), resized)

    def save(self, path):
        self.im.save(path, format='PNG', optimize=True)