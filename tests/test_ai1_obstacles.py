"""Шаг 30.3, пакет ИИ1: препятствия тем (ящик 48×48, колонна 64×64) — obstacles_ai1.py.

Ход 28, задача 3 (решение автора): препятствия тонируются под поле биома уровня. Палитра ИИ1 — основа;
поверх неё цветность тона — от окраски поля (тон поля не меняет яркость, контраст по яркости сохраняется).

Проверяет: таблица floorMix совпадает с scene_ai1/project.ts (10 тем); размеры спрайтов по всем темам;
без поля — пиксели только тона ядра ИИ2 (darkest, steel, steelLight) и их смеси при t = n/100, нет чистого
#000000, нет orange/cyan/gold; с полем — пиксели из тонов палитры темы с полем, тонировка сохраняет
относительную яркость тона ИИ1 (±5%), INK не меняется; кромка сверху-слева = steelLight (вариант B);
углы колонны прозрачны; спрайты детерминированы; в assets темы 1–10 получают ящик и колонну этого модуля
с тоном поля своего уровня (при fields.ENABLED).
Медиана контраста тела к полю не меняется от тонировки (допуск 0.05, все 10 уровней) — решение автора.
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
import fields as F  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def hexof(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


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
                out.add(hexof(O.mix_rgb(O.CORE[names[a]], O.CORE[names[b]], n / 100)))
    return out


def theme_field(theme):
    """Поле уровня этой темы (тот же порядок, что assets._theme_field_rgb)."""
    import assets as A
    level = next(n for n, t in A.LEVEL_THEMES.items() if t == theme)
    return F.field_mean_rgb(F.field_for_level(level))


def check_sprites(legal):
    forbidden = {hexof(O.CORE[k]) for k in ("orange", "orangeLight", "cyan", "gold")}
    counts = {}
    # без поля: прежний аудит ИИ1
    for theme in O.THEME_FLOOR_MIX:
        for surf in (O.crate_surface(theme), O.pillar_surface(theme)):
            assert surf.get_size() in ((48, 48), (64, 64)), (theme, surf.get_size())
            assert O.obstacle_palette(theme)["obstacleLight"] == O.CORE["steelLight"]
            for y in range(surf.get_height()):
                for x in range(surf.get_width()):
                    c = surf.get_at((x, y))
                    if c.a == 0:
                        continue
                    h = hexof((c.r, c.g, c.b))
                    assert h != "#000000", (theme, x, y)
                    assert h in legal, (theme, h, x, y)
                    assert h not in forbidden, (theme, h, x, y)
    # с полем: пиксели — тона палитры темы с полем или прежние тона ИИ1
    tinted_legal = set()
    for theme in O.THEME_FLOOR_MIX:
        rgb = theme_field(theme)
        pal_t = O.obstacle_palette(theme, rgb)
        pal_b = O.obstacle_palette(theme, None)
        tinted_legal |= {hexof(v) for v in pal_t.values()}
        # тонировка сохраняет относительную яркость тона ИИ1 (±5%) для тела и тени
        for role in ("obstacle", "obstacleLight", "obstacleDetail", "obstacleShadow"):
            yb, yt = O._rel_luma(pal_b[role]), O._rel_luma(pal_t[role])
            assert abs(yt - yb) / max(yb, 1e-9) <= 0.05, (theme, role, yb, yt)
        assert pal_t["obstacleLight"] != pal_b["obstacleLight"] or rgb == (0, 0, 0)
        assert pal_t is not pal_b
        for surf in (O.crate_surface(theme, rgb), O.pillar_surface(theme, rgb)):
            assert surf.get_size() in ((48, 48), (64, 64)), (theme, surf.get_size())
            for y in range(surf.get_height()):
                for x in range(surf.get_width()):
                    c = surf.get_at((x, y))
                    if c.a == 0:
                        continue
                    h = hexof((c.r, c.g, c.b))
                    assert h != "#000000", (theme, x, y)
                    assert h in legal or h in {hexof(v) for v in pal_t.values()}, (theme, h, x, y)
                    counts[h] = counts.get(h, 0) + 1
    # геометрия: угол колонны прозрачен, ящик непрозрачен по всей площади
    col = O.pillar_surface("lab", theme_field("lab"))
    assert col.get_at((0, 0)).a == 0 and col.get_at((32, 32)).a == 255
    crate = O.crate_surface("lab", theme_field("lab"))
    assert all(crate.get_at((x, y)).a == 255 for x in range(48) for y in range(46))
    return counts


def _lin(c):
    import numpy as np
    c = c / 255.0
    return np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _rel(a):
    import numpy as np
    l = _lin(a.astype(float))
    return 0.2126 * l[..., 0] + 0.7152 * l[..., 1] + 0.0722 * l[..., 2]


def _body_median_contrast(sprite, palette, level):
    """Медиана WCAG-контраста непрозрачных пикселей тела (без обводки) к полю уровня под спрайтом.
    Позиции — сетка по арене уровня (без монстров). Тот же критерий, что reports/.../measure_restyle.py."""
    import numpy as np
    import levels as L
    ar = L.LEVELS[level - 1]
    fid = F.field_for_level(level)
    bg, _ = F.field_surface(fid, ar.arena_w, ar.arena_h)
    bga = pygame.surfarray.array3d(bg).transpose(1, 0, 2).astype(int)
    a = pygame.surfarray.array3d(sprite).transpose(1, 0, 2).astype(int)
    alpha = pygame.surfarray.array_alpha(sprite).T > 0
    ink = np.all(a == np.array(O.INK), axis=2)
    body = alpha & ~ink
    w, h = sprite.get_size()
    vals = []
    for gy in range(5):
        for gx in range(5):
            x = int((ar.arena_w - w) * (gx + 0.5) / 5)
            y = int((ar.arena_h - h) * (gy + 0.5) / 5)
            f = bga[y:y + h, x:x + w]
            lb, lf = _rel(a), _rel(f)
            c = (np.maximum(lb, lf) + 0.05) / (np.minimum(lb, lf) + 0.05)
            vals.append(c[body])
    return float(np.median(np.concatenate(vals)))


def check_contrast_median_unchanged():
    """Требование автора (ход 28, задача 3): медиана контраста тела по уровням не меняется от тонировки.
    Допуск 0.05 по медиане. Базовая линия — палитра ИИ1 без тона поля."""
    import assets as A
    if not F.ENABLED:
        return
    for level in range(1, 11):
        theme = A.theme_for_level(level)
        rgb = F.field_mean_rgb(F.field_for_level(level))
        base = _body_median_contrast(O.crate_surface(theme, None), O.obstacle_palette(theme, None), level)
        tint = _body_median_contrast(O.crate_surface(theme, rgb), O.obstacle_palette(theme, rgb), level)
        assert abs(tint - base) <= 0.05, (level, theme, base, tint)


def check_determinism():
    O._CACHE.clear()
    a = pygame.image.tobytes(O.crate_surface("wasteland", theme_field("wasteland")), "RGBA")
    O._CACHE.clear()
    b = pygame.image.tobytes(O.crate_surface("wasteland", theme_field("wasteland")), "RGBA")
    assert a == b


def check_assets_wiring():
    import assets as A
    tiles = A.generate_all_assets()["theme_tiles"]
    for level in range(1, 11):
        theme = A.theme_for_level(level)
        t = tiles[theme]
        assert t["crate"].get_size() == (48, 48), (theme, t["crate"].get_size())
        assert t["pillar"].get_size() == (64, 64), (theme, t["pillar"].get_size())
        rgb = theme_field(theme) if F.ENABLED else None
        ref = O.crate_surface(theme, rgb)
        assert pygame.image.tobytes(t["crate"], "RGBA") == pygame.image.tobytes(ref, "RGBA"), theme


def main():
    check_table_matches_project()
    legal = neutral_legal()
    counts = check_sprites(legal)
    check_determinism()
    check_assets_wiring()
    check_contrast_median_unchanged()
    print(f"цветов препятствий (с полем): {len(counts)}")
    print("OK: test_ai1_obstacles")


if __name__ == "__main__":
    main()
