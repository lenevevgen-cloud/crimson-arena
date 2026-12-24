"""Шаг 30.3, пакет ИИ1: препятствия тем (ящик 48×48, колонна 64×64) — obstacles_ai1.py.

Проверяет: таблица floorMix совпадает с scene_ai1/project.ts (10 тем); размеры спрайтов по всем темам;
все непрозрачные пиксели — тона ядра ИИ2 (darkest, steel, steelLight) и их смеси при t = n/100;
нет чистого #000000, нет orange/cyan/gold; кромка сверху-слева = steelLight (вариант B);
углы колонны прозрачны; спрайты детерминированы; в assets темы 1–10 получают ящик и колонну этого модуля.
Запуск: python tests/test_ai1_obstacles.py
"""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp(prefix="ai1_obstacles_"))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import obstacles_ai1 as O  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check_table_matches_project():
    src = open(os.path.join(REPO, "scene_ai1", "project.ts"), encoding="utf-8").read()
    pat = re.compile(r"id: '(\w+)', level: \d+.*?floorMix: \{ a: '(\w+)', b: '(\w+)', t: ([\d.]+) \}", re.S)
    found = {m[0]: (m[1], m[2], float(m[3])) for m in pat.findall(src)}
    assert found == O.THEME_FLOOR_MIX, (found, O.THEME_FLOOR_MIX)
    assert len(O.THEME_FLOOR_MIX) == 10


def neutral_legal():
    out = set()
    names = O.NEUTRAL
    for a in range(len(names)):
        for b in range(a, len(names)):
            for n in range(101):
                out.add("#" + "".join(f"{v:02x}" for v in O.mix_rgb(O.CORE[names[a]], O.CORE[names[b]], n / 100)))
    return out


def check_sprites(legal):
    forbidden = {"#" + "".join(f"{v:02x}" for v in O.CORE[k]) for k in ("orange", "orangeLight", "cyan", "gold")}
    counts = {}
    for theme in O.THEME_FLOOR_MIX:
        crate = O.crate_surface(theme)
        column = O.pillar_surface(theme)
        assert crate.get_size() == (48, 48), (theme, crate.get_size())
        assert column.get_size() == (64, 64), (theme, column.get_size())
        assert O.obstacle_palette(theme)["obstacleLight"] == O.CORE["steelLight"]
        for surf in (crate, column):
            for y in range(surf.get_height()):
                for x in range(surf.get_width()):
                    c = surf.get_at((x, y))
                    if c.a == 0:
                        continue
                    h = "#%02x%02x%02x" % (c.r, c.g, c.b)
                    assert h != "#000000", (theme, x, y)
                    assert h in legal, (theme, h, x, y)
                    assert h not in forbidden, (theme, h, x, y)
                    counts[h] = counts.get(h, 0) + 1
    # колонна: угол прозрачен (восьмиугольник), ящик — непрозрачный по всей площади
    col = O.pillar_surface("lab")
    assert col.get_at((0, 0)).a == 0 and col.get_at((32, 32)).a == 255
    crate = O.crate_surface("lab")
    assert all(crate.get_at((x, y)).a == 255 for x in range(48) for y in range(46))
    return counts


def check_determinism():
    O._CACHE.clear()
    a = pygame.image.tobytes(O.crate_surface("wasteland"), "RGBA")
    O._CACHE.clear()
    b = pygame.image.tobytes(O.crate_surface("wasteland"), "RGBA")
    assert a == b


def check_assets_wiring():
    import assets as A
    tiles = A.generate_all_assets()["theme_tiles"]
    for level in range(1, 11):
        theme = A.theme_for_level(level)
        t = tiles[theme]
        assert t["crate"].get_size() == (48, 48), (theme, t["crate"].get_size())
        assert t["pillar"].get_size() == (64, 64), (theme, t["pillar"].get_size())
        ref = O.crate_surface(theme)
        assert pygame.image.tobytes(t["crate"], "RGBA") == pygame.image.tobytes(ref, "RGBA"), theme


def main():
    check_table_matches_project()
    legal = neutral_legal()
    counts = check_sprites(legal)
    check_determinism()
    check_assets_wiring()
    print(f"цветов препятствий: {len(counts)}")
    print("OK: test_ai1_obstacles")


if __name__ == "__main__":
    main()
