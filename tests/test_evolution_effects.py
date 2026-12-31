"""
Эффекты эволюций (шаг 24 D): «Последнее слово», «Мясорубка», «Беглый огонь».

Проверяется на настоящих кадрах игры (update), без окна. Монстры расставляются вручную,
волны не мешают. Вторичные эффекты: не критуют, не лечат, не запускают цепи, одна цель один раз.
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
from monsters import Monster  # noqa: E402
from weapons import WEAPONS, Bullet  # noqa: E402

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


def _pin(m):
    """Монстр стоит на месте: отбрасывание от попаданий не сдвигает его с линии огня."""
    m.home = (m.x, m.y)
    return m


def _frame(g, mons) -> None:
    g.player.x, g.player.y = PX, PY
    g.player.kvx = g.player.kvy = 0.0
    for m in mons:
        if hasattr(m, "home"):
            m.x, m.y = m.home
            m.kvx = m.kvy = 0.0
    g.monsters = [m for m in mons if not m.dead]
    g.update(DT)


def _run(g, mons, frames: int) -> None:
    for _ in range(frames):
        _frame(g, mons)


def _shoot(g, wid: str = "pistol", aim: float = 0.0) -> list:
    """Выстрел вправо (или под углом aim). Прицел задаём прямо перед try_shoot: update пересчитывает его из мыши."""
    g.player.current_weapon = wid
    g.player.fire_timer = 0.0
    g.player.aim_angle = aim
    bullets, _, _ = g.player.try_shoot()
    g.player_bullets.extend(bullets)
    return bullets


def _zombie(x, y, hp=None) -> Monster:
    m = Monster("zombie", x, y, elite=False)
    m.speed = 0.0
    if hp is not None:
        m.hp = hp
    return m


# ---------------------------------------------------------------------------
def test_nearest_targets_pure() -> None:
    class T:
        def __init__(self, x, y, dead=False):
            self.x, self.y, self.dead = x, y, dead
    a, b, c, d = T(10, 0), T(20, 0), T(5, 0, dead=True), T(400, 0)
    got = E.nearest_targets(0, 0, [a, b, c, d], 320, set(), 2)
    assert got == [a, b], "ближайшие по расстоянию, без мёртвых и вне радиуса"
    assert E.nearest_targets(0, 0, [a, b], 320, {id(a)}, 2) == [b], "исключённые id пропускаются"


def test_last_word_ricochet_secondary_rules() -> None:
    g = _game()
    g.player.evolve("last_word")
    g.player.last_word_guaranteed = True  # выстрел гарантированно критический
    tank = _pin(Monster("tank", PX + 200.0, PY, elite=False)); tank.speed = 0.0
    z_b = _pin(_zombie(PX + 200.0, PY + 40.0))
    z_c = _pin(_zombie(PX + 200.0, PY - 40.0))
    z_far = _pin(_zombie(PX - 600.0, PY))            # 800 px от цели (x=100, внутри арены L1 1280×720) — вне радиуса 320
    mons = [tank, z_b, z_c, z_far]
    bullets = _shoot(g)
    assert bullets and all(b.is_crit for b in bullets), "гарантированный крит"
    _run(g, mons, 90)
    # первичный крит по танку: 24 × 2
    assert abs((185.0 - tank.hp) - 48.0) < 1e-6, tank.hp
    # два ближайших получают вторичный рикошет: LAST_WORD_DAMAGE_MULT от некритического урона (24), без крита
    want = E.LAST_WORD_DAMAGE_MULT * 24.0
    assert abs((48.0 - z_b.hp) - want) < 1e-6 and abs((48.0 - z_c.hp) - want) < 1e-6, (z_b.hp, z_c.hp, want)
    assert z_far.hp == 48.0, "дальний враг не задет рикошетом"


def test_streak_four_hits_guarantee_crit_and_miss_resets() -> None:
    g = _game()
    g.player.evolve("last_word")
    tank = _pin(Monster("tank", PX + 200.0, PY, elite=False)); tank.speed = 0.0
    tank.hp = 1e6
    for i in range(3):
        _shoot(g)
        _run(g, [tank], 30)
    assert g.player.last_word_streak == 3, g.player.last_word_streak
    _shoot(g)
    _run(g, [tank], 30)
    assert g.player.last_word_streak == 0 and g.player.last_word_guaranteed, "4 попадания подряд — гарантированный крит"
    shot = _shoot(g)
    assert shot and shot[0].is_crit, "следующий выстрел критический"
    _run(g, [tank], 30)
    assert not g.player.last_word_guaranteed, "гарантия потрачена"
    # промах сбрасывает серию
    g.player.last_word_streak = 3
    _shoot(g)
    _run(g, [], 120)  # пуля улетела в пустоту
    assert g.player.last_word_streak == 0, "промах сбрасывает серию"


def test_weapon_switch_resets_streak() -> None:
    g = _game()
    g.player.evolve("last_word")
    g._update_evolutions(DT, False)  # фиксируем текущее оружие
    g.player.last_word_streak = 3
    g.player.current_weapon = "shotgun"
    g._update_evolutions(DT, False)
    assert g.player.last_word_streak == 0, "смена оружия сбрасывает серию"


def test_meat_grinder_shrapnel_and_cap() -> None:
    g = _game()
    g.player.owned_weapons.append("shotgun")
    g.player.evolve("meat_grinder")
    g.player.ammo["shotgun"] = 50
    z = _zombie(PX + 60.0, PY, hp=1.0)  # в упор
    _shoot(g, "shotgun")
    killed_frame = False
    for _ in range(40):
        _frame(g, [z])
        if z.dead:
            killed_frame = True
            break
    assert killed_frame, "дробь убивает врага вплотную"
    sec = [b for b in g.player_bullets if b.secondary and b.evo == ""]
    assert len(sec) == 8, f"осколков по кругу 8: {len(sec)}"
    # кап: 3 взрыва за выстрел
    m = _zombie(PX + 60.0, PY, hp=1.0)
    proto = Bullet(x=PX, y=PY, vx=700.0, vy=0.0, angle=0.0, radius=3, damage=16.0, pierce_left=0,
                   explosion_radius=0.0, knockback=0.0, sprite_key="shotgun", color=(255, 255, 255),
                   evo="meat_grinder", base_damage=16.0)
    proto.attack = {"ids": set(), "blasts": 0}
    g._evo_pending = []
    for _ in range(5):
        g._meat_grinder_burst(m, proto)
    assert len(g._evo_pending) == 8 * 3, f"взрывов за выстрел не больше 3: {len(g._evo_pending)}"
    assert all(b.secondary and b.evo == "" for b in g._evo_pending), "осколки не запускают взрывы"
    # дальше 140 px взрыва нет
    g._evo_pending = []
    far = _zombie(PX + 200.0, PY)
    proto.attack = {"ids": set(), "blasts": 0}
    g._meat_grinder_burst(far, proto)
    assert g._evo_pending == [], "убийство дальше 140 px — без взрыва"


def test_wildfire_moving_only_free_and_alternating() -> None:
    g = _game()
    g.player.owned_weapons.append("smg")
    g.player.evolve("wildfire")
    g.player.current_weapon = "smg"
    g.player.ammo["smg"] = 37
    tank = _pin(Monster("tank", PX + 300.0, PY, elite=False)); tank.speed = 0.0; tank.hp = 1e6
    g.monsters = [tank]
    for _ in range(60):          # стоит: ни одного выстрела
        g._update_evolutions(DT, False)
    assert not [b for b in g.player_bullets if b.secondary], "на месте не стреляет"
    for _ in range(60):          # на ходу: 1 с → floor(1 / WILDFIRE_INTERVAL) выстрелов
        g._update_evolutions(DT, True)
    shots = [b for b in g.player_bullets if b.secondary]
    want = int(1.0 / E.WILDFIRE_INTERVAL + 1e-9)
    assert len(shots) == want, (len(shots), want)
    assert g.player.ammo["smg"] == 37, "патроны не тратятся"
    assert abs(shots[0].damage - WEAPONS["smg"].damage * E.WILDFIRE_DAMAGE) < 1e-9, shots[0].damage
    assert all(not b.is_crit for b in shots), "не критует"
    # поочерёдно слева и справа от ствола: знак смещения чередуется
    sides = [round(b.y - PY) for b in shots]
    assert all(abs(v) == 14 for v in sides), sides
    assert all(sides[i] == -sides[i + 1] for i in range(len(sides) - 1)), sides
    # цель вне 420 px — выстрела нет
    g.player_bullets = []
    g.player.wildfire_cd = 0.0
    g.monsters = [Monster("tank", PX + 500.0, PY, elite=False)]
    for _ in range(60):
        g._update_evolutions(DT, True)
    assert not [b for b in g.player_bullets if b.secondary], "дальше 420 px не стреляет"


def test_evolution_bullets_are_secondary_only_for_wildfire() -> None:
    g = _game()
    g.player.evolve("wildfire")
    g.player.current_weapon = "smg"
    b = _shoot(g, "smg")
    assert b and not b[0].secondary, "обычный выстрел автомата — первичный"


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    test_nearest_targets_pure()
    test_last_word_ricochet_secondary_rules()
    test_streak_four_hits_guarantee_crit_and_miss_resets()
    test_weapon_switch_resets_streak()
    test_meat_grinder_shrapnel_and_cap()
    test_wildfire_moving_only_free_and_alternating()
    test_evolution_bullets_are_secondary_only_for_wildfire()
    print("OK: рикошет, серия, осколки и предел, свободный огонь на ходу, сброс серии")


if __name__ == "__main__":
    main()
