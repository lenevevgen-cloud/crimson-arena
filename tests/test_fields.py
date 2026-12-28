"""Ход 27, часть 2: раскладка полей по биомам и правило масштаба (кратный ×1/×2, без растяжения)."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import fields as F  # noqa: E402
from levels import LEVELS  # noqa: E402


def test_every_level_has_field_and_files_exist() -> None:
    assert sorted(F.LEVEL_FIELD) == list(range(1, len(LEVELS) + 1))
    for fid in F.LEVEL_FIELD.values():
        assert fid in F.FIELD_FILES
        assert os.path.exists(os.path.join(F.FIELD_DIR, F.FIELD_FILES[fid])), fid


def test_biome_grouping_matches_map_order() -> None:
    assert F.biome_levels("grave") == [1, 2]
    assert F.biome_levels("swamp") == [3, 4]
    assert F.biome_levels("lab") == [5, 6]
    assert F.biome_levels("hogg") == [7, 8, 9, 10]
    assert F.LEVEL_FIELD[9] == F.LEVEL_FIELD[7]  # повтор hogg_01 по решению автора
    assert F.LEVEL_FIELD[10] == "hogg_02"        # финал — «Чужая плоть»


def test_scale_is_integer_only() -> None:
    assert F.field_scale(1536, 1536, 1400, 1000) == (1, True)
    assert F.field_scale(1024, 1024, 1600, 1150) == (2, True)
    assert F.field_scale(1024, 1024, 2100, 1500) == (2, False)  # ×2 не покрывает: дальше — кламп, не растяжение


def test_clamp_repeats_edge_column_not_stretch() -> None:
    # L9: hogg_01 ×2 = 2048 < 2100 → столбцы 2048..2099 = столбец 2047 (кламп), левая часть = масштабированное поле
    surf, _ = F.field_surface("hogg_01", 2100, 1500)
    assert surf.get_size() == (2100, 1500)
    ref = surf.get_at((2047, 700))[:3]
    for x in (2048, 2070, 2099):
        assert tuple(surf.get_at((x, 700)))[:3] == tuple(ref), x


def test_coverage_matches_arenas() -> None:
    for n, lvl in enumerate(LEVELS, start=1):
        k, cw, ch = F.covered_size(F.LEVEL_FIELD[n], lvl.arena_w, lvl.arena_h)
        assert k in (1, 2)
        # после клампа (ход 27, п. 3) покрыта вся арена, включая L9 (hogg_01: 2048 → кламп до 2100)
        assert (cw, ch) == (lvl.arena_w, lvl.arena_h), n


def test_layers_have_arena_rect() -> None:
    lvl = LEVELS[0]
    surf, rect = F.level_field_layers(1, lvl.arena_w, lvl.arena_h)
    assert rect.size == (lvl.arena_w, lvl.arena_h)
    assert surf.get_size() == (lvl.arena_w, lvl.arena_h)


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
