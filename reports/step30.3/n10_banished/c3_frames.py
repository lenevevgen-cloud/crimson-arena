"""W2.9 часть 2: кадры экрана выбора улучшений (1280×720). Запуск: python c3_frames.py <корень_дерева> <папка_вывода>
Фиксированный сид выбора; курсор — пусто / на карточке 2 (приподнятость) / исключённая карточка (X)."""
import os, random, sys, tempfile
ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, ROOT); os.chdir(tempfile.mkdtemp()); os.makedirs(OUT, exist_ok=True)
import pygame  # noqa: E402
import main as M  # noqa: E402

def game(seed: int, pending: int = 1) -> M.Game:
    g = M.Game(); g.start_new_run(level_idx=0, diff_idx=0)
    random.seed(seed)
    g.player.pending_level_ups = pending
    g.upgrade_choices = g.player.upgrades.get_choices(3)
    g.state = M.STATE_UPGRADE
    return g

def shot(g, name, mouse):
    pygame.mouse.get_pos = lambda: mouse
    surf = pygame.Surface((1280, 720))
    g.hud.draw_upgrade_screen(surf, g.upgrade_choices, g.player, g.assets["icons"], mouse,
                              rerolls_left=g.rerolls_left, reroll_enabled=g._can_reroll(),
                              banish_left=g.player.upgrades.banish_left)
    pygame.image.save(surf, os.path.join(OUT, name + ".png"))
    print("кадр", name, "rects", [tuple(r) for r in g.hud.upgrade_rects][:3])

for seed, tag in ((3, "a"), (11, "b")):
    g = game(seed)
    shot(g, f"{tag}_idle", (5, 5))
    shot(g, f"{tag}_hover2", g.hud.upgrade_rects[1].center if g.hud.upgrade_rects else (640, 360))
g = game(3)
g.player.upgrades.banish(g.upgrade_choices[0].uid)  # исключённая карточка (X)
shot(g, "c_banished", (5, 5))
print("uids", [c.uid for c in game(3).upgrade_choices])

# эволюция в слоте 2 (карточка эволюции — тот же корпус, золотой контур)
from evolutions import EVOLUTIONS  # noqa: E402
g = game(3)
g.upgrade_choices[1] = EVOLUTIONS[0]
shot(g, "d_evolution", (5, 5))
