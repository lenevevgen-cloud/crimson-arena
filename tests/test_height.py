"""Шаг 30 Z: поле высоты — тень, перелёт над препятствием, слои попаданий, лужи бьют только по земле,
наведение берёт летающего, у всех текущих монстров z = 0. Запуск: python tests/test_height.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import test_corpses as T  # noqa: E402
import weapons as W  # noqa: E402
from monsters import MONSTER_SPECS, Monster  # noqa: E402
from juice import FLY_Z_DEFAULT  # noqa: E402


def _flyer(x: float, y: float) -> Monster:
    m = Monster("zombie", x, y, elite=False)
    m.flying = True
    m.z = FLY_Z_DEFAULT
    return m


def test_only_wasp_flies() -> None:
    # шаг 30 M3: единственный летающий вид — Веспа; остальные наземные
    flyers = {k for k, spec in MONSTER_SPECS.items() if spec.flying}
    assert flyers == {"wasp"}, flyers
    assert Monster("zombie", 100.0, 100.0, elite=False).z == 0.0


def test_flyer_crosses_obstacle_ground_is_pushed() -> None:
    rect = pygame.Rect(480, 480, 80, 80)
    # центр на 2 px правее правого края препятствия (560): круг перекрывает стену
    ground = Monster("zombie", 562.0, 520.0, elite=False)
    fly = _flyer(562.0, 520.0)
    ground.update(0.0, 900.0, 900.0, 2000, 2000, [rect], [])
    fly.update(0.0, 900.0, 900.0, 2000, 2000, [rect], [])
    assert ground.x > 562.0, "наземный выталкивается из препятствия наружу"
    assert fly.x == 562.0, "летающий перелетает препятствие"


def test_puddle_hurts_ground_not_flyer() -> None:
    g = T._game()
    g.monsters.clear()
    ground = Monster("zombie", 600.0, 600.0, elite=False)
    fly = _flyer(600.0, 600.0)
    g.monsters.extend([ground, fly])
    hp0 = {id(ground): ground.hp, id(fly): fly.hp}
    g.puddles.append({"x": 600.0, "y": 600.0, "t": 2.0, "tick": 0.0, "r": 40.0, "dmg": 5.0,
                      "period": 0.1, "kind": "acid", "target": "monsters", "owner": "player"})
    g._update_puddles(0.2)
    assert ground.hp < hp0[id(ground)], "лужа бьёт наземного"
    assert fly.hp == hp0[id(fly)], "лужа не бьёт летающего"


def test_bullet_layers() -> None:
    b_all = W.make_bullet(W.WEAPONS["pistol"], 0.0, 0.0, 0.0, 10.0, 400.0)
    assert W.layer_ok(b_all, True) and W.layer_ok(b_all, False), "обычное оружие бьёт и летающих, и наземных"
    b_ground = b_all
    b_ground.hits_air = False
    assert not W.layer_ok(b_ground, True) and W.layer_ok(b_ground, False), "огонь по полу — только наземные"


def test_shadow_visible_under_flyer() -> None:
    g = T._game()
    m = _flyer(400.0, 400.0)
    surf = pygame.Surface((800, 800))
    surf.fill((60, 60, 60))
    m.draw(surf, 0.0, 0.0, g.assets["monsters"])
    under = surf.get_at((400, 402))
    assert under.r < 60 and under.g < 60, "тень под летающим темнее пола"


def test_homing_targets_flyer() -> None:
    fly = _flyer(300.0, 120.0)  # цель сбоку от курса: ракета летит вдоль +x
    b = W.make_bullet(W.WEAPONS["pistol"], 0.0, 0.0, 0.0, 10.0, 400.0)
    b.homing = 4.0
    before = b.vy
    W.steer_homing(b, [fly], 0.1)
    assert b.vy > before, "наведение поворачивает к летающему цели (вниз по экрану)"


def main() -> None:
    test_only_wasp_flies()
    test_flyer_crosses_obstacle_ground_is_pushed()
    test_puddle_hurts_ground_not_flyer()
    test_bullet_layers()
    test_shadow_visible_under_flyer()
    test_homing_targets_flyer()
    print("OK: test_height 6/6")


if __name__ == "__main__":
    main()
