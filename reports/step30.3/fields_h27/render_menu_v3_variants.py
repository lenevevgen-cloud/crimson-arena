"""Ход 27, меню v3 — ПРЕВЬЮ вариантов по замечаниям автора (ОК условное, ход 27 п.2–3). Не подключается к игре.
Вариант по умолчанию в коде НЕ меняется: все отличия подменяются только в этом процессе.
  а) кнопка «ВОЙТИ В ЗОНУ» приглушённая (нейтральная плашка, как в example_map2) вместо красной — кадр панели Мёртвых земель;
  б) закрытая строка панели плоти без красной полосы — кадр панели Чужой плоти;
  в) значки состояния на одном листе: А — внутри маркера (кольцо + глиф/замок), Б — снаружи у края маркера, на тёмной подложке.
Глифы — авторские из sprite-badges1.png (галочка и стрелка, верхний ряд, bbox ÷8 целым box-фильтром) и
badge_locked_x8.png (замок ÷8, готов). Новых значков не рисуется.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/render_menu_v3_variants.py [папка_вывода]
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import hud as H  # noqa: E402
import hud_text as HT  # noqa: E402
import level_map as LM  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "reports", "step30.3", "fields_h27"))
import render_menu_v3 as R3  # noqa: E402  (make_game: та же подстановка прогресса, что у трёх основных кадров)

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports", "step30.3", "fields_h27", "previews")
SHEET = "reports/step30.3/fields/finall/sprite-badges1.png"
WORLD = "world_art"


def _glyph(box, pad_to=8):
    """Авторский глиф: bbox (x, y, w, h) → расширен до кратного 8 → box-фильтр ÷8 (целый коэффициент)."""
    im = Image.open(os.path.join(ROOT, SHEET)).convert("RGBA")
    x, y, w, h = box
    x0, y0 = x - x % pad_to, y - y % pad_to
    x1, y1 = x + w + (-(x + w)) % pad_to, y + h + (-(y + h)) % pad_to
    small = im.crop((x0, y0, x1, y1)).reduce(pad_to)
    return pygame.image.fromstring(small.tobytes(), small.size, "RGBA").convert_alpha()


CHECK = _glyph((66, 220, 141, 129))   # верхняя галочка листа (золотая)
ARROW = _glyph((815, 212, 152, 142))  # верхняя стрелка листа (красно-оранжевая)
LOCK = pygame.image.load(os.path.join(ROOT, WORLD, "badge_locked_x8.png")).convert_alpha()  # замок ÷8, 33×41


def _disk(surf, c, r, fill, ring=None, ring_w=3):
    pygame.draw.circle(surf, fill, c, r)
    if ring is not None:
        pygame.draw.circle(surf, ring, c, r, ring_w)


def marker_inside(self, surf, save, biome, selected, hovered):
    """Вариант А: состояние внутри маркера — кольцо + глиф в круге; закрыт — тусклое кольцо и замок ÷8."""
    cx, cy = self._biome_screen_xy(biome)
    state = LM.biome_state(biome, lambda i: save.max_cleared_difficulty(i) > 0, save.is_level_unlocked)
    R = H.LEVEL_MARKER_R
    if state == "done":
        _disk(surf, (cx, cy), R, (14, 16, 24), HT.GOLD, 4)
        surf.blit(CHECK, CHECK.get_rect(center=(cx, cy)))
    elif state == "open":
        _disk(surf, (cx, cy), R, (14, 16, 24), (110, 190, 110), 4)
        surf.blit(ARROW, ARROW.get_rect(center=(cx, cy)))
    else:
        _disk(surf, (cx, cy), R, (14, 16, 24), (90, 96, 110), 3)
        surf.blit(LOCK, LOCK.get_rect(center=(cx, cy)))
    _label(self, surf, biome, cx, cy, state)


def marker_outside(self, surf, save, biome, selected, hovered):
    """Вариант Б: маркер с кольцом цвета состояния; значок ÷8 на тёмной круглой подложке у верхнего правого края."""
    cx, cy = self._biome_screen_xy(biome)
    state = LM.biome_state(biome, lambda i: save.max_cleared_difficulty(i) > 0, save.is_level_unlocked)
    R = H.LEVEL_MARKER_R
    ring = {"done": HT.GOLD, "open": (110, 190, 110), "locked": (90, 96, 110)}[state]
    _disk(surf, (cx, cy), R, (14, 16, 24), ring, 3)
    pygame.draw.circle(surf, ring, (cx, cy), 6)
    ex, ey = cx + int(R * 0.72), cy - int(R * 0.72)  # край маркера, верхний правый
    if state == "locked":
        _disk(surf, (ex, ey), 22, (10, 10, 14), (90, 96, 110), 2)
        surf.blit(LOCK, LOCK.get_rect(center=(ex, ey)))
    else:
        _disk(surf, (ex, ey), 13, (10, 10, 14), HT.GOLD if state == "done" else (110, 190, 110), 2)
        g = CHECK if state == "done" else ARROW
        surf.blit(g, g.get_rect(center=(ex, ey)))
    _label(self, surf, biome, cx, cy, state)


def _label(self, surf, biome, cx, cy, state):
    _c, label = self._marker_rects(biome)
    plate = pygame.Surface(label.size, pygame.SRCALPHA)
    plate.fill((10, 10, 14, 200))
    surf.blit(plate, label.topleft)
    tone = getattr(HT, biome.text_tone)
    t = H.FONT_SMALL.render(biome.title.upper(), True, tone if state != "locked" else HT.DIM)
    surf.blit(t, (label.x + 7, label.y + 3))


def _with_patches(patches, fn):
    saved = {}
    try:
        for owner, name, new in patches:
            saved[(id(owner), name)] = (owner, name, getattr(owner, name))
            setattr(owner, name, new)
        return fn()
    finally:
        for owner, name, old in saved.values():
            setattr(owner, name, old)


def frame_grave_enter_muted():
    orig_button = HT.button

    def button(w, h, label, state="normal", scale=1):
        if label == "ВОЙТИ В ЗОНУ" and state == "primary":
            state = "normal"  # приглушённая плашка (как в референсе)
        return orig_button(w, h, label, state, scale)

    def run():
        g = R3.make_game()
        surf = pygame.Surface((1280, 720))
        g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=0)
        g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=0)  # второй кадр — то же состояние
        return surf
    return _with_patches([(HT, "button", button)], run)


def frame_hogg_row_neutral():
    orig_row = H.HUD._draw_level_row

    def row(self, surf, save, idx, pos, row_rect, tone, selected):
        if not save.is_level_unlocked(idx):
            tone = HT.DIM  # закрытая строка — без красной полосы
        return orig_row(self, surf, save, idx, pos, row_rect, tone, selected)

    def run():
        g = R3.make_game()
        surf = pygame.Surface((1280, 720))
        g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=6)
        g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=6)
        return surf
    return _with_patches([(H.HUD, "_draw_level_row", row)], run)


def frame_markers(variant):
    fn = marker_inside if variant == "A" else marker_outside

    def run():
        g = R3.make_game()
        surf = pygame.Surface((1280, 720))
        g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=None)
        return surf
    return _with_patches([(H.HUD, "_draw_biome_marker", fn)], run)


def _sheet(path_a_surf, path_b_surf, out):
    """Лист: вариант А и вариант Б — полные кадры 1280×720 один над другим, подписи — отдельной полосой."""
    W, Hh, band = 1280, 720, 40
    canvas = Image.new("RGB", (W, (band + Hh) * 2), (20, 20, 24))
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    labels = ["А) ВНУТРИ маркера: пройден — золотое кольцо + галочка; доступен — зелёное + стрелка; закрыт — тусклое + замок ÷8",
              "Б) СНАРУЖИ у края маркера: значки ÷8 на тёмной подложке r=13; замок ÷8 — на подложке r=22"]
    for k, (surf, lab) in enumerate(((path_a_surf, labels[0]), (path_b_surf, labels[1]))):
        y0 = k * (band + Hh)
        d.text((12, y0 + 8), lab, fill=(235, 235, 240), font=font)
        raw = pygame.image.tostring(surf, "RGB")
        canvas.paste(Image.frombytes("RGB", (W, Hh), raw), (0, y0 + band))
    canvas.save(out)


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    fe = frame_grave_enter_muted()
    pygame.image.save(fe, os.path.join(OUT, "menu_v3_var_a_enter_muted_grave.png"))
    fr = frame_hogg_row_neutral()
    pygame.image.save(fr, os.path.join(OUT, "menu_v3_var_b_row_neutral_hogg.png"))
    fa = frame_markers("A")
    fb = frame_markers("B")
    _sheet(fa, fb, os.path.join(OUT, "menu_v3_badges_AB.png"))
    print("saved variants to", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
