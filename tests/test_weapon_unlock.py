"""
Разблокировка оружия по кампании (шаг 22, B).

Открыты всегда: пистолет, автомат (SMG), дробовик. Остальные семь открываются по одному
за прохождение уровней кампании 1–7 (уровень пройден = его оружие открыто). Хранение — progress.json.

Проверки:
- стартовый прогресс: открыты только три всегда-открытых ствола;
- register_clear открывает оружие уровня; повторный clear не ломает;
- разблокировки сохраняются в progress.json и загружаются из него;
- старый progress.json без поля weapons_unlocked выводит открытое из cleared;
- переключатель «Всё оружие открыто» сохраняется, действует сразу и всегда;
- закрытое оружие не выпадает (пул дропа) и не выдаётся (подбор) в игре;
- новый забег не отбирает уже полученное оружие, но дроп фильтруется по прогрессу;
- roll_drops с пустым пулом не даёт оружия, с пулом — только из пула.

Запуск: python tests/test_weapon_unlock.py
"""
import json
import os
import random
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
WORK = tempfile.mkdtemp()
os.chdir(WORK)

import pygame  # noqa: E402

from monsters import Monster, Pickup, roll_drops  # noqa: E402
from save_manager import ALWAYS_OPEN_WEAPONS, WEAPON_CAMPAIGN_UNLOCK, SaveManager  # noqa: E402
from weapons import WEAPON_DROP_POOL  # noqa: E402

ALL_WEAPONS = ["pistol", "shotgun", "smg", "laser", "grenade", "minigun", "plasma", "missile", "cryo", "acid"]


def _fresh(name: str) -> str:
    return os.path.join(WORK, name)


def test_start_state() -> None:
    sm = SaveManager(path=_fresh("start.json"))
    open_now = [w for w in ALL_WEAPONS if sm.weapon_open(w)]
    assert sorted(open_now) == sorted(ALWAYS_OPEN_WEAPONS) == ["pistol", "shotgun", "smg"], open_now
    assert sm.all_weapons_open is False
    print("  старт: открыты", open_now)


def test_campaign_unlocks_one_per_level() -> None:
    assert sorted(WEAPON_CAMPAIGN_UNLOCK.values()) == list(range(7)), "семь оружий на уровни 1–7"
    sm = SaveManager(path=_fresh("campaign.json"))
    for level_idx, wid in sorted(((i, w) for w, i in WEAPON_CAMPAIGN_UNLOCK.items())):
        assert not sm.weapon_open(wid), f"{wid} открыто до прохождения"
        sm.register_clear(level_idx, 0, 10)
        assert sm.weapon_open(wid), f"{wid} не открылось после уровня {level_idx + 1}"
        sm.register_clear(level_idx, 0, 10)  # повтор не ломает
        assert sm.weapon_open(wid)
    assert all(sm.weapon_open(w) for w in ALL_WEAPONS)
    print("  кампания: 7 оружий открываются по одному за уровень 1–7")


def test_persist_and_reload() -> None:
    path = _fresh("persist.json")
    sm = SaveManager(path=path)
    sm.register_clear(2, 1, 50)  # уровень 3 -> minigun
    sm.set_all_weapons_open(False)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert "minigun" in data["weapons_unlocked"], data.get("weapons_unlocked")
    sm2 = SaveManager(path=path)
    assert sm2.weapon_open("minigun") and not sm2.weapon_open("plasma")
    print("  сохранение: weapons_unlocked =", data["weapons_unlocked"])


