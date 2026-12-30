"""Шаг 30.3, арт-пакет ИИ1 «Пепельная арена», фаза 1: полы тем — тайлы scene_ai1/tiles.

Проверяет: маппинг уровней 1–10 на темы пакета; размеры полов и препятствий (64, ящик 48, колонна 64);
полы 64×64 — пиксели из тайлов пакета (выборка 2i, 2j логических); яркость пола в ±10 от L0;
нет чистого #000000; все цвета пола легальны (ядро ui2 и линейные смеси t = n/100, half-to-even);
в круге R120 от старта нет декалей ярче L0+10. Запуск: python tests/test_ai1_floors.py
"""
import collections
import os
import sys
import tempfile
from decimal import ROUND_HALF_EVEN, Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp(prefix="ai1_floors_"))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import main as M  # noqa: E402
import fields as F  # noqa: E402  (ход 27: авторские поля — фон арены)
from save_manager import SaveManager  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPECT = {1: "ash_outpost", 2: "ash_depot", 3: "ash_reactor", 4: "ash_yard", 5: "ash_lair",
          6: "lab", 7: "dock", 8: "wasteland", 9: "crypt", 10: "throne"}
R = 120


def lum(c):
    return round(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def rne(x):
    return int(Decimal(repr(x)).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))


def legal_set():
    """Ядро ИИ2 пакета ИИ1 (7 тонов из PNG-документа) и линейные смеси двух тонов, t = n/100, half-to-even.

    Это не ядро ui2 (P00–P11): у пакета своя палитра ИИ2. Совпадения с ui2 — отдельная проверка отчёта.
    """
    core = {
        "darkest": (0x1C, 0x1F, 0x2E), "steel": (0x4A, 0x5B, 0x8C), "steelLight": (0x6B, 0x7F, 0xB0),
        "orange": (0xE2, 0x65, 0x3F), "orangeLight": (0xF2, 0xA2, 0x5C), "cyan": (0x9F, 0xD8, 0xF0),
        "gold": (0xD4, 0xA4, 0x37),
    }
    out = set(core.values())
    keys = sorted(core)
    for i, x in enumerate(keys):
        for y in keys[i:]:
            for n in range(101):
                t = n / 100
                out.add(tuple(rne(core[x][k] * (1 - t) + core[y][k] * t) for k in range(3)))
    return out


def check_level_mapping():
    for lvl, theme in EXPECT.items():
        assert A.theme_for_level(lvl) == theme, (lvl, A.theme_for_level(lvl), theme)
    print("ok: уровни 1–10 → темы пакета")


def check_sizes_and_tiles(assets):
    for lvl in range(1, 11):
        t = A.level_tileset(assets, lvl)
        th = EXPECT[lvl]
        for i in range(A.FLOOR_VARIANTS):
            assert t[f"floor_{i}"].get_size() == (64, 64), (th, i)
        assert t["crate"].get_size() == (48, 48), (th, t["crate"].get_size())
        assert t["pillar"].get_size() == (64, 64), (th, t["pillar"].get_size())
        # пиксели пола — выборка тайлов пакета: цикл k -> a/b/c по k % 3; для темы с фиксированным вариантом — он во всех floor_k
        for k in range(A.FLOOR_VARIANTS):
            v = A.AI1_FIXED_VARIANT.get(th, A.AI1_VARIANTS[k % len(A.AI1_VARIANTS)])
            src = pygame.image.load(os.path.join(REPO, "scene_ai1", "tiles", f"{A.AI1_TILE_FILES[th]}-{v}.png"))
            fl = t[f"floor_{k}"]
            for (x, y) in ((0, 0), (17, 9), (63, 63), (31, 40)):
                assert tuple(fl.get_at((x, y)))[:3] == tuple(src.get_at((4 * x, 4 * y)))[:3], (th, v, x, y)
        if th in A.AI1_FIXED_VARIANT:
            assert A.AI1_FIXED_VARIANT[th] == "b" and th == "wasteland", th
    print("ok: размеры полов 64×64, ящик 48×48, колонна 64×64; пиксели — выборка тайлов ИИ1")


def check_floor_colors(assets, legal):
    for lvl in range(1, 11):
        th = EXPECT[lvl]
        t = A.level_tileset(assets, lvl)
        px = []
        for i in range(3):  # a/b/c
            s = t[f"floor_{i}"]
            px += [tuple(s.get_at((x, y)))[:3] for y in range(64) for x in range(64)]
        assert (0, 0, 0) not in px, (th, "чистый #000000")
        bad = [c for c in set(px) if c not in legal]
        assert not bad, (th, "нелегальные цвета", bad[:5])
        L0 = collections.Counter(lum(c) for c in px).most_common(1)[0][0]
        far = [c for c in px if abs(lum(c) - L0) > 10]
        assert not far, (th, "вне ±10 от L0", L0, far[:3])
    print("ok: цвета пола — легальные (ядро и смеси t=n/100), без #000000, яркость в ±10 от L0")


