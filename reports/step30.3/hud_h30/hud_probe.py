"""Ход 30, задача 2 (рестайл HUD боя): кадры ДО/ПОСЛЕ. Запуск:
  /tmp/venv_arena/bin/python reports/step30.3/hud_h30/hud_probe.py <корень_кода> <папка_кадров>
Кадры: удар по HP (хвост), кольцо отката (идёт/готово), полоса босса (появление, полностью), расходники, кропы."""
import os
import sys
import tempfile

REPO = os.path.abspath(sys.argv[1])
OUT = os.path.abspath(sys.argv[2])
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
TMP = tempfile.mkdtemp()
os.chdir(TMP)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
from hud import HP_TAIL_S as H_TAIL_S  # noqa: E402
import monsters as MO  # noqa: E402
from save_manager import SaveManager  # noqa: E402

NEW = hasattr(pygame, "Surface") and os.path.exists(os.path.join(REPO, "hud.py")) and \
    "draw_dash_ring" in open(os.path.join(REPO, "hud.py"), encoding="utf-8").read()


def make_game(level=3):
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"progress_{level}.json"))
    g.save.unlocked_levels = 10
    g.player.max_hp = 100.0
    g.player.hp = 100.0
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g.update(1.0 / 60.0)
    return g


def boss(g, phase=1, frac=0.8):
    px, py = g.player.x, g.player.y
    b = MO.Monster("boss", px + 260, py - 40, hp_scale=1.0, speed_scale=1.0,
                   boss_profile=MO.BOSS_PROFILES.get(3, MO.BOSS_PROFILES[5]))
    b.wave_id = 0
    b.phase = phase
    b.hp = b.max_hp * frac
    return b


def save(g, name):
    pygame.image.save(g.screen, os.path.join(OUT, name))
    # увеличенные кропы: левая верхняя панель и нижняя левая (расходники)
    for tag, rect in (("crop_top_left", (0, 0, 330, 130)), ("crop_bottom_left", (0, 500, 330, 220))):
        sub = g.screen.subsurface(pygame.Rect(rect)).copy()
        big = pygame.transform.scale(sub, (sub.get_width() * 2, sub.get_height() * 2))
        pygame.image.save(big, os.path.join(OUT, name.replace(".png", f"_{tag}.png")))


# 1. удар по HP: кадр до удара и через кадр после удара 38 HP
g = make_game()
g.monsters = [boss(g, 1, 0.8)]
g.hud._hp_seen = None if hasattr(g.hud, "_hp_seen") else None
g.draw()
g.player.hp = 62.0
g.draw()
save(g, "hit_L03.png")                       # сразу после удара 100 → 62: хвост на полную
g.hud._hp_tail_t = pygame.time.get_ticks() / 1000.0 - H_TAIL_S - 0.01   # состарить удар на 0.5 с
g.draw()
save(g, "hit_L03_0p5s.png")                  # через 0.5 с: хвост погас

# 2. кольцо отката: откат идёт (≈60 %) и готово
if NEW:
    g = make_game()
    g.player.max_dash_charges = 1
    g.player.dash_charges = 0
    g.player.dash_cd_total = 1.65
    g.player.dash_cd_timer = 1.65 * 0.4
    g.draw()
    save(g, "ring_recharge.png")
    g = make_game()
    g.draw()
    save(g, "ring_ready.png")

# 3. полоса босса: появление (середина) и полностью
g = make_game()
g.monsters = [boss(g, 1, 0.8)]
g.hud._boss_alpha = 0.0
g.hud._hud_last = None
g.draw()
g.hud._boss_alpha = 0.5
g.draw()
save(g, "boss_fade_mid.png")
g.hud._boss_alpha = 1.0
g.draw()
save(g, "boss_full_p1.png")

# 4. расходники: все строки (аптечка, щит, орбита и замедление — приобретены)
g = make_game()
g.player.medkits = 2
g.player.shield_charges = 1
try:
    g.player.orbital_cd = 0.0
    g.player.slowmo_cd = 0.0
except Exception:
    pass
g.draw()
save(g, "consumables_L03.png")
print("frames", OUT, "new" if NEW else "before")
