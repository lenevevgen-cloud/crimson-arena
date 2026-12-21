"""Снимок следа рывка в движении (шаг 30.1, п.7): силуэты кадров игрока за рывок.

Запуск: python reports/step30.1/shots_dash_p7.py  ->  dash_trail_p7.png (весь кадр),
dash_trail_p7_zoom.png (увеличенный кроп вокруг игрока).
Забег без монстров, рывок вправо; снимок на 9-м кадре рывка (~0,15 с), когда видны 3–4 силуэта.
Файлы пишутся рядом со скриптом; сохранения и кеш — во временной папке.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402

DT = 1.0 / 60.0
SHOT_FRAME = 9  # номер кадра рывка для снимка (к нему видно 3–4 силуэта)

pygame.display.set_mode((1280, 720))
cwd = os.getcwd()
os.chdir(tempfile.mkdtemp())
g = M.Game()
g._handoff = None  # снимок игрового кадра, а не переход из окна загрузки (п.5)
g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
g.start_new_run(level_idx=0, diff_idx=0)
g.state = M.STATE_PLAYING
g.monsters = []  # чистый кадр: силуэты без врагов рядом
p = g.player
p.x, p.y = g.level_rt.level_def.arena_w / 2, g.level_rt.level_def.arena_h / 2
p.aim_angle = 0.0
p.dash_charges = max(1, p.dash_charges)
assert p.start_dash(1.0, 0.0), "рывок не стартовал"

frame_no = 0
while p.dash_timer > 0.0:
    frame_no += 1
    g.update(DT)
    g.screen.fill((0, 0, 0))
    g.draw()
    if frame_no == SHOT_FRAME:
        full = os.path.join(HERE, "dash_trail_p7.png")
        pygame.image.save(g.screen, full)
        cx = g.screen.get_width() // 2
        cy = g.screen.get_height() // 2
        crop = g.screen.subsurface(pygame.Rect(cx - 170, cy - 90, 340, 180)).copy()
        zoom = pygame.transform.scale(crop, (crop.get_width() * 3, crop.get_height() * 3))
        pygame.image.save(zoom, os.path.join(HERE, "dash_trail_p7_zoom.png"))
        print("saved dash_trail_p7.png, dash_trail_p7_zoom.png; ghosts:", len(g.particles.dash_ghosts))
os.chdir(cwd)
