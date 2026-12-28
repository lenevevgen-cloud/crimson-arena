"""Ход 27, часть 2: превью полей в игре (1x, 1280×720), ДО (процедурный пол) и ПОСЛЕ (авторское поле).

Снимается реальный путь отрисовки: Game._load_level → Game.draw() в состоянии PLAYING.
Для ДО подменяется arena_fields.LEVEL_FIELD = {} (поле не накладывается; всё остальное то же).
Монстров не спавним мимо волн: сразу после загрузки уровня (до первого update) — только фон, игрок, HUD.

Запуск из корня:  /tmp/venv_arena/bin/python reports/step30.3/fields_h27/render_fields.py
Выход: reports/step30.3/fields_h27/previews/{before,after}_L{n}.png и coverage.json
"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import fields as F  # noqa: E402
F.ENABLED = True  # превью и замер — с полями (в игре флаг F.ENABLED остаётся False до решения автора)
from save_manager import SaveManager  # noqa: E402
from levels import LEVELS  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "fields_h27", "previews")


def shot(game, path):
    game.state = M.STATE_PLAYING
    game._update_camera()
    game.draw()
    pygame.image.save(game.screen, path)


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    real_map = dict(F.LEVEL_FIELD)
    cov = []
    game = M.Game()
    game.save = SaveManager(path="/tmp/fields_preview_progress.json")  # не трогаем progress.json репозитория
    game.run_class = "rifleman"
    game.start_new_run(level_idx=0, diff_idx=0)
    for n in range(1, len(LEVELS) + 1):
        lvl = LEVELS[n - 1]
        aw, ah = lvl.arena_w, lvl.arena_h
        fid = real_map.get(n)
        k, cw, ch = F.covered_size(fid, aw, ah) if fid else (None, 0, 0)
        cov.append({
            "level": n, "name": lvl.name, "arena": [aw, ah], "field": fid,
            "scale": k, "covered": [cw, ch], "uncovered_arena_px": (aw * ah) - (min(cw, aw) * min(ch, ah)) if fid else aw * ah,
            "uncovered_strip": ("x>=%d" % cw) if fid and cw < aw else ("y>=%d" % ch if fid and ch < ah else None),
        })
        # ДО
        F.LEVEL_FIELD = {}
        game.start_new_run(level_idx=n - 1, diff_idx=0)
        shot(game, os.path.join(OUT, f"before_L{n}.png"))
        # ПОСЛЕ
        F.LEVEL_FIELD = real_map
        game.start_new_run(level_idx=n - 1, diff_idx=0)
        shot(game, os.path.join(OUT, f"after_L{n}.png"))
    F.LEVEL_FIELD = real_map
    with open(os.path.join(OUT, "coverage.json"), "w", encoding="utf-8") as fh:
        json.dump(cov, fh, ensure_ascii=False, indent=1)
    for c in cov:
        print(c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
