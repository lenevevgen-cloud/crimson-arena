"""N14 (ход 10): кадры «до/после» — иконки эволюций в кодексе и супер-оружие в бою.

Запуск (из корня репо, каждый режим — отдельным префиксом):
  PYTHONUTF8=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python reports/step30.3/N14_super/n14_frames.py <префикс>

Выход в reports/step30.3/N14_super/:
  <префикс>_codex_open_evo.png / _codex_closed_evo.png — кодекс, вкладка «Оружие и классы», прокрутка до конца (секция эволюций), открытые / закрытые
  <префикс>_codex_open_top.png / _codex_closed_top.png — то же с прокруткой 0 (оружие)
  <префикс>_battle_<uid>.png   — бой: герой с эволюционным оружием и её снарядом (полный кадр)
  <префикс>_battle_<uid>_x4.png — увеличенный фрагмент у героя (×4, nearest)
Фиксированные сиды; врагов нет; препятствия убраны.
"""
import os
import random
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import assets as A  # noqa: E402
import hud as H  # noqa: E402
import upgrades as U  # noqa: E402
import shop as S  # noqa: E402
import skilltree as ST  # noqa: E402
import main as M  # noqa: E402
from evolutions import EVOLUTIONS  # noqa: E402
from save_manager import SaveManager  # noqa: E402

PREFIX = sys.argv[1] if len(sys.argv) > 1 else "frame"
random.seed(1)
assets = A.generate_all_assets()


def codex_save(evo_open: bool) -> SaveManager:
    save = SaveManager(path=os.path.join(tempfile.gettempdir(), "n14_progress.json"))
    save.all_weapons_open = True
    save.codex_upgrades = set(U.UPGRADE_ORDER)
    save.codex_shop = set(S.SHOP_MAP.keys()) if hasattr(S, "SHOP_MAP") else set()
    save.codex_skills = set(n.uid for n in ST.SKILL_NODES) if hasattr(ST, "SKILL_NODES") else set()
    save.codex_evolutions = set(e.uid for e in EVOLUTIONS) if evo_open else set()
    return save


def codex_frames() -> None:
    hud = H.HUD(1280, 720)
    icons = assets["icons"]
    mons = assets["monsters"]
    for name, opened in (("codex_open", True), ("codex_closed", False)):
        # сначала — прокрутка до конца: секция «Эволюции» внизу вкладки «Оружие и классы»
        surf = pygame.Surface((1280, 720))
        hud.draw_codex(surf, codex_save(opened), 0, set(U.UPGRADE_ORDER), set(), icons, 10 ** 6, mons)
        mx = hud.codex_scroll_max
        pygame.image.save(surf, os.path.join(HERE, f"{PREFIX}_{name}_evo.png"))
        print("saved", f"{PREFIX}_{name}_evo.png", "scroll_max", mx)
        surf = pygame.Surface((1280, 720))
        hud.draw_codex(surf, codex_save(opened), 0, set(U.UPGRADE_ORDER), set(), icons, 0, mons)
        pygame.image.save(surf, os.path.join(HERE, f"{PREFIX}_{name}_top.png"))
        print("saved", f"{PREFIX}_{name}_top.png")


def battle_frame(uid: str, weapon: str) -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.gettempdir(), f"n14_{uid}.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g.player.evolved = {weapon: uid}
    g.player.current_weapon = weapon
    g.player.ammo[weapon] = 999
    g.player.aim_angle = -0.35
    g.player.fire_timer = 0.0
    bullets, _, _ = g.player.try_shoot()
    g.player_bullets.extend(bullets)
    g.monsters = []
    g.draw()
    pygame.image.save(g.screen, os.path.join(HERE, f"{PREFIX}_battle_{uid}.png"))
    cx, cy = int(g.player.x), int(g.player.y)
    sx, sy = g.screen.get_width() // 2, g.screen.get_height() // 2
    r = pygame.Rect(sx - 60, sy - 45, 200, 120).clip(g.screen.get_rect())
    crop = g.screen.subsurface(r).copy()
    pygame.image.save(pygame.transform.scale(crop, (r.w * 4, r.h * 4)),
                      os.path.join(HERE, f"{PREFIX}_battle_{uid}_x4.png"))
    print("saved", f"{PREFIX}_battle_{uid}.png", "bullets", len(bullets), "player", (cx, cy))


if __name__ == "__main__":
    codex_frames()
    for uid, weapon in (("last_word", "pistol"), ("meat_grinder", "shotgun"),
                        ("wildfire", "smg"), ("bastion", "minigun")):
        battle_frame(uid, weapon)
    print("DONE", PREFIX)
