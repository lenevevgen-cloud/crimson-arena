"""
Кодекс, вкладка «Улучшения» (шаг 23, C): накопители, статусы и миграция.

Проверки:
- старый progress.json (v0 без version и v1 без codex-полей) грузится, codex-поля — пустые дефолты,
  существующие значения не меняются; при записи версия = 2;
- накопитель «открыто» пишется при первом получении улучшения, покупке товара и покупке узла дерева;
  повтор не перезаписывает файл;
- «встречено» — только для карточек, выпавших в текущем забеге; новый забег сбрасывает;
- статусы: открыто важнее встречено; не встречено — «???» вместо описания и эффекта;
- узел дерева: доступен к покупке = встречено, закрыт = не встречено;
- не встречено рисуется силуэтом (иконка другая, размер 40×40).

Запуск: python tests/test_codex_progress.py
"""
import json
import os
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
WORK = tempfile.mkdtemp()
os.chdir(WORK)
import pygame  # noqa: E402

import codex  # noqa: E402
import main as M  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402
from upgrades import UPGRADE_POOL  # noqa: E402


def _path(name: str) -> str:
    return os.path.join(WORK, name)


def _write(name: str, data: dict) -> str:
    p = _path(name)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return p


def _game_with_temp_save() -> M.Game:
    g = M.Game()
    g.save = SaveManager(path=_path(f"progress_{time.time_ns()}.json"))
    return g


# ---------------------------------------------------------------- миграция
def test_migrate_v0_file() -> None:
    p = _write("v0.json", {"best_score": 555, "player_name": "Олег", "skill_points": 4})
    sm = SaveManager(path=p)
    assert sm.best_score == 555 and sm.player_name == "Олег" and sm.skill_points == 4
    assert sm.codex_upgrades == set() and sm.codex_shop == set() and sm.codex_skills == set()
    sm.save()
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION
    assert data["best_score"] == 555 and data["codex_upgrades"] == []
    print("  миграция v0: дефолты codex, значения сохранены, version = 2")


def test_migrate_v1_file() -> None:
    p = _write("v1.json", {
        "version": 1, "best_score": 900, "skill_tree": {"core": 2}, "skill_points": 7,
        "weapons_unlocked": ["laser"], "bosses_defeated": [6], "last_class": "drummer",
    })
    sm = SaveManager(path=p)
    assert sm.best_score == 900 and sm.skill_tree == {"core": 2} and sm.skill_points == 7
    assert sm.bosses_defeated == {6} and sm.last_class == "drummer"
    assert sm.codex_upgrades == set() and sm.codex_skills == set()
    sm.record_upgrade_taken("damage")
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["codex_upgrades"] == ["damage"] and data["version"] == PROGRESS_VERSION
    assert data["skill_tree"] == {"core": 2}, "существующие поля не меняются"
    print("  миграция v1: codex-поля дефолтами, старые поля не тронуты")


# ---------------------------------------------------------------- накопители
def test_upgrade_accumulator_writes_once() -> None:
    sm = SaveManager(path=_path("acc_up.json"))
    assert sm.record_upgrade_taken("crit") is True
    assert os.path.exists(_path("acc_up.json"))
    assert sm.record_upgrade_taken("crit") is False, "повтор не пишется заново"
    assert SaveManager(path=_path("acc_up.json")).codex_upgrades == {"crit"}
    print("  накопитель улучшений: запись при первом получении, повтор без записи")


def test_shop_and_skill_accumulators() -> None:
    sm = SaveManager(path=_path("acc_shop.json"))
    assert sm.record_shop_bought("ricochet") is True and sm.record_shop_bought("ricochet") is False
    sm.skill_points = 10
    assert sm.purchase_skill("core", 1, 3) is True
    assert sm.purchase_skill("core", 3, 3) is True
    sm.reset_skills_refund(4)  # сброс дерева: ранги уходят, накопитель остаётся
    again = SaveManager(path=_path("acc_shop.json"))
    assert again.codex_shop == {"ricochet"}
    assert again.codex_skills == {"core"}, "накопитель «открыто» переживает сброс дерева"
    assert again.skill_tree == {}, "ранги после сброса обнулены"
    print("  накопители магазина и дерева: первая покупка пишется, сброс дерева не стирает")


def test_pickup_and_purchase_wiring() -> None:
    g = _game_with_temp_save()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.upgrade_choices = g.player.upgrades.get_choices(3)
    g.player.pending_level_ups = 2
    uid = g.upgrade_choices[0].uid
    g._select_upgrade(0)
    assert uid in g.save.codex_upgrades, "получение улучшения пишет накопитель"
    assert SaveManager(path=g.save.path).codex_upgrades == {uid}
    shown = {u.uid for u in g.upgrade_choices}
    assert shown <= g.run_seen_upgrades, "выпавшие карточки отмечены как встреченные (следующий уровень)"
    print("  получение улучшения: накопитель записан, карточки следующего уровня — встречены")


