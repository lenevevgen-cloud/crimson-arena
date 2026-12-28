"""
Бестиарий (шаг 23, D): записи, уровни появления, механики, накопитель «встречен».

Проверки:
- записи: 12 обычных типов (8 старых и 4 новых шага 30) и 10 боссов (по одному на уровень), ключи накопителя;
- уровни появления — из составов волн и пулов призыва боссов; формат диапазонов;
- механики — строки по коду; числа взрывателя сверены с main.py (продублированы в bestiary.py);
- накопитель «встречен»: убийство обычного монстра и босса пишет ключ при первом убийстве;
- миграция v2 → v3: поле codex_monsters добавляется дефолтом, остальное не меняется;
- статусы «встречен/не встречен»; вкладка рисует силуэт у не встреченных и не падает;
- шаг 30 K: новые виды — «встречен» по появлению в бою, счётчики убийств и смертей, стадии карточки,
  миграция v11 → v12, цифры карточки сверены с константами monsters_new, дроп рыхлителя — только монеты.

Запуск: python tests/test_bestiary.py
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

import bestiary  # noqa: E402
import hud as hud_mod  # noqa: E402
import main as M  # noqa: E402
import monsters as mon  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402


def _save(name: str, data: dict = None) -> SaveManager:
    path = os.path.join(WORK, name)
    if data is not None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    return SaveManager(path=path)


def test_entries_shape() -> None:
    import boss_schedule as BS  # ход 26: боссы бестиария — по сложности; boss:1 не выводится ни на одной
    for d in (0, 1, 2):
        es = bestiary.entries(_save("shape.json"), d)
        mons = [e for e in es if e.kind == bestiary.KIND_MONSTER]
        bosses = [e for e in es if e.kind == bestiary.KIND_BOSS]
        assert len(mons) == 12 and len(bosses) == len(BS.boss_levels(d)), (d, len(mons), len(bosses))
        assert {e.key for e in mons} == set(bestiary.BESTIARY_MONSTERS)
        assert [e.key for e in bosses] == [f"boss:{n}" for n in BS.boss_levels(d)], d
        assert all(e.name and e.mechanic for e in es)
        assert all(e.status == bestiary.UNMET for e in es), "на чистом сохранении все не встречены"
        for e in bosses:
            n = int(e.key.split(":")[1])
            assert e.name == BS.ROLE_NAME[BS.boss_entry(d, n)[0]] == e.boss_profile.name, (d, n)
        assert "boss:1" not in {e.key for e in es}
    print("  записи: 12 обычных типов; боссы: Рядовой boss:6–10, Ветеран boss:4–10, Кошмар boss:2–10; boss:1 нет")


def test_levels_from_waves_and_summons() -> None:
    es = {e.key: e for e in bestiary.entries(_save("lv.json"), 2)}
    assert es["zombie"].levels == tuple(range(1, 11)), es["zombie"].levels
    assert es["tank"].levels[0] == 2, "танк — с уровня 2"
    assert es["buffer"].levels == (5, 8, 9, 10), es["buffer"].levels
    assert es["boss:4"].levels == (4,)
    assert "toxic" in {k for k in es if es[k].levels and 4 in es[k].levels}
    print("  уровни: из составов волн; боссы — свой уровень")


def test_format_levels() -> None:
    f = bestiary.format_levels
    assert f((1, 2, 3, 5, 8, 9, 10)) == "1–3, 5, 8–10"
    assert f((1,)) == "1" and f((2, 3, 4)) == "2–4" and f(()) == "—"
    assert f((1, 3, 5)) == "1, 3, 5"
    print("  формат уровней: диапазоны и отдельные номера")


def test_mechanics_numbers_match_code() -> None:
    assert bestiary.BOMBER_BLAST_RADIUS == M.BOMBER_BLAST_RADIUS
    assert bestiary.BOMBER_BLAST_DAMAGE == M.BOMBER_BLAST_DAMAGE
    assert bestiary.BOMBER_FUSE_S == mon.Monster("bomber", 0, 0).fuse_timer
    spit = bestiary.monster_mechanic("spitter")
    assert "210–330" in spit and "20" in spit
    boss1 = bestiary.boss_mechanic(mon.BOSS_PROFILES[1])
    assert f"веер {mon.BOSS_PROFILES[1].fan_count_1}/{mon.BOSS_PROFILES[1].fan_count_2}" in boss1
    assert "вторая фаза" in boss1
    print("  механики: числа взрывателя совпадают с main.py, плевун и босс — по коду")


def test_kill_key_and_migration() -> None:
    assert bestiary.kill_key("zombie", 3) == "zombie"
    assert bestiary.kill_key("boss", 6) == "boss:6"
    p = os.path.join(WORK, "v2.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"version": 2, "best_score": 321, "codex_upgrades": ["crit"], "bosses_defeated": [4]}, f)
    sm = SaveManager(path=p)
    assert sm.codex_monsters == set(), "новое поле — дефолт"
    assert sm.best_score == 321 and sm.codex_upgrades == {"crit"} and sm.bosses_defeated == {4}
    sm.record_monster_killed("tank")
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION >= 5
    assert data["codex_monsters"] == ["tank"] and data["codex_upgrades"] == ["crit"]
    assert data["bosses_defeated"] == [4], "существующие поля не меняются"
    print("  миграция v2 → v3: codex_monsters дефолтом, остальные поля не тронуты")


def test_kill_records_monster_and_boss() -> None:
    g = M.Game()
    g.save = _save(f"kill_{time.time_ns()}.json")
    g.start_new_run(level_idx=0, diff_idx=0)
    g._on_monster_killed(mon.Monster("zombie", 300.0, 300.0, elite=False))
    assert "zombie" in g.save.codex_monsters
    assert "zombie" in _save(os.path.basename(g.save.path)).codex_monsters, "пишется на диск сразу"
    boss = mon.Monster("boss", 300.0, 300.0, elite=False, boss_profile=mon.BOSS_PROFILES[1])
    g._on_monster_killed(boss)
    assert "boss:1" in g.save.codex_monsters
    assert "boss:2" not in g.save.codex_monsters
    print("  убийство: монстр и босс уровня пишутся в накопитель")


def test_status_and_silhouette_draw() -> None:
    g = M.Game()
    g.save = _save(f"draw_{time.time_ns()}.json")
    g.save.record_monster_killed("zombie")
    g.save.record_monster_killed("boss:5")
    es = {e.key: e for e in bestiary.entries(g.save, 2)}  # Кошмар: босс уровня 5 есть в расписании
    assert es["zombie"].status == bestiary.MET and es["boss:5"].status == bestiary.MET
    assert es["tank"].status == bestiary.UNMET
    g.state = M.STATE_CODEX
    g.codex_tab = 2
    g.draw()
    met_sprite = g.hud._bestiary_sprite(es["zombie"], g.assets["monsters"])
    unmet_sprite = g.hud._bestiary_silhouette(es["tank"], g.hud._bestiary_sprite(es["tank"], g.assets["monsters"]))
    assert met_sprite is not unmet_sprite
    assert g.hud.codex_scroll_max >= 0
    print("  статусы и вкладка: встречен/не встречен, силуэт, отрисовка без ошибок")


def test_new_cards_stages_and_numbers() -> None:
    import monsters_new as MN
    # числа карточки — из констант кода (ТЗ): HP, скорость, радиусы, кулдауны
    assert MN.BURROW_HP == 111.0 and MN.COLLECTOR_HP == 48.0
    assert abs(MN.RES_HP - 57.6) < 1e-6 and abs(MN.WASP_HP - 38.4) < 1e-6
    assert bestiary.numbers_text("resonator").startswith("HP 57,6 ·"), bestiary.numbers_text("resonator")
    assert "HP 111 ·" in bestiary.numbers_text("burrower") and "цикл 2–3 с" in bestiary.numbers_text("burrower")
    assert "канал подбора 1,5 с" in bestiary.numbers_text("collector")
    # стадии знания: 0 — только «опасен»; 1 — + «контрится» и «роняет»; 25 — + «цифры»
    assert [r[0] for r in bestiary.new_card_rows("wasp", 0)] == ["опасен"]
    assert [r[0] for r in bestiary.new_card_rows("wasp", 1)] == ["опасен", "контрится", "роняет"]
    assert [r[0] for r in bestiary.new_card_rows("wasp", 24)] == ["опасен", "контрится", "роняет"]
    assert [r[0] for r in bestiary.new_card_rows("wasp", 25)] == ["опасен", "контрится", "роняет", "цифры"]
    assert bestiary.knowledge_stage(0) == 0 and bestiary.knowledge_stage(1) == 1 and bestiary.knowledge_stage(25) == 2
    # «роняет»: патроны и аптечка падают с любого убийства (main._on_monster_killed), поэтому строка общая
    for t in bestiary.NEW_TYPES:
        assert bestiary.GLOBAL_DROPS_TEXT in bestiary.DROPS_TEXT[t], t
    assert bestiary.DROPS_TEXT["burrower"].startswith("Монеты. "), "у рыхлителя монеты, не патроны"
    print("  карточки: стадии 0/1/25, числа совпадают с кодом, «роняет» с общей строкой про патроны")


# Известный дефект (REPORT 4е): с Arial (метрики эталона tests/fontref.py) эти строки карточки 536×96
# не влезают в ширину текста (440 px) и обрезаются «…» (hud._fit_text). Layout не меняется по решению автора;
# список фиксирует состояние. Новая строка сверх списка — ошибка; исправленная строка — тоже ошибка (убрать из списка).
KNOWN_CARD_OVERFLOW = {
    ("burrower", "контрится"), ("burrower", "цифры"),
    ("resonator", "контрится"), ("resonator", "роняет"), ("resonator", "цифры"),
    ("wasp", "контрится"), ("wasp", "роняет"),
    ("collector", "опасен"), ("collector", "контрится"), ("collector", "роняет"),
}


def test_drops_line_fits_card() -> None:
    # Ширины меряются эталонным шрифтом Arial-метрик (не системным): одинаково на любой машине.
    import fontref
    f = fontref.arial_bold(13)  # та же роль и кегль, что hud.font_xs (typography: xs = 13, bold)
    avail = 536 - (hud_mod.BEST_ICON_BOX + 16) - 12
    overflow = set()
    for t in bestiary.NEW_TYPES:
        for label, text in bestiary.new_card_rows(t, 25):
            lab = f.render(label + ": ", True, (0, 0, 0))
            w = f.size(text)[0] + lab.get_width()
            if w > avail:
                overflow.add((t, label))
    new = overflow - KNOWN_CARD_OVERFLOW
    fixed = KNOWN_CARD_OVERFLOW - overflow
    assert not new, f"новые строки не влезают в карточку (Arial-метрики): {sorted(new)}"
    assert not fixed, f"строки из известного списка больше не переполняют, убрать из KNOWN_CARD_OVERFLOW: {sorted(fixed)}"
    print(f"  карточки: переполнений Arial-метрик {len(overflow)} — все зафиксированы как известный дефект 4е")


def test_abandon_run_saves_bestiary_counters() -> None:
    g = M.Game()
    path = os.path.join(WORK, f"abandon_{time.time_ns()}.json")
    g.save = SaveManager(path=path)
    g.start_new_run(level_idx=0, diff_idx=0)
    for _ in range(2):
        g._on_monster_killed(mon.Monster("resonator", 300.0, 300.0, elite=False))
    g.state = M.STATE_PAUSED
    assert g.save.kill_count("resonator") == 2
    if os.path.exists(path):  # до выхода счётчик на диске не нужен (пишется при конце забега или выходе)
        with open(path, encoding="utf-8") as f:
            assert (json.load(f).get("kill_counts") or {}).get("resonator") is None, "до выхода счётчик не пишется"
    g._abandon_run()
    g._go_menu()
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["kill_counts"] == {"resonator": 2}, data.get("kill_counts")
    assert g.state == M.STATE_MENU and g.player is None
    assert data.get("best_score", 0) == g.save.best_score, "счёт забега в файл не пишется"
    print("  выход в меню из боя: счётчики бестиария сохраняются, забег не пишется")


def test_new_species_seen_kill_and_death_counters() -> None:
    g = M.Game()
    g.save = _save(f"newk_{time.time_ns()}.json")
    g.start_new_run(level_idx=0, diff_idx=0)
    es = {e.key: e for e in bestiary.entries(g.save)}
    assert es["resonator"].status == bestiary.UNMET, "до появления в бою — не встречен"
    # появление в бою отмечает вид (один раз, файл сразу)
    assert g.save.mark_seen("resonator") is True and g.save.mark_seen("resonator") is False
    assert _save(os.path.basename(g.save.path)).is_seen("resonator"), "пишется на диск сразу"
    es = {e.key: e for e in bestiary.entries(g.save)}
    assert es["resonator"].status == bestiary.MET and es["wasp"].status == bestiary.UNMET
    # счётчик убийств растёт при каждом убийстве вида; накопитель «встречен» — прежний
    for _ in range(3):
        g._on_monster_killed(mon.Monster("resonator", 300.0, 300.0, elite=False))
    assert g.save.kill_count("resonator") == 3
    es = {e.key: e for e in bestiary.entries(g.save)}
    assert es["resonator"].kills == 3 and bestiary.knowledge_stage(es["resonator"].kills) == 1
    # смерть игрока от вида: одна запись за забег, учитывается в карточке
    g._last_hit = ("wasp", "contact")
    g._finish_run(victory=False, reached_level=1)
    assert g.save.death_count("wasp") == 1, g.save.death_by
    es = {e.key: e for e in bestiary.entries(g.save)}
    assert es["wasp"].deaths == 1
    print("  накопители: встреча один раз, счётчики убийств и смертей по виду")


def test_new_card_draw_and_icons() -> None:
    g = M.Game()
    g.save = _save(f"newdraw_{time.time_ns()}.json")
    g.save.mark_seen("burrower")
    g.save.count_kill("burrower")
    es = {e.key: e for e in bestiary.entries(g.save)}
    surf = pygame.Surface((560, 120), pygame.SRCALPHA)
    for key in ("burrower", "resonator", "wasp", "collector"):
        for kills in (0, 1, 25):
            e = es[key]
            e = bestiary.BestiaryEntry(kind=e.kind, key=e.key, mtype=e.mtype, name=e.name, mechanic=e.mechanic,
                                       levels=e.levels, status=bestiary.MET, kills=kills, deaths=2)
            g.hud._paint_new_bestiary_card(surf, pygame.Rect(0, 0, 536, 96), e)
    # неизвестный вид — силуэт (иконка того же размера, но другой цвет)
    met_icon = g.hud._new_icon("wasp", True)
    unmet_icon = g.hud._new_icon("wasp", False)
    assert met_icon.get_size() == unmet_icon.get_size() and met_icon.get_size()[0] <= 84
    print("  карточки: отрисовка на всех стадиях, иконки цветные и силуэты")


def test_progress_v12_migration_and_fields() -> None:
    assert PROGRESS_VERSION == 15  # ход 25: сброс убийств boss:N (версия 15); W1.1 — полный экран (версия 14)
    p = os.path.join(WORK, "v11.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"version": 11, "best_score": 77, "codex_monsters": ["tank"], "presented": ["burrower"]}, f)
    sm = SaveManager(path=p)
    assert sm.codex_seen == set() and sm.kill_counts == {} and sm.death_by == {}, "новые поля — дефолт"
    assert sm.best_score == 77 and sm.presented == {"burrower"}
    sm.mark_seen("wasp")
    sm.count_kill("wasp")
    sm.add_death_by("wasp")
    sm.save()
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION and data["codex_seen"] == ["wasp"]
    assert data["kill_counts"] == {"wasp": 1} and data["death_by"] == {"wasp": 1}
    assert data["codex_monsters"] == ["tank"] and data["presented"] == ["burrower"], "старые поля не меняются"
    # мусор в файле отбрасывается, а не падает
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"version": 12, "kill_counts": {"wasp": "x", "tank": -1, "zombie": 4, "ok": True}}, f)
    sm2 = SaveManager(path=p)
    assert sm2.kill_counts == {"zombie": 4}, sm2.kill_counts
    print("  миграция v11 → v12: новые накопители дефолтом, мусор отбрасывается")


def main() -> int:
    pygame.init()
    failed = 0
    tests = [
        ("entries_shape", test_entries_shape),
        ("levels_from_waves_and_summons", test_levels_from_waves_and_summons),
        ("format_levels", test_format_levels),
        ("mechanics_numbers_match_code", test_mechanics_numbers_match_code),
        ("kill_key_and_migration", test_kill_key_and_migration),
        ("kill_records_monster_and_boss", test_kill_records_monster_and_boss),
        ("status_and_silhouette_draw", test_status_and_silhouette_draw),
        ("new_cards_stages_and_numbers", test_new_cards_stages_and_numbers),
        ("new_species_seen_kill_and_death_counters", test_new_species_seen_kill_and_death_counters),
        ("new_card_draw_and_icons", test_new_card_draw_and_icons),
        ("drops_line_fits_card", test_drops_line_fits_card),
        ("abandon_run_saves_bestiary_counters", test_abandon_run_saves_bestiary_counters),
        ("progress_v12_migration_and_fields", test_progress_v12_migration_and_fields),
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
