"""N2 (зам. 2): оверлей оружия — кадры на углах 0/45/90/135 и счёт уникальных спрайтов при свипе прицела.
До = тот же Player.draw с quantize_aim, подменённым тождественной функцией (это HEAD-формулы: поворот на точный угол).
После = рабочая копия (16 фиксированных углов, предрендер).
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n2_aim/render_n2.py"""
import os, sys, math, hashlib
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
pygame.init(); pygame.display.set_mode((10, 10))
import player as P
import assets as A
from weapons_w35 import build_all
from hero_vanguard import pick_frame  # noqa: F401  (импорт для совпадения окружения)

WEAPONS = build_all()
BODY = A._ai3_body_frames("rifleman")

def h(s): return hashlib.md5(pygame.image.tobytes(s, "RGBA")).hexdigest()[:10]

def render(weapon, deg, after):
    orig = P.quantize_aim
    if not after:
        P.quantize_aim = lambda d: d
    try:
        p = P.Player(100.0, 100.0)
        p.current_weapon = weapon
        p.aim_angle = math.radians(deg)
        p.dash_timer = 0.0; p.hurt_blink = 0.0; p.invuln_timer = 0.0; p.muzzle_timer = 0.0; p.recoil = 0.0
        surf = pygame.Surface((200, 200), pygame.SRCALPHA); surf.fill((0, 0, 0, 0))
        p.draw(surf, 0.0, 0.0, BODY, WEAPONS)
        return surf
    finally:
        P.quantize_aim = orig

def overlay_only(weapon, deg, after):
    """Только оверлей оружия: тело не рисуем — пустой кадр с тем же якорем."""
    orig = P.quantize_aim
    if not after:
        P.quantize_aim = lambda d: d
    try:
        p = P.Player(100.0, 100.0); p.current_weapon = weapon; p.aim_angle = math.radians(deg)
        p.dash_timer = p.hurt_blink = p.invuln_timer = p.muzzle_timer = p.recoil = 0.0
        empty = {"right": [pygame.Surface((68, 68), pygame.SRCALPHA)] * 8, "left": [pygame.Surface((68, 68), pygame.SRCALPHA)] * 8,
                 "up": [pygame.Surface((68, 68), pygame.SRCALPHA)] * 8, "down": [pygame.Surface((68, 68), pygame.SRCALPHA)] * 8}
        surf = pygame.Surface((200, 200), pygame.SRCALPHA); surf.fill((0, 0, 0, 0))
        p.draw(surf, 0.0, 0.0, empty, WEAPONS)
        return surf
    finally:
        P.quantize_aim = orig

lines = []
for weapon in ("missile", "shotgun"):
    for after in (False, True):
        hs = {h(overlay_only(weapon, d, after)) for d in range(0, 360)}
        lines.append(f"{weapon:8s} {'after ' if after else 'before'} уникальных кадров оверлея при свипе 0..359°: {len(hs)}")
    lines.append("")
    # лист: строка до (углы 0/45/90/135 и отрицательные), строка после
    angles = (0, 45, 90, 135)
    sheet = pygame.Surface((len(angles) * 230 + 10, 2 * 230 + 10)); sheet.fill((40, 44, 58))
    for row, after in enumerate((False, True)):
        for i, d in enumerate(angles):
            f = render(weapon, d, after)
            crop = f.subsurface(pygame.Rect(40, 40, 120, 120)).copy()
            sheet.blit(pygame.transform.scale(crop, (220, 220)), (i * 230 + 5, row * 230 + 5))
    pygame.image.save(sheet, os.path.join(HERE, f"aim_{weapon}_before_after.png"))
open(os.path.join(HERE, "counts.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
