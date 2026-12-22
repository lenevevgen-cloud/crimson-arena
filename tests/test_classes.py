"""
Классы персонажей (шаг 22, C): четыре класса на забег, последний выбор в progress.json.

Проверки:
- статы каждого класса: HP, скорость, заряды рывка, стартовое оружие, монеты;
- Диверсант: 2 заряда рывка сохраняются в игре (и после перехода на уровень);
- Барабанщик: дрон ранг 1 без траты монет магазина, дрон реально стреляет;
- Берсерк: убийство ближе 120 px даёт +2 HP, стакается с вампиризмом; дальнее — нет;
- Берсерк: подобранное оружие превращается в монеты (цена × 5), не выдаётся;
- выбор класса запоминается в progress.json и подхватывается при старте;
- клик по строке классов на экране выбора уровня.

Запуск: python tests/test_classes.py
"""
import os
import random
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
from monsters import Monster, Pickup  # noqa: E402
from player import (  # noqa: E402
    BERSERK_KILL_HEAL,
    BERSERK_KILL_RANGE,
    CHARACTER_CLASSES,
    CLASS_ORDER,
    WEAPON_DROP_PRICE,
    Player,
)
from save_manager import SaveManager  # noqa: E402

DT = 1.0 / 60.0


class _Keys:
    """Нажата только указанная клавиша; Player.update читает keys[код]."""

    def __init__(self, *pressed: int) -> None:
        self.pressed = set(pressed)

    def __getitem__(self, key) -> bool:
        return key in self.pressed


def _unlock_all(sm: SaveManager) -> None:
    """Открывает все классы тем же путём, что игрок: уровни 3 и 5, босс уровня 7 (шаг 22 D)."""
    sm.register_clear(2, 0, 1)
    sm.register_clear(4, 0, 1)
    sm.register_boss_kill(6)


def _fresh_game(cid: str) -> "M.Game":
    g = M.Game()
    g.save = SaveManager(path=os.path.join(os.getcwd(), f"progress_{cid}.json"))
    _unlock_all(g.save)
    g.run_class = cid
    g.start_new_run(level_idx=0, diff_idx=0)
    return g


def test_class_stats() -> None:
    expect = {
        "rifleman": (100.0, 1.00, 1, "pistol", 1.00),
        "saboteur": (75.0, 1.10, 2, "smg", 1.00),
        "drummer": (100.0, 0.85, 1, "pistol", 1.25),
        "berserker": (100.0, 1.00, 1, "shotgun", 1.00),
    }
    assert tuple(CHARACTER_CLASSES) == CLASS_ORDER
    for cid, (hp, spd, dash, weapon, coin) in expect.items():
        pl = Player(0, 0)
        pl.apply_class(cid)
        assert pl.max_hp == hp and pl.hp == hp, (cid, pl.max_hp)
        assert pl.speed_mult == spd, (cid, pl.speed_mult)
        assert pl.max_dash_charges == dash and pl.dash_charges == dash, (cid, pl.max_dash_charges)
        assert pl.current_weapon == weapon and weapon in pl.owned_weapons, (cid, pl.owned_weapons)
        assert "pistol" in pl.owned_weapons
        assert pl.coin_mult == coin, (cid, pl.coin_mult)
    print("  статы: 4 класса совпадают с таблицей")


def test_speed_applies_in_movement() -> None:
    dist = {}
    for cid in CLASS_ORDER:
        pl = Player(500.0, 500.0)
        pl.apply_class(cid)
        x0 = pl.x
        pl.update(DT, _Keys(pygame.K_d), (0, 0), 2000, 2000, [])
        dist[cid] = pl.x - x0  # смещение за кадр (скорость в player.py не хранится отдельно)
    assert dist["saboteur"] > dist["rifleman"] > dist["drummer"], dist
    assert abs(dist["saboteur"] / dist["rifleman"] - 1.10) < 1e-6
    assert abs(dist["drummer"] / dist["rifleman"] - 0.85) < 1e-6
    print("  скорость: диверсант ×1.10, барабанщик ×0.85 при ходьбе")


def test_saboteur_double_dash_in_game() -> None:
    g = _fresh_game("saboteur")
    assert g.player.max_dash_charges == 2 and g.player.dash_charges == 2
    g._load_level(1)  # переход на другой уровень не сбрасывает класс
    assert g.player.max_dash_charges == 2
    g2 = _fresh_game("rifleman")
    assert g2.player.max_dash_charges == 1
    print("  рывок: диверсант 2 заряда в игре, рядовой 1")


