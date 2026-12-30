"""Ход 35, пересборка: вкладка «Бестиарий» кодекса (все записи открыты) с заданной папкой значков.

Запуск: python render_bestiary_tab.py <папка_значков> <файл.png>
Папка — bestiary_icons/ (после) или копия из HEAD (до). Каждый запуск — отдельный процесс (кэш карточек не мешает).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import bestiary as BS  # noqa: E402
import hud as H  # noqa: E402
import upgrades as U  # noqa: E402
import shop as S  # noqa: E402
import skilltree as ST  # noqa: E402
import evolutions as EV  # noqa: E402
from save_manager import SaveManager  # noqa: E402

icon_dir, out = sys.argv[1], sys.argv[2]
BS.BESTIARY_ICON_DIR = os.path.abspath(icon_dir)
assets = A.generate_all_assets()
save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "bestiary_progress.json"))
save.all_weapons_open = True
save.codex_upgrades = set(U.UPGRADE_ORDER)
save.codex_shop = set(S.SHOP_MAP.keys()) if hasattr(S, "SHOP_MAP") else set()
save.codex_skills = set(n.uid for n in ST.SKILL_NODES) if hasattr(ST, "SKILL_NODES") else set()
save.codex_monsters = set(list(BS.BESTIARY_MONSTERS) + [f"boss:{n}" for n in range(2, 11)])
save.codex_evolutions = set(e.uid for e in EV.EVOLUTIONS)
save.codex_seen = set(BS.NEW_TYPES)
hud = H.HUD(1280, 720)
surf = pygame.Surface((1280, 720))
hud.draw_codex(surf, save, 2, set(U.UPGRADE_ORDER), set(), assets["icons"], 0, assets["monsters"])
pygame.image.save(surf, out)
print("saved", out, "icons from", BS.BESTIARY_ICON_DIR)
