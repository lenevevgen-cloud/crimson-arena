"""Шаг 30 M3: Веспа-пикировщик — характеристики, облёт над препятствиями, телеграф по текущей позиции,
пикирование 520 px/с с z 42→6, попадание (×1.2, одиночное), промах (оглушение на земле), криозаморозка
(падение и отмена пикирования), рывок игрока (телеграф откладывается), слой попаданий, предел на поле.
Запуск: python tests/test_wasp.py.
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

import pygame  # noqa: E402

import test_corpses as T  # noqa: E402
import monsters_new as MN  # noqa: E402
from juice import FLY_Z_DEFAULT  # noqa: E402
from levels import LevelRuntime  # noqa: E402
from monsters import MONSTER_SPECS, Monster  # noqa: E402
from player import PLAYER_RADIUS  # noqa: E402
from weapons import layer_ok  # noqa: E402

DT = 1.0 / 60.0
ARENA = (1800, 1300)


def _wasp(x: float, y: float) -> Monster:
    return Monster("wasp", x, y, elite=False)


def _run(m: Monster, seconds: float, px: float, py: float, can_fire: bool = True, obstacles=None) -> list:
    """Шагает монстра; возвращает список событий, которые он выставил."""
    evs = []
    frames = int(round(seconds / DT))
    for _ in range(frames):
        m.update(DT, px, py, ARENA[0], ARENA[1], obstacles or [], [], player_dashing=not can_fire)
        if m.events:
            evs.extend(m.events)
            m.events.clear()
    return evs


def test_spec_matches_tz() -> None:
    spec = MONSTER_SPECS["wasp"]
    assert abs(spec.hp - MONSTER_SPECS["zombie"].hp * 0.8) < 1e-9, "ТЗ M3: HP зомби × 0.8"
    assert spec.flying and spec.contact_damage == 0.0, "летает; контакта нет: урон только пикированием"
    assert MN.WASP_Z == FLY_Z_DEFAULT == 42.0, "ТЗ M3: z = 42"
    assert MN.WASP_PLAYER_R == PLAYER_RADIUS, "константа игрока сверена"
    assert MN.WASP_ZOMBIE_HP == MONSTER_SPECS["zombie"].hp
    assert MN.WASP_ZOMBIE_CONTACT == MONSTER_SPECS["zombie"].contact_damage
    m = _wasp(500.0, 500.0)
    assert m.flying and m.z == 42.0, "экземпляр стартует на высоте полёта"


def test_orbit_keeps_radius_and_ignores_obstacles() -> None:
    w = _wasp(400.0, 600.0)
    wall = pygame.Rect(600, 300, 60, 600)  # стена на пути облёта
    inside_wall = False
    px, py = 800.0, 600.0
    for _ in range(int(6.0 / DT)):
        w.update(DT, px, py, ARENA[0], ARENA[1], [wall], [])
        if wall.collidepoint(w.x, w.y):
            inside_wall = True
    assert inside_wall, "веспа пролетает над препятствием"
    d = math.hypot(w.x - px, w.y - py)
    assert MN.WASP_ORBIT_MIN - 40 <= d <= MN.WASP_ORBIT_MAX + 40, f"облёт вокруг игрока: {d}"


def _to_dive(w: Monster, px: float, py: float) -> None:
    """Запускает телеграф и ждёт начала пикирования; игрок стоит в (px, py)."""
    w.nstate.cd = 0.0
    for _ in range(int(1.0 / DT)):
        w.update(DT, px, py, ARENA[0], ARENA[1], [], [])
        w.events.clear()
        if w.nstate.phase == "dive":
            return
    raise AssertionError(f"пикирование не началось: {w.nstate.phase}")


def test_telegraph_then_dive_speed_and_height() -> None:
    w = _wasp(500.0, 600.0)  # в 300 px от игрока
    w.nstate.cd = 0.0
    evs = _run(w, 0.05, 800.0, 600.0)
    assert ("squeal",) in evs, "визг в начале телеграфа"
    assert w.nstate.phase == "tele"
    _run(w, 0.2, 900.0, 650.0)
    assert (w.nstate.tx, w.nstate.ty) == (900.0, 650.0), "пунктир к текущей позиции игрока"
    for _ in range(int(1.0 / DT)):
        w.update(DT, 900.0, 650.0, ARENA[0], ARENA[1], [], [])  # игрок стоит до конца телеграфа
        if w.nstate.phase == "dive":
            break
    assert w.nstate.phase == "dive", w.nstate.phase
    assert abs(w.nstate.dive_len - math.hypot(900.0 - w.nstate.sx, 650.0 - w.nstate.sy)) < 1e-6, "цель — позиция игрока в конце телеграфа"
    x0, y0 = w.x, w.y
    w.update(DT, 1500.0, 1200.0, ARENA[0], ARENA[1], [], [])
    step = math.hypot(w.x - x0, w.y - y0)
    assert abs(step - MN.WASP_DIVE_V * DT) < 0.05, f"скорость пикирования 520 px/с: шаг {step}"
    zs = []
    for _ in range(int(1.5 / DT)):
        w.update(DT, 1500.0, 1200.0, ARENA[0], ARENA[1], [], [])  # игрок ушёл: пикирование доходит до точки
        if w.nstate.phase != "dive":
            break
        zs.append(w.z)
    assert zs and zs[0] > zs[-1], "пикирование опускает z"
    assert zs[-1] <= MN.WASP_Z - 0.9 * (MN.WASP_Z - MN.WASP_DIVE_Z_END), f"z у точки пикирования близка к 6: {zs[-1]}"


def test_miss_stuns_on_ground_and_is_ground_target() -> None:
    w = _wasp(500.0, 600.0)
    _to_dive(w, 800.0, 600.0)
    evs = []
    for _ in range(int(3.0 / DT)):
        w.update(DT, 1500.0, 1200.0, ARENA[0], ARENA[1], [], [])  # игрок ушёл — промах
        evs.extend(w.events)
        w.events.clear()
        if w.nstate.phase == "stun":
            break
    assert w.nstate.phase == "stun", w.nstate.phase
    assert ("dive_hit",) not in evs, "промах — не попадание"
    assert w.z == 0.0 and not w.airborne, "оглушённая веспа на земле"
    assert layer_ok(_FakeBullet(hits_air=False, hits_ground=True), w.airborne), "наземный слой попадает"
    _run(w, MN.WASP_STUN_S + MN.WASP_RISE_S + 0.1, 1500.0, 1200.0)
    assert w.nstate.phase == "orbit" and abs(w.z - MN.WASP_Z) < 1e-6, "после стана — подъём и облёт"


def test_hit_is_single_and_applies_damage() -> None:
    w = _wasp(500.0, 600.0)
    _to_dive(w, 800.0, 600.0)
    evs = []
    for _ in range(int(1.0 / DT)):
        w.update(DT, 800.0, 600.0, ARENA[0], ARENA[1], [], [])  # игрок стоит на точке
        evs.extend(w.events)
        w.events.clear()
        if w.nstate.phase != "dive":
            break
    assert evs.count(("dive_hit",)) == 1, evs
    assert w.nstate.phase == "rise", "после попадания — подъём, без оглушения"
    g = T._game()
    g.monsters = [w]
    g.player.x, g.player.y = 800.0, 600.0
    hp0 = g.player.hp
    g._wasp_hit(w)
    dmg = hp0 - g.player.hp
    expect = MN.WASP_ZOMBIE_CONTACT * MN.WASP_HIT_MULT * (1.0 + 0.22 * g.level_idx)
    assert abs(dmg - expect) < 1e-6, f"урон ×1.2 контакта зомби: {dmg} vs {expect}"


def test_frost_drops_to_ground_and_cancels_dive() -> None:
    w = _wasp(500.0, 600.0)
    _to_dive(w, 800.0, 600.0)
    w.frost_t = 2.0  # хрупкость (криопушка) в начале пикирования
    _run(w, 0.4, 800.0, 600.0)
    assert w.nstate.phase == "frozen" and w.z == 0.0 and not w.airborne, "заморозка роняет на землю"
    evs = _run(w, 0.5, 800.0, 600.0)  # игрок стоит на точке, но веспа заморожена
    assert ("dive_hit",) not in evs, "заморозка отменяет пикирование"
    w.frost_t = 0.0
    _run(w, MN.WASP_RISE_S + 0.1, 800.0, 600.0)
    assert w.nstate.phase == "orbit" and abs(w.z - MN.WASP_Z) < 1e-6, "после разморозки — подъём и облёт"


def test_dash_defers_telegraph() -> None:
    w = _wasp(800.0, 600.0)
    w.nstate.cd = 0.0
    _run(w, 1.0, 800.0, 600.0, can_fire=False)
    assert w.nstate.phase == "orbit" and w.nstate.cd == 0.0, "во время рывка игрока телеграф откладывается"
    _run(w, 0.05, 800.0, 600.0, can_fire=True)
    assert w.nstate.phase == "tele", "после рывка телеграф начинается"


def test_airborne_rule_and_puddle_layer() -> None:
    w = _wasp(500.0, 500.0)
    assert w.airborne, "в полёте — воздушный слой"
    w.z = 0.0
    assert not w.airborne, "на земле — наземный слой"
    assert layer_ok(_FakeBullet(hits_air=True, hits_ground=False), _wasp(0, 0).airborne) is True
    z = _zomb_like()
    assert not z.airborne, "обычный наземный монстр — наземный"


def test_wasp_is_local_rng_only() -> None:
    w = _wasp(800.0, 600.0)  # конструктор — старый код; проверяем только цикл вида
    w.nstate.cd = 0.0
    before = random.getstate()
    _run(w, 3.0, 800.0, 600.0)
    assert random.getstate() == before, "цикл веспы не трогает глобальный random"


def test_level_caps_wasps_at_two() -> None:
    rt = LevelRuntime(9)  # уровень 10: пары веспы
    rt._release(0)
    rt.wave_queues[0] = ["wasp"] * 5
    mons: list = []
    peak = 0
    for _ in range(2400):
        rt.update(DT, mons, 0.0, 0.0, 1280, 720, 640.0, 360.0)
        peak = max(peak, sum(1 for m in mons if m.mtype == "wasp" and not m.dead))
    assert peak == 2, f"пик веспы на поле {peak}"


def test_draw_smoke() -> None:
    pygame.init()
    surf = pygame.Surface((800, 600), pygame.SRCALPHA)
    w = _wasp(400.0, 300.0)
    w.nstate.cd = 0.0
    _run(w, 0.05, 400.0, 300.0)
    w.draw(surf, 0.0, 0.0, {})  # телеграф
    w.nstate.phase = "stun"
    w.z = 0.0
    w.draw(surf, 0.0, 0.0, {})
    w.frost_t = 1.0
    w.draw(surf, 0.0, 0.0, {})


class _FakeBullet:
    def __init__(self, hits_air: bool, hits_ground: bool) -> None:
        self.hits_air = hits_air
        self.hits_ground = hits_ground


def _zomb_like() -> Monster:
    return Monster("zombie", 100.0, 100.0, elite=False)


def main() -> None:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: test_wasp {len(tests)}/{len(tests)}")


if __name__ == "__main__":
    main()
