"""
Единая точка урона (шаг 24 B): правила Damage и запрет обхода точки.

- Damage.effective: первичный удар не меняется; вторичный не критует, не лечит, по боссу ×0.5.
- Вторичное убийство не даёт вампиризм (живой Game, вампиризм 100%).
- Вторичный удар по боссу наносит половину урона первичного.
- Статически: take_damage монстров и игрока и _on_monster_killed вызываются только из
  _hit_monster / _hit_player / _on_monster_killed. Новые источники урона обязаны идти через точку.
"""
import ast
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from damage import BOSS_SECONDARY_MULT, Damage, HitFx  # noqa: E402
from monsters import BOSS_PROFILES, Monster  # noqa: E402


def test_effective_rules() -> None:
    primary = Damage(40.0, crit=True, lifesteal=True)
    assert primary.effective(is_boss=True) is primary, "первичный удар не меняется"
    sec = Damage(40.0, crit=True, secondary=True, lifesteal=True)
    eff = sec.effective(is_boss=False)
    assert eff.amount == 40.0 and eff.crit is False and eff.lifesteal is False, eff
    eff_boss = sec.effective(is_boss=True)
    assert eff_boss.amount == 40.0 * BOSS_SECONDARY_MULT == 20.0, eff_boss.amount
    assert BOSS_SECONDARY_MULT == 0.5


def _game():
    import main as M
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 100.0
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.player.x, g.player.y = 700.0, 500.0
    return g


def test_secondary_kill_no_vampirism() -> None:
    import random as _r
    _r.seed(7)
    g = _game()
    g.player.upgrades.levels["vampirism"] = 3   # шанс вампиризма > 0 при полном здоровье
    assert g.player.upgrades.vampirism_chance(1.0) > 0.0
    hp0 = g.player.hp
    for _ in range(60):   # вторичные убийства: лечения быть не должно ни разу
        m = Monster("zombie", 760.0, 500.0, elite=False)
        g.monsters = [m]
        g._hit_monster(m, Damage(1e6, secondary=True))
        assert m.dead
    assert g.player.hp == hp0, f"вторичное убийство не лечит: {hp0} -> {g.player.hp}"

    healed = 0
    for _ in range(60):   # первичные убийства: вампиризм срабатывает
        m = Monster("zombie", 760.0, 500.0, elite=False)
        g.monsters = [m]
        before = g.player.hp
        g._hit_monster(m, Damage(1e6))
        healed += g.player.hp > before
    assert healed > 0, "первичное убийство лечит вампиризмом"


def test_secondary_boss_half_damage() -> None:
    g = _game()
    boss = Monster("boss", 760.0, 500.0, boss_profile=BOSS_PROFILES[1])
    g.monsters = [boss]
    hp0 = boss.hp
    g._hit_monster(boss, Damage(100.0))
    prim = hp0 - boss.hp
    hp1 = boss.hp
    g._hit_monster(boss, Damage(100.0, secondary=True))
    sec = hp1 - boss.hp
    assert abs(sec - prim * BOSS_SECONDARY_MULT) < 1e-6, (prim, sec)


def test_secondary_no_crit_on_monster() -> None:
    g = _game()
    m = Monster("zombie", 760.0, 500.0, elite=False)
    g.monsters = [m]
    g._hit_monster(m, Damage(10.0, secondary=True, crit=True), HitFx(number=True))
    assert m.hit_flash_crit is False, "вторичный удар не даёт критическую вспышку"


def test_all_damage_goes_through_point() -> None:
    """Статическая проверка: прямых вызовов take_damage/_on_monster_killed вне точки нет."""
    allowed_take = {"_hit_monster", "_hit_player"}
    allowed_kill = {"_hit_monster", "_on_monster_killed"}
    for fname in ("main.py",):
        tree = ast.parse(open(os.path.join(ROOT, fname), encoding="utf-8").read())
        parents = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node

        def enclosing(node):
            cur = node
            while cur in parents:
                cur = parents[cur]
                if isinstance(cur, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return cur.name
            return "<module>"

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr == "take_damage":
                where = enclosing(node)
                assert where in allowed_take, f"{fname}:{node.lineno} take_damage вне точки ({where})"
            if node.func.attr == "_on_monster_killed":
                where = enclosing(node)
                assert where in allowed_kill, f"{fname}:{node.lineno} _on_monster_killed вне точки ({where})"


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    test_effective_rules()
    test_secondary_kill_no_vampirism()
    test_secondary_boss_half_damage()
    test_secondary_no_crit_on_monster()
    test_all_damage_goes_through_point()
    print("OK: правила точки урона, вторичный урон и запрет обхода")


if __name__ == "__main__":
    main()