def test_legacy_file_derives_from_cleared() -> None:
    path = _fresh("legacy.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"cleared": {"0": 1, "3": 2}, "unlocked_levels": 5}, f)
    sm = SaveManager(path=path)
    assert sm.weapon_open("laser"), "уровень 1 пройден -> laser открыт"
    assert sm.weapon_open("plasma"), "уровень 4 пройден -> plasma открыт"
    assert not sm.weapon_open("cryo") and not sm.weapon_open("acid")
    print("  старый файл: открыто выведено из cleared")


def test_all_weapons_toggle() -> None:
    path = _fresh("toggle.json")
    sm = SaveManager(path=path)
    assert sm.set_all_weapons_open(True)
    assert all(sm.weapon_open(w) for w in ALL_WEAPONS), "переключатель открывает всё сразу"
    sm2 = SaveManager(path=path)
    assert sm2.all_weapons_open and sm2.weapon_open("acid"), "переключатель переживает перезапуск"
    sm2.set_all_weapons_open(False)
    assert not sm2.weapon_open("acid"), "выключение возвращает закрытое"
    print("  переключатель: включён/выключен, сохраняется")


def test_roll_drops_respects_pool() -> None:
    random.seed(1234)
    m = Monster("zombie", 200.0, 200.0)
    empty_weapons = 0
    for _ in range(4000):
        for p in roll_drops(m, 1.0, []):
            if p.kind.startswith("weapon:"):
                empty_weapons += 1
    assert empty_weapons == 0, "пустой пул: оружие не выпадает"
    pool = ["smg", "shotgun"]
    seen = set()
    boss = Monster("boss", 200.0, 200.0)
    for _ in range(300):
        for p in roll_drops(boss, 1.0, pool):
            if p.kind.startswith("weapon:"):
                seen.add(p.kind.split(":", 1)[1])
    assert seen and seen <= set(pool), seen
    assert "acid" in WEAPON_DROP_POOL, "кислота в общем пуле дропа (ошибка шага 20 C)"
    print("  дроп: пустой пул — 0; пул [smg, shotgun] -> ", sorted(seen))


def test_game_filters_pickup_and_drop() -> None:
    import main as M

    random.seed(7)
    g = M.Game()
    g.save = SaveManager(path=_fresh("game.json"))  # чистый прогресс: открыты три ствола
    # пистолет вечный и не дропается: дроп-пул стартового прогресса = дробовик и автомат
    assert sorted(g._weapon_drop_pool()) == ["shotgun", "smg"], g._weapon_drop_pool()
    g.save.register_clear(0, 0, 10)  # laser открыт
    assert "laser" in g._weapon_drop_pool()

    g.start_new_run(level_idx=0, diff_idx=0)
    assert not g.save.weapon_open("cryo")
    owned_before = list(g.player.owned_weapons)
    assert g._take_weapon_pickup(Pickup(x=0.0, y=0.0, kind="weapon:cryo")), "закрытое: предмет пропадает"
    assert g.player.owned_weapons == owned_before
    assert g._take_weapon_pickup(Pickup(x=0.0, y=0.0, kind="weapon:smg")), "открытое оружие подбирается"
    assert "smg" in g.player.owned_weapons

    # уже полученное в текущем забеге не отбирается, даже если прогресс его закрыл
    # (закрыть можно только сбросом прогресса; здесь имитируем это прямым снятием из набора)
    g.save.weapons_unlocked.discard("laser")
    g.save.all_weapons_open = False
    assert g.player.acquire_weapon("laser")
    assert "laser" in g.player.owned_weapons
    g.save.weapons_unlocked.discard("laser")
    assert "laser" in g.player.owned_weapons, "полученное в забеге не отбирается"
    assert g._weapon_drop_pool().count("laser") == 0, "а дроп уже фильтруется"
    print("  игра: закрытое не выдаётся, открытое подбирается, пул фильтруется по прогрессу")


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("start_state", test_start_state),
        ("campaign_unlocks_one_per_level", test_campaign_unlocks_one_per_level),
        ("persist_and_reload", test_persist_and_reload),
        ("legacy_file_derives_from_cleared", test_legacy_file_derives_from_cleared),
        ("all_weapons_toggle", test_all_weapons_toggle),
        ("roll_drops_respects_pool", test_roll_drops_respects_pool),
        ("game_filters_pickup_and_drop", test_game_filters_pickup_and_drop),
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
