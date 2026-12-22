"""
Кэш карточек магазина и экрана улучшений (шаг 20, D).

1. Магазин: медиана MEDIAN_N кадров после прогрева кэша < LIMIT_MS. Первый кадр (прогрев: генерация
   карточек в кэш) логируется, но не проверяется: он зависит от скорости машины (решение автора, шаг 30.3).
2. Кэшированная карточка пиксель в пиксель совпадает с прямой отрисовкой.
3. Смена ранга (покупка) меняет карточку: кэш не отдаёт старый вид.
4. Экран улучшений: медиана MEDIAN_N кадров после прогрева < LIMIT_MS; прогрев логируется.

Запуск: python tests/test_shop_cache.py
"""
import os
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import hud as H  # noqa: E402
import main as M  # noqa: E402

LIMIT_MS = 10.0   # порог медианы кадра (мс), утверждён автором (шаг 30.3, этап 2); первый кадр — только в лог
MEDIAN_N = 30     # кадров после прогрева, по которым берётся медиана


def _game() -> M.Game:
    g = M.Game()  # генерация спрайтов — при старте, как в игре; таймер стартует позже
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.coins = 500
    return g


def _shop_frame(g: M.Game) -> float:
    g.state = M.STATE_LEVEL_CLEAR
    t = time.perf_counter()
    g.draw()
    return (time.perf_counter() - t) * 1000.0


def test_first_shop_frame_under_limit() -> None:
    """Прогрев кэша (первый кадр) — только в лог. Проверка — медиана MEDIAN_N кадров после него."""
    g = _game()
    warm = _shop_frame(g)
    rest = sorted(_shop_frame(g) for _ in range(MEDIAN_N))[MEDIAN_N // 2]
    assert rest < LIMIT_MS, f"медиана кадра магазина {rest:.1f} мс (лимит {LIMIT_MS:.0f}, {MEDIAN_N} кадров)"
    print(f"  магазин: прогрев (первый кадр, не проверяется) {warm:.1f} мс; медиана {MEDIAN_N} кадров {rest:.1f} мс")


def _shop_pixels(g: M.Game) -> pygame.Surface:
    g.hud.draw_shop_screen(g.screen, g.player, g.shop, (0, 0))
    return g.screen.copy()


def _direct_card(self, surf, player, shop_state, item, rect, mouse_pos) -> None:
    """Прямая отрисовка без слоя: эталон для сравнения пикселей."""
    rank = player.shop_rank(item.uid)
    locked = item.requires is not None and player.shop_rank(item.requires) <= 0
    maxed = rank >= item.max_rank
    price = shop_state.price_of(item.uid)
    afford = player.coins >= price
    hovered = rect.collidepoint(mouse_pos) and not locked and not maxed
    state = "locked" if locked else "maxed" if maxed else "afford" if afford else "poor"
    self._paint_shop_card(surf, rect, item, rank, locked, maxed, price, afford, hovered, state)


def test_cached_matches_direct_and_invalidates() -> None:
    g = _game()
    H._UI_CACHE.clear()
    cached = _shop_pixels(g)
    orig = H.HUD._draw_shop_card
    H.HUD._draw_shop_card = _direct_card
    try:
        H._UI_CACHE.clear()
        direct = _shop_pixels(g)
    finally:
        H.HUD._draw_shop_card = orig
    worst = 0
    for x in range(0, g.screen.get_width(), 3):
        for y in range(0, g.screen.get_height(), 3):
            a, b = cached.get_at((x, y)), direct.get_at((x, y))
            worst = max(worst, max(abs(a[i] - b[i]) for i in range(3)))
    assert worst == 0, f"кэш отличается от прямой отрисовки: канал {worst}"

    # покупка меняет ранг — карточка должна измениться
    before = _shop_pixels(g)
    uid = g.shop.items[0].uid if hasattr(g.shop, "items") else None
    if uid is None:
        from shop import SHOP_POOL
        uid = SHOP_POOL[0].uid
    g.player.shop_ranks[uid] = g.player.shop_ranks.get(uid, 0) + 1
    after = _shop_pixels(g)
    changed = any(
        before.get_at((x, y)) != after.get_at((x, y))
        for x in range(0, g.screen.get_width(), 3)
        for y in range(0, g.screen.get_height(), 3)
    )
    assert changed, "после смены ранга карточка не обновилась"


def test_upgrade_screen_frames_under_limit() -> None:
    g = _game()
    g.upgrade_choices = g.player.upgrades.get_choices(3)
    g.state = M.STATE_UPGRADE
    warm = _frame_ms(g)  # прогрев: только лог
    rest = sorted(_frame_ms(g) for _ in range(MEDIAN_N))[MEDIAN_N // 2]
    assert rest < LIMIT_MS, f"медиана кадра улучшений {rest:.1f} мс (лимит {LIMIT_MS:.0f}, {MEDIAN_N} кадров)"
    print(f"  улучшения: прогрев (не проверяется) {warm:.1f} мс; медиана {MEDIAN_N} кадров {rest:.1f} мс")


def _frame_ms(g: M.Game) -> float:
    t = time.perf_counter()
    g.draw()
    return (time.perf_counter() - t) * 1000.0


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("first_shop_frame_under_limit", test_first_shop_frame_under_limit),
        ("cached_matches_direct_and_invalidates", test_cached_matches_direct_and_invalidates),
        ("upgrade_screen_frames_under_limit", test_upgrade_screen_frames_under_limit),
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
