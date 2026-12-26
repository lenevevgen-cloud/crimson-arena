"""J (W3.3) кадры до/после: сборщик относительно игрока (сцена сверху, кадр в момент t).
Запуск из корня репозитория или копии HEAD: python j_frames.py <label> <outdir>. Рисунок — Monster.draw без спрайтов."""
import math, os, sys
sys.path.insert(0, os.getcwd())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
pygame.init()
import monsters_new as MN
from monsters import Monster
LABEL, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
DT = 1.0 / 60.0
W, H = 640, 360
AW, AH = 1600, 1200
D = getattr(MN, "COLLECTOR_HOLD_D", 40.0)
EDGE = getattr(MN, "COLLECTOR_EDGE", 0.0)


def run(px, py, t_end, start=(800.0, 600.0)):
    m = Monster("collector", start[0], start[1], elite=False)
    n = int(t_end / DT)
    for _ in range(n):
        MN.update_collectors([m], [], DT)
        m.update(dt=DT, px=px, py=py, arena_w=AW, arena_h=AH, obstacles=[], enemy_bullets=[])
    return m


def frame(name, m, px, py, t, title):
    surf = pygame.Surface((W, H))
    surf.fill((34, 38, 52))
    cam_x = px - W / 2.0
    cam_y = py - H / 2.0
    # граница арены (ориентир)
    pygame.draw.rect(surf, (80, 88, 120), pygame.Rect(int(-cam_x), int(-cam_y), AW, AH), 2)
    if EDGE:
        pygame.draw.rect(surf, (60, 66, 92), pygame.Rect(int(-cam_x + EDGE), int(-cam_y + EDGE), AW - 2 * EDGE, AH - 2 * EDGE), 1)
    # кольцо D вокруг игрока (ориентир, пунктир)
    if D > 0:
        for k in range(0, 360, 6):
            a = math.radians(k)
            x = px + math.cos(a) * D - cam_x
            y = py + math.sin(a) * D - cam_y
            pygame.draw.circle(surf, (120, 200, 160), (int(x), int(y)), 1)
    pygame.draw.circle(surf, (235, 235, 235), (int(px - cam_x), int(py - cam_y)), 15)
    m.draw(surf, cam_x, cam_y, {})
    d = math.hypot(m.x - px, m.y - py)
    font = pygame.font.Font(None, 22)
    surf.blit(font.render(f"{title}  t={t:.0f} с  дистанция до игрока {d:.0f} px", True, (230, 230, 230)), (8, 6))
    pygame.image.save(surf, os.path.join(OUT, name))
    return d


if __name__ == "__main__":
    pygame.font.init()
    d1 = frame(f"{LABEL}_hold_t8.png", run(800.0, 600.0, 8.0), 800.0, 600.0, 8.0, f"{LABEL}: игрок в центре")
    d2 = frame(f"{LABEL}_corner_t12.png", run(60.0, 60.0, 12.0), 60.0, 60.0, 12.0, f"{LABEL}: игрок в углу")
    print(LABEL, "hold d=", round(d1, 1), "corner d=", round(d2, 1))
