"""Шаг 30.3, интеграция сцены в меню: кадр главного меню штатным draw() и замер времени кадра.

Запуск (из корня репозитория):
  /tmp/venv_arena/bin/python reports/step30.3/scene_integration/shot_menu_30_3.py
Выход: menu_scene_30_3.png (кадр 1280x720) и строки замера в stdout.
"""
import os
import sys
import tempfile
import time

REPO = "/home/user/crimson-arena"
OUT = os.path.join(REPO, "reports", "step30.3", "scene_integration")
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests"))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
import test_corpses as T  # noqa: E402

os.makedirs(OUT, exist_ok=True)

t0 = time.time()
g = T._game()  # Game() грузит ассеты, включая фон меню из scene_ai2 (шаг загрузки «Сборка фона главного меню…»)
print(f"старт игры (Game + ассеты): {time.time() - t0:.1f} c")

g.state = M.STATE_MENU
g.draw()  # первый кадр: _handoff (кадр окна загрузки, альфа 128) накладывается один раз
g.draw()  # второй кадр: чистое меню без остатка загрузки
NAME = sys.argv[1] if len(sys.argv) > 1 else "menu_scene_30_3.png"  # имя кадра: аргумент, чтобы не перезаписывать коммиты
pygame.image.save(g.screen, os.path.join(OUT, NAME))

N = 120
t1 = time.time()
for _ in range(N):
    g.draw()
ms = (time.time() - t1) / N * 1000.0
print(f"кадр меню: {ms:.2f} мс/кадр, {1000.0 / ms:.0f} FPS (N={N}, без ограничения частоты)")
print("сохранено:", os.path.join(OUT, NAME))
