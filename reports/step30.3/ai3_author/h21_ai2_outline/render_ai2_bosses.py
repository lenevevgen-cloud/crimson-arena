"""Ход 21: кадры ai2-боссов striker / swarm / final до и после снятия обводки P07.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h21_ai2_outline/render_ai2_bosses.py before|after
Вывод: <tag>/<роль>.png — строки: фаза I (walk, 4 кадра, вправо), фаза II (p2, 4 кадра, вправо); масштаб 2×; тёмный фон.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((64, 64))
import ai2_bosses as AB  # noqa: E402

ROLES = ("striker", "swarm", "final")
SCALE = 2
GAP = 6
BG = (38, 34, 44)
P07 = (242, 246, 255)


def white_count(surf: pygame.Surface) -> int:
    w, h = surf.get_size()
    n = 0
    for y in range(h):
        for x in range(w):
            p = surf.get_at((x, y))
            if p.a and (p.r, p.g, p.b) == P07:
                n += 1
    return n


def main() -> int:
    tag = sys.argv[1] if len(sys.argv) > 1 else "before"
    out_dir = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h21_ai2_outline", tag)
    os.makedirs(out_dir, exist_ok=True)
    report = {}
    for role in ROLES:
        sets = AB.build_role(role)
        rows = [("walk", sets["walk"]["right"]), ("p2", sets["p2"]["right"])]
        n = AB.NATIVE * SCALE
        canvas = pygame.Surface((4 * (n + GAP) + GAP, 2 * (n + GAP) + GAP))
        canvas.fill(BG)
        for r, (name, frames) in enumerate(rows):
            for c, f in enumerate(frames):
                canvas.blit(pygame.transform.scale(f, (n, n)), (GAP + c * (n + GAP), GAP + r * (n + GAP)))
        pygame.image.save(canvas, os.path.join(out_dir, f"{role}.png"))
        report[role] = {rn: [white_count(f) for f in frames] for rn, frames in rows}
    import json
    with open(os.path.join(out_dir, "white_px.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(tag, json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
