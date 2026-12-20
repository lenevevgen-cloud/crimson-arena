"""
Вторая волна эволюций (шаг 25 C/D): Бастион, Могильщик, Гильотина, Абсолютный ноль.

Проверяется на настоящих кадрах игры (update) там, где это возможно, и через точки входа
(_evo_blast, _guillotine_fire, _frost_on_hit) там, где нужна точная величина урона.
Монстры стоят на месте (_pin), волны отключены. Вторичные удары: не критуют, не лечат,
по боссу — общее правило 50%; импульс Гильотины и взрывы мин — основной урон (не вторичный).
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
from damage import SOURCE_DRONE  # noqa: E402
from monsters import BOSS_PROFILES, Monster, Pickup  # noqa: E402
from weapons import WEAPONS, make_bullet  # noqa: E402

DT = 1.0 / 60.0
PX, PY = 700.0, 500.0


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


def _tank(x: float, y: float, hp: float = 1e6) -> Monster:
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


# ---------------------------------------------------------------------------
# Условия предложения
# ---------------------------------------------------------------------------
def test_recipe_conditions() -> None:
    cases = {
        "bastion": ("armor", "minigun"),
        "gravedigger": ("magnet", "grenade"),
        "guillotine": ("accuracy", "laser"),
        "absolute_zero": ("luck", "cryo"),
    }
    for uid, (item, weapon) in cases.items():
        assert [e.uid for e in E.ready_recipes({item: 2}, [weapon], set(), {})] == [uid], uid
        assert E.ready_recipes({item: 1}, [weapon], set(), {}) == [], f"{uid}: ранг 1 — нет"
        assert E.ready_recipes({item: 2}, ["pistol"], set(), {}) == [], f"{uid}: оружия нет"
        assert E.ready_recipes({item: 2}, [weapon], {uid}, {}) == [], f"{uid}: исключён"
        two = {"minigun": "bastion", "grenade": "gravedigger"}
        assert E.ready_recipes({item: 2}, [weapon], set(), two) == [], f"{uid}: лимит 2 за забег"
    both = E.ready_recipes({"armor": 2, "magnet": 2}, ["minigun", "grenade"], set(), {})
    assert [e.uid for e in both] == ["bastion", "gravedigger"], [e.uid for e in both]
    assert E.offered_card(both) in both


# ---------------------------------------------------------------------------
# Бастион
# ---------------------------------------------------------------------------
def _is_ring(b) -> bool:
    return b.secondary and b.attack is not None


def _armed_bastion(g) -> None:
    if "minigun" not in g.player.owned_weapons:
        g.player.owned_weapons.append("minigun")
    g.player.evolve("bastion")
    g.player.current_weapon = "minigun"
    g.player.ammo["minigun"] = 500


def test_bastion_pulses_every_0_6_s_and_costs_ammo() -> None:
    g = _game()
    _armed_bastion(g)
    seen = {}  # id -> пуля: один снаряд учитывается один раз, даже если живёт несколько кадров
    for _ in range(int(1.25 / DT)):  # ~2 импульса
        g.player.spinup = 1.0
        g.player._since_shot = 0.0
        g.player.fire_timer = 1.0  # не стреляем основным огнём
        _frame(g, [])
        for b in g.player_bullets:
            if _is_ring(b):
                seen[id(b)] = b
    ring_seen = list(seen.values())
    assert len(ring_seen) == 2 * E.BASTION_PULSES, len(ring_seen)  # 0.6 и 1.2 с
    assert g.player.ammo["minigun"] == 500 - 2 * E.BASTION_AMMO, g.player.ammo["minigun"]
    b = ring_seen[0]
    assert abs(b.damage - WEAPONS["minigun"].damage * E.BASTION_DAMAGE) < 1e-9, b.damage
    assert not b.is_crit and b.secondary, "периметр не критует"
    g.player_bullets = []
    g._bastion_pulse()  # время жизни задано при создании: дальность = BASTION_RANGE
    fresh = [x for x in g.player_bullets if _is_ring(x)]
    assert len(fresh) == E.BASTION_PULSES
    assert abs(fresh[0].life - E.BASTION_RANGE / E.BASTION_SPEED) < 1e-9, fresh[0].life


def test_bastion_needs_full_spin_and_ammo() -> None:
    g = _game()
    _armed_bastion(g)
    g.player.spinup = 0.5
    g.player.fire_timer = 1.0
    _run(g, [], 60)
    assert not [b for b in g.player_bullets if _is_ring(b)], "без полного разгона периметра нет"
    assert g.player.evo_speed_mult == 1.0, "без разгона скорость не режется"
    g.player.spinup = 1.0
    g.player.ammo["minigun"] = 1
    g.player.fire_timer = 1.0
    _run(g, [], 60)
    assert not [b for b in g.player_bullets if _is_ring(b)], "патронов меньше двух — импульса нет"


def test_bastion_slows_player_only_while_active() -> None:
    g = _game()
    _armed_bastion(g)
    g.player.spinup = 1.0
    g.player.fire_timer = 1.0
    _frame(g, [])
    assert abs(g.player.evo_speed_mult - (1.0 - E.BASTION_SLOW)) < 1e-9, g.player.evo_speed_mult
    g.player.spinup = 0.0
    _frame(g, [])
    assert g.player.evo_speed_mult == 1.0, "периметр выключен — скорость нормальная"


def test_bastion_does_not_touch_enemy_bullets() -> None:
    g = _game()
    _armed_bastion(g)
    eb = make_bullet(WEAPONS["pistol"], PX + 60.0, PY, 0.0, 10.0, 60.0)
    eb.is_enemy = True
    g.enemy_bullets = [eb]
    g.player.spinup = 1.0
    g.player.fire_timer = 1.0
    _frame(g, [])
    g.player.spinup = 1.0
    g.player.fire_timer = 1.0
    _frame(g, [])
    assert eb in g.enemy_bullets, "вражеский снаряд не сбит периметром"


def test_bastion_hits_each_monster_once_per_pulse() -> None:
    g = _game()
    _armed_bastion(g)
    t = _tank(PX + 50.0, PY, hp=1e6)
    g.player.spinup = 1.0
    g.player.fire_timer = 1.0
    g.player.bastion_cd = E.BASTION_PULSE_INTERVAL - DT  # импульс на ближайшем кадре
    before = t.hp
    _run(g, [t], 40)
    took = before - t.hp
    assert abs(took - WEAPONS["minigun"].damage * E.BASTION_DAMAGE) < 1e-6, (took, "ровно один удар от импульса")


# ---------------------------------------------------------------------------
# Могильщик
# ---------------------------------------------------------------------------
def _grenade_mine_setup(g) -> None:
    if "grenade" not in g.player.owned_weapons:
        g.player.owned_weapons.append("grenade")
    g.player.evolve("gravedigger")
    g.player.ammo["grenade"] = 99


def test_grenade_landing_makes_mine_not_explosion() -> None:
    g = _game()
    _grenade_mine_setup(g)
    t = _tank(PX + 200.0, PY + 300.0)  # в стороне от линии огня: граната долетит до конца
    _shoot(g, "grenade", aim=0.0)
    _run(g, [t], 120)  # 2 с — граната уже упала
    assert len(g.evo_mines) == 1, len(g.evo_mines)
    assert t.hp == 1e6, "при падении без врага взрыва нет"
    assert not [b for b in g.player_bullets if b.evo == "gravedigger"], "граната израсходована"


def test_mine_detonates_near_enemy_after_arm_and_fuse() -> None:
    g = _game()
    _grenade_mine_setup(g)
    t = _tank(PX + 200.0, PY)
    _shoot(g, "grenade", aim=0.0)
    hit_frame = None
    for f in range(200):
        _frame(g, [t])
        if g.evo_mines and hit_frame is None:
            hit_frame = f
        if t.hp < 1e6:
            break
    assert t.hp < 1e6, "мина сработала у врага"
    assert not g.evo_mines, "мина израсходована"
    dmg = 1e6 - t.hp
    grenade_base = WEAPONS["grenade"].damage
    assert abs(dmg - E.GRAVE_DAMAGE * grenade_base) < 1e-6, (dmg, E.GRAVE_DAMAGE * grenade_base)


def test_mine_lifetime_and_limit_of_six() -> None:
    g = _game()
    _grenade_mine_setup(g)
    spec = WEAPONS["grenade"]
    for i in range(E.GRAVE_MAX):
        b = make_bullet(spec, 100.0 + 200 * i, 100.0, 0.0, 10.0, 100.0)
        b.base_damage = spec.damage
        g._grave_land(b)
    assert len(g.evo_mines) == E.GRAVE_MAX
    oldest = (g.evo_mines[0]["x"], g.evo_mines[0]["y"])
    b = make_bullet(spec, 9000.0, 9000.0, 0.0, 10.0, 100.0)
    b.base_damage = spec.damage
    g._grave_land(b)  # седьмая: старейшая детонирует
    assert len(g.evo_mines) == E.GRAVE_MAX
    assert (g.evo_mines[0]["x"], g.evo_mines[0]["y"]) != oldest, "старейшая ушла"
    # без врагов мины живут GRAVE_LIFE секунд и детонируют сами: к концу все шесть ушли
    g.monsters = []
    _run(g, [], int((E.GRAVE_LIFE + 0.1) / DT))
    assert not g.evo_mines, f"по таймеру детонируют все мины: осталось {len(g.evo_mines)}"


def test_boss_window_full_then_half() -> None:
    g = _game()
    boss = Monster("boss", PX + 200.0, PY, boss_profile=BOSS_PROFILES[1])
    boss.hp = 1e6
    boss.speed = 0.0
    boss.home = (boss.x, boss.y)
    g.monsters = [boss]
    amount = 100.0
    g.evo_clock = 0.0
    g._evo_blast(boss.x, boss.y, 105.0, amount)
    assert abs((1e6 - boss.hp) - amount) < 1e-6, "первая мина — полный урон"
    before = boss.hp
    g._evo_blast(boss.x, boss.y, 105.0, amount)
    assert abs((before - boss.hp) - amount * E.GRAVE_BOSS_MULT) < 1e-6, "в окне 0.4 с — 50%"
    g.evo_clock = E.GRAVE_BOSS_WINDOW + 0.01
    before = boss.hp
    g._evo_blast(boss.x, boss.y, 105.0, amount)
    assert abs((before - boss.hp) - amount) < 1e-6, "после окна — снова полный урон"


# ---------------------------------------------------------------------------
# Гильотина
# ---------------------------------------------------------------------------
def _laser_setup(g) -> None:
    if "laser" not in g.player.owned_weapons:
        g.player.owned_weapons.append("laser")
    g.player.evolve("guillotine")
    g.player.ammo["laser"] = 99


def test_guillotine_repeats_impulse_on_same_line_and_pierces() -> None:
    g = _game()
    _laser_setup(g)
    on = _tank(PX + 260.0, PY, hp=1e6)
    off = _tank(PX + 260.0, PY + 80.0, hp=1e6)  # вне луча
    _shoot(g, "laser", aim=0.0)
    _run(g, [on, off], 30)  # луч долетел, след зарегистрирован
    assert len(g.evo_beams) == 1, len(g.evo_beams)
    hp_after_laser = on.hp
    assert hp_after_laser < 1e6, "первичный выстрел попал"
    assert off.hp == 1e6, "вне линии не задето"
    _run(g, [on, off], int(E.GUILLO_DELAY / DT) + 5)
    assert not g.evo_beams, "импульс сработал"
    laser_dmg = WEAPONS["laser"].damage
    assert abs((hp_after_laser - on.hp) - E.GUILLO_DAMAGE * laser_dmg) < 1e-6, (hp_after_laser - on.hp)
    assert off.hp == 1e6, "импульс не задевает соседний луч"


def test_guillotine_limit_four_fires_oldest() -> None:
    g = _game()
    _laser_setup(g)
    calls = []
    orig = g._guillotine_fire
    g._guillotine_fire = lambda bm: (calls.append(bm), orig(bm))
    for i in range(E.GUILLO_MAX + 1):
        b = make_bullet(WEAPONS["laser"], PX + i, PY, 0.0, 10.0, 1250.0)
        b.base_damage = WEAPONS["laser"].damage
        b.beam_logged = False
        b.evo = "guillotine"  # как у пуль из try_shoot
        g.player_bullets = [b]
        _frame(g, [])  # регистрация луча в начале цикла пуль
        g.player_bullets = []
    assert len(g.evo_beams) == E.GUILLO_MAX, len(g.evo_beams)
    assert len(calls) == 1, "пятый луч: старейший импульс сразу"


def test_guillotine_impulse_is_not_secondary_no_crit_no_new_beam() -> None:
    g = _game()
    _laser_setup(g)
    boss = Monster("boss", PX + 200.0, PY, boss_profile=BOSS_PROFILES[1])
    boss.hp = 1e6
    boss.speed = 0.0
    boss.home = (boss.x, boss.y)
    g.monsters = [boss]
    bm = {"x": PX, "y": PY, "dx": 1.0, "dy": 0.0, "len": 600.0, "t": 0.0, "base": WEAPONS["laser"].damage}
    g.evo_beams = []  # луч уже снят из очереди (как в _update_beams); импульс сам не должен создать новый
    g._guillotine_fire(bm)
    assert abs((1e6 - boss.hp) - E.GUILLO_DAMAGE * E.GUILLO_BOSS * WEAPONS["laser"].damage) < 1e-6, "по боссу 75%"
    assert not g.evo_beams and not g.player_bullets, "импульс не порождает новый луч"


# ---------------------------------------------------------------------------
# Абсолютный ноль
# ---------------------------------------------------------------------------
def _zero_setup(g) -> None:
    if "cryo" not in g.player.owned_weapons:
        g.player.owned_weapons.append("cryo")
    g.player.evolve("absolute_zero")
    g.player.ammo["cryo"] = 99


def test_three_hits_in_two_seconds_make_fragile() -> None:
    g = _game()
    _zero_setup(g)
    z = _pin(Monster("zombie", PX + 150.0, PY, elite=False))
    z.hp = 1e6
    for t in (0.0, 0.5, 1.0):
        g.evo_clock = t
        g._frost_on_hit(z)
    assert z.frost_t > 0 and z.frost_slow == E.ZERO_SLOW and z.shell, (z.frost_t, z.frost_slow, z.shell)


def test_spread_hits_do_not_make_fragile() -> None:
    g = _game()
    _zero_setup(g)
    z = _pin(Monster("zombie", PX + 150.0, PY, elite=False))
    z.hp = 1e6
    for t in (0.0, 1.5, 3.0):
        g.evo_clock = t
        g._frost_on_hit(z)
    assert z.frost_t == 0.0 and not z.shell, "три попадания дальше 2 с — не хрупкость"


def test_frost_caps_by_class_and_no_shell_on_boss() -> None:
    g = _game()
    _zero_setup(g)
    elite = Monster("zombie", PX + 100.0, PY, elite=True)
    boss = Monster("boss", PX + 200.0, PY, boss_profile=BOSS_PROFILES[1])
    for m in (elite, boss):
        m.hp = 1e6
        for t in (0.0, 0.2, 0.4):
            g.evo_clock = t
            g._frost_on_hit(m)
    assert elite.frost_slow == E.ZERO_SLOW_ELITE_CAP and elite.shell
    assert boss.frost_slow == E.ZERO_SLOW_BOSS_CAP and not boss.shell


def test_drone_hits_do_not_freeze() -> None:
    g = _game()
    _zero_setup(g)
    z = _pin(Monster("zombie", PX + 150.0, PY, elite=False))
    z.hp = 1e6
    b = make_bullet(WEAPONS["cryo"], PX, PY, 0.0, 1.0, 100.0)
    b.evo = "absolute_zero"
    b.source = SOURCE_DRONE
    for t in (0.0, 0.2, 0.4):
        g.evo_clock = t
        g._evo_on_hit(b, z, False)
    assert z.frost_t == 0.0, "дрон не накладывает охлаждение"


def test_dash_shatters_shells_with_budget_and_coin_bonus() -> None:
    g = _game()
    _zero_setup(g)
    g.player.dash_charges = 2
    # шесть хрупких целей вдоль рывка (рывок 115 px), +1 лишняя — за бюджетом
    mons = []
    for i in range(6):
        m = _pin(Monster("zombie", PX + 25.0 + 15.0 * i, PY, elite=False))
        m.hp = 1e6
        m.shell = True
        m.frost_t = 2.0
        m.frost_slow = E.ZERO_SLOW
        mons.append(m)
    assert g.player.start_dash(1.0, 0.0), "рывок стартовал"
    for _ in range(int(0.3 / DT)):
        _frame(g, mons, keep_player=True)
    shattered = [m for m in mons if not m.shell and m.coin_mult == E.ZERO_COIN_MULT]
    assert len(shattered) == E.ZERO_SHATTER_MAX_PER_DASH, len(shattered)
    left = [m for m in mons if m.shell]
    assert len(left) == 6 - E.ZERO_SHATTER_MAX_PER_DASH, len(left)
    assert all(m.frost_cd <= E.ZERO_RECAST_COOLDOWN for m in shattered), "после разрушения — кулдаун хрупкости"


def test_recast_waits_after_shatter() -> None:
    g = _game()
    _zero_setup(g)
    z = _pin(Monster("zombie", PX + 150.0, PY, elite=False))
    z.hp = 1e6
    z.frost_cd = E.ZERO_RECAST_COOLDOWN
    for t in (0.0, 0.2, 0.4):
        g.evo_clock = t
        g._frost_on_hit(z)
    assert z.frost_t == 0.0, "повторная хрупкость не раньше 1.5 с после разрушения"
    z.frost_cd = 0.0
    for t in (0.6, 0.8, 1.0):
        g.evo_clock = t
        g._frost_on_hit(z)
    assert z.frost_t > 0.0


def test_shatter_splash_and_coin_double_on_kill() -> None:
    g = _game()
    _zero_setup(g)
    g.player.dash_charges = 2
    target = _pin(Monster("zombie", PX + 40.0, PY, elite=False))
    target.hp = 1e6
    target.shell = True
    target.frost_t = 2.0
    neighbour = _pin(Monster("zombie", PX + 40.0, PY + 60.0, elite=False))
    neighbour.hp = 1e6
    mons = [target, neighbour]
    t_hp = target.hp
    n_hp = neighbour.hp
    assert g.player.start_dash(1.0, 0.0)
    for _ in range(int(0.3 / DT)):
        _frame(g, mons, keep_player=True)
    assert abs((t_hp - target.hp) - E.ZERO_SHATTER_DAMAGE) < 1e-6, (t_hp - target.hp)
    assert abs((n_hp - neighbour.hp) - E.ZERO_SHATTER_SPLASH) < 1e-6, (n_hp - neighbour.hp)
    # монеты x2: сравниваем одну и ту же награду с двумя целями
    drops = {}

    def fake_roll(m, luck, pool):
        return [Pickup(x=m.x, y=m.y, kind="coin", value=10, radius=14.0)]

    orig = M.roll_drops
    M.roll_drops = fake_roll
    try:
        ctrl = _pin(Monster("zombie", PX + 300.0, PY, elite=False))
        g.pickups = []
        g._on_monster_killed(ctrl)
        drops["ctrl"] = sum(p.value for p in g.pickups if p.kind == "coin")
        g.pickups = []
        g._on_monster_killed(target)
        drops["shattered"] = sum(p.value for p in g.pickups if p.kind == "coin")
    finally:
        M.roll_drops = orig
    assert drops["shattered"] == 2 * drops["ctrl"], drops


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок второй волны эволюций")


if __name__ == "__main__":
    main()
