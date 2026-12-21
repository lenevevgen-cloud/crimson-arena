"""Снимки окна загрузки (шаг 30.1, п.5): кадр на середине сборки и экран ошибки.

Запуск: python reports/step30.1/shots_loading.py  ->  loading_window.png, loading_error.png (рядом со скриптом).
Кадры рисуются той же функцией, что и в игре (loading.draw_frame); шрифт — из typography.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

import assets as A  # noqa: E402
import loading as L  # noqa: E402

pygame.init()
screen = pygame.display.set_mode((1280, 720))
fonts = L._make_fonts()
build = A.AssetBuild()
notes = ["шрифт «arial» не найден: запасной системный шрифт"]  # фолбэк этой машины (видно в окне)
L.draw_frame(screen, fonts, 4, build.total, "Сборка спрайтов врагов…", notes)
pygame.image.save(screen, os.path.join(HERE, "loading_window.png"))
L.draw_frame(screen, fonts, 4, build.total, "Сборка спрайтов врагов…", notes,
             error=["Не удалось собрать ассеты", "Сборка спрайтов врагов… ValueError: пример ошибки"])
pygame.image.save(screen, os.path.join(HERE, "loading_error.png"))
print("saved loading_window.png, loading_error.png")
