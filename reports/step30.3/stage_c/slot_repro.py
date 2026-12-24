"""Этап C, пункт 2 (слот оружия): воспроизведение обрезания «[2] Кислотн...» и кадры до/после.

Запуск из корня репозитория:  python reports/step30.3/stage_c/slot_repro.py <метка>   (before|after)
Сценарий: слоты пистолет / Кислотный плеватель / Гранатомёт / Криопушка, активен слот 2 (кислота).
Файлы: slot_<метка>_full.png (кадр 1280×720) и slot_<метка>_zoom.png (полоса слотов ×2).
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(REPO, "reports", "step30.3", "stage_c")
BAR = (262, 640, 760, 80)  # полоса слотов внизу (x, y, w, h)


def main() -> None:
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    if label not in ("before", "after"):
        raise SystemExit("аргумент: before|after")
    g = M.Game()
    g._handoff = None  # кадр окна загрузки холодного старта не попадает в съёмку
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g._fade_t = 0.0
    for wid in ("acid", "grenade", "cryo"):
        g.player.acquire_weapon(wid)
    g.player.switch_weapon_slot(2)  # активна кислота
    for _ in range(3):
        g.update(1.0 / 60.0)
        g.monsters = []
    x, y, w, h = BAR
    for suffix, evo in (("", None), ("_evo", {"acid": "black_mold"})):
        g.player.evolved = dict(evo or {})
        g.draw()
        if not suffix:
            pygame.image.save(g.screen, os.path.join(OUT, f"slot_{label}_full.png"))
        crop = g.screen.subsurface(pygame.Rect(x, y, w, h)).copy()
        pygame.image.save(pygame.transform.scale(crop, (w * 2, h * 2)),
                          os.path.join(OUT, f"slot_{label}{suffix}_zoom.png"))
    print("inventory:", g.player.inventory_slots())
    print("saved:", label)


if __name__ == "__main__":
    main()
