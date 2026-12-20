"""Шаг 30 M1: Рыхлитель — цикл BURROW→WARN→LEAP→VULN, маркер не под игроком, укрытие под землёй,
30% от взрывов, приземление, отсутствие контакта, локальный RNG (глобальный random не сдвигается).
Запуск: python tests/test_burrower.py."""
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
from monsters import MONSTER_SPECS, Monster  # noqa: E402
from weapons import WEAPONS, make_bullet  # noqa: E402

DT = 1.0 / 60.0


def _burrower(x: float, y: float) -> Monster:
    m = Monster("burrower", x, y, elite=False)
    return m


def _step_mon(m: Monster, frames: int, px: float, py: float, arena=(1800, 1300)) -> None:
    for _ in range(frames):
        m.update(DT, px, py, arena[0], arena[1], [], [], player_vx=0.0, player_vy=0.0)


def test_spec_matches_tz() -> None:
    spec = MONSTER_SPECS["burrower"]
    assert abs(spec.hp - 185.0 * 0.6) < 1e-9, "ТЗ M1: HP как у танка × 0.6"
    assert spec.contact_damage == 0.0, "контакта нет: урон только приземлением"
    assert MN.BURROW_TANK_CONTACT == MONSTER_SPECS["tank"].contact_damage, "константа сверена с танком"
    assert abs(MN.BURROW_TANK_CONTACT * MN.BURROW_LAND_MULT - 25.6) < 1e-9


def test_speed_range_is_local_and_in_tz_band() -> None:
    # Вклад нового вида — только локальный генератор (базовый Monster.__init__ — старый код, его random не меняем)
    before = random.getstate()
    rng = random.Random(7)
    speeds = [MN.burrower_speed(rng, 1.0, 1.0) for _ in range(60)]
    st = MN.new_state("burrower")
    MN.burrow_marker_center(500.0, 500.0, 300.0, 300.0, 0.0, 0.0, 1800, 1300)
    assert random.getstate() == before, "скорость и состояние рыхлителя — через локальный RNG (ТЗ)"
    assert st is not None and st.rng is not None
    speeds_m = [Monster("burrower", 500.0 + i, 500.0, elite=False, speed_scale=1.0).speed for i in range(60)]
    speeds = speeds_m
    assert all(MN.BURROW_SPEED[0] - 1e-9 <= s <= MN.BURROW_SPEED[1] + 1e-9 for s in speeds), f"{min(speeds)} {max(speeds)}"
    assert len({round(s, 3) for s in speeds}) > 20, "скорости разные у разных экземпляров"


def test_phase_sequence_and_durations() -> None:
    m = _burrower(900.0, 500.0)
    m.nstate.t = 0.05  # таймер подземного хода почти кончился
    seen = []
    px, py = 900.0 + 120.0, 500.0  # уже в 120 px — ближе порога 130
    for _ in range(int(4.0 / DT)):
        m.update(DT, px, py, 1800, 1300, [], [], player_vx=0.0, player_vy=0.0)
        if not seen or seen[-1] != m.nstate.phase:
            seen.append(m.nstate.phase)
        if len(seen) >= 5:
            break
    assert seen[:5] == ["burrow", "warn", "leap", "vuln", "burrow"], seen  # полный цикл из ТЗ


def test_phase_durations_match_tz() -> None:
    m = _burrower(900.0, 500.0)
    m.nstate.phase, m.nstate.t = "warn", MN.BURROW_WARN_S
    px, py = 900.0 + 100.0, 500.0
    frames = 0
    while m.nstate.phase == "warn" and frames < 1000:
        m.update(DT, px, py, 1800, 1300, [], [])
        frames += 1
    assert abs(frames * DT - MN.BURROW_WARN_S) <= DT + 1e-9, frames
    frames = 0
    while m.nstate.phase == "leap" and frames < 1000:
        m.update(DT, px, py, 1800, 1300, [], [])
        frames += 1
    assert abs(frames * DT - MN.BURROW_LEAP_S) <= DT + 1e-9, frames
    frames = 0
    while m.nstate.phase == "vuln" and frames < 1000:
        m.update(DT, px, py, 1800, 1300, [], [])
        frames += 1
    assert abs(frames * DT - MN.BURROW_VULN_S) <= DT + 1e-9, frames


