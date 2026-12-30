"""Ход 35, п.3: секция «Эволюции» кодекса (вкладка «Оружие и классы», арсенал) — все 10 открыты.
Запуск: .venv/bin/python reports/step35/evolutions/render_evo_section.py <префикс>. Панель — как в кодексе (1120×455 под меню)."""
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
import codex  # noqa: E402
import evolutions as EV  # noqa: E402
from save_manager import SaveManager  # noqa: E402

prefix = sys.argv[1] if len(sys.argv) > 1 else "frame"
assets = A.generate_all_assets()
save = SaveManager(path=os.path.join(tempfile.gettempdir(), "h35_evo_section.json"))
save.all_weapons_open = True
save.codex_evolutions = set(e.uid for e in EV.EVOLUTIONS)
hud = H.HUD(1280, 720)
icons = assets["icons"]
evs = codex.evolution_arsenal_entries(save)
surf = pygame.Surface((1280, 720))
surf.fill((18, 20, 28))
panel = pygame.Rect(80, 165, 1120, 455)
pygame.draw.rect(surf, (28, 32, 42), panel, border_radius=8)
paint = lambda s, r, e: hud._paint_arsenal_card(s, r, e, icons.get("evo:" + e.uid))
hud._draw_codex_grid(surf, panel, [(f"Эволюции: открыто {codex.count_arsenal_open(evs)} из {len(evs)}",
                                    evs, paint, 2, H.BEST_CARD_W, H.ARSENAL_E_H)], 0, top_pad=56)
out = os.path.join(HERE, "previews", f"{prefix}_evo_section.png")
pygame.image.save(surf, out)
print("saved", os.path.relpath(out, ROOT), "entries", len(evs))
