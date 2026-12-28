"""Ход 28: инфраструктура масок препятствий (obstacles.py) — формат, масштаб, углы, отладочная отрисовка.
Данные (черновые маски) проверяются формой и значениями; логику препятствий модуль не меняет.
Запуск: python tests/test_obstacles.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import obstacles as OB  # noqa: E402
import fields as F  # noqa: E402
import fields  # noqa: E402
from levels import LEVELS  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))  # fields.* конвертирует поля в экранный формат


def test_cells_for_partial_and_exact():
    assert OB.cells_for(1024) == 16 and OB.cells_for(1536) == 24
    assert OB.cells_for(1254) == 20, "1254 = 19 полных клеток + неполная 38 px"


def test_downsample_full_max_and_partial_center():
    full = np.zeros((1254, 1254), dtype=np.uint8)
    full[5, 5] = 2                      # полная клетка (0,0): max → 2
    full[1235, 1235] = 1                # центр неполной клетки (19,19) → 1
    full[1230, 1230] = 2                # не центр — неполная клетка берёт только центр
    g = OB.downsample_full(full)
    assert g.shape == (20, 20)
    assert g[0, 0] == 2 and g[19, 19] == 1, "неполная клетка — по пикселю центра"
    assert g[18, 18] == 0


def test_binary_input_and_bad_values():
    b = np.zeros((128, 128), dtype=np.uint8)
    b[0:10, 0:10] = 255
    g = OB.downsample_full(b)
    assert g[0, 0] == 2 and set(np.unique(g).tolist()) <= {0, 2}
    bad = np.full((64, 64), 7, dtype=np.uint8)
    try:
        OB.downsample_full(bad)
    except ValueError:
        pass
    else:
        raise AssertionError("значения вне 0/1/2 и 0/255 должны отвергаться")


def test_arena_grid_scale_k():
    src = np.array([[0, 1], [2, 0]], dtype=np.uint8)
    g1 = OB.arena_grid(src, 1, 128, 128)
    assert g1.shape == (2, 2) and g1[1, 0] == 2 and g1[0, 1] == 1
    g2 = OB.arena_grid(src, 2, 256, 256)  # ×2: каждая клетка поля — 2×2 клетки арены
    assert g2.shape == (4, 4)
    assert g2[0, 0] == 0 and g2[0, 2] == 1 and g2[2, 0] == 2 and g2[3, 3] == 0
    g3 = OB.arena_grid(src, 2, 384, 384)  # вне покрытия поля — 0
    assert g3[5, 5] == 0 and g3[0, 5] == 0


def test_corner_rule_zeroes_corners():
    g = np.full((6, 6), 2, dtype=np.uint8)
    z = OB.apply_corner_rule(g)
    assert z[0:2, 0:2].sum() == 0 and z[-2:, -2:].sum() == 0 and z[0:2, -2:].sum() == 0 and z[-2:, 0:2].sum() == 0
    assert z[2, 2] == 2 and z[3, 3] == 2


def test_draft_masks_match_fields_and_rules():
    import glob
    paths = sorted(glob.glob(os.path.join(OB.MASK_DIR, "*.json")))
    assert len(paths) == 9, "черновые маски на 8 полей первой поставки + зеркало hogg_02 (L9)"
    for path in paths:
        fid = os.path.splitext(os.path.basename(path))[0]
        doc = OB.load_mask(fid)
        assert doc is not None and doc["status"] == "draft"
        w, h = doc["src_px"]
        assert doc["grid"].shape == (OB.cells_for(h), OB.cells_for(w)), fid
        assert set(np.unique(doc["grid"]).tolist()) <= {0, 1, 2}, fid
        assert OB.apply_corner_rule(doc["grid"]).tobytes() == doc["grid"].tobytes(), f"{fid}: углы не обнулены"


def test_mirror_level_pixels_and_mask():
    assert F.LEVEL_MIRROR == frozenset({9}), "решение автора ход 28: зеркало hogg_02 на L9"
    need = 2508  # hogg_02 ×2 — покрытие без клэмпа
    o, _ = F.field_surface("hogg_02", need, need)
    m, _ = F.field_surface("hogg_02", need, need, mirror=True)
    # зеркало пикселями, затем ×2: совпадение патчей с отражённым оригиналом со сдвигом 1 px (полпикселя поля)
    A = pygame.surfarray.array3d(m).astype(int)
    B = pygame.surfarray.array3d(o).astype(int)
    for x0, y0 in ((1, 0), (100, 900), (1200, 300), (2000, 1400), (800, 600)):
        pa = A[x0:x0 + 40, y0:y0 + 40]
        xs = need - 1 - (x0 + 39) + 1
        pb = B[xs:xs + 40, y0:y0 + 40][::-1]
        assert float(np.abs(pa - pb).mean()) <= 1.0, f"зеркало не совпадает в патче ({x0},{y0})"
    assert OB.load_mask("hogg_02_mirror") is not None, "нет зеркальной маски hogg_02_mirror"
    g9 = OB.grid_for_level(9, 2100, 1500)
    g8 = OB.grid_for_level(8, 2100, 1450)
    assert g9 is not None and g8 is not None and g9.shape == (OB.cells_for(1500), OB.cells_for(2100))
    assert not F.is_mirrored(8) and not F.is_mirrored(10)


def test_grid_for_every_level_covers_arena():
    for lvl in LEVELS:
        g = OB.grid_for_level(lvl.level_num, lvl.arena_w, lvl.arena_h)
        assert g is not None, f"уровень {lvl.level_num}: нет маски поля"
        assert g.shape == (OB.cells_for(lvl.arena_h), OB.cells_for(lvl.arena_w)), lvl.level_num


def test_debug_default_none_and_modes():
    assert OB.OBSTACLE_DEBUG == "none", "по умолчанию отладка выключена — игра не меняется"
    surf = pygame.Surface((256, 256))
    surf.fill((50, 50, 50))
    before = pygame.image.tobytes(surf, "RGB")
    grid = np.array([[2, 0], [0, 1]], dtype=np.uint8)
    OB.draw_debug(surf, grid, "none")
    assert pygame.image.tobytes(surf, "RGB") == before, "none не рисует"
    OB.draw_debug(surf, grid, "frames")
    assert pygame.image.tobytes(surf, "RGB") != before, "frames рисует контуры"
    surf2 = pygame.Surface((256, 256))
    surf2.fill((50, 50, 50))
    OB.draw_debug(surf2, grid, "tint")
    assert pygame.image.tobytes(surf2, "RGB") != before, "tint заливает клетки"
    try:
        OB.draw_debug(surf, grid, "bogus")
    except ValueError:
        pass
    else:
        raise AssertionError("неизвестный режим — ошибка")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    fails = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not fails else 'FAILED'}: test_obstacles {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
