"""Ход 40 (решение автора): бросок оружия сохраняет его состояние. Дроп хранит снимок запаса патронов,
подъём возвращает ровно снимок. Цикл «бросил → поднял» нейтрален: двойной цикл не меняет запас.
Дроп без снимка (с монстра, у Сборщика) — стартовый запас, как раньше (баланс не меняется).
Запуск: python tests/test_drop_ammo_h40.py"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
from monsters import Pickup  # noqa: E402
from save_manager import SaveManager  # noqa: E402
from weapons import WEAPONS  # noqa: E402


def _game():
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.save.all_weapons_open = True  # все стволы открыты — проверка идёт по патронам, не по открытию
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.monsters = []
    g.state = M.STATE_PLAYING
    g.player.x, g.player.y = 640.0, 360.0
    return g


def _floor_drop(g, wid: str, ammo=None) -> Pickup:
    p = Pickup(x=g.player.x + 60, y=g.player.y, kind=f"weapon:{wid}", radius=16.0, ttl=20.0, ammo=ammo)
    g.pickups = [p]
    return p


def _last_drop(g, wid: str) -> Pickup:
    drops = [q for q in g.pickups if q.kind == f"weapon:{wid}"]
    assert drops, f"дроп {wid} не появился на полу"
    return drops[-1]


def _replace(g, slot: int, drop: Pickup) -> None:
    g.pickups = [drop]
    g._replace_pick = drop
    g._replace_with_slot(slot)


def test_cycle_restores_exact_state() -> None:
    """Бросил → поднял: патроны до броска == патроны после подъёма; двойной цикл не меняет запас."""
    g = _game()
    pl = g.player
    pl.owned_weapons = ["pistol", "minigun", "shotgun", "laser"]
    pl.current_weapon = "pistol"
    pl.ammo["minigun"] = 42                      # состояние, которое нельзя потерять при броске
    pl.ammo["smg"] = 7
    smg_drop = _floor_drop(g, "smg")             # свежий дроп (как с монстра): стартовый запас при подъёме
    _replace(g, 1, smg_drop)                     # smg в слот 1, minigun падает на пол со снимком 42
    assert pl.owned_weapons[1] == "smg"
    mini_drop = _last_drop(g, "minigun")
    assert mini_drop.ammo == 42, mini_drop.ammo
    before_smg = pl.ammo["smg"]                  # состояние smg в руках до следующего броска
    for cycle in range(2):
        # бросаем smg (снимок = текущий запас), поднимаем minigun обратно с пола
        _replace(g, 1, mini_drop)
        assert pl.owned_weapons[1] == "minigun"
        assert pl.ammo["minigun"] == 42, (cycle, pl.ammo["minigun"])
        smg_on_floor = _last_drop(g, "smg")
        assert smg_on_floor.ammo == before_smg, (cycle, smg_on_floor.ammo, before_smg)
        # возвращаем smg: состояние идентично тому, что было до броска; minigun падает на пол снимком
        _replace(g, 1, smg_on_floor)
        assert pl.owned_weapons[1] == "smg"
        assert pl.ammo["smg"] == before_smg, (cycle, pl.ammo["smg"], before_smg)
        mini_drop = _last_drop(g, "minigun")
        assert mini_drop.ammo == 42, (cycle, mini_drop.ammo)
    print(f"  цикл бросить/поднять ×2: smg {before_smg}, minigun 42 — без изменения")


def test_pickup_into_free_slot_restores_snapshot() -> None:
    """Подбор в свободный слот с дропа-снимка: запас ровно снимок, не +стартовый."""
    g = _game()
    pl = g.player
    pl.owned_weapons = ["pistol", "minigun"]
    pl.ammo["smg"] = 5
    p = Pickup(x=pl.x, y=pl.y, kind="weapon:smg", radius=16.0, ttl=20.0, ammo=5)
    got = g._take_weapon_pickup(p)
    assert got == "equip", got
    assert "smg" in pl.owned_weapons and pl.ammo["smg"] == 5, pl.ammo["smg"]
    print("  подбор в свободный слот: снимок 5 возвращён как есть")


def test_monster_drop_keeps_start_ammo() -> None:
    """Дроп без снимка (с монстра) — стартовый запас, как раньше. Баланс не меняется."""
    g = _game()
    pl = g.player
    pl.owned_weapons = ["pistol"]
    pl.ammo["smg"] = 0
    p = Pickup(x=pl.x, y=pl.y, kind="weapon:smg", radius=16.0, ttl=None, ammo=None)
    assert g._take_weapon_pickup(p) == "equip"
    start = WEAPONS["smg"].start_ammo
    assert pl.ammo["smg"] == min(WEAPONS["smg"].max_ammo, start), (pl.ammo["smg"], start)
    print(f"  дроп с монстра: стартовый запас {start} (как раньше)")


def main() -> int:
    tests = [test_cycle_restores_exact_state, test_pickup_into_free_slot_restores_snapshot,
             test_monster_drop_keeps_start_ammo]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
