"""Шаг 29б: визуальные проверки. Запуск: python reports/step29b/shots_29b.py <репо> <папка-вывода> <префикс>
Снимает: меню, пауза-настройки (строка режима), вспышку импульса Гильотины (3 кадра после выстрела)."""
import os, sys, tempfile
REPO, OUT, PFX = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, REPO); sys.path.insert(0, os.path.join(REPO, "tests"))
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
import main as M
import test_corpses as T
g = T._game()
os.makedirs(OUT, exist_ok=True)
g.state = M.STATE_MENU
g.draw(); pygame.image.save(g.screen, f"{OUT}/{PFX}_menu.png")
g.state = M.STATE_SETTINGS; g.settings_row = 0
g.draw(); pygame.image.save(g.screen, f"{OUT}/{PFX}_settings.png")
# Гильотина: одна линия импульса через центр поля, враги не нужны для вида
g.state = M.STATE_PLAYING
g.start_new_run(level_idx=0, diff_idx=0)
g.monsters = []
px, py = g.player.x, g.player.y
bm = {"x": px, "y": py, "dx": 1.0, "dy": 0.0, "len": 600.0, "base": 10.0, "t": 0.0}
g.evo_beams = []
g._guillotine_fire(bm)
for i in range(3):
    if hasattr(g, "_update_guillo_fx"):
        g._update_guillo_fx(1 / 60)
    g.draw()
    pygame.image.save(g.screen, f"{OUT}/{PFX}_guillo_{i}.png")
print("saved", OUT, PFX, "fx:", len(getattr(g, "guillo_fx", [])))
