"""Шаг 30.3, пункт 3e: заморозка мира при смерти до итогов; маркер текущей смерти E2;
прошлые контуры по теме из ядра ui2 (16 дуг, α по замеру).
Запуск: python tests/test_death_freeze.py (как и остальные тесты репозитория)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import juice  # noqa: E402
import main as M  # noqa: E402
import test_corpses as T  # noqa: E402
from assets import LEVEL_THEMES  # noqa: E402

E2_FILL = (235, 186, 146)  # mix(orangeLight #f2a25c, P06 #dfe7f5, 0.35)
E2_ORANGE_LIGHT = (242, 162, 92)
P06 = (223, 231, 245)


def _mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def _core_colors() -> set:
    """Палитра контуров: только ядро ui2 P00–P11 и M01–M14 (palette.json)."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui2", "data", "palette.json")
    data = json.load(open(path, encoding="utf-8"))
    out = set()
    for e in data["palette"]:
        h = e["hex"].lstrip("#")
        out.add(tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)))
    return out


def test_marker_fill_is_e2() -> None:
    assert _mix(E2_ORANGE_LIGHT, P06, 0.35) == E2_FILL
    assert juice.DEATH_MARKER_FILL == E2_FILL
    assert juice.DEATH_MARKER_OUTLINE == (28, 31, 46), "обводка — P01 #1c1f2e, 1 px"


def test_contour_is_16_arcs_same_geometry() -> None:
    assert juice.DEATH_CONTOUR_ARCS == 16, "пунктир плотнее: 16 дуг вместо 8"
    assert juice.DEATH_CONTOUR_R == 30, "геометрия (радиус) не меняется"


def test_contour_colors_core_palette_only() -> None:
    core = _core_colors()
    assert len(core) == 26, "ядро ui2: P00–P11 (12) + M01–M14 (14)"
    for theme, (color, alpha) in juice.DEATH_CONTOUR_STYLE.items():
        assert color in core, f"{theme}: цвет {color} не из ядра ui2"
        assert color not in {(232, 101, 63), (156, 77, 57), (232, 152, 130), (78, 101, 120), (113, 151, 172)}, \
            f"{theme}: оранжевый/cyan запрещён для контуров"
        assert 120 <= alpha <= 191, f"{theme}: α вне диапазона (старт 120, потолок 0.75 ≈ 191)"


def test_contour_tone_follows_floor_brightness() -> None:
    # шаг 30.3, пакет ИИ1: полы всех тем тёмные-средние (lab L50 91, wasteland L50 72) → светлый тон P07
    # (решение автора, вариант B). Темы без записи (ash_*) — fallback «default», тоже P07.
    light_floor: set = set()
    for theme in set(LEVEL_THEMES.values()):
        color, _ = juice.DEATH_CONTOUR_STYLE.get(theme, juice.DEATH_CONTOUR_STYLE["default"])
        if theme.startswith("ash_"):
            assert theme not in juice.DEATH_CONTOUR_STYLE, f"{theme}: появилась своя запись — проверить 3e"
        if theme in light_floor:
            assert color == (20, 16, 24), f"{theme}: тёмный тон P00 на светлом полу"
        else:
            assert color == (242, 246, 255), f"{theme}: светлый тон P07 на тёмном полу"


def test_contour_sprite_uses_theme_style() -> None:
    for theme, (color, alpha) in juice.DEATH_CONTOUR_STYLE.items():
        spr = juice.death_contour_sprite(theme)
        seen = set()
        for y in range(spr.get_height()):
            for x in range(spr.get_width()):
                c = spr.get_at((x, y))
                if c.a:
                    seen.add((c.r, c.g, c.b, c.a))
        assert seen == {(color[0], color[1], color[2], alpha)}, f"{theme}: спрайт не в цвете темы"


def test_freeze_delays_finish_and_stops_world() -> None:
    g = T._game()
    g.state = M.STATE_PLAYING
    calls = []
    def _fake_finish(victory: bool, reached_level: int) -> None:
        calls.append((victory, reached_level))
        g.state = M.STATE_GAME_OVER  # как настоящий _finish_run: переход на экран итогов
    g._finish_run = _fake_finish  # type: ignore[assignment]
    g.player.hp = 0.0
    g.update(1.0 / 60.0)
    assert g._death_freeze_t == M.DEATH_FREEZE_S, "смерть запускает заморозку"
    assert calls == [], "итоги не вызываются в кадре смерти"
    run_t = g.telemetry.run_time
    for _ in range(5):
        g.update(0.1)
    assert g.telemetry.run_time == run_t, "мир стоит: телеметрия времени не идёт"
    assert calls == [], "итоги не раньше конца заморозки"
    steps = int(M.DEATH_FREEZE_S / 0.1) + 2
    for _ in range(steps):
        g.update(0.1)
    assert calls == [(False, g.level_idx + 1)], "итоги — один раз, после заморозки, поражение"
    assert g._death_freeze_t is None


