"""
Третья волна эволюций (шаг 26 B): Судный день, Коронный разряд, Чёрная плесень.

Проверяется на настоящих кадрах игры (update, реальные выстрелы) там, где это возможно, и через точки
входа (_doom_fire, _doom_on_death, _corona_charge, _spore_infect) там, где нужна точная величина урона.
Монстры стоят на месте (_pin), волны отключены. Огонь и споры — вторичный урон (не критует, не лечит,
по боссу — общее правило 50%); разряд — вторичный урон по прыжку с −20% от базового урона плазмы.
"""
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import evolutions as E  # noqa: E402
import main as M  # noqa: E402
from monsters import BOSS_PROFILES, Monster  # noqa: E402
from weapons import WEAPONS  # noqa: E402

DT = 1.0 / 60.0
PX, PY = 700.0, 500.0
HP_BIG = 1e6


def _game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.player.x, g.player.y = PX, PY
    return g


def _pin(m: Monster) -> Monster:
    m.home = (m.x, m.y)
    m.speed = 0.0
    return m


def _tank(x: float, y: float, hp: float = HP_BIG) -> Monster:
    m = _pin(Monster("tank", x, y, elite=False))
    m.hp = hp
    return m


def _frame(g, mons, keep_player: bool = False) -> None:
    if not keep_player:
        g.player.x, g.player.y = PX, PY
        g.player.kvx = g.player.kvy = 0.0
    for m in mons:
        if hasattr(m, "home"):
            m.x, m.y = m.home
            m.kvx = m.kvy = 0.0
    g.monsters = [m for m in mons if not m.dead]
    g.update(DT)


def _run(g, mons, frames: int, keep_player: bool = False) -> None:
    for _ in range(frames):
        _frame(g, mons, keep_player)


def _shoot(g, wid: str, aim: float = 0.0) -> list:
    g.player.current_weapon = wid
    g.player.fire_timer = 0.0
    g.player.aim_angle = aim
    bullets, _, _ = g.player.try_shoot()
    g.player_bullets.extend(bullets)
    return bullets


def _wave3_setup(g, wid: str, uid: str) -> None:
    if wid not in g.player.owned_weapons:
        g.player.owned_weapons.append(wid)
    g.player.evolve(uid)
    g.player.ammo[wid] = 999
    g.player.current_weapon = wid


def _doom_patches(g) -> list:
    return [p for p in g.puddles if p["owner"] == "doom"]


def _jumps(g) -> list:
    return [p for p in g.puddles if p["owner"] == "doom_jump"]


# ---------------------------------------------------------------------------
# Условия предложения
# ---------------------------------------------------------------------------
def test_recipe_conditions_wave3() -> None:
    cases = {
        "doom": ("explosion", "missile"),
        "corona": ("pierce", "plasma"),
        "black_mold": ("fire_rate", "acid"),
    }
    for uid, (item, weapon) in cases.items():
        assert [e.uid for e in E.ready_recipes({item: 2}, [weapon], set(), False)] == [uid], uid
        assert E.ready_recipes({item: 1}, [weapon], set(), False) == [], f"{uid}: ранг 1 — нет"
        assert E.ready_recipes({item: 2}, ["pistol"], set(), False) == [], f"{uid}: оружия нет"
        assert E.ready_recipes({item: 2}, [weapon], {uid}, False) == [], f"{uid}: исключён"
    assert len(E.EVOLUTIONS) == 10, len(E.EVOLUTIONS)


# ---------------------------------------------------------------------------
# Судный день
# ---------------------------------------------------------------------------
def test_missile_hit_leaves_fire_patch() -> None:
    g = _game()
    _wave3_setup(g, "missile", "doom")
    t = _tank(PX + 260.0, PY, hp=HP_BIG)
    _shoot(g, "missile", aim=0.0)
    _run(g, [t], 120)
    assert t.hp < HP_BIG, "ракета попала"
    patches = _doom_patches(g)
    assert patches, "после попадания ракеты — горящий участок"
    p = patches[0]
    assert p["target"] == "monsters" and p["kind"] == "fire", (p["target"], p["kind"])
    assert math.hypot(p["x"] - t.x, p["y"] - t.y) < E.DOOM_FIRE_R, "участок на месте взрыва"
    assert abs(p["r"] - E.DOOM_FIRE_R) < 1e-9, p["r"]


