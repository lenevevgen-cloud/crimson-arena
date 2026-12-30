"""W1.2, срез 1: роли ai_art2 в бою (ai2_monsters.py, assets._generate_monster_sprites).

- для каждого типа среза: ключи направлений, по 4 кадра, холст = размер процедурного спрайта;
- left — зеркало right; up и down — фронтальный кадр (правило A);
- кадры непустые (есть альфа), процедурные типы (zombie) не тронуты;
- прогон цикла кадров sprite_frame у живого Monster не падает.

Запуск: python tests/test_ai2_monsters.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import ai2_monsters as AI2  # noqa: E402
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402


def _sprites():
    return A.generate_all_assets()["monsters"]


def test_slice_types_have_full_direction_sets() -> None:
    d = _sprites()
    for mtype in AI2.SLICE:
        entry = d[mtype]
        assert set(entry) == {"right", "left", "down", "up"}, (mtype, set(entry))
        for direction, frames in entry.items():
            assert len(frames) == 4, (mtype, direction, len(frames))
            k = A.MONSTER_BODY_SCALE  # ход 33, п.9.2: обычные виды ×2 (холст тоже ×2)
            assert frames[0].get_size() == ((A.MONSTER_SIZES[mtype] + 32) * k, (A.MONSTER_SIZES[mtype] + 32) * k), mtype


def test_left_is_mirror_of_right_and_up_down_front() -> None:
    d = _sprites()
    for mtype in AI2.SLICE:
        right = d[mtype]["right"][0]
        left = d[mtype]["left"][0]
        assert pygame.image.tobytes(pygame.transform.flip(right, True, False), "RGBA") == pygame.image.tobytes(left, "RGBA"), mtype
        assert pygame.image.tobytes(d[mtype]["up"][0], "RGBA") == pygame.image.tobytes(right, "RGBA"), mtype
        assert pygame.image.tobytes(d[mtype]["down"][0], "RGBA") == pygame.image.tobytes(right, "RGBA"), mtype


def test_slice_frames_have_alpha_and_content() -> None:
    d = _sprites()
    for mtype in AI2.SLICE:
        for frame in d[mtype]["right"]:
            alpha = pygame.surfarray.pixels_alpha(frame)
            assert alpha.max() > 0, mtype
            assert (alpha > 0).sum() > 200, (mtype, int((alpha > 0).sum()))


def test_zombie_is_in_ai2_style_slice() -> None:
    """W1.2a: zombie — в срезе стиля ai_art2 (локальный генератор ai2_zombie.py), 4 кадра walk, без #000000."""
    d = _sprites()
    assert "zombie" in AI2.SLICE
    assert set(d["zombie"]) == {"down", "up", "left", "right"}
    import ai2_zombie as Z
    palette = {Z.INK, Z.MUD, Z.MOSS, Z.BONE, Z.RUST, AI2.OUTLINE}
    for state, frames in Z.generate_zombie(seed=AI2.SEED).items():
        for img in frames:
            assert img.get_size() == (Z.SIZE, Z.SIZE), state
            px = {tuple(img.get_at((x, y)))[:3] for x in range(Z.SIZE) for y in range(Z.SIZE) if img.get_at((x, y)).a}
            assert px <= palette, (state, sorted(px - palette))
            assert (0, 0, 0) not in px, state
            # поле ≥ 3 px от края холста (критерий DESIGN.md)
            alpha = pygame.surfarray.pixels_alpha(img)
            assert alpha[:3, :].max() == 0 and alpha[-3:, :].max() == 0, state
            assert alpha[:, :3].max() == 0 and alpha[:, -3:].max() == 0, state
    # кадры шага различаются (цикл не вырожден)
    walk = Z.generate_zombie(seed=AI2.SEED)["walk"]
    assert len({pygame.image.tobytes(f, "RGBA") for f in walk}) == 4


def test_live_monster_draws_slice_sprite() -> None:
    d = _sprites()
    m = MO.Monster("shield", 400.0, 300.0, hp_scale=1.0, speed_scale=1.0)
    m.facing = "left"
    frame = m.sprite_frame(d)
    assert frame is not None and frame.get_size() == d["shield"]["left"][0].get_size()
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    m.draw(surf, 0.0, 0.0, d)  # не падает, рисует кадр
    region = surf.subsurface(pygame.Rect(400 - 50, 300 - 50, 100, 100))
    lit = sum(1 for x in range(region.get_width()) for y in range(region.get_height()) if region.get_at((x, y))[:3] != (0, 0, 0))
    assert lit > 100, lit  # спрайт реально нарисован в кадре


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
