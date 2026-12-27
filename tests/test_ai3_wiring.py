"""ИИ3 (ход 18e): подключение ролей e3_* автора — ключи словаря спрайтов, размеры, кадры, привязка боссов, тень движка."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import ai3_monsters as E3  # noqa: E402
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402


def _sprites():
    return A.generate_all_assets()["monsters"]


def test_supply_files_present_and_match_author_copy() -> None:
    """Файлы игры — побайтно та же поставка, что приняла приёмка (supply_h18d)."""
    import hashlib
    for role in E3.E3_ROWS:
        a = os.path.join(ROOT, "ai3_supply", f"{role}.png")
        b = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "supply_h18d", f"{role}.png")
        assert os.path.exists(a), role
        assert hashlib.sha256(open(a, "rb").read()).hexdigest() == hashlib.sha256(open(b, "rb").read()).hexdigest(), role


def test_regular_types_use_e3_walk_frames() -> None:
    d = _sprites()
    for mtype, size in E3.REGULAR_ROLE.items():
        if mtype in E3.STATE_TYPES:
            continue
        entry = d[mtype]
        assert set(entry) == {"right", "left", "up", "down"}, mtype
        for direction, frames in entry.items():
            assert len(frames) == 4, (mtype, direction)
            assert frames[0].get_size() == (MO.MONSTER_SIZES[mtype] + 32,) * 2, (mtype, direction)


def test_state_types_keys_and_mirror() -> None:
    d = _sprites()
    for mtype, states in E3.STATE_MAP.items():
        for game_state in states:
            key = f"{mtype}_{game_state}"
            assert d[key] and d[key + "_l"], key
            assert len(d[key]) >= 1 and d[key][0].get_size() == (52, 52), key


def test_boss_roles_and_phases() -> None:
    d = _sprites()
    for level, role in E3.BOSS_E3_BY_LEVEL.items():
        assert MO.BOSS_PROFILES[level].role == role, level
        for key in (f"boss_{role}", f"boss_{role}_p2"):
            assert set(d[key]) == {"right", "left", "up", "down"}, key
            assert len(d[key]["right"]) == 4 and d[key]["right"][0].get_size() == (128, 128), key
    # уровни вне поставки остаются на ролях ai2
    assert MO.BOSS_PROFILES[5].role == "striker" and MO.BOSS_PROFILES[10].role == "final"


def test_no_pixels_altered_in_frames() -> None:
    """Кадры в игре — пиксель в пиксель с листом поставки (контур и палитра не перерисовываются)."""
    body = E3.load_body("e3_zombie")
    sheet = pygame.image.load(os.path.join(ROOT, "ai3_supply", "e3_zombie.png"))
    walk = body["walk"]
    for i, fr in enumerate(walk):
        for y in range(52):
            for x in range(52):
                assert fr.get_at((x, y)) == sheet.get_at((x + 52 * i, y + 52 * 1)), (i, x, y)


def test_engine_shadow_covers_external_types() -> None:
    """Тень движка — для всех типов с внешними спрайтами (включая боссов); каждый тип игры с кадрами — в наборе."""
    for mtype in E3.REGULAR_ROLE:
        assert mtype in MO.ENGINE_SHADOW_TYPES, mtype
    assert "boss" in MO.ENGINE_SHADOW_TYPES


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    ok = 0
    for t in tests:
        t()
        ok += 1
        print("ok ", t.__name__)
    print(f"итого: {ok}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