def test_fire_patch_ticks_damage_and_expires() -> None:
    g = _game()
    base = WEAPONS["missile"].damage
    t = _tank(PX + 300.0, PY, hp=HP_BIG)
    g.monsters = [t]
    g._doom_fire(t.x, t.y, base)
    before = t.hp
    _run(g, [t], int((E.DOOM_FIRE_S + 0.5) / DT))
    took = before - t.hp
    per_tick = E.DOOM_FIRE_DAMAGE * base
    ticks = round(took / per_tick)
    assert ticks >= 1 and abs(took - ticks * per_tick) < 1e-6, (took, per_tick)
    assert ticks <= math.ceil(E.DOOM_FIRE_S / E.DOOM_TICK) + 1, ticks
    assert not _doom_patches(g), "по таймеру участок гаснет"
    after = t.hp
    _run(g, [t], int(2.0 / DT))
    assert t.hp == after, "после угасания урона нет"


def test_fire_patch_cap_keeps_newest() -> None:
    g = _game()
    base = WEAPONS["missile"].damage
    for i in range(E.DOOM_MAX_PUDDLES + 2):
        g._doom_fire(100.0 + 300.0 * i, 100.0, base)
    patches = _doom_patches(g)
    assert len(patches) == E.DOOM_MAX_PUDDLES, len(patches)
    assert patches[-1]["x"] == 100.0 + 300.0 * (E.DOOM_MAX_PUDDLES + 1), "самый старый участок ушёл"


def test_burning_death_jumps_once_to_nearest_in_range() -> None:
    g = _game()
    base = WEAPONS["missile"].damage
    a = _tank(PX + 300.0, PY, hp=1.0)
    b = _tank(a.x + 100.0, a.y, hp=HP_BIG)  # ближайший в радиусе прыжка
    c = _tank(a.x + 130.0, a.y + 60.0, hp=HP_BIG)  # в радиусе, но дальше
    far = _tank(a.x + E.DOOM_JUMP_RANGE + 80.0, a.y, hp=HP_BIG)  # за радиусом
    g.monsters = [a, b, c, far]
    g._doom_fire(a.x, a.y, base)
    g._doom_on_death(a)  # горящий погиб (вызов той же точки, что из _on_monster_killed)
    jumps = _jumps(g)
    assert len(jumps) == 1, len(jumps)
    j = jumps[0]
    assert math.hypot(j["x"] - b.x, j["y"] - b.y) < 1e-6, "прыжок на ближайшего в радиусе"
    assert abs(j["t"] - E.DOOM_JUMP_FIRE_S) < 1e-9 and j["owner"] == "doom_jump"
    assert abs(j["dmg"] - E.DOOM_FIRE_DAMAGE * base) < 1e-9, "урон прыжка — как у горящего участка"


def test_jump_fire_does_not_chain() -> None:
    g = _game()
    base = WEAPONS["missile"].damage
    a = _tank(PX + 300.0, PY, hp=1.0)
    b = _tank(a.x + 100.0, a.y, hp=1.0)
    c = _tank(b.x + 100.0, b.y, hp=HP_BIG)
    g.monsters = [a, b, c]
    g._doom_fire(a.x, a.y, base)
    g._doom_on_death(a)
    assert len(_jumps(g)) == 1
    g.monsters = [b, c]
    _run(g, [b, c], 1)  # прыжковый огонь бьёт b
    b.hp = 0.0
    b.dead = True
    g._doom_on_death(b)  # b умер в прыжковом огне: второго прыжка нет
    assert len(_jumps(g)) == 1, "один прыжок, без цепи"


def test_no_jump_without_target_or_without_burning() -> None:
    g = _game()
    base = WEAPONS["missile"].damage
    a = _tank(PX + 300.0, PY, hp=1.0)
    g.monsters = [a]
    g._doom_fire(a.x, a.y, base)
    g._doom_on_death(a)
    assert not _jumps(g), "рядом никого — прыжка нет"
    g2 = _game()
    x = _tank(PX + 300.0, PY, hp=1.0)
    y = _tank(x.x + 90.0, x.y, hp=HP_BIG)
    g2.monsters = [x, y]
    g2._doom_on_death(x)  # x не стоял на участке
    assert not _jumps(g2), "погиб не на горящем участке — прыжка нет"


