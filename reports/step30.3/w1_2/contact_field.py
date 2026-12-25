"""W1.2 (п.11): контактный лист на игровом поле. Запуск из корня:
  /tmp/venv_arena/bin/python reports/step30.3/w1_2/contact_field.py
Выход: game_field.png — 13 типов игры (реальный бой, g.draw); ai2_field.png — 10 ролей + 5 боссов ai_art2
на том же поле (кадр idle, первый кадр); contact_sheet.png — оба кадра рядом.
Ничего в игре не подключается: скрипт только рисует. ai_art2 импортируется по пути файла.
"""
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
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

spec = importlib.util.spec_from_file_location("ai_sprites", os.path.join(REPO, "ai_art2", "ai_sprites.py"))
AI = importlib.util.module_from_spec(spec)
spec.loader.exec_module(AI)

GAME_TYPES = ["zombie", "sprinter", "tank", "spitter", "bomber", "shield", "toxic",
              "buffer", "burrower", "collector", "wasp", "resonator"]
# роль ai_art2 → тип игры (см. mapping.md); пять боссов — отдельно
AI_ROLES = [
    ("A flyer", AI.generate_flyer, "wasp"),
    ("B burrower", AI.generate_burrower, "burrower"),
    ("C shieldbearer", AI.generate_shieldbearer, "shield"),
    ("D amplifier", AI.generate_amplifier, "buffer"),
    ("E collector", AI.generate_collector, "collector"),
    ("F marksman", AI.generate_marksman, "spitter"),
    ("G lobber", AI.generate_lobber, "toxic"),
    ("H fan shooter", AI.generate_fan_shooter, "—"),
    ("I rammer", AI.generate_rammer, "tank"),
    ("J serpentine", AI.generate_serpentine_walker, "—"),
]
BOSSES = [
    ("boss 1 striker", AI.generate_boss_striker),
    ("boss 2 swarm", AI.generate_boss_swarm),
    ("boss 3 guillotine", AI.generate_boss_guillotine),
    ("boss 4 bulwark", AI.generate_boss_bulwark),
    ("boss 5 final", AI.generate_boss_final),
]


def first_frame(frames: dict) -> pygame.Surface:
    """Первый кадр состояния idle; если его нет — первое состояние без оверлеев/эффектов."""
    if "idle" in frames:
        return frames["idle"][0]
    skip = ("overlay", "shadow", "telegraph", "ring", "bag", "marker", "radius", "effect")
    for k, v in frames.items():
        if not any(w in k for w in skip) and v:
            return v[0]
    return next(iter(frames.values()))[0]


def make_game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, "progress.json"))
    g.save.unlocked_levels = 10
    g.player.max_hp = 100.0
    g.player.hp = 100.0
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g.update(1.0 / 60.0)
    return g


def slots(n_row: int, y: float, x0: float = 170.0, x1: float = 1110.0) -> list:
    step = (x1 - x0) / max(1, n_row - 1)
    return [(int(x0 + i * step), int(y)) for i in range(n_row)]


def label(surf: pygame.Surface, text: str, x: int, y: int) -> None:
    font = pygame.font.Font(None, 20)
    img = font.render(text, True, (235, 240, 250))
    bg = pygame.Surface((img.get_width() + 6, img.get_height() + 2))
    bg.fill((12, 14, 22))
    bg.blit(img, (3, 1))
    surf.blit(bg, (x - bg.get_width() // 2, y))


g = make_game()
for _ in range(240):  # ~4 с: баннер начала уровня уходит с поля
    g.update(1.0 / 60.0)
cam_x, cam_y = g.cam_x, g.cam_y
px, py = g.player.x, g.player.y
# фон поля без монстров
g.monsters = []
g.draw()
g.draw()  # второй кадр: переходный слой начала уровня уже не перекрывает поле
background = g.screen.copy()

# 1) игра: 13 типов в двух рядах (7 + 6), реальный g.draw()
row1 = slots(7, 215)
row2 = slots(6, 470)
placed = list(zip(GAME_TYPES, row1 + row2))
g.monsters = []
for mtype, (sx, sy) in placed:
    wx, wy = cam_x + sx, cam_y + sy
    if mtype == "boss":
        continue
    m = MO.Monster(mtype, wx, wy, hp_scale=1.0, speed_scale=1.0)
    m.wave_id = 0
    g.monsters.append(m)
g.draw()
game_field = g.screen.copy()
for mtype, (sx, sy) in placed:
    label(game_field, mtype, sx, sy + 34)
pygame.image.save(game_field, os.path.join(HERE, "game_field.png"))

# 2) ai_art2: 10 ролей + 5 боссов на том же фоне; роли — первый кадр idle, боссы — первый кадр первого состояния
ai_field = background.copy()
row1 = slots(5, 215)
row2 = slots(5, 380)
roles_pos = row1 + row2
for (name, gen, game_type), (sx, sy) in zip(AI_ROLES, roles_pos):
    img = first_frame(gen(seed=1))
    ai_field.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))
    label(ai_field, f"{name} -> {game_type}", sx, sy + 34)
boss_slots = slots(5, 520, 230, 1050)
for (name, gen), (sx, sy) in zip(BOSSES, boss_slots):
    frames = gen(seed=1)
    key = next((k for k in frames if k.endswith("_right") and "idle" in k), None)
    img = frames[key][0] if key else first_frame(frames)
    ai_field.blit(img, (sx - img.get_width() // 2, sy - img.get_height() // 2))
    label(ai_field, name, sx, sy + 68)
pygame.image.save(ai_field, os.path.join(HERE, "ai2_field.png"))

# 3) лист: два поля рядом (уменьшено до половины ширины каждое — для обзора)
sheet = pygame.Surface((1280 * 2 + 20, 720))
sheet.fill((20, 22, 30))
sheet.blit(game_field, (0, 0))
sheet.blit(ai_field, (1300, 0))
pygame.image.save(sheet, os.path.join(HERE, "contact_sheet.png"))
print("ok: game_field.png ai2_field.png contact_sheet.png")
