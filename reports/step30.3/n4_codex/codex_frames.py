"""N4 (зам. 3): кадры кодекса — вкладки «Улучшения», «Оружие и классы», «Бестиарий» при полном открытии.
Прогресс: все улучшения/товары/узлы/оружие/классы/эволюции/монстры открыты (тест на худший случай обрезки).
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n4_codex/codex_frames.py <префикс_имени>"""
import os, sys, tempfile
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
pygame.init(); pygame.display.set_mode((1280, 720))
import assets as A
import hud as H
import upgrades as U
import shop as S
import skilltree as ST
from save_manager import SaveManager
prefix = sys.argv[1] if len(sys.argv) > 1 else "frame"
assets = A.generate_all_assets()
save = SaveManager(path=os.path.join(tempfile.gettempdir(), "n4_progress.json"))
save.all_weapons_open = True
save.codex_upgrades = set(U.UPGRADE_ORDER)
save.codex_shop = set(S.SHOP_MAP.keys()) if hasattr(S, "SHOP_MAP") else set()
save.codex_skills = set(n.uid for n in ST.SKILL_NODES) if hasattr(ST, "SKILL_NODES") else set()
save.codex_monsters = set(["zombie", "boss:1", "boss:2", "boss:3", "boss:4", "boss:5", "boss:6", "boss:7", "boss:8", "boss:9", "boss:10"])
save.codex_evolutions = set()
hud = H.HUD(1280, 720)
icons = assets["icons"]
mons = assets["monsters"]
for tab in (0, 1, 2):
    surf = pygame.Surface((1280, 720))
    hud.draw_codex(surf, save, tab, set(U.UPGRADE_ORDER), set(), icons, 0, mons)
    pygame.image.save(surf, os.path.join(HERE, f"{prefix}_tab{tab}.png"))
    print("saved", f"{prefix}_tab{tab}.png")