def test_patch_kill_triggers_jump_exactly_once() -> None:
    g = _game()
    base = WEAPONS["missile"].damage
    a = _tank(PX + 300.0, PY, hp=0.5)
    b = _tank(a.x + 100.0, a.y, hp=HP_BIG)
    g.monsters = [a, b]
    g._doom_fire(a.x, a.y, base)
    calls = []
    orig = g._doom_on_death
    g._doom_on_death = lambda m: (calls.append(m), orig(m))
    _run(g, [a, b], 30)  # участок тикает и добивает a
    assert a.dead, "огонь добил монстра"
    assert len([c for c in calls if c is a]) == 1, "смерть от огня — один вызов прыжка"
    assert len(_jumps(g)) == 1, "один прыжок"


# ---------------------------------------------------------------------------
# Коронный разряд
# ---------------------------------------------------------------------------
def _corona_hit(g, m: Monster, base: float = None) -> None:
    g._corona_charge(m, WEAPONS["plasma"].damage if base is None else base)


def test_third_hit_discharges_nearest_three() -> None:
    g = _game()
    tgt = _tank(PX + 300.0, PY, hp=HP_BIG)
    near = [_tank(tgt.x + 60.0 + 20.0 * i, tgt.y, hp=HP_BIG) for i in range(4)]
    g.monsters = [tgt] + near
    for _ in range(E.CORONA_HITS - 1):
        _corona_hit(g, tgt)
    assert not g.evo_arcs, "два попадания — разряда нет"
    hp_before = [t.hp for t in near]
    _corona_hit(g, tgt)
    assert len(g.evo_arcs) == E.CORONA_JUMPS, len(g.evo_arcs)
    hit = [i for i, t in enumerate(near) if t.hp < hp_before[i]]
    assert hit == [0, 1, 2], hit  # три ближайших; четвёртый — нет


def test_discharge_damage_is_80_percent_secondary() -> None:
    g = _game()
    base = WEAPONS["plasma"].damage
    tgt = _tank(PX + 300.0, PY, hp=HP_BIG)
    n = _tank(tgt.x + 70.0, tgt.y, hp=HP_BIG)
    g.monsters = [tgt, n]
    for _ in range(E.CORONA_HITS):
        _corona_hit(g, tgt, base)
    took = HP_BIG - n.hp
    assert abs(took - E.CORONA_JUMP_MULT * base) < 1e-6, (took, E.CORONA_JUMP_MULT * base)
    assert abs(E.corona_jump_damage(base) - 0.8 * base) < 1e-9
    assert abs(E.CORONA_JUMP_MULT - 0.8) < 1e-12, "−20% от базового урона плазмы"


def test_cooldown_blocks_charge_then_recharges() -> None:
    g = _game()
    tgt = _tank(PX + 300.0, PY, hp=HP_BIG)
    n = _tank(tgt.x + 70.0, tgt.y, hp=HP_BIG)
    g.monsters = [tgt, n]
    for _ in range(E.CORONA_HITS):
        _corona_hit(g, tgt)
    assert tgt.corona_cd > 0.0
    arcs = len(g.evo_arcs)
    for _ in range(E.CORONA_HITS + 2):  # попадания в перезарядку не копят заряд
        _corona_hit(g, tgt)
    assert len(g.evo_arcs) == arcs, "в перезарядке разряда нет"
    _run(g, [tgt, n], int((E.CORONA_COOLDOWN + 0.2) / DT))
    assert tgt.corona_cd == 0.0, "перезарядка кончилась"
    for _ in range(E.CORONA_HITS):
        _corona_hit(g, tgt)
    assert g.evo_arcs, "после перезарядки заряд снова копится (дуги свежие)"


def test_real_plasma_shots_discharge() -> None:
    g = _game()
    _wave3_setup(g, "plasma", "corona")
    tgt = _tank(PX + 300.0, PY, hp=HP_BIG)
    n = _tank(tgt.x + 70.0, tgt.y + 40.0, hp=HP_BIG)
    g.monsters = [tgt, n]
    arcs_seen = 0
    for _ in range(4):  # выстрелы по очереди — каждая плазма касается цели и взрывается
        _shoot(g, "plasma", aim=0.0)
        for _f in range(40):
            _frame(g, [tgt, n])
            arcs_seen = max(arcs_seen, len(g.evo_arcs))  # дуга живёт 0.25 с — ловим по кадрам
        g.player.fire_timer = 0.0
    assert arcs_seen > 0, "три касания по одной цели дают разряд"
    assert n.hp < HP_BIG, "разряд достал соседа"


