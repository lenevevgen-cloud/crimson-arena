"""Этап C, слот оружия: имя ствола в поле подписи (slot_w - 12) не выходит за пределы.

Перенос по смысловым единицам (hud_text.wrap_lines): не больше двух строк, каждая строка
шире поля не бывает, «[2]» не отрывается от названия при переносе только если влезает в строку.
Самое длинное имя («[2] Кислотный плеватель») должно переноситься на две строки без «...».
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((10, 10))

import hud_text as HT  # noqa: E402
from weapons import WEAPONS  # noqa: E402

SLOT_W = 178
FIELD = SLOT_W - 12


def test_every_weapon_name_fits_field_in_at_most_two_lines():
    for wid, spec in WEAPONS.items():
        for idx in range(4):
            label = f"[{idx + 1}] {spec.name}"
            lines = HT.wrap_lines(label, "xs", FIELD)
            assert 1 <= len(lines) <= 2, (wid, label, lines)
            for ln in lines:
                assert HT.measure(ln, "xs") <= FIELD, (wid, label, ln)
            assert "".join(lines).replace(" ", "") == label.replace(" ", ""), (wid, label, lines)


def test_acid_slot_wraps_on_word_boundary_without_ellipsis():
    lines = HT.wrap_lines("[2] " + WEAPONS["acid"].name, "xs", FIELD)
    assert lines == ["[2] Кислотный", "плеватель"], lines
    assert all("…" not in ln and "..." not in ln for ln in lines)


def test_short_names_stay_on_one_line():
    for wid in ("pistol", "grenade", "cryo"):
        lines = HT.wrap_lines(f"[1] {WEAPONS[wid].name}", "xs", FIELD)
        assert len(lines) == 1, (wid, lines)


if __name__ == "__main__":
    test_every_weapon_name_fits_field_in_at_most_two_lines()
    test_acid_slot_wraps_on_word_boundary_without_ellipsis()
    test_short_names_stay_on_one_line()
    print("test_slot_wrap: OK")
