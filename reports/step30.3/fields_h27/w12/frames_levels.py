"""W1.2 срез 3: босс по уровням (10 уровней), фаза I и фаза II, с контрольным проходом без тени (STANDARD_masks.md).
Запуск: /tmp/venv_arena/bin/python frames_levels.py <корень_кода> <before|after>
Выход: slice3/<mode>/L{nn}_p1.png, L{nn}_p1_ns.png, L{nn}_p2.png, L{nn}_p2_ns.png, bg_L{nn}.png (логический кадр 1280×720).
Босс стоит в слоте (640, 330); фаза задаётся m.phase. Телеграфы босса рисует игра (состояние tg_left сброшено).
"""
import os
import random
import sys
import tempfile

CODE = os.path.abspath(sys.argv[1])
MODE = sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, MODE)
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, CODE)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
TMP = tempfile.mkdtemp()
os.chdir(TMP)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import monsters as MO  # noqa: E402
from save_manager import SaveManager  # noqa: E402

SLOT = (640, 330)


def make_game(level: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"p{level}.json"))
    g.save.unlocked_levels = 10
    g.player.max_hp = 100.0
    g.player.hp = 100.0
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    for _ in range(240):
        g.update(1.0 / 60.0)
    return g


def make_boss(level: int, x: float, y: float, phase: int) -> "MO.Monster":
    prof = MO.BOSS_PROFILES.get(level, MO.BOSS_PROFILES[5])
    m = MO.Monster("boss", x, y, hp_scale=1.0, speed_scale=1.0, boss_profile=prof)
    m.wave_id = 0
    m.facing = "right"
    m.elite = False
    m.phase = phase
    m.anim_timer = 0.0
    return m


def shot(g, name):
    g.draw()
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, name))


for level in range(1, 11):
    random.seed(2000 + level)
    g = make_game(level)
    g.player.hp = g.player.max_hp
    cx, cy = g.cam_x, g.cam_y
    # фон без босса (и без HUD-полосы босса, которая появляется только при боссе в списке)
    g.monsters = []
    g.draw()
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, f"bg_L{level:02d}.png"))
    for phase in (1, 2):
        random.seed(2000 + level)
        g.monsters = [make_boss(level, cx + SLOT[0], cy + SLOT[1], phase)]
        g.player.hp = g.player.max_hp
        shot(g, f"L{level:02d}_p{phase}.png")
        # контрольный проход: тот же кадр без тени (тень босса не рисуется; проход для единообразия стандарта)
        # контрольный проход (STANDARD_masks.md): без тени и без ауры фазы II — отдельных слоёв игры вокруг босса.
        # Аура — кольцо (235,45,70) толщиной 3 px в Monster.draw; подмена вызова pygame.draw.circle только для него.
        _real = MO.shadow_sprite
        _circle = pygame.draw.circle
        MO.shadow_sprite = lambda rx: pygame.Surface((1, 1), pygame.SRCALPHA)

        def _no_aura(surf, color, center, radius, width=0, *a, **k):
            if tuple(color)[:3] == (235, 45, 70) and width == 3:
                return None
            return _circle(surf, color, center, radius, width, *a, **k)
        pygame.draw.circle = _no_aura
        try:
            shot(g, f"L{level:02d}_p{phase}_ns.png")
        finally:
            MO.shadow_sprite = _real
            pygame.draw.circle = _circle
    g.monsters = []
    print("saved", MODE, level)
