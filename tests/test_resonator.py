"""Шаг 30 M2: Резонатор — характеристики из ТЗ, поиск группы, цикл импульса, ускорение врагов,
одно ускорение на врага (без продления и стака), резонаторы не ускоряют резонаторов, конфликт с баффом
Раздувателя, предел двух резонаторов на поле, локальный RNG, рисование.
Запуск: python tests/test_resonator.py.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import monsters_new as MN  # noqa: E402
from monsters import BUFFER_BUFF_S, MONSTER_SPECS, Monster  # noqa: E402
from levels import LevelRuntime  # noqa: E402

DT = 1.0 / 60.0
ARENA = (1800, 1300)


def _res(x: float, y: float) -> Monster:
    return Monster("resonator", x, y, elite=False)


def _zomb(x: float, y: float) -> Monster:
    return Monster("zombie", x, y, elite=False)


def _frames(m: Monster, mons, n: int, px: float, py: float) -> None:
    for _ in range(n):
        MN.update_resonators(mons, DT)
        m.update(DT, px, py, ARENA[0], ARENA[1], [], [], player_vx=0.0, player_vy=0.0)


def test_spec_matches_tz() -> None:
    spec = MONSTER_SPECS["resonator"]
    assert abs(spec.hp - MN.RES_ZOMBIE_HP * 1.2) < 1e-9, "ТЗ M2: HP зомби × 1.2"
    assert abs(spec.speed - MN.RES_TANK_SPEED * 0.6) < 1e-9, "ТЗ M2: скорость танка × 0.6"
    assert abs(spec.contact_damage - MN.RES_ZOMBIE_CONTACT * 0.5) < 1e-9, "ТЗ M2: контакт зомби × 0.5"
    assert MN.RES_ZOMBIE_HP == MONSTER_SPECS["zombie"].hp, "константа зомби сверена со спеком"
    assert MN.RES_ZOMBIE_CONTACT == MONSTER_SPECS["zombie"].contact_damage
    assert MN.RES_TANK_SPEED == MONSTER_SPECS["tank"].speed


def test_moves_to_group_not_to_nearest_single() -> None:
    r = _res(500.0, 600.0)
    # одиночка ближе, группа из трёх — правее
    single = _zomb(420.0, 600.0)
    group = [_zomb(950.0, 560.0), _zomb(960.0, 600.0), _zomb(975.0, 640.0)]
    mons = [r, single] + group
    MN.update_resonators(mons, DT)
    tgt = r.nstate.target
    assert tgt is not None and tgt[0] > 900.0, f"цель — центр группы справа, а не одиночка слева: {tgt}"
    x0 = r.x
    _frames(r, mons, 30, px=100.0, py=600.0)  # игрок слева: без группы резонатор пошёл бы налево
    assert r.x > x0, "резонатор идёт к группе, а не к игроку"


def test_without_group_goes_to_player() -> None:
    r = _res(800.0, 600.0)
    mons = [r]
    x0 = r.x
    _frames(r, mons, 30, px=100.0, py=600.0)
    assert r.x < x0, "без группы — к игроку"


def test_pulse_cycle_and_charge_length() -> None:
    r = _res(500.0, 600.0)
    mons = [r]
    st = r.nstate
    st.t = 0.0  # немедленно в заряд
    st.phase = "idle"
    t_now = 0.0
    seen = []
    prev = st.phase
    for i in range(int(14.0 / DT)):
        MN.update_resonators(mons, DT)
        t_now += DT
        if st.phase != prev:
            seen.append((st.phase, round(t_now, 2)))
            prev = st.phase
    charges = [t for ph, t in seen if ph == "charge"]
    idles = [t for ph, t in seen if ph == "idle"]
    assert len(charges) >= 2, seen
    period = charges[1] - charges[0]
    assert abs(period - MN.RES_PULSE_CYCLE) < 0.1, f"период импульса ≈ 6 с: {period}"
    # заряд: charge → idle (импульс) через RES_CHARGE_S
    c0 = charges[0]
    i0 = next(t for t in idles if t > c0)
    assert abs((i0 - c0) - MN.RES_CHARGE_S) < 0.05, f"заряд 0.6 с: {i0 - c0}"


def test_pulse_hits_only_enemies_in_radius_and_sets_speed() -> None:
    r = _res(500.0, 600.0)
    near = _zomb(500.0 + 120.0, 600.0)     # в 160 px
    far = _zomb(500.0 + 220.0, 600.0)      # вне 160 px
    boss = Monster("boss", 500.0 - 60.0, 600.0, elite=False)
    other_res = _res(500.0, 600.0 - 80.0)  # резонатор не ускоряется резонатором
    mons = [r, near, far, boss, other_res]
    hit = MN.resonance_pulse(r, mons)
    assert hit == 1, hit
    assert abs(near.res_t - MN.RES_EFFECT_S) < 1e-9
    assert far.res_t == 0.0, "вне радиуса — нет"
    assert boss.res_t == 0.0, "боссы не получают эффекта"
    assert other_res.res_t == 0.0, "резонаторы не ускоряют резонаторов"


def test_speed_multiplier_while_active() -> None:
    z = _zomb(1000.0, 600.0)
    base = z.speed
    z.res_t = MN.RES_EFFECT_S
    x0 = z.x
    z.update(0.1, 0.0, 600.0, ARENA[0], ARENA[1], [], [])  # идёт к игроку справа налево
    moved = x0 - z.x
    assert abs(moved - base * 0.1 * MN.RES_SPEED_MULT) < 0.6, f"×1.4: {moved} vs {base * 0.1 * MN.RES_SPEED_MULT}"


def test_no_stacking_no_extension() -> None:
    r1 = _res(500.0, 600.0)
    r2 = _res(520.0, 600.0)
    z = _zomb(560.0, 600.0)
    mons = [r1, r2, z]
    MN.resonance_pulse(r1, mons)
    assert abs(z.res_t - MN.RES_EFFECT_S) < 1e-9
    z.res_t = 1.0  # прошла половина
    hit = MN.resonance_pulse(r2, mons)  # второй резонатор рядом — не продлевает
    assert hit == 0 and abs(z.res_t - 1.0) < 1e-9, "эффект не продлевается и не стакается"
    z.update(0.1, 0.0, 600.0, ARENA[0], ARENA[1], [], [])
    assert abs(z.res_t - 0.9) < 1e-9, "таймер идёт вниз"


def test_buffer_and_resonance_do_not_stack() -> None:
    z = _zomb(600.0, 600.0)
    z.buff_t = BUFFER_BUFF_S
    z.buff_speed = 1.3
    r = _res(500.0, 600.0)
    assert MN.resonance_pulse(r, [r, z]) == 0, "под баффом Раздувателя импульс не действует"
    z2 = _zomb(600.0, 600.0)
    z2.res_t = 1.0
    buffer_mon = Monster("buffer", 500.0, 680.0, elite=False)
    from monsters import update_buffers  # noqa: E402
    buffer_mon.pulse_cd = 0.0
    update_buffers([buffer_mon, z2], DT)
    assert z2.buff_t == 0.0, "Раздуватель не накладывает бафф поверх ускорения Резонатора"


def test_resonator_state_is_local_rng() -> None:
    # конструктор Monster — старый код (глобальный random для общих полей); проверяем только цикл вида
    r = _res(500.0, 600.0)
    mons = [r, _zomb(600.0, 600.0), _zomb(640.0, 600.0)]
    before = random.getstate()
    for _ in range(120):
        MN.update_resonators(mons, DT)
        r.update(DT, 100.0, 600.0, ARENA[0], ARENA[1], [], [])
    assert random.getstate() == before, "цикл резонатора не трогает глобальный random"


def test_level_caps_resonators_at_two() -> None:
    rt = LevelRuntime(9)  # уровень 10: резонаторы в волнах
    k = 0
    rt._release(k)
    rt.wave_queues[k] = ["resonator"] * 5
    mons: list = []
    peak = 0
    for _ in range(2400):
        rt.update(DT, mons, 0.0, 0.0, 1280, 720, 640.0, 360.0)
        alive = sum(1 for m in mons if m.mtype == "resonator" and not m.dead)
        peak = max(peak, alive)
    assert peak <= 2, peak  # RES_MAX_ALIVE в levels.py
    assert peak == 2, f"на поле должно быть ровно два резонатора (пик {peak})"


def test_draw_smoke() -> None:
    pygame.init()
    surf = pygame.Surface((800, 600), pygame.SRCALPHA)
    r = _res(400.0, 300.0)
    r.nstate.phase = "charge"
    r.nstate.t = 0.3
    r.nstate.flash = 0.2
    r.draw(surf, 0.0, 0.0, {})
    z = _zomb(420.0, 300.0)
    z.res_t = 1.0
    z.draw(surf, 0.0, 0.0, {})
    r.nstate.phase = "idle"
    r.draw(surf, 0.0, 0.0, {})


def main() -> None:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: test_resonator {len(tests)}/{len(tests)}")


if __name__ == "__main__":
    main()
