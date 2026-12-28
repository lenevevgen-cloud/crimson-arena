"""Ход 27, часть 3 — МАКЕТ меню выбора с картой мира и узлами (не встроен в игру).

Почему макет, а не игра: текущая сетка 5×2 карточек (226×230) закрывает почти весь экран, карта под ней не видна.
Раскладка (карта слева / панель справа / карточки в список) — решение автора, до него меню не меняется.

Карта: world_art/map_world.png (1254², ×1 без растяжения), вырез 1254×720 по вертикали, поля 13 px слева/справа.
Узлы: координаты в КОДЕ (NODE_MAP_XY, в системе координат map_world.png), группировка по биомам.
Значки: из авторских листов по bbox компонент; уменьшение — только ÷4 (целый делитель, box-фильтр), без некратного.
  unlocked-пройден — галочка (sprite-badges1), доступен — стрелка (sprite-badges1), закрыт — замок (badge_locked.png).
Запуск из корня: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/mock_menu.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
from save_manager import SaveManager  # noqa: E402
import main as M  # noqa: E402
import fields as F  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "fields_h27", "previews")
MAP_Y0 = 250                 # вертикальный вырез карты (720 строк из 1254)
MAP_X0 = 13                  # поля слева/справа (1280 − 1254) / 2
# узлы: центр узла в координатах map_world.png; группы — по биомам (L1–L2 кладбище, L3–L4 топь, L5–L6 алхимики, L7–L10 плоть)
NODE_MAP_XY = {
    1: (250, 380), 2: (470, 300),
    3: (880, 300), 4: (1080, 400),
    5: (240, 740), 6: (460, 860),
    7: (930, 640), 8: (1000, 760), 9: (700, 900), 10: (1080, 900),
}
# макетный статус: 1–3 пройдены, 4 доступен, 5–10 закрыты
STATUS = {n: ("done" if n <= 3 else "open" if n == 4 else "locked") for n in NODE_MAP_XY}
# bbox компонент из авторских листов (проверено в inventory): галочка, стрелка — sprite-badges1; замок — badge_locked (малый)
BADGE_BOX = {
    "done": ("sprite-badges1.png", (66, 220, 141, 129)),
    "open": ("sprite-badges1.png", (815, 212, 152, 142)),
    "locked": ("badge_locked.png", (121, 109, 268, 331)),
}
BIOME_LABELS = [  # подписи — из example_map1 (авторские названия биомов)
    ("Мёртвые земли", (60, 90)), ("Гниющая топь", (830, 90)),
    ("Квартал алхимиков", (60, 610)), ("Чужая плоть", (820, 600)),
]


def _badge(name: str, box, div: int = 4) -> pygame.Surface:
    path = os.path.join(ROOT, "world_art", name)
    im = Image.open(path).convert("RGBA")
    x, y, w, h = box
    crop = im.crop((x, y, x + w, y + h))
    small = crop.resize((w // div, h // div), Image.BOX)  # целый делитель 4
    return pygame.image.frombuffer(small.tobytes(), small.size, "RGBA").copy()


def draw_map_mock(font_small, font_num) -> pygame.Surface:
    base = Image.open(os.path.join(ROOT, "world_art", "map_world.png")).convert("RGB")
    strip = base.crop((0, MAP_Y0, base.width, MAP_Y0 + 720))
    canvas = pygame.Surface((1280, 720))
    canvas.fill((8, 8, 10))
    surf = pygame.image.frombuffer(strip.tobytes(), strip.size, "RGB").copy()
    canvas.blit(surf, (MAP_X0, 0))
    dim = pygame.Surface((1280, 720), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 115))
    canvas.blit(dim, (0, 0))
    # затемнение центра под панелью
    plate = pygame.Surface((520, 300), pygame.SRCALPHA)
    pygame.draw.rect(plate, (12, 14, 22, 215), plate.get_rect(), border_radius=14)
    pygame.draw.rect(plate, (200, 170, 90), plate.get_rect(), 2, border_radius=14)
    canvas.blit(plate, (380, 210))
    ph = font_small.render("ПАНЕЛЬ УРОВНЯ (макет)", True, (220, 200, 140))
    canvas.blit(ph, (640 - ph.get_width() // 2, 224))
    # подписи биомов
    for label, (x, y) in BIOME_LABELS:
        t = font_small.render(label, True, (235, 225, 200))
        bg = pygame.Surface((t.get_width() + 16, t.get_height() + 8), pygame.SRCALPHA)
        bg.fill((10, 10, 14, 200))
        canvas.blit(bg, (x, y))
        canvas.blit(t, (x + 8, y + 4))
    # узлы
    for n, (mx, my) in NODE_MAP_XY.items():
        sx, sy = mx + MAP_X0, my - MAP_Y0
        pygame.draw.circle(canvas, (14, 16, 24), (sx, sy), 27)
        ring = (235, 190, 80) if STATUS[n] != "locked" else (90, 96, 110)
        pygame.draw.circle(canvas, ring, (sx, sy), 27, 3)
        num = font_num.render(str(n), True, (245, 238, 220) if STATUS[n] != "locked" else (120, 126, 140))
        canvas.blit(num, (sx - num.get_width() // 2, sy - num.get_height() // 2))
        name, box = BADGE_BOX[STATUS[n]]
        b = _badge(name, box)
        canvas.blit(b, (sx + 16, sy - 30))
    return canvas


def render_current_menu() -> pygame.Surface:
    """Текущий экран выбора уровня: hud.draw_level_select на чистой поверхности (без заставки загрузки из Game.__init__)."""
    g = M.Game()
    g.save = SaveManager(path="/tmp/fields_preview_progress.json")
    surf = pygame.Surface((1280, 720))
    g.hud.draw_level_select(surf, g.save, None, run_class="rifleman", focus=0)
    return surf


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    font_small = pygame.font.Font(None, 22)
    font_num = pygame.font.Font(None, 30)
    mock = draw_map_mock(font_small, font_num)
    pygame.image.save(mock, os.path.join(OUT, "menu_mock_v1.png"))
    pygame.image.save(render_current_menu(), os.path.join(OUT, "menu_current.png"))
    print("saved menu_mock_v1.png, menu_current.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