def test_warn_waits_for_130_px() -> None:
    m = _burrower(200.0, 500.0)
    m.nstate.t = 0.0
    px, py = 900.0, 500.0  # далеко
    for _ in range(120):
        m.update(DT, px, py, 1800, 1300, [], [])
    assert m.nstate.phase == "burrow", "далеко от игрока WARN не начинается"
    assert m.x > 200.0, "под землёй сближается с игроком"
    m.x = px - 100.0  # войти в 100 px
    m.update(DT, px, py, 1800, 1300, [], [])
    assert m.nstate.phase == "warn", "в пределах 130 px — WARN"


def test_marker_is_never_under_player() -> None:
    rng = random.Random(1234)
    arena = (1800, 1300)
    worst = 1e9
    for _ in range(3000):
        px = rng.uniform(120, arena[0] - 120)
        py = rng.uniform(120, arena[1] - 120)
        mx = rng.uniform(40, arena[0] - 40)
        my = rng.uniform(40, arena[1] - 40)
        speed = rng.choice([0.0, 10.0, 60.0, 200.0])
        ang = rng.uniform(0, math.tau)
        cx, cy = MN.burrow_marker_center(mx, my, px, py, speed * math.cos(ang), speed * math.sin(ang),
                                         arena[0], arena[1])
        d = math.hypot(cx - px, cy - py)
        worst = min(worst, d)
        assert d >= MN.BURROW_MARKER_OFFSET - 1e-6, (d, px, py, cx, cy)
        assert MN.BURROW_MARKER_EDGE - 1e-6 <= cx <= arena[0] - MN.BURROW_MARKER_EDGE + 1e-6
        assert MN.BURROW_MARKER_EDGE - 1e-6 <= cy <= arena[1] - MN.BURROW_MARKER_EDGE + 1e-6
    assert worst >= MN.BURROW_MARKER_OFFSET - 1e-6


def test_marker_at_wall_keeps_distance() -> None:
    # Игрок у левого края, всё «наружу» — маркер должен уйти вбок, но не ближе 70 px
    cx, cy = MN.burrow_marker_center(900.0, 500.0, 30.0, 500.0, -200.0, 0.0, 1800, 1300)
    assert math.hypot(cx - 30.0, cy - 500.0) >= MN.BURROW_MARKER_OFFSET - 1e-6
    assert cx >= MN.BURROW_MARKER_EDGE - 1e-6


def test_bullets_pass_burrowed_monster() -> None:
    g = T._game()
    m = _burrower(g.player.x + 300.0, g.player.y)
    m.nstate.phase, m.nstate.t = "burrow", 5.0
    m.burrowed = True
    g.monsters = [m]
    spec = WEAPONS["pistol"]
    b = make_bullet(spec, m.x - 60.0, m.y, 0.0, spec.damage, 800.0)
    g.player_bullets = [b]
    hp0 = m.hp
    for _ in range(12):
        g.update(DT)
    assert m.hp == hp0, "прямая пуля под землёй не попадает"


def test_explosion_30_percent_on_burrowed() -> None:
    g = T._game()
    spec = WEAPONS["grenade"]
    under = _burrower(900.0, 500.0)
    under.burrowed = True
    above = _burrower(900.0, 500.0)
    g.monsters = [under]
    g._handle_explosion(900.0, 500.0, spec.explosion_radius, spec.damage, False, True)
    dmg_under = MN.BURROW_HP - under.hp
    g.monsters = [above]
    g._handle_explosion(900.0, 500.0, spec.explosion_radius, spec.damage, False, True)
    dmg_above = MN.BURROW_HP - above.hp
    assert dmg_above > 0.0
    assert abs(dmg_under - dmg_above * MN.BURROW_BLAST_MULT) < 1e-6, (dmg_under, dmg_above)


def test_non_blast_damage_refused_under_ground() -> None:
    from damage import Damage, SOURCE_CHAIN
    g = T._game()
    m = _burrower(900.0, 500.0)
    m.burrowed = True
    hp0 = m.hp
    assert g._hit_monster(m, Damage(50.0, source=SOURCE_CHAIN)) is False
    assert m.hp == hp0


