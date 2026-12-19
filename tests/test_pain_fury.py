"""
«Ярость боли»: после ранения бафф скорострельности держится PAIN_FURY_S = 4.0 с (отдельный таймер),
а видимая вспышка спрайта — HURT_BLINK_S, четыре кадра при 60 FPS.

Запуск: python tests/test_pain_fury.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

from player import HURT_BLINK_S, PAIN_FURY_S, Player  # noqa: E402

DT = 1.0 / 60.0


class _NoKeys:
    """Все клавиши отпущены: Player.update читает keys[код]."""

    def __getitem__(self, _key) -> bool:
        return False


KEYS = _NoKeys()


def _player_with_pain() -> Player:
    pl = Player(0, 0)
    pl.shop_ranks["pain_fury"] = 1
    pl.invuln_timer = 0.0
    return pl


def test_pain_buff_lasts_four_seconds() -> None:
    pl = _player_with_pain()
    assert pl.take_damage(10.0)
    assert pl.shop_fire_rate_mult() == 1.6
    t = 0.0
    while t < PAIN_FURY_S - 0.05:
        pl.update(DT, KEYS, (0, 0), 1000, 1000, [])  # упрощённый шаг: только таймеры
        t += DT
    assert pl.shop_fire_rate_mult() == 1.6, "бафф пропал раньше 4 с"
    while t < PAIN_FURY_S + 0.05:
        pl.update(DT, KEYS, (0, 0), 1000, 1000, [])
        t += DT
    assert pl.shop_fire_rate_mult() == 1.0, "бафф держится дольше 4 с"


def test_pain_refreshes_on_new_hit() -> None:
    pl = _player_with_pain()
    pl.take_damage(10.0)
    for _ in range(int(3.0 / DT)):
        pl.update(DT, KEYS, (0, 0), 1000, 1000, [])
    pl.invuln_timer = 0.0
    pl.take_damage(10.0)  # новое ранение: отсчёт заново
    t = 0.0
    while t < PAIN_FURY_S - 0.05:
        pl.update(DT, KEYS, (0, 0), 1000, 1000, [])
        t += DT
    assert pl.shop_fire_rate_mult() == 1.6


def test_visual_flash_four_frames() -> None:
    frames = 0
    left = HURT_BLINK_S
    while left > 0.0:
        left -= DT
        frames += 1
    assert frames == 4, f"вспышка {frames} кадров, ожидалось 4"


def test_no_buff_without_rank() -> None:
    pl = Player(0, 0)
    pl.take_damage(10.0)
    assert pl.shop_fire_rate_mult() == 1.0


def main() -> int:
    import pygame
    pygame.init()
    failed = 0
    for name, fn in [
        ("pain_buff_lasts_four_seconds", test_pain_buff_lasts_four_seconds),
        ("pain_refreshes_on_new_hit", test_pain_refreshes_on_new_hit),
        ("visual_flash_four_frames", test_visual_flash_four_frames),
        ("no_buff_without_rank", test_no_buff_without_rank),
    ]:
        try:
            fn()
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
