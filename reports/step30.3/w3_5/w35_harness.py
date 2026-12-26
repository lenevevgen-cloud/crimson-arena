"""W3.5: эскизы 6 видов оружия, кадры «до/после» через Player.draw, чек героя с оружием по 10 полам.

Запуск:
  python w35_harness.py sketch            — лист эскизов (ствол вправо, ×4) и подписи DejaVu Sans -> sketch_weapons.png
  MON_REPO=<корень> python w35_harness.py frames <tag>   — before (архив HEAD) | after -> w35_ingame_<tag>.png
  python w35_harness.py check             — контраст героя с оружием (углы 0/90/180, отдача) по 10 полам -> check_w35.md
Контраст — метод check_visual.py (маска |Δ|≥12 в окне 128, кольцо 6 px, слот (640,470)).
"""
import math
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
import player as PL  # noqa: E402

NAMES = {"pistol": "пистолет", "laser": "лазер", "minigun": "миниган", "acid": "кислотный плеватель",
         "grenade": "гранатомёт", "cryo": "криопушка",
         "shotgun": "дробовик", "smg": "пистолет-пулемёт", "plasma": "плазменная винтовка", "missile": "ракетомёт"}
W35 = list(NAMES)
LEVELS = range(1, 11)
THRESH = 2.0
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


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


def sketch() -> None:
    from weapons_w35 import build_weapon
    cell = 200
    sheet = pygame.Surface((cell * 5, cell * 2 + 0))   # п.9: 10 видов, 5×2
    sheet.fill((18, 20, 28))
    font = pygame.font.Font(FONT, 14)
    for i, n in enumerate(W35):
        img = pygame.transform.scale(build_weapon(n), (32 * 4, 24 * 4))
        x, y = (i % 5) * cell, (i // 5) * cell
        sheet.blit(img, (x + (cell - img.get_width()) // 2, y + 36))
        sheet.blit(font.render(NAMES[n], True, (235, 240, 250)), (x + 6, y + 8))
    out = os.path.join(HERE, "sketch_weapons.png")
    pygame.image.save(sheet, out)
    print("saved", out)


def _player_at(aim_deg: float, shooting: bool):
    p = PL.Player(0.0, 0.0)
    p.aim_angle = math.radians(aim_deg)
    p.invuln_timer = 0.0
    p.dash_timer = 0.0
    p.hurt_blink = 0.0
    if shooting:
        p.muzzle_timer = 0.05
        p.recoil = 4.0
    return p


def _draw_on_canvas(weapon: str, aim_deg: float, shooting: bool, sprites: dict, weapons: dict) -> pygame.Surface:
    p = _player_at(aim_deg, shooting)
    p.current_weapon = weapon
    canvas = pygame.Surface((128, 128), pygame.SRCALPHA)
    canvas.fill((0, 0, 0, 0))
    p.x, p.y = 64.0, 64.0          # центр холста = точка героя
    p.draw(canvas, 0.0, 0.0, sprites, weapons, {})
    return canvas


def frames(tag: str) -> None:
    arts = A.generate_all_assets()
    sprites, weapons = arts["player"], arts["weapons"]
    bg = pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", "bg_L01.png"))
    cells = []
    for n in W35:
        for aim, shoot in ((0.0, False), (0.0, True), (90.0, False), (180.0, False)):
            c = _draw_on_canvas(n, aim, shoot, sprites, weapons)
            fr = bg.subsurface(pygame.Rect(640 - 64, 470 - 64, 128, 128)).copy()
            fr.blit(c, (0, 0))
            cells.append(pygame.transform.scale(fr, (256, 256)))
    cols = 4
    sheet = pygame.Surface((256 * cols, 256 * ((len(cells) + cols - 1) // cols)))
    for i, c in enumerate(cells):
        sheet.blit(c, ((i % cols) * 256, (i // cols) * 256))
    dest = HERE if REPO.startswith("/home/user/crimson-arena") else "/tmp"
    out = os.path.join(dest, f"w35_ingame_{tag}.png")
    pygame.image.save(sheet, out)
    print("saved", out, sheet.get_size())


def check() -> None:
    arts = A.generate_all_assets()
    sprites, weapons = arts["player"], arts["weapons"]
    cases = [(n, aim, sh) for n in W35 for aim, sh in ((0.0, False), (0.0, True), (90.0, False), (180.0, False))]
    lines = ["# W3.5: контраст героя с оружием к 10 полам (метод check_visual.py, слот (640,470))", "",
             "| вид | углы/состояние | " + " | ".join(f"L{l:02d}" for l in LEVELS) + " | min | итог |",
             "|---|---|" + "---|" * 10 + "---|---|"]
    worst = (9e9, "")
    fails = 0
    for n, aim, sh in cases:
        c = _draw_on_canvas(n, aim, sh, sprites, weapons)
        vals = [contrast(c, l) for l in LEVELS]
        ok = min(vals) >= THRESH
        fails += 0 if ok else 1
        if min(vals) < worst[0]:
            worst = (min(vals), f"{NAMES[n]} {int(aim)}° {'отдача' if sh else 'покой'}")
        lines.append(f"| {NAMES[n]} | {int(aim)}°, {'отдача' if sh else 'покой'} | " + " | ".join(f"{v:.2f}" for v in vals)
                     + f" | {min(vals):.2f} | {'PASS' if ok else 'FAIL'} |")
    lines += ["", f"Минимум: **{worst[0]:.2f}** ({worst[1]}); FAIL: {fails} из {len(cases)}. Порог ≥2:1.", ""]
    with open(os.path.join(HERE, "check_w35.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    if mode == "sketch":
        sketch()
    elif mode == "frames":
        frames(sys.argv[2] if len(sys.argv) > 2 else "after")
    else:
        check()