def test_corona_leaves_boss_rush_timer_alone() -> None:
    g = _game()
    boss = Monster("boss", PX + 300.0, PY, boss_profile=BOSS_PROFILES[1])
    boss.hp = HP_BIG
    boss.speed = 0.0
    boss.home = (boss.x, boss.y)
    boss.charge_cd = 3.3  # таймер рывка босса — отдельное поле
    g.monsters = [boss]
    for _ in range(E.CORONA_HITS):
        _corona_hit(g, boss)
    assert abs(boss.charge_cd - 3.3) < 1e-9, "рывок босса не сбит перезарядкой заряда"
    assert boss.corona_cd > 0.0, "заряд плазмы идёт в своё поле"


# ---------------------------------------------------------------------------
# Чёрная плесень
# ---------------------------------------------------------------------------
def test_infect_stacks_capped() -> None:
    assert E.infect_stacks(0) == 1
    assert E.infect_stacks(E.SPORE_MAX) == E.SPORE_MAX
    assert E.infect_stacks(E.SPORE_MAX + 5) == E.SPORE_MAX
    assert E.SPORE_MAX == 3


def test_acid_hits_stack_up_to_three_real_shots() -> None:
    g = _game()
    _wave3_setup(g, "acid", "black_mold")
    t = _tank(PX + 260.0, PY, hp=HP_BIG)
    seen = []
    for _ in range(5):
        _shoot(g, "acid", aim=0.0)
        _run(g, [t], 45)
        g.player.fire_timer = 0.0
        seen.append(t.infect)
    assert max(seen) == E.SPORE_MAX, seen
    assert all(a <= b for a, b in zip(seen, seen[1:])), "стаки не падают"


def test_spore_burst_next_frame_after_death() -> None:
    g = _game()
    base = WEAPONS["acid"].damage
    dead_one = _tank(PX + 300.0, PY, hp=1.0)
    dead_one.infect = 2
    dead_one.infect_base = base
    n = _tank(dead_one.x + 60.0, dead_one.y, hp=HP_BIG)
    g.monsters = [dead_one, n]
    g._hit_monster(dead_one, M.Damage(5.0))  # смертельный удар
    assert dead_one.dead
    hp_now = n.hp
    assert g._spore_queue, "взрыв спор поставлен в очередь"
    assert n.hp == hp_now, "в кадр смерти взрыва ещё нет"
    _run(g, [n], 1)
    assert n.hp < hp_now, "взрыв спор — на следующем кадре"


def test_spore_burst_damage_per_stack_radius_and_infection() -> None:
    g = _game()
    base = WEAPONS["acid"].damage
    dead_one = _tank(PX + 300.0, PY, hp=1.0)
    dead_one.infect = 2
    dead_one.infect_base = base
    inside = _tank(dead_one.x + 80.0, dead_one.y, hp=HP_BIG)
    outside = _tank(dead_one.x + E.SPORE_RADIUS + 120.0, dead_one.y, hp=HP_BIG)
    g.monsters = [dead_one, inside, outside]
    g._hit_monster(dead_one, M.Damage(5.0))
    g._update_spores(DT)
    took = HP_BIG - inside.hp
    assert abs(took - E.spore_burst_damage(2, base)) < 1e-6, (took, E.spore_burst_damage(2, base))
    assert outside.hp == HP_BIG, "за радиусом — нет"
    assert inside.infect == 1, "сосед получает стак"
    assert outside.infect == 0


def test_spore_burst_caps_stacks_and_damage_per_stack() -> None:
    assert abs(E.spore_burst_damage(E.SPORE_MAX, 16.0) - E.SPORE_MAX * E.SPORE_DAMAGE * 16.0) < 1e-9
    assert E.spore_burst_damage(E.SPORE_MAX + 4, 16.0) == E.spore_burst_damage(E.SPORE_MAX, 16.0)
    assert E.spore_burst_damage(0, 16.0) == 0


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок третьей волны эволюций")


if __name__ == "__main__":
    main()
