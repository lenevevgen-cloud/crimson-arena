"""Ход 35, п.2 (резонатор): сверка масштаба кадров sheet-06 (нижний ряд, 9 кадров) с героем 68 px и обычным зомби ×2.
Кадры — нативный размер авторского листа (без пересэмплирования). Решение о масштабе — за автором.
Запуск: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step35/resonator/scale_check.py"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402

d = A.generate_all_assets()
hero = d["player_classes"]["rifleman"]["down"][8]
zombie = d["monsters"]["zombie"]["down"][0] if isinstance(d["monsters"].get("zombie"), dict) else d["monsters"]["zombie"][0]
frames = [pygame.image.load(p).convert_alpha() for p in sorted(glob.glob(os.path.join(HERE, "frames", "res_*.png")))]
W = 1280
bg = (34, 30, 38)
surf = pygame.Surface((W, 330))
surf.fill(bg)
font = pygame.font.Font(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 16)
surf.blit(font.render("Нативный размер кадров sheet-06 (нижний ряд) — рядом с героем 68 px и зомби ×2 (тело 52×70)", True, (230, 230, 230)), (10, 8))
x = 10
for i, f in enumerate(frames):
    surf.blit(f, (x, 300 - f.get_height()))
    surf.blit(font.render(str(i), True, (200, 200, 200)), (x, 306))
    x += f.get_width() + 12
hx = 1280 - 260
surf.blit(hero, (hx, 300 - hero.get_height()))
surf.blit(font.render("герой 68", True, (200, 200, 200)), (hx, 306))
surf.blit(zombie, (hx + 110, 300 - zombie.get_height() * 1))
surf.blit(font.render("зомби ×2", True, (200, 200, 200)), (hx + 110, 306))
p = os.path.join(HERE, "previews", "scale_check_native.png")
pygame.image.save(surf, p)
print("frames", [f.get_size() for f in frames], "zombie", zombie.get_size(), "saved", os.path.relpath(p, ROOT))
