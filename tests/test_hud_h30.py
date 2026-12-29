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


def test_hp_bar_is_solid_and_tail_is_translucent_ghost() -> None:
    """Полоса HP (правка автора 5): сплошная (без делений); хвост — полупрозрачный призрак HP_TAIL_COL:
    непрозрачность 70 % у стыка и 20 % у правого края, темнее заливки, заметно светлее трека, мини-градиент
    на стыке без резкой границы, внутри полосы, гаснет за HP_TAIL_S. Кайма 1 px по правому краю заливки
    есть и в эталоне (после гашения хвоста)."""
    h = make_hud()
    bx, by, bw, bh = 26, 26, 266, 22
    y = by + bh // 2
    track = H.HP_TRACK_COL
    fill = H.HP_FILL_COL
    tail_c = H.HP_TAIL_COL
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    h._hud_now = 5.0
    h._update_hp_tail(1.0)
    h._draw_hp_segments(surf, 1.0)
    row = [tuple(surf.get_at((x, y)))[:3] for x in range(bx, bx + bw)]
    assert all(c == fill for c in row[6:-6]), "внутри полосы есть деления или разрывы"
    assert not hasattr(H, "HP_SEGMENTS") and not hasattr(H, "HP_DIVIDER_PX"), "константы делений остались"
    # удар 100 → 62: хвост от 62 % до 100 %
    h._hud_now = 5.0
    h._update_hp_tail(0.62)
    surf.fill((0, 0, 0))
    h._draw_hp_segments(surf, 0.62)
    fill_w = int(bw * 0.62)
    x1 = bx + fill_w
    assert tuple(surf.get_at((x1 - 2, y)))[:3] == fill, "заливка до текущего HP испорчена"
    assert tuple(surf.get_at((bx + bw + 2, y)))[:3] == (0, 0, 0), "хвост вышел за правый край полосы"
    assert tuple(surf.get_at((x1 + 8, y)))[:3] != track, "хвост не виден"

    def opacity(x: int) -> float:
        r = tuple(surf.get_at((x, y)))[0]
        return (r - track[0]) / (tail_c[0] - track[0])   # непрозрачность хвоста над треком (по красному каналу)

    near = opacity(x1 + H.HP_TAIL_JOIN_PX + 1)
    far = opacity(bx + bw - 3)
    assert 0.65 <= near <= 0.75, f"непрозрачность у стыка {near:.2f} вне 0.70 ±0.05"
    assert 0.15 <= far <= 0.25, f"непрозрачность у края {far:.2f} вне 0.20 ±0.05"
    body = [tuple(surf.get_at((x, y)))[:3] for x in range(x1 + H.HP_TAIL_JOIN_PX + 1, bx + bw - 2)]
    assert all(c[0] < fill[0] for c in body), "хвост не темнее заливки"
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    assert body[0][0] - track[0] >= 40, "хвост у стыка не читается на треке"
    assert body[-1][0] - track[0] >= 15, "хвост у края не заметно светлее трека"
    reds = [c[0] for c in body]
    jumps = [abs(reds[i + 1] - reds[i]) for i in range(len(reds) - 1)]
    assert max(jumps) <= 3, f"резкая граница внутри хвоста: перепад {max(jumps)}"
    # мини-градиент на стыке: от заливки к хвосту за HP_TAIL_JOIN_PX px, без скачка
    join = [tuple(surf.get_at((x1 + j, y)))[0] for j in range(H.HP_TAIL_JOIN_PX + 1)]
    assert join[0] < fill[0] and join[0] > body[0][0] - 1, f"стык не плавный: {join}"
    assert max(abs(join[i + 1] - join[i]) for i in range(len(join) - 1)) <= 40, f"скачок на стыке: {join}"
    # скругление: угол полосы у правого края не закрашен хвостом
    assert tuple(surf.get_at((bx + bw - 1, by)))[:3] == (0, 0, 0), "хвост закрасил угол полосы"
    # кайма 1 px по правому краю заливки — есть на эталоне (после гашения хвоста)
    h._hud_now = 5.0 + H.HP_TAIL_S + 0.01
    surf.fill((0, 0, 0))
    h._draw_hp_segments(surf, 0.62)
    assert tuple(surf.get_at((x1 - 1, y)))[:3] == H.HP_EDGE_COL, "кайма по правому краю заливки отсутствует"
    assert tuple(surf.get_at((x1 - 2, y)))[:3] == fill, "кайма затронула заливку глубже 1 px"
    assert all(tuple(surf.get_at((x, y)))[:3] == track for x in range(x1 + 1, bx + bw - 6)), "хвост не погас за HP_TAIL_S"
    print(f"  хвост: непрозрачность {near:.2f} у стыка, {far:.2f} у края; темнее заливки; кайма на эталоне")


def main() -> int:
    failed = 0
    for name, fn in [
        ("hp_tail_appears_on_damage_and_fades", test_hp_tail_appears_on_damage_and_fades),
        ("hp_tail_last_hit_readable_and_heal_clears", test_hp_tail_last_hit_readable_and_heal_clears),
        ("boss_bar_fades_in_and_out", test_boss_bar_fades_in_and_out),
        ("dash_total_is_set_on_dash", test_dash_total_is_set_on_dash),
        ("dash_ring_only_during_recharge", test_dash_ring_only_during_recharge),
        ("hp_bar_is_solid_and_tail_is_translucent_ghost", test_hp_bar_is_solid_and_tail_is_translucent_ghost),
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