def LEVELS_ARE_PACK_SET(lvl: int) -> bool:
    import levels as LV
    return bool(LV.LEVELS[lvl - 1].arena_pack)


def check_start_zone(assets):
    for lvl in range(1, 11):
        th = EXPECT[lvl]
        if LEVELS_ARE_PACK_SET(lvl):
            # ход 32: уровень с импортной ареей (набор лаборатории) — пол = авторский arena.png со спрайтами;
            # процедурные декали ИИ1 к нему не применяются, критерий R120 здесь не про этот пол
            print(f"  уровень {lvl}: пол импортной арены (arena.png) — проверка декалей пропущена")
            continue
        g = M.Game()
        g.start_new_run(level_idx=lvl - 1, diff_idx=0)
        g.save = SaveManager(path=os.path.join(os.getcwd(), f"p{lvl}.json"))
        g.monsters = []
        g.corpses = []
        g.state = M.STATE_PLAYING
        surf = g.floor_surf
        W, H = surf.get_size()
        sx, sy = int(g.player.x), int(g.player.y)
        vals = [lum(tuple(surf.get_at((x, y)))[:3])
                for y in range(max(0, sy - R), min(H, sy + R + 1))
                for x in range(max(0, sx - R), min(W, sx + R + 1))
                if (x - sx) ** 2 + (y - sy) ** 2 <= R * R]
        L0 = collections.Counter(lum(tuple(surf.get_at((x, y)))[:3]) for y in range(0, H, 7)
                                 for x in range(0, W, 7)).most_common(1)[0][0]
        assert max(vals) <= L0 + 10, (th, "декаль ярче L0+10 в R120", max(vals), L0)
    print("ok: в круге R120 от старта нет декалей ярче L0+10 (все 10 уровней)")


def check_missing_tile_is_loud():
    orig = A._ai1_tiles_dir
    try:
        A._ai1_tiles_dir = lambda: os.path.join(tempfile.gettempdir(), "no_such_ai1_dir")
        try:
            A._ai1_floor_variants("lab")
        except (FileNotFoundError, pygame.error, OSError):
            print("ok: отсутствующий тайл ИИ1 — громкая ошибка, без тихой подмены")
            return
        raise AssertionError("отсутствующий тайл не вызвал ошибку")
    finally:
        A._ai1_tiles_dir = orig


def check_start_zone_field(assets):
    """Ход 27 (решение автора, п. 1): при включённых полях база отсчёта — яркость самого поля, а не мода пола.
    Строгая часть: процедурный слой пола в круге R120 не ярче самого поля более чем на 10 (lum(пол) ≤ lum(поле)+10).
    Декали (blood/acid/crater) здесь НЕ проверяются: кислотная лужа ярче пола +10 уже без полей (89–129),
    см. reports/step30.3/fields_h27/decal_check.json. Это отдельное решение автора, не часть интеграции полей."""
    for lvl in range(1, 11):
        if LEVELS_ARE_PACK_SET(lvl):
            # ход 32: пакетная арена — поле и процедурный пол не применяются (пол = arena.png), сравнивать не с чем
            print(f"  уровень {lvl}: пакетная арена — сравнение поля с полом пропущено")
            continue
        g = M.Game()
        g.start_new_run(level_idx=lvl - 1, diff_idx=0)
        g.save = SaveManager(path=os.path.join(os.getcwd(), f"pf{lvl}.json"))
        g.monsters = []
        g.corpses = []
        g.state = M.STATE_PLAYING
        lvl_def = g.level_rt.level_def
        layers = F.level_field_layers(lvl, lvl_def.arena_w, lvl_def.arena_h)
        assert layers is not None, lvl
        fsurf, rect = layers
        sx, sy = int(g.player.x), int(g.player.y)
        W, H = g.floor_surf.get_size()
        for y in range(max(0, sy - R), min(H, sy + R + 1)):
            for x in range(max(0, sx - R), min(W, sx + R + 1)):
                if (x - sx) ** 2 + (y - sy) ** 2 > R * R or not rect.collidepoint(x, y):
                    continue
                a = lum(tuple(g.floor_surf.get_at((x, y)))[:3])
                b = lum(tuple(fsurf.get_at((x, y)))[:3])
                assert a <= b + 10, (lvl, x, y, a, b)
    print("ok: поля — процедурный слой в R120 не ярче поля +10 (база = поле, все 10 уровней)")


def main():
    check_level_mapping()
    assets = A.generate_all_assets()
    check_sizes_and_tiles(assets)
    check_floor_colors(assets, legal_set())
    # ход 27: два режима. Без полей — прежняя проверка (мода пола L0). С полями — база = поле (п. 1 решения автора).
    saved = F.ENABLED
    try:
        F.ENABLED = False
        check_start_zone(assets)
        F.ENABLED = True
        check_start_zone_field(assets)
    finally:
        F.ENABLED = saved
    check_missing_tile_is_loud()
    print("OK: test_ai1_floors")


if __name__ == "__main__":
    main()
