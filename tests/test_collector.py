"""Шаг 30 M4: Сборщик дропа — характеристики, выбор оружия на полу, канал 1.5 с, стаггер сбрасывает канал,
кража (один предмет), движение с украденным к игроку, выпадение при смерти с таймером 20 с, без контакта,
предел на поле, локальный RNG цикла.
Запуск: python tests/test_collector.py.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import monsters_new as MN  # noqa: E402
import test_corpses as T  # noqa: E402
from levels import LevelRuntime  # noqa: E402
from main import WEAPON_FLOOR_TTL  # noqa: E402
from monsters import MONSTER_SPECS, Monster, Pickup  # noqa: E402

DT = 1.0 / 60.0
ARENA = (1800, 1300)


def _col(x: float, y: float) -> Monster:
    return Monster("collector", x, y, elite=False)


def _wpn(x: float, y: float, wid: str = "smg") -> Pickup:
    return Pickup(x=x, y=y, kind=f"weapon:{wid}", radius=16.0)


def test_spec_matches_tz() -> None:
    spec = MONSTER_SPECS["collector"]
    assert abs(spec.hp - MONSTER_SPECS["zombie"].hp * 1.0) < 1e-9, "ТЗ M4: HP зомби × 1.0"
    assert abs(spec.speed - MONSTER_SPECS["zombie"].speed * 0.9) < 1e-9, "ТЗ M4: скорость зомби × 0.9"
    assert spec.contact_damage == 0.0, "ТЗ M4: контактного урона нет"
    assert MN.COLLECTOR_ZOMBIE_HP == MONSTER_SPECS["zombie"].hp
    assert MN.COLLECTOR_ZOMBIE_SPEED == MONSTER_SPECS["zombie"].speed
    assert MN.COLLECTOR_CHANNEL_S == 1.5, "ТЗ M4: канал 1.5 с"


def test_targets_only_weapons_nearest() -> None:
    c = _col(500.0, 500.0)
    coin = Pickup(x=480.0, y=500.0, kind="coin", value=3)
    near_w = _wpn(560.0, 500.0, "smg")
    far_w = _wpn(900.0, 500.0, "shotgun")
    picked = MN.collector_pick(c, [coin, far_w, near_w])
    assert picked is near_w, "ближайшее оружие, монеты не трогает"
    assert MN.collector_pick(c, [coin]) is None


def test_channel_1p5s_then_steals_and_removes_from_floor() -> None:
    c = _col(500.0, 500.0)
    w = _wpn(500.0, 500.0)  # уже в досягаемости
    pickups = [w]
    steps = int(MN.COLLECTOR_CHANNEL_S / DT) - 2
    for _ in range(steps):
        MN.update_collectors([c], pickups, DT)
    assert pickups == [w] and c.nstate.carry is None, "до 1.5 с не крадёт"
    for _ in range(6):
        MN.update_collectors([c], pickups, DT)
    assert pickups == [] and c.nstate.carry == "weapon:smg", "после 1.5 с украл оружие"
    assert c.nstate.carry_color is not None


def test_stagger_resets_channel() -> None:
    c = _col(500.0, 500.0)
    w = _wpn(500.0, 500.0)
    pickups = [w]
    for _ in range(int(1.0 / DT)):
        MN.update_collectors([c], pickups, DT)
    c.hp -= 5.0  # стаггер: удар по сборщику
    MN.update_collectors([c], pickups, DT)
    assert c.nstate.chan == 0.0, "стаггер сбрасывает канал"
    for _ in range(int(1.0 / DT)):
        MN.update_collectors([c], pickups, DT)
    assert c.nstate.carry is None, "после стаггера нужно снова полные 1.5 с"


def test_leaving_reach_resets_channel() -> None:
    c = _col(500.0, 500.0)
    w = _wpn(500.0, 500.0)
    pickups = [w]
    for _ in range(int(1.0 / DT)):
        MN.update_collectors([c], pickups, DT)
    w.x = 900.0  # предмет ушёл из досягаемости
    MN.update_collectors([c], pickups, DT)
    assert c.nstate.chan == 0.0


def test_holds_one_item_and_walks_to_player() -> None:
    c = _col(500.0, 500.0)
    pickups = [_wpn(500.0, 500.0, "smg"), _wpn(520.0, 500.0, "shotgun")]
    for _ in range(int(2.0 / DT)):
        MN.update_collectors([c], pickups, DT)
    assert c.nstate.carry == "weapon:smg", "берёт один предмет"
    assert len(pickups) == 1, "второй предмет остаётся на полу"
    # с украденным идёт к игроку (вправо, игрок в 800)
    x0 = c.x
    c.update(DT * 30, 800.0, 500.0, ARENA[0], ARENA[1], [], [])
    assert c.x > x0, "с украденным — к игроку"


def test_death_drops_item_with_20s_timer() -> None:
    g = T._game()
    c = _col(700.0, 500.0)
    c.nstate.carry = "weapon:smg"
    c.nstate.carry_color = (110, 235, 255)
    c.dead = True
    g.monsters = [c]
    g.pickups = []
    g._drop_carried_items()
    assert c.nstate.carry is None, "украденное выпало один раз"
    assert len(g.pickups) == 1
    p = g.pickups[0]
    assert p.kind == "weapon:smg" and abs(p.x - 700.0) < 1e-9 and abs(p.y - 500.0) < 1e-9
    assert p.ttl == WEAPON_FLOOR_TTL == 20.0, "ТЗ M4: выброс с обновлённым таймером 20 с"
    g._drop_carried_items()
    assert len(g.pickups) == 1, "повторный вызов ничего не добавляет"


def test_coins_and_medkits_are_not_stolen() -> None:
    c = _col(500.0, 500.0)
    coin = Pickup(x=500.0, y=500.0, kind="coin", value=3)
    med = Pickup(x=500.0, y=500.0, kind="medkit")
    pickups = [coin, med]
    for _ in range(int(3.0 / DT)):
        MN.update_collectors([c], pickups, DT)
    assert pickups == [coin, med] and c.nstate.carry is None, "монеты и аптечки не крадутся"


def test_level_caps_collectors_at_two() -> None:
    rt = LevelRuntime(5)  # уровень 6: сборщики в волнах
    rt._release(0)
    rt.wave_queues[0] = ["collector"] * 5
    mons: list = []
    peak = 0
    for _ in range(2400):
        rt.update(DT, mons, 0.0, 0.0, 1280, 720, 640.0, 360.0)
        peak = max(peak, sum(1 for m in mons if m.mtype == "collector" and not m.dead))
    assert peak <= 2, f"пик сборщиков {peak}"


def test_local_rng_only() -> None:
    c = _col(500.0, 500.0)
    pickups = [_wpn(500.0, 500.0)]
    before = random.getstate()
    for _ in range(int(3.0 / DT)):
        MN.update_collectors([c], pickups, DT)
    assert random.getstate() == before, "канал и кража не трогают глобальный random"


def test_draw_smoke() -> None:
    import pygame
    pygame.init()
    surf = pygame.Surface((800, 600), pygame.SRCALPHA)
    c = _col(400.0, 300.0)
    pickups = [_wpn(400.0, 300.0)]
    for _ in range(int(0.8 / DT)):
        MN.update_collectors([c], pickups, DT)
    c.draw(surf, 0.0, 0.0, {})  # канал
    for _ in range(int(2.0 / DT)):
        MN.update_collectors([c], pickups, DT)
    c.draw(surf, 0.0, 0.0, {})  # с украденным


def main() -> None:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: test_collector {len(tests)}/{len(tests)}")


if __name__ == "__main__":
    main()
