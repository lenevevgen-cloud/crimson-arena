"""N7 (зам. 10): карточки улучшений «было → стало» — кадры до/после и замер контраста.
Запуск из корня: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n7_delta/delta_cards.py <префикс>"""
import os, sys, tempfile
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init(); pygame.display.set_mode((1280, 720))
import assets as A
import upgrade_screen_c3 as UC
import codex_icons
import upgrades as U
prefix = sys.argv[1] if len(sys.argv) > 1 else "frame"
HERE = os.path.dirname(os.path.abspath(__file__))
icons = A.generate_all_assets()["icons"]
# по одной карточке каждой категории (атака / защита / утилити), уровень 1 — видно «было → стало»
want = {"attack": None, "defense": None, "utility": None}
for upg in U.UPGRADE_POOL:
    cat = codex_icons.UPGRADE_ICON_SPEC.get(upg.uid, ("utility", ""))[0]
    if cat in want and want[cat] is None and not UC.is_evolution(upg) and UC._effect_pair(upg.uid, 1) is not None:
        want[cat] = upg
picks = [u for u in want.values() if u is not None]
surf = pygame.Surface((1280, 720)); surf.fill((20, 22, 30))
for i, upg in enumerate(picks):
    UC.paint_card(surf, 60 + i * 300, 120, upg, 1, False, icons.get(upg.uid), False, False, key_label=str(i + 1))
pygame.image.save(surf, os.path.join(HERE, f"{prefix}_cards.png"))
print("saved", f"{prefix}_cards.png", [(u.uid, UC._effect_pair(u.uid, 1)) for u in picks])
