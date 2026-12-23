import os, sys, tempfile, time
sys.path.insert(0, '/home/user/crimson-arena')
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init()
import main as M, camp as CP
g = M.Game(); g._handoff=None; g._fade_t=0.0
g.state = M.STATE_MENU; g._menu_activate("start")
scene = g.camp_scene
t0=time.perf_counter()
for i in range(120): scene.draw_fire(i/60.0)
dt=(time.perf_counter()-t0)/120
print("draw_fire mean ms", round(dt*1000,2))
t0=time.perf_counter()
for i in range(30): g.draw()
print("full camp draw mean ms", round((time.perf_counter()-t0)/30*1000,2))
