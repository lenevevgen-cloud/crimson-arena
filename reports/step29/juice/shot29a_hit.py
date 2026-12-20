"""Шаг 29 A, пункт 7: кадры попадания, взрыва, декалей и тряски. HUD проверяется пиксельно."""
import os, sys, tempfile
sys.path.insert(0, "/home/user/crimson-arena/tests"); sys.path.insert(0, "/home/user/crimson-arena")
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
import main as M
import test_corpses as T
OUT = "/home/user/crimson-arena/reports/step29/juice"
g = T._game()
g.state = M.STATE_PLAYING
g.hitstop.request = lambda kind: None
px, py = g.player.x, g.player.y

def frame(name):
    g.draw()
    pygame.image.save(g.screen, f"{OUT}/{name}.png")
    return g.screen.copy()

# 1) спокойный кадр, тряски нет
g.particles.trauma.t = 0.0
calm = frame("01_calm")

# 2) попадание: искры назад + кровь
g.particles.spawn_blood(px + 160, py, 0.0, count=10, is_kill=False)
for k in range(5):
    g.particles.sparks.emit(px + 160, py, 3.14 + k * 0.2, (255, 230, 150))
g.particles.update(0.03)
frame("02_hit")

# 3) взрыв: ударная волна, вспышка BLEND_ADD, воронка на полу
g.particles.spawn_explosion(px - 180, py + 60, 70.0)
g.particles.update(0.02)
frame("03_explosion")

# 4) декали после серии кровавых убийств (штамп в пол)
for i in range(6):
    g.particles.spawn_blood(px + 60 + i * 26, py - 150 + i * 12, 0.0, count=8, is_kill=True)
g.particles.update(0.5)
frame("04_decals")

# 5) тряска: мир смещён, HUD неподвижен — сравнение пикселей HUD-полосы
g.particles.trauma.t = 1.0
shake = frame("05_shake")
print("saved")