def _e2_pixels(surf, box) -> list:
    x0, y0, x1, y1 = box
    out = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = surf.get_at((x, y))
            if abs(c.r - E2_FILL[0]) < 6 and abs(c.g - E2_FILL[1]) < 6 and abs(c.b - E2_FILL[2]) < 6:
                out.append((x, y))
    return out


def test_marker_drawn_only_in_freeze() -> None:
    g = T._game()
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0  # входной фейд уровня не должен закрывать кадр
    g.player.x, g.player.y = 500.0, 400.0
    g._update_camera()  # ход 39: камера ставится от героя (как в update); мир 2560×1440, старт камеры не совпадает с 500,400
    g.draw()

    def box() -> tuple:
        sx, sy = int(g.player.x - g.cam_x), int(g.player.y + juice.DEATH_MARKER_DY - g.cam_y)
        return (sx - 22, sy - 12, sx + 23, sy + 13)

    assert len(_e2_pixels(g.screen, box())) == 0, "вне заморозки маркера нет"
    g.player.hp = 0.0
    g.update(1.0 / 60.0)
    g.draw()
    n = len(_e2_pixels(g.screen, box()))
    # видимая часть под спрайтом игрока: на кадре лаборатории 99 px (спрайт закрывает центр эллипса); порог — с запасом.
    # Порог привязан к текущему спрайту игрока и его якорю: при их смене пересчитать по кадру, не наследовать.
    assert n > 50, f"в заморозке наземный маркер E2 под ногами (найдено {n})"


def test_marker_not_over_crate_and_clipped_to_arena() -> None:
    """Эллипс рисуется до препятствий: ящик под ногами его перекрывает (непрозрачные пиксели ящика — без изменений).
    Клип: метка не выходит за прямоугольник арены; после отрисовки клип экрана восстановлен."""
    g = T._game()
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0
    g.player.x, g.player.y = 500.0, 400.0
    tiles = M.level_tileset(g.assets, g.level_idx + 1)
    crate_rect = pygame.Rect(int(g.player.x) - 24, int(g.player.y) + 4, 48, 48)  # ящик прямо под ногами
    g.level_rt.obstacles = [(crate_rect, "crate")]
    g.player.hp = 0.0
    g.update(1.0 / 60.0)  # заморозка; камера стабилизируется в этом кадре
    orig_marker = g._draw_death_marker
    g._draw_death_marker = lambda cx, cy, aw, ah: None  # базовый кадр той же заморозки, без маркера
    g.draw()
    base = g.screen.copy()
    g._draw_death_marker = orig_marker
    g.draw()  # кадр с маркером
    spr = tiles["crate"]
    sx, sy = crate_rect.x - g.cam_x, crate_rect.y - g.cam_y
    changed_on_opaque_crate = 0
    e2_in_crate = 0
    for dy in range(spr.get_height()):
        for dx in range(spr.get_width()):
            if spr.get_at((dx, dy)).a == 255:
                x, y = int(sx) + dx, int(sy) + dy
                if 0 <= x < 1280 and 0 <= y < 720 and g.screen.get_at((x, y)) != base.get_at((x, y)):
                    changed_on_opaque_crate += 1
                    if g.screen.get_at((x, y))[:3] == E2_FILL:
                        e2_in_crate += 1
    assert e2_in_crate == 0, "маркер не рисуется поверх ящика"
    assert changed_on_opaque_crate == 0, f"непрозрачные пиксели ящика изменились: {changed_on_opaque_crate}"
    assert g.screen.get_clip() == g.screen.get_rect(), "клип экрана восстановлен после маркера"
    # клип арены: у края арены метка не выходит за прямоугольник арены
    g.level_rt.obstacles = []
    g.player.x, g.player.y = 6.0, 400.0
    g.draw()
    aw, ah = g.level_rt.level_def.arena_w, g.level_rt.level_def.arena_h
    arena = pygame.Rect(int(-g.cam_x), int(-g.cam_y), aw, ah).clip(g.screen.get_rect())
    outside = [(x, y) for (x, y) in _e2_pixels(g.screen, (0, 0, 1280, 720)) if not arena.collidepoint(x, y)]
    assert outside == [], f"маркер вне арены: {outside[:3]}"


def test_new_run_clears_freeze() -> None:
    g = T._game()
    g._death_freeze_t = 0.3
    g.start_new_run(level_idx=0, diff_idx=0)
    assert g._death_freeze_t is None


def main() -> None:
    test_marker_fill_is_e2()
    test_contour_is_16_arcs_same_geometry()
    test_contour_colors_core_palette_only()
    test_contour_tone_follows_floor_brightness()
    test_contour_sprite_uses_theme_style()
    test_freeze_delays_finish_and_stops_world()
    test_marker_drawn_only_in_freeze()
    test_marker_not_over_crate_and_clipped_to_arena()
    test_new_run_clears_freeze()
    print("OK: test_death_freeze 9/9")


if __name__ == "__main__":
    main()
