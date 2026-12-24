"""Этап C, пункт 3: карточки улучшений — перенос имени и строки следующего ранга.

Метрика — Arimo-Bold (совместим с Arial Bold, FACE = "arial"); на машине без Arial pygame подставил бы
дефолтный шрифт и ширины были бы другими. Внутренняя ширина текста карточки: 250 - 2*16 = 218 px.
Правила: имя переносится не больше чем на две строки, каждая строка ≤ 218 px;
строка следующего ранга не рвёт пару «A → B» (стрелка не в начале/конце строки);
«Второй снаряд» даёт «Ранг 0 → 1: доп. снарядов» / «+0 → +1».
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((10, 10))

import hud as H  # noqa: E402
import typography as TY  # noqa: E402

ARIMO = os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf")
H.make_font = lambda role: pygame.font.Font(ARIMO, TY.ROLE_SIZES[role])

import main as M  # noqa: E402
import rankfx  # noqa: E402
from upgrades import UPGRADE_POOL  # noqa: E402

INNER = 250 - 32


def _game():
    g = M.Game()
    g._handoff = None
    return g


def test_names_wrap_to_at_most_two_lines_within_inner_width():
    g = _game()
    for upg in UPGRADE_POOL:
        lines = g.hud._wrap_px(g.hud.font_md, upg.name, INNER, max_lines=2)
        assert 1 <= len(lines) <= 2, (upg.uid, lines)
        assert " ".join(lines) == upg.name, (upg.uid, lines)
        for ln in lines:
            assert g.hud.font_md.size(ln)[0] <= INNER, (upg.uid, ln)


def test_next_rank_never_breaks_an_arrow_pair():
    g = _game()
    for upg in UPGRADE_POOL:
        for lvl in range(upg.max_level):
            text = rankfx.upgrade_next_rank(upg.uid, lvl)
            lines = g.hud._wrap_px(g.hud.font_xs, text, INNER, max_lines=3)
            for ln in lines:
                assert not ln.startswith("→") and not ln.endswith("→"), (upg.uid, lvl, lines)
                assert not ln.endswith("+") and not ln.endswith("-"), (upg.uid, lvl, lines)


def test_multishot_wraps_by_meaning():
    text = rankfx.upgrade_next_rank("multishot", 0)
    g = _game()
    lines = g.hud._wrap_px(g.hud.font_xs, text, INNER, max_lines=3)
    # неразрывные пробелы (U+00A0) внутри пары «A → B» — их сравниваем как обычные пробелы
    plain = [ln.replace("\u00a0", " ") for ln in lines]
    assert plain == ["Ранг 0 → 1: доп. снарядов", "+0 → +1"], lines


if __name__ == "__main__":
    test_names_wrap_to_at_most_two_lines_within_inner_width()
    test_next_rank_never_breaks_an_arrow_pair()
    test_multishot_wraps_by_meaning()
    print("test_upgrade_cards_wrap: OK")
