"""N5 (зам. 7): кадры вкладки «Бестиарий» и лист иконок монстров.
Два состояния: «всё встречено» (цвет) и «ничего не встречено» (силуэты). Лист — иконки ×2 из карточек.
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n5_bestiary/bestiary_frames.py <префикс>"""
import os, sys, tempfile
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
pygame.init(); pygame.display.set_mode((1280, 720))
import assets as A
import hud as H
import bestiary as B
import monsters as MON
from save_manager import SaveManager
prefix = sys.argv[1] if len(sys.argv) > 1 else "frame"
assets = A.generate_all_assets()
sprites = assets["monsters"]
hud = H.HUD(1280, 720)

def make_save(all_met: bool) -> SaveManager:
    save = SaveManager(path=os.path.join(tempfile.gettempdir(), f"n5_{int(all_met)}.json"))
    save.codex_monsters = set()
    save.codex_seen = set()
    if all_met:
        save.codex_monsters = set(m for m in B.BESTIARY_MONSTERS if m not in B.NEW_TYPES)
        save.codex_monsters |= {B.kill_key("boss", n) for n in MON.BOSS_PROFILES}
        save.codex_seen = set(B.NEW_TYPES)
    return save

for all_met in (True, False):
    save = make_save(all_met)
    surf = pygame.Surface((1280, 720))
    hud.draw_codex(surf, save, 2, set(), set(), assets["icons"], 0, sprites)
    name = f"{prefix}_{'met' if all_met else 'unmet'}.png"
    pygame.image.save(surf, os.path.join(HERE, name))
    print("saved", name)

# лист иконок ×2 (то, что видит игрок в карточке, 2× для читаемости)
save = make_save(True)
ents = B.entries(save)
cell = 2 * 72
cols = 6
rows = (len(ents) + cols - 1) // cols
sheet = pygame.Surface((cols * cell, rows * cell)); sheet.fill((28, 33, 46))
for i, e in enumerate(ents):
    s = hud._bestiary_sprite(e, sprites)
    s2 = pygame.transform.scale(s, (s.get_width() * 2, s.get_height() * 2))
    sheet.blit(s2, ((i % cols) * cell + 4, (i // cols) * cell + 4))
pygame.image.save(sheet, os.path.join(HERE, f"{prefix}_icons_x2.png"))
print("saved", f"{prefix}_icons_x2.png", "entries", len(ents))

# лист карточек: новые виды (с ролью и без) и бossы — то, что не попадает в первый экран
from hud import BEST_CARD_W, BEST_CARD_H
pick = [e for e in B.entries(make_save(True)) if e.mtype in B.NEW_TYPES or e.kind == B.KIND_BOSS][:8]
cw, ch = BEST_CARD_W + 16, BEST_CARD_H + 16
cards = pygame.Surface((2 * cw, ((len(pick) + 1) // 2) * ch)); cards.fill((12, 14, 20))
for i, e in enumerate(pick):
    r = pygame.Rect((i % 2) * cw + 8, (i // 2) * ch + 8, BEST_CARD_W, BEST_CARD_H)
    hud._paint_bestiary_card_focus(cards, r, e, sprites)
pygame.image.save(cards, os.path.join(HERE, f"{prefix}_cards_new_boss.png"))
print("saved", f"{prefix}_cards_new_boss.png", [e.name for e in pick])