def test_run_seen_resets_on_new_run() -> None:
    g = _game_with_temp_save()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.upgrade_choices = g.player.upgrades.get_choices(3)
    g._mark_upgrades_seen()
    assert g.run_seen_upgrades, "в забеге есть встреченные"
    g.run_seen_shop.add("ricochet")
    g.start_new_run(level_idx=0, diff_idx=0)
    assert g.run_seen_upgrades == set() and g.run_seen_shop == set()
    print("  «встречено»: новый забег сбрасывает")


# ---------------------------------------------------------------- статусы
def test_statuses_and_text() -> None:
    p = _write("status.json", {"codex_upgrades": ["damage", "crit"]})
    sm = SaveManager(path=p)
    entries = {e.uid: e for e in codex.upgrade_entries(sm, {"crit", "fire_rate"})}
    assert entries["damage"].status == codex.STATUS_OPEN
    assert entries["crit"].status == codex.STATUS_OPEN, "открыто важнее встречено"
    assert entries["fire_rate"].status == codex.STATUS_SEEN
    assert entries["regen"].status == codex.STATUS_UNKNOWN
    unk = entries["regen"]
    assert unk.name == "Регенерация", "название видно всегда"
    assert unk.description == "???" and unk.effect == "???", "не встречено: описание и эффект — «???»"
    seen = entries["fire_rate"]
    assert seen.description != "???" and "→" in seen.effect, "эффект — из rankfx"
    assert "15%" in seen.effect, "число эффекта из формулы"
    assert len(entries) == len(UPGRADE_POOL) == 20
    print("  статусы улучшений: открыто > встречено > не встречено; «???» у неизвестных")


def test_skill_status_from_tree() -> None:
    sm = SaveManager(path=_path("tree_status.json"))
    by_uid = {e.uid: e for e in codex.skill_entries(sm)}
    assert by_uid["core"].status == codex.STATUS_SEEN, "корень доступен — виден"
    assert by_uid["atk_caliber"].status == codex.STATUS_UNKNOWN, "закрыт родителем — не встречен"
    assert by_uid["atk_caliber"].description == "???"
    sm.skill_points = 1
    sm.purchase_skill("core", 1, 3)
    by_uid = {e.uid: e for e in codex.skill_entries(sm)}
    assert by_uid["core"].status == codex.STATUS_OPEN
    assert by_uid["atk_caliber"].status == codex.STATUS_SEEN, "после покупки родителя узел доступен"
    print("  дерево: корень — встречено, закрытый — не встречено, после покупки родителя — встречено")


def test_shop_status_and_unknown_icon() -> None:
    sm = SaveManager(path=_path("shop_status.json"))
    sm.record_shop_bought("reroll_pack")
    shop_by = {e.uid: e for e in codex.shop_entries(sm, {"grenadier_belt"})}
    assert shop_by["reroll_pack"].status == codex.STATUS_OPEN
    assert shop_by["grenadier_belt"].status == codex.STATUS_SEEN
    assert shop_by["homing"].status == codex.STATUS_UNKNOWN and shop_by["homing"].effect == "???"
    g = _game_with_temp_save()
    g.draw()
    icons = g.assets["icons"]
    unknown = codex.upgrade_entries(sm, set())[0]  # damage: не встречено
    known = codex.upgrade_entries(sm, {"damage"})[0]
    icon_u = g.hud._codex_icon(unknown, icons)
    icon_k = g.hud._codex_icon(known, icons)
    assert icon_u is not icon_k, "не встреченное рисуется силуэтом, а не цветной иконкой"
    # W2.9 (часть 1): иконки улучшений/узлов/товаров — пак ИИ3 64 px (целый масштаб от базы 128)
    assert icon_u.get_size() == icon_k.get_size() == (64, 64)
    print("  магазин: статусы; силуэт неизвестной иконки отличается от цветной")


def test_codex_draw_time() -> None:
    g = _game_with_temp_save()
    g.save.record_upgrade_taken("damage")
    g.state = M.STATE_CODEX
    g.codex_tab = 1
    g.draw()
    t0 = time.perf_counter()
    for _ in range(20):
        g.draw()
    avg_ms = (time.perf_counter() - t0) / 20 * 1000
    assert avg_ms < 40, f"слишком медленно: {avg_ms:.1f} мс"
    print(f"  отрисовка вкладки «Улучшения»: {avg_ms:.2f} мс в среднем")


def main() -> int:
    pygame.init()
    failed = 0
    tests = [
        ("migrate_v0_file", test_migrate_v0_file),
        ("migrate_v1_file", test_migrate_v1_file),
        ("upgrade_accumulator_writes_once", test_upgrade_accumulator_writes_once),
        ("shop_and_skill_accumulators", test_shop_and_skill_accumulators),
        ("pickup_and_purchase_wiring", test_pickup_and_purchase_wiring),
        ("run_seen_resets_on_new_run", test_run_seen_resets_on_new_run),
        ("statuses_and_text", test_statuses_and_text),
        ("skill_status_from_tree", test_skill_status_from_tree),
        ("shop_status_and_unknown_icon", test_shop_status_and_unknown_icon),
        ("codex_draw_time", test_codex_draw_time),
    ]
    for name, fn in tests:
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
