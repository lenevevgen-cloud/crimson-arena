"""W2.10-E: кадры боя — класс ИИ3 (тело + оверлей оружия W3.5 по углу прицела), 4 класса × 3 направления прицела.
Запуск: python combat_frames.py <корень_дерева> <папка_вывода>. Фиксированные позиции, без кадра интерфейса."""
import os, sys, tempfile
ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, ROOT); os.chdir(tempfile.mkdtemp()); os.makedirs(OUT, exist_ok=True)
import math
import pygame  # noqa: E402
import main as M  # noqa: E402
from player import CHARACTER_CLASSES  # noqa: E402

pygame.init()
g = M.Game()
g.start_new_run(level_idx=0, diff_idx=0)
A = g.assets
W, H = 150, 150                       # окно кадра вокруг героя
AIMS = [("прицел вправо", 0.0, "right"), ("прицел вниз-вправо", math.radians(45), "right"), ("прицел влево", math.pi, "left")]
CIDS = ["rifleman", "saboteur", "drummer", "berserker"]
rows = []
for cid in CIDS:
    row = []
    for label, aim, facing in AIMS:
        p = g.player
        p.char_class = cid
        p.current_weapon = CHARACTER_CLASSES[cid].weapon
        if p.current_weapon not in p.owned_weapons:
            p.owned_weapons.append(p.current_weapon)
        p.x, p.y = 75.0, 75.0
        p.aim_angle = aim
        p.facing = facing
        p.moving = False
        p.recoil = 0.0
        p.muzzle_timer = 0.0
        p.invuln_timer = 0.0
        p.hurt_blink = 0.0
        p.dash_timer = 0.0
        surf = pygame.Surface((W, H))
        surf.fill((58, 64, 84))   # пол — средний тон ui2 (для видимости силуэта)
        p.draw(surf, 0.0, 0.0, g._player_frames(), A["weapons"], A.get("muzzle"))
        row.append(surf)
    rows.append((cid, row))
sheet = pygame.Surface((len(AIMS) * (W + 8) + 8, len(CIDS) * (H + 8) + 8))
sheet.fill((20, 22, 30))
for r, (cid, row) in enumerate(rows):
    for c, s in enumerate(row):
        sheet.blit(s, (8 + c * (W + 8), 8 + r * (H + 8)))
    pygame.image.save(pygame.transform.scale(row[0], (W * 2, H * 2)), os.path.join(OUT, f"{cid}_aim0.png"))
pygame.image.save(sheet, os.path.join(OUT, "combat_sheet.png"))
print("кадры:", os.listdir(OUT))
