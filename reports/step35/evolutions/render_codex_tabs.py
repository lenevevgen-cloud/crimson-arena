"""Ход 35, п.3 (эволюции): кадры кодекса с открытыми эволюциями. Запуск: <префикс> как аргумент.
Вкладки 0 «Оружие и классы», 1 «Улучшения», 2 «Бестиарий» — все записи открыты (как codex_frames в N4), эволюции — все 10."""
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
import hud as H  # noqa: E402
import upgrades as U  # noqa: E402
import shop as S  # noqa: E402
import skilltree as ST  # noqa: E402
import evolutions as EV  # noqa: E402
from save_manager import SaveManager  # noqa: E402

prefix = sys.argv[1] if len(sys.argv) > 1 else "frame"
assets = A.generate_all_assets()
save = SaveManager(path=os.path.join(tempfile.gettempdir(), "h35_evo_progress.json"))
save.all_weapons_open = True
save.codex_upgrades = set(U.UPGRADE_ORDER)
save.codex_shop = set(S.SHOP_MAP.keys()) if hasattr(S, "SHOP_MAP") else set()
save.codex_skills = set(n.uid for n in ST.SKILL_NODES) if hasattr(ST, "SKILL_NODES") else set()
import bestiary as BS  # noqa: E402
save.codex_monsters = set(list(BS.BESTIARY_MONSTERS) + [f"boss:{n}" for n in range(2, 11)])
save.codex_evolutions = set(e.uid for e in EV.EVOLUTIONS)
hud = H.HUD(1280, 720)
icons = assets["icons"]
mons = assets["monsters"]
for tab in (0, 1, 2):
    surf = pygame.Surface((1280, 720))
    hud.draw_codex(surf, save, tab, set(U.UPGRADE_ORDER), set(), icons, 0, mons)
    pygame.image.save(surf, os.path.join(HERE, "previews", f"{prefix}_tab{tab}.png"))  # tab2 = бестиарий
    print("saved", f"{prefix}_tab{tab}.png")
