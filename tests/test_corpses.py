"""
Трупы монстров (шаг 28, задача B): короткий след смерти без хитбокса.
Труп не в self.monsters: не блокирует пули, не получает урона, не цель наведения и эффектов.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import main as M  # noqa: E402
from monsters import CORPSE_CAP, CORPSE_LIFE_S, Corpse, Monster  # noqa: E402
from save_manager import SaveManager  # noqa: E402

DT = 1.0 / 60.0


def _game() -> "M.Game":
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.corpses = []
    return g


def test_dead_monster_leaves_monsters_and_becomes_corpse() -> None:
    g = _game()
    m = Monster("zombie", g.player.x + 300.0, g.player.y, elite=False)
    g.monsters = [m]
    m.dead = True
    g.update(DT)
    assert m not in g.monsters, "мёртвый уходит из боя сразу"
    assert len(g.corpses) == 1 and isinstance(g.corpses[0], Corpse)
    assert abs(g.corpses[0].x - m.x) < 1e-6 and abs(g.corpses[0].y - m.y) < 1e-6


def test_corpse_expires_after_life() -> None:
    g = _game()
    g.monsters = [Monster("zombie", g.player.x + 300.0, g.player.y, elite=False)]
    g.monsters[0].dead = True
    g.update(DT)
    for _ in range(int(CORPSE_LIFE_S / DT) + 5):
        g.update(DT)
    assert g.corpses == [], "труп исчезает по сроку"


def test_corpse_has_no_hitbox_for_targeting_or_damage() -> None:
    g = _game()
    m = Monster("zombie", g.player.x + 300.0, g.player.y, elite=False)
    g.monsters = [m]
    m.dead = True
    g.update(DT)
    # труп не попадает в списки, по которым работают пули, наведение и эффекты
    assert all(not hasattr(c, "hp") and not hasattr(c, "take_damage") for c in g.corpses)
    assert not any(mm is g.corpses[0] for mm in g.monsters)


def test_cap_drops_oldest() -> None:
    g = _game()
    ms = []
    for i in range(CORPSE_CAP + 10):
        mm = Monster("zombie", g.player.x + 300.0 + i, g.player.y, elite=False)
        mm.dead = True
        ms.append(mm)
    g._spawn_corpses(ms)
    assert len(g.corpses) == CORPSE_CAP, len(g.corpses)
    assert abs(g.corpses[-1].x - ms[-1].x) < 1e-6, "новейший остаётся"
    assert abs(g.corpses[0].x - ms[10].x) < 1e-6, "старейшие (первые 10) убраны"


def test_new_run_clears_corpses() -> None:
    g = _game()
    g.monsters = [Monster("zombie", g.player.x + 300.0, g.player.y, elite=False)]
    g.monsters[0].dead = True
    g.update(DT)
    assert g.corpses
    g.start_new_run(level_idx=0, diff_idx=0)
    assert g.corpses == []


def test_draw_with_and_without_sprite() -> None:
    g = _game()
    surf = pygame.Surface((400, 300))
    frame = pygame.Surface((40, 40), pygame.SRCALPHA)
    frame.fill((200, 40, 40, 255))
    for age in (0.0, 0.05, 0.3, CORPSE_LIFE_S - 0.01):
        c = Corpse(100.0, 100.0, frame, 16.0)
        c.age = age
        c.draw(surf, 0.0, 0.0)
        c2 = Corpse(100.0, 100.0, None, 16.0)  # спрайта нет — круг-фолбэк
        c2.age = age
        c2.draw(surf, 0.0, 0.0)


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок трупов")


if __name__ == "__main__":
    main()
