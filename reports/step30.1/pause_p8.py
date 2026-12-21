"""Холодный старт: замер паузы от кадра «Готово» до первого кадра меню; проверка порядка _load_ui_sprites."""
import os, sys, tempfile, time
sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
os.chdir(tempfile.mkdtemp())
import pygame
pygame.display.set_mode((1280,720))
import loading as L
import hud
import main as M
assert hud._UI_SPRITES == {} or all(v is None for v in hud._UI_SPRITES.values()) or not hud._UI_SPRITES, "до Game спрайты уже заполнены"
t = {}
orig_present_done = {}
orig_run = L.run_loading
def timed_run(*a, **k):
    res = orig_run(*a, **k)
    t["done"] = time.perf_counter()
    t["frames"] = list(res.frames)[-2:]
    return res
L.run_loading = timed_run
orig_draw = M.Game.draw
first = {}
def timed_draw(self):
    if "draw" not in first:
        first["draw"] = time.perf_counter()
        first["ui_none"] = hud._UI_SPRITES.get("menu_background") is None
    return orig_draw(self)
M.Game.draw = timed_draw
t0 = time.perf_counter()
g = M.Game()
t["game"] = time.perf_counter()
g._handoff = g._handoff  # не сбрасываем: кадр перехода — часть паузы
g.state = M.STATE_MENU
g.draw()
print(f"window_total={t['done']-t0:.3f}s  done->game_init_end={t['game']-t['done']:.4f}s  done->first_menu_draw={first['draw']-t['done']:.4f}s")
print("last frames:", t["frames"])
print("menu_background is None at first draw:", first["ui_none"], " sprites loaded:", sum(1 for v in hud._UI_SPRITES.values() if v is not None), "/", len(hud._UI_SPRITES))
