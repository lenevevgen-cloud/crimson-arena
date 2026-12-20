"""
Кодекс, раздел «Эволюции» (шаг 26 D): все 10 рецептов видны; рецепт и эффект — «???» до первой активации;
после неё раскрываются навсегда (накопитель codex_evolutions в progress.json, миграция v3 -> v4).

До активации в записях нет ничего, кроме названия: ни название оружия, ни предмет-ингредиент, ни формула.
Абсолютный ноль оформлен как контроль (замедление, разрушение рывком, монеты ×2), без прироста DPS.
"""
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
WORK = tempfile.mkdtemp()
os.chdir(WORK)

import codex  # noqa: E402
import evolutions as E  # noqa: E402
import main as M  # noqa: E402
from save_manager import PROGRESS_VERSION, SaveManager  # noqa: E402
from upgrades import UPGRADE_MAP  # noqa: E402
from weapons import WEAPONS  # noqa: E402


def _path(name: str) -> str:
    return os.path.join(WORK, name)


def _save(name: str) -> SaveManager:
    return SaveManager(path=_path(name))


def _game(name: str) -> "M.Game":
    g = M.Game()
    g.save = _save(name)
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.level_rt.obstacles = []
    g.monsters = []
    g.puddles = []
    return g


def _entry_texts(e: codex.EvoEntry) -> str:
    return " | ".join([e.name, e.recipe, e.effect])


# ---------------------------------------------------------------- закрыто
def test_all_ten_shown_closed_without_leaks() -> None:
    sm = _save(f"c_{time.time_ns()}.json")
    es = codex.evolution_entries(sm)
    assert len(es) == 10 == len(E.EVOLUTIONS)
    assert codex.count_arsenal_open(codex.evolution_arsenal_entries(sm)) == 0
    for e in es:
        assert e.status == codex.ARSENAL_CLOSED, e.uid
        assert e.recipe == codex.UNKNOWN_TEXT and e.effect == codex.UNKNOWN_TEXT, e.uid
        src = E.EVOLUTION_MAP[e.uid]
        leaked = [w for w in (src.formula, UPGRADE_MAP[src.item].name, WEAPONS[src.weapon].name)
                  if w and w in _entry_texts(e)]
        assert not leaked, (e.uid, leaked)
    # в карточках вкладки — то же самое
    for a in codex.evolution_arsenal_entries(sm):
        assert a.condition == "рецепт: " + codex.UNKNOWN_TEXT and a.detail == codex.UNKNOWN_TEXT, a.uid


def test_absolute_zero_is_control_not_dps() -> None:
    sm = _save(f"z_{time.time_ns()}.json")
    sm.record_evolution_taken("absolute_zero")
    e = {x.uid: x for x in codex.evolution_entries(sm)}["absolute_zero"]
    assert e.effect.startswith("Контроль"), e.effect
    for word in ("замедл", "рывок", "монет"):
        assert word in e.effect, (word, e.effect)
    assert "DPS" not in e.effect and "урон" not in e.effect.lower(), e.effect


# ---------------------------------------------------------------- открытие
def test_activation_opens_forever_and_persists() -> None:
    name = f"o_{time.time_ns()}.json"
    sm = _save(name)
    assert sm.record_evolution_taken("doom") is True, "первая запись"
    assert sm.record_evolution_taken("doom") is False, "повторно — без записи"
    es = {x.uid: x for x in codex.evolution_entries(sm)}
    assert es["doom"].status == codex.ARSENAL_OPEN
    src = E.EVOLUTION_MAP["doom"]
    assert src.formula in es["doom"].recipe
    assert f"предмет ранга {src.item_rank}" in es["doom"].recipe
    assert es["doom"].effect == src.effect
    assert es["corona"].status == codex.ARSENAL_CLOSED and es["corona"].recipe == codex.UNKNOWN_TEXT, "другие закрыты"
    again = SaveManager(path=sm.path)
    assert again.codex_evolutions == {"doom"}, "пишется в progress.json"
    assert {x.uid: x for x in codex.evolution_entries(again)}["doom"].status == codex.ARSENAL_OPEN


def test_selecting_evolution_card_records_codex() -> None:
    g = _game(f"s_{time.time_ns()}.json")
    g.player.owned_weapons.append("missile") if "missile" not in g.player.owned_weapons else None
    g.player.upgrades.levels["explosion"] = 2
    g.upgrade_choices = [E.EVOLUTION_MAP["doom"], *g.player.upgrades.get_choices(2)]
    g.state = M.STATE_UPGRADE
    g._select_upgrade(0)
    assert g.player.evolved.get("missile") == "doom"
    assert g.save.codex_evolutions == {"doom"}, "активация пишется в Кодекс"
    assert SaveManager(path=g.save.path).codex_evolutions == {"doom"}


# ---------------------------------------------------------------- миграция
def test_migrate_v3_file_adds_empty_evolutions() -> None:
    p = _path(f"v3_{time.time_ns()}.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump({"version": 3, "best_score": 777, "codex_upgrades": ["crit"], "codex_monsters": ["zombie"]}, f)
    sm = SaveManager(path=p)
    assert sm.best_score == 777 and sm.codex_upgrades == {"crit"} and sm.codex_monsters == {"zombie"}
    assert sm.codex_evolutions == set(), "миграция: раздел пуст"
    sm.save()
    with open(p, encoding="utf-8") as f:
        data = json.load(f)
    assert data["version"] == PROGRESS_VERSION, "файл сохранён в текущей версии формата (была зашита 4 до шагов 27 A–F)"
    assert data["codex_evolutions"] == [] and data["best_score"] == 777


def main() -> None:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок Кодекса (эволюции): закрыто без утечек, открытие, сохранение, миграция v3→v4")


if __name__ == "__main__":
    main()
