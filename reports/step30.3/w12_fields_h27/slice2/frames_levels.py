"""W1.2, срез 2: кадры боя по каждому уровню (живая сцена), 10 слотов. Запуск:
  /tmp/venv_arena/bin/python frames_levels.py <корень_кода> <before|after>
Выход: reports/step30.3/w1_2/slice2/<mode>/L01.png … L10.png и bg_L01.png … bg_L10.png (логический кадр 1280×720).
Ряд 1 (y=230): shield, spitter, toxic, tank, buffer. Ряд 2 (y=470): zombie (W1.2a: стиль ai_art2), burrower, collector, wasp, resonator.
Wasp стоит в полёте (z = WASP_Z = 42), burrower — под землёй (холмик), остальные — на земле.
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
import monsters_new as MN  # noqa: E402

TYPES = ["shield", "spitter", "toxic", "tank", "buffer", "zombie", "burrower", "collector", "wasp", "resonator"]
SLOTS = [(230, 230), (430, 230), (640, 230), (850, 230), (1050, 230),
         (640, 470), (230, 470), (430, 470), (850, 470), (1050, 470)]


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
    for _ in range(240):  # баннер уровня уходит
        g.update(1.0 / 60.0)
    return g


def make_monster(mtype: str, x: float, y: float) -> "MO.Monster":
    m = MO.Monster(mtype, x, y, hp_scale=1.0, speed_scale=1.0)
    m.wave_id = 0
    m.facing = "right"
    m.elite = False  # без случайной ауры/ромба элиты: кадр детерминирован
    if mtype == "wasp":
        m.z = MN.WASP_Z  # в полёте, как в бою (тень рисует игра)
    return m


for level in range(1, 11):
    random.seed(1000 + level)  # детерминизм генераторов уровня и частиц
    g = make_game(level)
    g.player.hp = g.player.max_hp  # виньетка низкого HP не попадает в кадр (фон снимается при том же состоянии)
    cx, cy = g.cam_x, g.cam_y
    g.monsters = []
    for mtype, (sx, sy) in zip(TYPES, SLOTS):
        m = make_monster(mtype, cx + sx, cy + sy)
        g.monsters.append(m)
    g.player.hp = g.player.max_hp
    g.draw()
    g.draw()  # второй кадр: окно загрузки уровня уже не лежит поверх поля
    pygame.image.save(g.screen, os.path.join(OUT, f"L{level:02d}.png"))
    # контрольный проход без тени (решение автора, W1.2a): тень — отдельный слой juice под монстром, не силуэт.
    # Те же монстры, те же состояние и порядок отрисовки; подменяется только shadow_sprite (прозрачный 1×1).
    _shadow_real = MO.shadow_sprite
    MO.shadow_sprite = lambda rx: pygame.Surface((1, 1), pygame.SRCALPHA)
    try:
        g.draw()
        g.draw()
    finally:
        MO.shadow_sprite = _shadow_real
    pygame.image.save(g.screen, os.path.join(OUT, f"L{level:02d}_ns.png"))
    g.monsters = []
    g.player.hp = g.player.max_hp
    g.draw()
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, f"bg_L{level:02d}.png"))
    print("saved", MODE, level)
