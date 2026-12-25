"""W1.3 (маркер, вариант А): кадр смерти в заморозке — реальный g.draw(), герой и маркер E2 под ногами.
Запуск: MARKER_REPO=<корень> python marker_frames.py <tag>   (before — архив ba23bd5, after — рабочее дерево).
Выход: marker_<tag>.png (кроп 120×100 вокруг героя, x4)."""
import os
import sys

REPO = os.environ.get("MARKER_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TAG = sys.argv[1] if len(sys.argv) > 1 else "after"
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

import test_corpses as T  # noqa: E402
import main as M  # noqa: E402

g = T._game()
g.state = M.STATE_PLAYING
g._fade_t = 0.0
g.player.x, g.player.y = 500.0, 400.0
g.draw()
g.player.hp = 0.0
g.update(1.0 / 60.0)
g.draw()
sx, sy = int(g.player.x - g.cam_x), int(g.player.y - g.cam_y)
crop = g.screen.subsurface(pygame.Rect(sx - 60, sy - 50, 120, 100)).copy()
out = pygame.transform.scale(crop, (480, 400))
dest = os.path.dirname(os.path.abspath(__file__)) if REPO.startswith("/home/user/crimson-arena") else "/tmp"
path = os.path.join(dest, f"marker_{TAG}.png")
pygame.image.save(out, path)
print("saved", path)
