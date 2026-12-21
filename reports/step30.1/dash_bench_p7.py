"""Микро-замер кадра рывка: player.draw + частицы следа + силуэты (если есть). Только для сравнения до/после."""
import os, sys, time, tempfile, statistics
ROOT = "/home/user/crimson-arena"
sys.path.insert(0, ROOT)
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init()
screen = pygame.display.set_mode((1280, 720))
import assets as A
from player import Player
from particles import ParticleSystem
a = A.generate_all_assets()
p = Player(400.0, 400.0)
ps = ParticleSystem()
has_sil = hasattr(ps, "draw_dash_silhouettes")
frames = a["player"]
weapons, muzzle = a["weapons"], a["muzzle"]
times = []
dt = 1 / 60
p.start_dash(1.0, 0.0)
for f in range(4000):
    if p.dash_timer <= 0:
        p.dash_charges = 9; p.start_dash(1.0, 0.0)
    t0 = time.perf_counter()
    p.update(dt, pygame.key.get_pressed(), (640, 360), 4000, 4000, [])
    if p.dash_timer > 0:
        if has_sil:
            ps.spawn_dash_trail(p.x, p.y, p.current_frame(frames))
        else:
            ps.spawn_dash_trail(p.x, p.y)
    ps.update(dt)
    if has_sil:
        ps.draw_dash_silhouettes(screen, 0, 0)
    p.draw(screen, 0, 0, frames, weapons, muzzle)
    ps.draw_particles(screen, 0, 0)
    times.append((time.perf_counter() - t0) * 1000)
    if f % 60 == 0 and p.dash_timer > 0:
        pass
times.sort()
print(f"sil={has_sil} n={len(times)} mean={statistics.mean(times):.4f} ms p50={times[len(times)//2]:.4f} p99={times[int(len(times)*0.99)]:.4f} max={times[-1]:.3f}")
