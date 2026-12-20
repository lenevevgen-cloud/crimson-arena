"""Шаг 30 (часть 2): скриншоты в бою — четыре новых вида, баннер презентации, тень веспы в полёте.

Кадры рисуются штатным g.draw() на игровом поле уровня 1 (без волн: монстры расставлены вручную).
Запуск: python reports/step30/shots_30.py  (из корня репозитория).
"""
import os
import sys
import tempfile

ROOT = "/home/user/crimson-arena"
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame  # noqa: E402

import main as M  # noqa: E402
import monsters as mon  # noqa: E402
import test_corpses as T  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30")


def place_camera(g, px: float, py: float) -> None:
    g.cam_x = px - 640
    g.cam_y = py - 360


def base_game():
    g = T._game()
    g.state = M.STATE_PLAYING
    px, py = 640.0, 360.0
    g.player.x, g.player.y = px, py
    place_camera(g, px, py)
    return g, px, py


def combat_new_kinds() -> None:
    g, px, py = base_game()
    g.monsters = [
        mon.Monster("burrower", px + 150, py - 70, elite=False),
        mon.Monster("resonator", px - 150, py - 60, elite=False),
        mon.Monster("wasp", px + 60, py + 130, elite=False),
        mon.Monster("collector", px - 60, py + 120, elite=False),
    ]
    g.monsters[2].z = 42.0  # веспа в облёте — видна тень
    for m in g.monsters:
        m.age = 1.0
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, "combat_new_kinds_30.png"))


def presentation_banner() -> None:
    g, px, py = base_game()
    g.monsters = [mon.Monster("burrower", px + 170, py - 40, elite=False)]
    g.monster_banner = {"mtype": "burrower", "t": 2.0}
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, "presentation_banner_30.png"))


def wasp_shadow() -> None:
    g, px, py = base_game()
    w = mon.Monster("wasp", px, py - 20, elite=False)
    w.z = 42.0
    g.monsters = [w]
    g.draw()
    box = pygame.Rect(int(px - 120), int(py - 150), 240, 200)
    crop = g.screen.subsurface(box).copy()
    pygame.image.save(pygame.transform.scale(crop, (480, 400)), os.path.join(OUT, "wasp_shadow_30.png"))


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((1280, 720))
    combat_new_kinds()
    presentation_banner()
    wasp_shadow()
    print("saved: combat_new_kinds_30.png, presentation_banner_30.png, wasp_shadow_30.png")
