"""Шаг 30.3, W0.1: числовой чек-лист обрезки HUD (ширины в px на 1280×720, масштаб ×2 для xs/sm)."""
import os
import sys
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame  # noqa: E402
pygame.init()
pygame.display.set_mode((1280, 720))
import hud_text as HT  # noqa: E402
import monsters as MO  # noqa: E402
from levels import LEVELS  # noqa: E402

PANEL_INNER_W = 236
FREE_W = (1280 - 274) - 304 - 16
out = []
out.append(f"Правая панель HUD: внутренняя ширина {PANEL_INNER_W}; левая панель кончается на 304; свободная зона между панелями {FREE_W}.")
out.append("")
out.append("| уровень | название sm, px | вид до | вид после |")
out.append("|---|---|---|---|")
for lvl in LEVELS:
    w = HT.measure(lvl.name, "sm")
    before = "в одну строку" if w <= PANEL_INNER_W else "обрезано «...»"
    after = "в одну строку" if w <= PANEL_INNER_W else "две строки (после «Уровень N:»)"
    out.append(f"| {lvl.name} | {w} | {before} | {after} |")
out.append("")
out.append("| босс | фаза I, px (name+фаза) | фаза II, px | вмещается в зону |")
out.append("|---|---|---|---|")
for num, prof in MO.BOSS_PROFILES.items():
    t1 = HT.measure(f"{prof.name} (ФАЗА I)", "xs")
    t2 = HT.measure(f"{prof.name} (ФАЗА II: ЯРОСТЬ)", "xs")
    fits = "да" if t2 + 16 <= FREE_W else "нет"
    out.append(f"| {num} {prof.name} | {t1} | {t2} | {fits} |")
out.append("")
out.append("До: в фазе II HP был в заголовке «— N/M» и обрезался «...» (п.24–26). После: HP — на полосе, имя с фазой целиком.")
txt = "\n".join(out) + "\n"
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "checklist.txt"), "w", encoding="utf-8").write(txt)
print(txt)
