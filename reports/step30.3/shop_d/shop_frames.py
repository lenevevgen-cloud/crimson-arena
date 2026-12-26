"""W2.9 часть 2, пункт D: кадры магазина улучшений (1280×720). Запуск: python shop_frames.py <корень_дерева> <папка_вывода>
Фиксированный сид, монеты 60 (часть карточек доступна, часть — нет), ранги: часть куплена."""
import os, random, sys, tempfile
ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, ROOT); os.chdir(tempfile.mkdtemp()); os.makedirs(OUT, exist_ok=True)
import pygame  # noqa: E402
import main as M  # noqa: E402
from shop import SHOP_POOL, ShopState  # noqa: E402

random.seed(5)
g = M.Game(); g.start_new_run(level_idx=0, diff_idx=0)
g.player.coins = 60
g.shop = ShopState()
g.shop.player = g.player
try:
    g.shop.roll() if hasattr(g.shop, "roll") else None
except Exception as e:  # noqa: BLE001
    print("roll:", e)
surf = pygame.Surface((1280, 720))
g.hud.draw_shop_screen(surf, g.player, g.shop, (5, 5))
pygame.image.save(surf, os.path.join(OUT, "shop_idle.png"))
# наведение на первую доступную карточку (подсветка)
surf2 = pygame.Surface((1280, 720))
hov = g.hud.shop_rects[4].center if hasattr(g.hud, "shop_rects") and len(g.hud.shop_rects) > 4 else (5, 5)
g.hud.draw_shop_screen(surf2, g.player, g.shop, hov)
pygame.image.save(surf2, os.path.join(OUT, "shop_hover.png"))
print("uids", [i.uid for i in SHOP_POOL])
