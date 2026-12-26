"""W2.10-E: лист 4 классов ×4 (полный ИИ3 | тело без оружия). Запуск: python sheet.py"""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
pygame.init()
HERE = os.path.dirname(os.path.abspath(__file__))
C = ["vanguard", "recon", "cerberus", "specter"]
sheet = pygame.Surface((4 * 80 * 4 // 2 * 2 + 40, 2 * 80 * 4 + 40))
sheet.fill((28, 31, 46))
for row, folder in enumerate(["check_weapon_on", "base_body"]):
    for col, cid in enumerate(C):
        s = pygame.image.load(os.path.join(HERE, folder, cid + ".png"))
        s = pygame.transform.scale(s, (256, 256))
        sheet.blit(s, (20 + col * 276, 20 + row * 276))
pygame.image.save(sheet, os.path.join(HERE, "sheet_full_vs_body_x4.png"))
print("ok", sheet.get_size())
