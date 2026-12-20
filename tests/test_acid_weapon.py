"""
Кислотный плеватель (шаг 20, C): 10-е оружие.

1. Снаряд при попадании в монстра или по концу полёта оставляет кислотную лужу в этой точке.
2. Лужа бьёт только монстров внутри радиуса, раз в ACID_PUDDLE_TICK; срок ACID_PUDDLE_S.
3. Не более ACID_PUDDLE_MAX луж от одного оружия одновременно (самая старая уходит).
4. Слот 10 (клавиша 0), в дропе, звук shoot_acid с низким тоном, вражеские лужи (огонь) не сломаны.

Запуск: python tests/test_acid_weapon.py
"""
import math
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
from monsters import Monster  # noqa: E402
from sound import SoundManager  # noqa: E402
from weapons import (  # noqa: E402
    ACID_PUDDLE_DAMAGE,
    ACID_PUDDLE_MAX,
    ACID_PUDDLE_S,
    ACID_PUDDLE_TICK,
    WEAPON_DROP_POOL,
    WEAPON_ORDER,
    WEAPONS,
    make_bullet,
)

DT = 1.0 / 60.0


def _game() -> M.Game:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.level_rt.obstacles = []  # стены не мешают полёту снаряда
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    return g


def _frame(g: M.Game, mons: list) -> None:
    """Кадр без спавна волн: на поле только тестовые монстры, игрок стоит."""
    g.player.x, g.player.y = 700.0, 500.0
    g.player.kvx = g.player.kvy = 0.0
    g.monsters = [m for m in mons if not m.dead]
    g.update(DT)


def _acid_shot(g: M.Game, x: float, y: float, angle: float) -> None:
    spec = WEAPONS["acid"]
    g.player_bullets.append(make_bullet(spec, x, y, angle, spec.damage, 340.0))


def _acid_puddles(g: M.Game) -> list:
    return [p for p in g.puddles if p["owner"] == "acid"]


def test_puddle_where_bullet_ends() -> None:
    g = _game()
    _acid_shot(g, 700.0, 500.0, 0.0)  # в пустоту: конец полёта = лужа
    for _ in range(int(1.2 / DT)):
        _frame(g, [])
    pud = _acid_puddles(g)
    assert len(pud) == 1, f"луж после полёта: {len(pud)}"
    assert pud[0]["target"] == "monsters"
    assert abs(pud[0]["x"] - (700.0 + 340.0 * 1.0)) < 40.0, f"лужа в x={pud[0]['x']:.0f}"


def test_puddle_on_hit_and_direct_damage() -> None:
    g = _game()
    m = Monster("zombie", 760.0, 500.0, elite=False)
    m.max_hp = m.hp = 500.0
    _acid_shot(g, 700.0, 500.0, 0.0)
    for _ in range(int(0.2 / DT)):
        _frame(g, [m])
    assert m.hp < 500.0, "прямой урон по монстру не прошёл"
    assert len(_acid_puddles(g)) == 1, "при попадании должна появиться лужа"
    assert not g.player_bullets, "снаряд без пробития должен пропасть при попадании"


def test_puddle_hurts_monster_inside_only() -> None:
    g = _game()
    inside = Monster("tank", 900.0, 500.0, elite=False)
    outside = Monster("tank", 900.0, 900.0, elite=False)
    inside.speed = outside.speed = 0.0  # стоят: иначе танк уходит из лужи за 4.5 с
    inside.max_hp = inside.hp = 1000.0
    outside.max_hp = outside.hp = 1000.0
    g._spawn_acid_puddle(900.0, 500.0, "acid")
    mons = [inside, outside]
    elapsed = 0.0
    ticks_seen = 0
    while elapsed < ACID_PUDDLE_S + 0.5:
        before = inside.hp
        _frame(g, mons)
        if inside.hp < before:
            ticks_seen += 1
        elapsed += DT
    dealt = 1000.0 - inside.hp
    assert outside.hp == 1000.0, "монстр вне лужи получил урон"
    assert ticks_seen >= int(ACID_PUDDLE_S / ACID_PUDDLE_TICK) - 1, f"тиков {ticks_seen}"
    assert abs(dealt - ticks_seen * ACID_PUDDLE_DAMAGE) < ACID_PUDDLE_DAMAGE + 1e-6, f"урон {dealt}"
    assert not _acid_puddles(g), "лужа должна исчезнуть после ACID_PUDDLE_S"


def test_cap_four_puddles_per_weapon() -> None:
    g = _game()
    for i in range(ACID_PUDDLE_MAX + 3):
        g._spawn_acid_puddle(300.0 + 80.0 * i, 500.0, "acid")
        assert len(_acid_puddles(g)) <= ACID_PUDDLE_MAX, "луж больше лимита"
    left = [p["x"] for p in _acid_puddles(g)]
    assert len(left) == ACID_PUDDLE_MAX
    assert min(left) == 300.0 + 80.0 * 3, "самые старые должны уйти первыми"


def test_weapon_registration() -> None:
    spec = WEAPONS["acid"]
    assert spec.slot == 10 and WEAPON_ORDER[-1] == "acid"
    assert "acid" in WEAPON_DROP_POOL
    assert spec.puddle and spec.bullet_sprite == "acid"
    assert "acid" in SoundManager.SHOT_PARAMS
    gain, tone, noise, decay, bright = SoundManager.SHOT_PARAMS["acid"]
    assert tone < SoundManager.SHOT_PARAMS["pistol"][1], "кислотный выстрел должен быть ниже пистолета"
    assert noise >= 0.8, "шипение: высокий уровень шума"


def test_inventory_slot_selects_acid() -> None:
    # шаг 27 E: клавиши 1-4 — слоты инвентаря; кислотный плеватель — в своём слоте (не в 0)
    g = _game()
    g.player.owned_weapons.append("acid")
    g.player.ammo["acid"] = 10
    g.player.switch_weapon_slot(len(g.player.owned_weapons))
    assert g.player.current_weapon == "acid"


def test_fire_puddle_still_hurts_player() -> None:
    g = _game()
    g.player.invuln_timer = 0.0
    g.add_puddle(g.player.x, g.player.y, "fire", "player", M.FIRE_PUDDLE_S, M.FIRE_PUDDLE_R,
                 M.FIRE_PUDDLE_DAMAGE, M.FIRE_PUDDLE_TICK)
    hp0 = g.player.hp
    for _ in range(int(1.0 / DT)):
        g.player.invuln_timer = 0.0
        g._update_puddles(DT)
    assert g.player.hp < hp0, "огненная лужа перестала бить игрока"


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("puddle_where_bullet_ends", test_puddle_where_bullet_ends),
        ("puddle_on_hit_and_direct_damage", test_puddle_on_hit_and_direct_damage),
        ("puddle_hurts_monster_inside_only", test_puddle_hurts_monster_inside_only),
        ("cap_four_puddles_per_weapon", test_cap_four_puddles_per_weapon),
        ("weapon_registration", test_weapon_registration),
        ("inventory_slot_selects_acid", test_inventory_slot_selects_acid),
        ("fire_puddle_still_hurts_player", test_fire_puddle_still_hurts_player),
    ]:
        try:
            fn()
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
