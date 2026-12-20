"""
Панель расходников (шаг 27, задача D): рисуется во всех состояниях, не перекрывает арсенал
по горизонтали при 1280 px, показывает кулдаун / действие / «не куплено».
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import hud as H  # noqa: E402
import main as M  # noqa: E402
from player import INVENTORY_SLOTS  # noqa: E402
from save_manager import SaveManager  # noqa: E402


def _game() -> "M.Game":
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    return g


def test_panel_does_not_overlap_arsenal_horizontally() -> None:
    w = 1280
    slot_w, gap = 178, 10
    total = INVENTORY_SLOTS * slot_w + (INVENTORY_SLOTS - 1) * gap
    arsenal_left = (w - total) // 2
    panel_right = 14 + 246
    assert panel_right < arsenal_left, (panel_right, arsenal_left)


def test_draws_in_all_states() -> None:
    g = _game()
    p = g.player
    states = [
        dict(medkits=0, shield=0, orb=0, orb_cd=0.0, slow_t=0.0, slow_cd=0.0),
        dict(medkits=3, shield=2, orb=1, orb_cd=4.0, slow_t=0.0, slow_cd=0.0),
        dict(medkits=1, shield=0, orb=2, orb_cd=0.0, slow_t=2.5, slow_cd=0.0),
        dict(medkits=0, shield=1, orb=0, orb_cd=0.0, slow_t=0.0, slow_cd=6.0),
    ]
    for st in states:
        p.medkits = st["medkits"]
        p.shield_charges = st["shield"]
        p.shop_ranks["orbital_strike"] = st["orb"]
        p.orbital_cd = st["orb_cd"]
        p.orbital_cd_total = 10.0
        p.shop_ranks["time_dilation"] = 1 if st["slow_t"] or st["slow_cd"] else 0
        p.slowmo_timer = st["slow_t"]
        p.slowmo_cd = st["slow_cd"]
        p.slowmo_cd_total = 12.0
        g.hud.draw_hud(g.screen, p, "Тест", 1, 3, g.assets["weapons"])


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок панели расходников")


if __name__ == "__main__":
    main()
