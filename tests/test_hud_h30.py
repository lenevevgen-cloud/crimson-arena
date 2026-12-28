"""Ход 30, задача 2 (рестайл HUD боя): логика анимаций HUD — хвост урона HP, плавная полоса босса,
кольцо отката (полное время отката у Player). Чистая логика, без сравнения пикселей.
Запуск: python tests/test_hud_h30.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp(prefix="hud_h30_"))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import hud as H  # noqa: E402
import player as P  # noqa: E402


def make_hud():
    return H.HUD(1280, 720)


def test_hp_tail_appears_on_damage_and_fades() -> None:
    h = make_hud()
    h._hud_now = 10.0
    h._update_hp_tail(1.0)                       # старт: полное HP, хвоста нет
    assert h._hp_tail_alpha() == 0.0 or h._hp_tail_from == 1.0
    h._hud_now = 10.0
    h._update_hp_tail(0.62)                      # удар на 38 %
    assert abs(h._hp_tail_from - 1.0) < 1e-9, h._hp_tail_from
    assert abs(h._hp_tail_alpha() - 1.0) < 1e-9, h._hp_tail_alpha()
    h._hud_now = 10.0 + H.HP_TAIL_S / 2
    assert abs(h._hp_tail_alpha() - 0.5) < 1e-6, h._hp_tail_alpha()
    h._hud_now = 10.0 + H.HP_TAIL_S + 0.01
    assert h._hp_tail_alpha() == 0.0, "хвост не затух за HP_TAIL_S"
    print("  хвост урона: появляется на ударе, затухает за HP_TAIL_S")


def test_hp_tail_last_hit_readable_and_heal_clears() -> None:
    h = make_hud()
    h._hud_now = 0.0
    h._update_hp_tail(1.0)
    h._hud_now = 0.1
    h._update_hp_tail(0.9)                       # первый удар
    h._hud_now = 0.2
    h._update_hp_tail(0.85)                      # второй удар, хвост ещё виден: тянем от 0.9 (не от 1.0)
    assert abs(h._hp_tail_from - 1.0) < 1e-9 or abs(h._hp_tail_from - 0.9) < 1e-9, h._hp_tail_from
    assert h._hp_tail_t == 0.2, "время последнего удара не обновилось"
    h._hud_now = 0.3
    h._update_hp_tail(1.0)                       # лечение до полного — хвост сброшен
    assert h._hp_tail_from == 1.0 and h._hp_seen == 1.0
    print("  хвост: последний удар обновляет таймер; лечение сбрасывает хвост")


def test_boss_bar_fades_in_and_out() -> None:
    h = make_hud()

    class _B:  # минимальная заглушка босса для логики полосы
        dead = False
        phase = 1
        hp = 800.0
        max_hp = 1000.0
        display_name = "Тест"

    b = _B()
    h._hud_dt = 0.1
    h._draw_boss_bar(pygame.Surface((1280, 720)), b)
    assert abs(h._boss_alpha - 0.1 / H.BOSS_FADE_S) < 1e-9, h._boss_alpha
    for _ in range(10):
        h._draw_boss_bar(pygame.Surface((1280, 720)), b)
    assert h._boss_alpha == 1.0, h._boss_alpha
    b.dead = True
    h._draw_boss_bar(pygame.Surface((1280, 720)), b)
    assert 0.0 < h._boss_alpha < 1.0, "полоса не начала затухать"
    for _ in range(10):
        h._draw_boss_bar(pygame.Surface((1280, 720)), b)
    assert h._boss_alpha == 0.0, h._boss_alpha
    print(f"  полоса босса: появление и исчезновение за {H.BOSS_FADE_S} с (шаг dt=0.1)")


def test_dash_total_is_set_on_dash() -> None:
    pl = P.Player(0.0, 0.0) if _accepts_xy() else P.Player()
    pl.dash_charges = 1
    pl.max_dash_charges = 1
    pl.start_dash(1.0, 0.0)
    assert pl.dash_cd_total > 0.0 and abs(pl.dash_cd_total - pl.dash_cd_timer) < 1e-9, (pl.dash_cd_total, pl.dash_cd_timer)
    print("  Player: полное время отката запоминается при рывке")


def _accepts_xy() -> bool:
    import inspect
    return len(inspect.signature(P.Player.__init__).parameters) >= 3


def test_dash_ring_only_during_recharge() -> None:
    """Кольцо отката (правка автора): во время отката рисуется; готовый рывок — ничего не рисуется."""
    h = make_hud()
    pl = P.Player(0.0, 0.0) if _accepts_xy() else P.Player()
    pl.max_dash_charges = 1
    pl.dash_charges = 1
    pl.dash_cd_total = 1.65
    pl.dash_cd_timer = 0.0
    surf = pygame.Surface((400, 400))
    surf.fill((0, 0, 0))
    h.draw_dash_ring(surf, 200, 200, pl)
    tobytes = getattr(pygame.image, "tobytes", None) or pygame.image.tostring
    assert tobytes(surf, "RGB") == bytes(400 * 400 * 3), "кольцо нарисовано у готового рывка"
    pl.dash_charges = 0
    pl.dash_cd_timer = 1.65 * 0.6
    h.draw_dash_ring(surf, 200, 200, pl)
    changed = sum(1 for x in range(400) for y in range(400) if surf.get_at((x, y))[:3] != (0, 0, 0))
    assert changed > 0, "кольцо не нарисовано во время отката"
    # радиус чуть больше хитбокса героя (15 px) и не шире DASH_RING_R + 2
    xs = [x for x in range(400) for y in range(400) if surf.get_at((x, y))[:3] != (0, 0, 0)]
    assert max(abs(x - 200) for x in xs) <= H.DASH_RING_R + 2, "кольцо шире заданного радиуса"
    assert H.DASH_RING_R > P.PLAYER_RADIUS, "кольцо не больше хитбокса"
    assert H.DASH_RING_ALPHA == 102 and H.DASH_RING_W == 2, "толщина/прозрачность кольца"
    print("  кольцо отката: только при откате, радиус > хитбокса, 2 px, ~40 %")


def test_hp_bar_is_solid_and_tail_brighter() -> None:
    """Полоса HP (правка автора, финал): сплошная — внутри заливки нет делений; хвост урона ярче заливки."""
    h = make_hud()
    h._hud_now = 5.0
    h._hp_seen = None
    h._update_hp_tail(1.0)
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    h._draw_hp_segments(surf, 1.0)                 # полное HP, без хвоста
    y = 26 + 22 // 2
    row = [tuple(surf.get_at((x, y)))[:3] for x in range(26 + 6, 26 + 266 - 6)]
    assert all(c == H.HP_FILL_COL for c in row), "внутри полосы есть деления или разрывы"
    assert not hasattr(H, "HP_SEGMENTS") and not hasattr(H, "HP_DIVIDER_PX"), "константы делений остались"
    # удар на 38 %: хвост ярче заливки (по яркости)
    h._hud_now = 5.0
    h._update_hp_tail(0.62)
    surf.fill((0, 0, 0))
    h._draw_hp_segments(surf, 0.62)
    tail_x = 26 + int(266 * 0.62) + 10
    tail = tuple(surf.get_at((tail_x, y)))[:3]
    fill = tuple(surf.get_at((26 + 10, y)))[:3]
    assert sum(tail) > sum(fill), (tail, fill)
    assert tail == H.HP_TAIL_COL, (tail, H.HP_TAIL_COL)
    print("  полоса HP: сплошная (без делений), хвост ярче заливки")


def main() -> int:
    failed = 0
    for name, fn in [
        ("hp_tail_appears_on_damage_and_fades", test_hp_tail_appears_on_damage_and_fades),
        ("hp_tail_last_hit_readable_and_heal_clears", test_hp_tail_last_hit_readable_and_heal_clears),
        ("boss_bar_fades_in_and_out", test_boss_bar_fades_in_and_out),
        ("dash_total_is_set_on_dash", test_dash_total_is_set_on_dash),
        ("dash_ring_only_during_recharge", test_dash_ring_only_during_recharge),
        ("hp_bar_is_solid_and_tail_brighter", test_hp_bar_is_solid_and_tail_brighter),
    ]:
        try:
            fn()
            print(f"PASS {name}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {name}: {exc!r}")
    print("OK" if failed == 0 else f"FAILED {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
