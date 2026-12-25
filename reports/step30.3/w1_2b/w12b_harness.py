"""W1.2b: чек-скрипт по 10 полам и кадры «до/после» для bomber, resonator, холмика burrower.

Кадры берутся из словаря спрайтов, который реально использует игра (assets.generate_all_assets()['monsters']),
и рисуются через настоящий Monster.draw (логика не трогается).
Запуск:
  python w12b_harness.py check            — чек: контраст кадров к 10 полам, пороги 2:1, пишет check_w12b.md
  MON_REPO=<корень> python w12b_harness.py frames <tag>  — кадры: tag before (архив HEAD) | after (рабочее дерево)
Контраст — метод check_visual.py (маска |Δ|≥12 в окне 128, кольцо 6 px, слот (640,470)).
"""
import os
import sys

REPO = os.environ.get("MON_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402

THRESH = 2.0
LEVELS = range(1, 11)


def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def contrast(sprite, level):
    bg_surf = pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", f"bg_L{level:02d}.png"))
    bg = pygame.surfarray.array3d(bg_surf).astype(np.int16).transpose(1, 0, 2)
    s = bg_surf.copy()
    sx, sy = 640, 470
    s.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height() // 2))
    a = pygame.surfarray.array3d(s).astype(np.int16).transpose(1, 0, 2)
    m = np.abs(a - bg).sum(axis=2) >= 12
    win = np.zeros_like(m)
    win[sy - 64:sy + 64, sx - 64:sx + 64] = True
    m2 = m & win
    ys, xs = np.nonzero(m2)
    if len(xs) == 0:
        return 0.0
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    ring = np.zeros_like(m)
    ring[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = True
    ring &= ~m2
    return ratio(a[m2].mean(axis=0), bg[ring].mean(axis=0))


def check() -> None:
    mons = A.generate_all_assets()["monsters"]
    cases = [("bomber · walk 1 (вправо)", mons["bomber"]["right"][0]),
             ("bomber · walk 3 (вправо)", mons["bomber"]["right"][2]),
             ("resonator · кадр 1", mons["resonator_idle"][0]),
             ("resonator · кадр 2", mons["resonator_idle"][1]),
             ("burrower_mound · кадр 1", mons["burrower_mound"][0]),
             ("burrower_mound · кадр 2", mons["burrower_mound"][1])]
    lines = ["# W1.2b: контраст внедрённых кадров к 10 полам (метод check_visual.py, слот (640,470))", "",
             "| кадр | " + " | ".join(f"L{l:02d}" for l in LEVELS) + " | min | итог |",
             "|---|" + "---|" * 10 + "---|---|"]
    fails = 0
    for name, img in cases:
        vals = [contrast(img, l) for l in LEVELS]
        ok = min(vals) >= THRESH
        fails += 0 if ok else 1
        lines.append(f"| {name} | " + " | ".join(f"{v:.2f}" for v in vals) + f" | {min(vals):.2f} | {'PASS' if ok else 'FAIL'} |")
    # чистота пикселей: 0 чистого #000000; поле: крайний ряд/столбец холста пуст
    black = 0
    border = 0
    for _, img in cases:
        w, h = img.get_size()
        for y in range(h):
            for x in range(w):
                c = img.get_at((x, y))
                if c.a and (c.r, c.g, c.b) == (0, 0, 0):
                    black += 1
        if any(img.get_at((x, 0)).a or img.get_at((x, h - 1)).a for x in range(w)) or \
           any(img.get_at((0, y)).a or img.get_at((w - 1, y)).a for y in range(h)):
            border += 1
    lines += ["", f"Пиксели #000000: {black} (ожидается 0). Кадры с контуром у края холста: {border} (ожидается 0).",
              f"Итог: {'все PASS' if fails == 0 and black == 0 and border == 0 else 'есть FAIL'} (порог ≥2:1 по всем полам)."]
    with open(os.path.join(HERE, "check_w12b.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def frames(tag: str) -> None:
    mons = A.generate_all_assets()["monsters"]
    bgs = [pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", f"bg_L{l:02d}.png")) for l in (1, 6)]
    rows = []
    for bg in bgs:
        for mtype, burrowed in (("bomber", False), ("resonator", False), ("burrower", True)):
            for k in range(4 if mtype == "bomber" else 2):
                surf = bg.copy()
                m = MO.Monster(mtype, 640.0, 360.0, hp_scale=1.0, speed_scale=1.0)
                m.anim_timer = k * 0.2
                if mtype == "burrower":
                    m.burrowed = burrowed
                m.draw(surf, 0.0, 0.0, mons)
                rows.append(surf.subsurface(pygame.Rect(640 - 60, 360 - 60, 120, 120)).copy())
    cols = 4
    out_w = 120 * 2 * cols
    out_h = 120 * ((len(rows) + cols - 1) // cols) * 2
    sheet = pygame.Surface((out_w, out_h))
    sheet.fill((18, 20, 28))
    for i, r in enumerate(rows):
        sheet.blit(pygame.transform.scale(r, (240, 240)), ((i % cols) * 240, (i // cols) * 240))
    dest = HERE if REPO.startswith("/home/user/crimson-arena") else "/tmp"
    path = os.path.join(dest, f"w12b_ingame_{tag}.png")
    pygame.image.save(sheet, path)
    print("saved", path, sheet.get_size())


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "frames":
        frames(sys.argv[2] if len(sys.argv) > 2 else "after")
    else:
        check()
