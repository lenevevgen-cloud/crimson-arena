"""W1.3: кадры героя «в игре» — реальный Player.draw с ассетами из кода.

Запуск: HERO_REPO=<корень> python frames_hero.py <tag>   (tag: before | after)
  before — архив fb24fb6 (/tmp/hero_before), after — рабочее дерево.
Выход: hero_ingame_<tag>.png (состояния x направления на полах L01 и L06, x3), hero_ingame_<tag>.txt.
"""
import os
import sys

REPO = os.environ.get("HERO_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TAG = sys.argv[1] if len(sys.argv) > 1 else "after"
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("PYTHONUTF8", "1")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import player as PL  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE if REPO.startswith("/home/user/crimson-arena") else "/tmp"
ASSETS = A.generate_all_assets()
WEAPONS = ASSETS["weapons"]
MUZZLE = ASSETS.get("muzzle", {})
PS = ASSETS["player"]
FLOORS = [1, 6]
STATES = [
    ("ходьба", dict(moving=True, anim=(0.0, 1.0, 2.0, 3.0), shoot=False)),
    ("стойка", dict(moving=False, anim=(0.0,), shoot=False)),
    ("стрельба", dict(moving=False, anim=(0.0,), shoot=True)),
]
DIRS = ["right", "left", "up", "down"]
SCALE = 2
CELL = 150


def draw_one(bg, direction, state, anim_t, cls_sprites):
    p = PL.Player(640.0, 360.0)
    p.facing = direction
    p.moving = state["moving"]
    p.anim_timer = anim_t
    p.invuln_timer = 0.0
    p.dash_timer = 0.0
    p.hurt_blink = 0.0
    p.aim_angle = 0.0                      # прицел вправо: оружие к точке кисти (как в бою)
    if state["shoot"]:
        p.muzzle_timer = 0.05
        p.recoil = 4.0
    surf = bg.copy()
    cam_x, cam_y = p.x - 320, p.y - 180    # герой в центре кадра
    p.draw(surf, cam_x, cam_y, cls_sprites, WEAPONS, MUZZLE)
    return surf.subsurface(pygame.Rect(320 - CELL // 2, 180 - CELL // 2, CELL, CELL)).copy()


def main():
    cell_w, cell_h = CELL * SCALE, CELL * SCALE
    # строки: floor × state(×frames) ; колонки: направления
    rows = []
    for fl in FLOORS:
        bg = pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", f"bg_L{fl:02d}.png"))
        for sname, st in STATES:
            for a in st["anim"]:
                rows.append((fl, sname, a, bg, st))
    sheet = pygame.Surface((cell_w * len(DIRS), cell_h * len(rows) + 0))
    sheet.fill((18, 20, 28))
    font = pygame.font.Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    log = []
    for r, (fl, sname, a, bg, st) in enumerate(rows):
        for c, d in enumerate(DIRS):
            img = draw_one(bg, d, st, a, PS)
            big = pygame.transform.scale(img, (CELL * SCALE, CELL * SCALE))
            sheet.blit(big, (c * cell_w, r * cell_h))
            sheet.blit(font.render(f"L{fl:02d} · {sname} {int(a)} · {d}", True, (235, 240, 250)), (c * cell_w + 4, r * cell_h + 4))
            log.append(f"L{fl:02d} {sname} f{int(a)} {d}")
    out_png = os.path.join(OUT, f"hero_ingame_{TAG}.png")
    pygame.image.save(sheet, out_png)
    with open(os.path.join(OUT, f"hero_ingame_{TAG}.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(log) + "\n")
    print("saved", out_png, sheet.get_size())


if __name__ == "__main__":
    main()