def test_vulnerable_after_leap() -> None:
    g = T._game()
    m = _burrower(900.0, 500.0)
    m.nstate.phase, m.nstate.t = "vuln", 1.0
    m.burrowed = False
    g.monsters = [m]
    spec = WEAPONS["pistol"]
    g.player_bullets = [make_bullet(spec, m.x - 60.0, m.y, 0.0, spec.damage, 800.0)]
    hp0 = m.hp
    for _ in range(12):
        g.update(DT)
    assert m.hp < hp0, "лежащий рыхлитель уязвим полностью"


def test_landing_damage_and_radius() -> None:
    g = T._game()
    px, py = g.player.x, g.player.y
    m = _burrower(px + 300.0, py)
    m.nstate.phase = "leap"
    m.nstate.t = MN.BURROW_LEAP_S - DT / 2  # следующий кадр — приземление
    m.nstate.sx, m.nstate.sy = m.x, m.y
    m.nstate.tx, m.nstate.ty = px + MN.BURROW_MARKER_OFFSET, py  # маркер в 70 px от игрока
    g.monsters = [m]
    hp0 = g.player.hp
    g._drain_monster_events  # noqa: B018 — метод существует
    m.update(DT, px, py, g.level_rt.level_def.arena_w, g.level_rt.level_def.arena_h, [], [])
    g._drain_monster_events(m)
    lost = hp0 - g.player.hp
    assert abs(lost - MN.BURROW_TANK_CONTACT * MN.BURROW_LAND_MULT) < 1e-6, lost


def test_landing_misses_when_player_clears_radius() -> None:
    g = T._game()
    px, py = g.player.x, g.player.y
    m = _burrower(px + 300.0, py)
    m.nstate.phase = "leap"
    m.nstate.t = MN.BURROW_LEAP_S - DT / 2
    m.nstate.sx, m.nstate.sy = m.x, m.y
    m.nstate.tx, m.nstate.ty = px + MN.BURROW_MARKER_OFFSET, py
    g.monsters = [m]
    g.player.x = px + MN.BURROW_MARKER_OFFSET + MN.BURROW_BLAST_R + g.player.radius + 20.0  # ушёл из радиуса
    hp0 = g.player.hp
    m.update(DT, g.player.x, py, 1800, 1300, [], [])
    g._drain_monster_events(m)
    assert g.player.hp == hp0, "игрок вне радиуса приземления не получает урона"


def test_no_contact_damage_from_burrower() -> None:
    g = T._game()
    m = _burrower(g.player.x + 5.0, g.player.y)
    g.monsters = [m]
    hp0 = g.player.hp
    for _ in range(60):
        g.update(DT)
    assert g.player.hp == hp0, "рыхлитель без контактного урона"


def test_draw_all_phases() -> None:
    g = T._game()
    surf = pygame.Surface((1280, 720))
    m = _burrower(640.0, 360.0)
    for phase in ("burrow", "warn", "leap", "vuln"):
        m.nstate.phase = phase
        m.nstate.tx, m.nstate.ty = 700.0, 380.0
        m.burrowed = phase in ("burrow", "warn")
        m.z = MN.BURROW_LEAP_H if phase == "leap" else 0.0
        m.draw(surf, 0.0, 0.0, g.assets["monsters"])
    assert True


def test_marker_geometry_drawn_centered_on_marker() -> None:
    g = T._game()
    surf = pygame.Surface((1280, 720))
    m = _burrower(300.0, 300.0)
    m.nstate.phase = "warn"
    m.nstate.tx, m.nstate.ty = 500.0, 400.0
    m.burrowed = True
    m.draw(surf, 0.0, 0.0, g.assets["monsters"])
    # на кольце маркера (радиус 70) пиксель оранжевый; в центре маркера — заливка
    edge = surf.get_at((500 + int(MN.BURROW_BLAST_R) - 1, 400))
    assert edge.r > 200 and 90 < edge.g < 200, tuple(edge)


def main() -> None:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: test_burrower {len(tests)}/{len(tests)}")


if __name__ == "__main__":
    main()