def test_drummer_drone_free_and_fires() -> None:
    random.seed(3)
    g = _fresh_game("drummer")
    assert g.player.shop_rank("combat_drone") == 1, "дрон ранг 1 с рождения"
    assert g.player.coins == 0, "дрон не списал монеты"
    g.monsters = [Monster("zombie", g.drone_x + 150.0, g.drone_y, hp_scale=1.0, speed_scale=1.0)]
    fired = 0
    for _ in range(int(1.2 / DT)):
        g.player_bullets.clear()
        g.update(DT)
        fired += sum(1 for b in g.player_bullets if b.color == (110, 235, 255))
        if fired:
            break
    assert fired >= 1, "дрон должен стрелять без покупки"
    g_rifle = _fresh_game("rifleman")
    assert g_rifle.player.shop_rank("combat_drone") == 0
    print("  дрон: ранг 1 бесплатно, стреляет без покупки")


def test_berserker_kill_heal_stacks() -> None:
    g = _fresh_game("berserker")
    pl = g.player
    pl.upgrades.vampirism_chance = lambda hp_ratio=1.0: 1.0  # вампиризм срабатывает всегда
    random.seed(5)
    pl.hp = 50.0
    near = Monster("zombie", pl.x + BERSERK_KILL_RANGE - 30.0, pl.y, hp_scale=1.0, speed_scale=1.0)
    g._on_monster_killed(near)
    assert abs(pl.hp - (50.0 + 2.0 + BERSERK_KILL_HEAL)) < 1e-6, pl.hp  # вампиризм +2 и класс +2
    pl.hp = 50.0
    far = Monster("zombie", pl.x + BERSERK_KILL_RANGE + 80.0, pl.y, hp_scale=1.0, speed_scale=1.0)
    g._on_monster_killed(far)
    assert abs(pl.hp - 52.0) < 1e-6, f"дальнее убийство: только вампиризм, {pl.hp}"
    print("  берсерк: близкое убийство +2 HP поверх вампиризма, дальнее — только вампиризм")


def test_berserker_converts_weapon_pickup() -> None:
    g = _fresh_game("berserker")
    g.save.register_clear(0, 0, 10)  # laser открыт кампанией
    owned_before = list(g.player.owned_weapons)
    current_before = g.player.current_weapon
    coins_before = g.player.coins
    assert g._take_weapon_pickup(Pickup(x=0.0, y=0.0, kind="weapon:laser")), "предмет взят (превращён в монеты)"
    assert g.player.coins - coins_before == 5 * WEAPON_DROP_PRICE["laser"]
    assert g.player.owned_weapons == owned_before, "оружие не выдаётся"
    assert g.player.current_weapon == current_before, "в руки не берётся"

    g2 = _fresh_game("rifleman")
    g2.save.register_clear(0, 0, 10)
    assert g2._take_weapon_pickup(Pickup(x=0.0, y=0.0, kind="weapon:laser"))
    assert "laser" in g2.player.owned_weapons, "у рядового подбор обычный (в пустой слот)"
    print("  берсерк: подбор оружия → монеты ×5 от цены дропа; у рядового подбор обычный")


def test_last_class_persists() -> None:
    path = os.path.join(os.getcwd(), "progress.json")
    if os.path.exists(path):
        os.remove(path)
    sm = SaveManager(path=path)
    assert sm.last_class == "rifleman"
    _unlock_all(sm)
    assert sm.set_last_class("drummer")
    assert SaveManager(path=path).last_class == "drummer"
    g = M.Game()
    assert g.run_class == "drummer", g.run_class
    print("  сохранение: последний класс в progress.json и при старте")


def test_class_row_click_and_keys() -> None:
    g = M.Game()
    _unlock_all(g.save)
    g.run_class = "rifleman"
    import pygame
    import camp as CP
    g.state = M.STATE_CAMP  # класс выбирается в лагере (решение автора)
    g.draw()
    center = CP.hero_rects(CLASS_ORDER)["saboteur"].center
    g._handle_camp_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=center), center)
    assert g.run_class == "saboteur"
    g.run_class = "rifleman"
    g._select_class("saboteur")
    assert g.run_class == "saboteur"
    g._cycle_class(1)
    assert g.run_class == "drummer"
    g._cycle_class(-1)
    assert g.run_class == "saboteur"
    assert SaveManager().last_class == "saboteur"
    print("  экран выбора: клик по карточке и Tab/стрелки меняют класс")


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("class_stats", test_class_stats),
        ("speed_applies_in_movement", test_speed_applies_in_movement),
        ("saboteur_double_dash_in_game", test_saboteur_double_dash_in_game),
        ("drummer_drone_free_and_fires", test_drummer_drone_free_and_fires),
        ("berserker_kill_heal_stacks", test_berserker_kill_heal_stacks),
        ("berserker_converts_weapon_pickup", test_berserker_converts_weapon_pickup),
        ("last_class_persists", test_last_class_persists),
        ("class_row_click_and_keys", test_class_row_click_and_keys),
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
