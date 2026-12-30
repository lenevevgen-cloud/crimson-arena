"""Ход 31, п.2 (и п.4): превью боя на ИМПОРТНОЙ арене — старт, движение, монстры поверх спрайтов, упор в стену.

ВНИМАНИЕ: арена — фикстура механики (tests/arena_pack_fixture.py): кроп авторского кадра, тайлы crate/pillar,
синтетическая маска. Это НЕ набор лаборатории (его в репозитории нет, см. отчёт хода 31).

Запуск из корня:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step30.4/arena_import_h31/render_import_preview.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import test_arena_pack_runtime as TP  # noqa: E402
from monsters import Monster  # noqa: E402
import main as M  # noqa: E402

OUT = os.path.join(HERE, "previews")
DT = 1.0 / 60.0
HELD = set()


def fake_keys():
    return TP._Keys(HELD)


def run(g, seconds, held):
    HELD.clear()
    HELD.update(held)
    for _ in range(int(seconds / DT)):
        g.update(DT)
    g.draw()


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    pygame.key.get_pressed = fake_keys  # ввод для g.update
    os.makedirs(OUT, exist_ok=True)
    with TP.level0_as_pack():
        g = TP._game()
        g.state = M.STATE_PLAYING
        # монстры: обычные роли поля; старт на проходимых местах, мимо блоков маски
        for (x, y, role) in ((560, 200, "zombie"), (900, 330, "tank"), (420, 520, "sprinter")):
            g.monsters.append(Monster(role, float(x), float(y), hp_scale=1.0, speed_scale=1.0))
        g.player.x, g.player.y = g.level_rt.start_point()
        g._update_camera()
        g.draw()
        pygame.image.save(g.screen, os.path.join(OUT, "01_start.png"))
        run(g, 1.0, {pygame.K_d})                 # движение вправо, монстры идут к игроку
        pygame.image.save(g.screen, os.path.join(OUT, "02_moving.png"))
        # упор в стену — без монстров: их контактный толчок сносит игрока (это механика, не граница)
        g.monsters.clear()
        run(g, 6.0, {pygame.K_a})                 # упор влево — в стену по периметру маски (игрок доходит за ~3.3 с)
        pygame.image.save(g.screen, os.path.join(OUT, "03_wall_contact.png"))
        print(f"wall contact: player x={g.player.x:.1f} (маска 34 px + радиус {g.player.radius:g} = {34 + g.player.radius:g})")
    print("saved", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
