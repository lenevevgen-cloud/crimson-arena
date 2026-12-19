"""
Синергии улучшений (шаг 21, D): пары из существующих улучшений пула.

Проверки:
- состав: 5 пар (диапазон 4–6), у каждой два разных существующих uid, uid не повторяется между парами;
- активация только при ОБОИХ предметах и ровно один раз за забег (повторная прокачка не даёт второй раз);
- точные величины эффектов относительно базы без синергии (умеренные, не x2);
- баннер «СИНЕРГИЯ: …» появляется при активации, звучит стингер, гаснет через 2 с;
- новый забег сбрасывает синергии и баннер.

Запуск: python tests/test_synergy.py
"""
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
from upgrades import SYNERGIES_BY_UPGRADE, SYNERGY_POOL, UPGRADE_MAP, UpgradeManager  # noqa: E402


def test_pool_consistency() -> None:
    assert 4 <= len(SYNERGY_POOL) <= 6, f"пар {len(SYNERGY_POOL)}"
    seen = []
    for s in SYNERGY_POOL:
        assert s.a in UPGRADE_MAP and s.b in UPGRADE_MAP, f"{s.uid}: неизвестное улучшение"
        assert s.a != s.b, f"{s.uid}: пара из одного улучшения"
        seen += [s.a, s.b]
    assert len(seen) == len(set(seen)), "улучшение входит в две пары: пометка на карточке неоднозначна"


def test_needs_both_items() -> None:
    m = UpgradeManager()
    m.apply("crit")
    m.apply("accuracy")  # пара «Точный выстрел»: crit + accuracy
    assert m.synergies == {"sharp_eye"}, f"синергия без второго предмета: {m.synergies}"
    assert len(m.new_synergies) == 1

    m2 = UpgradeManager()
    m2.apply("crit")
    m2.apply("regen")  # посторонний предмет
    assert not m2.synergies, "активировалась без пары"


def test_once_per_run() -> None:
    m = UpgradeManager()
    m.apply("crit")
    m.apply("accuracy")
    m.new_synergies.clear()
    m.apply("crit")
    m.apply("accuracy")
    m.apply("accuracy")
    assert m.synergies == {"sharp_eye"}
    assert m.new_synergies == [], "синергия активировалась второй раз за забег"


def test_effect_values() -> None:
    # базовый менеджер: оба предмета на 1 уровне, синергии нет
    base = UpgradeManager()
    base.levels = {"crit": 1, "accuracy": 1, "regen": 1, "armor": 1, "magnet": 1, "luck": 1,
                   "vampirism": 1, "berserk": 1, "move_speed": 1, "dash_cd": 1}
    # то же, но синергии активированы через apply (как в игре)
    syn = UpgradeManager()
    for uid in ("crit", "accuracy", "regen", "armor", "magnet", "luck", "vampirism", "berserk", "move_speed", "dash_cd"):
        syn.apply(uid)
    assert len(syn.synergies) == len(SYNERGY_POOL), f"активировано {sorted(syn.synergies)}"

    crit_delta = syn.crit_chance() - base.crit_chance()
    assert abs(crit_delta - 0.08) < 1e-9, f"Точный выстрел: +{crit_delta:.3f}, ждали +0.08"
    regen_delta = syn.regen_per_sec() - base.regen_per_sec()
    assert abs(regen_delta - 1.0) < 1e-9, f"Крепкий тыл: +{regen_delta:.3f}, ждали +1.0"
    luck_delta = syn.drop_luck_mult() - base.drop_luck_mult()
    assert abs(luck_delta - 0.20) < 1e-9, f"Охота за добычей: +{luck_delta:.3f}, ждали +0.20"
    dash_ratio = syn.dash_cd_mult() / base.dash_cd_mult()
    assert abs(dash_ratio - 0.85) < 1e-9, f"Ветер: x{dash_ratio:.3f}, ждали x0.85"

    # Кровавый расчёт: ниже 50% HP — гарантия, выше — обычный шанс
    assert syn.vampirism_chance(0.40) == 1.0
    assert abs(syn.vampirism_chance(0.60) - base.vampirism_chance(0.60)) < 1e-9
    assert abs(base.vampirism_chance(0.40) - 0.12) < 1e-9, "без синергии вампиризм не гарантирован"

    # ни один эффект не выше ×2 и не сверх кап-ов
    assert syn.crit_chance() <= 0.75
    assert syn.dash_cd_mult() >= 0.35


def test_banner_and_sound_once() -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    played = []
    g.sound.play = lambda name, volume=1.0: played.append(name)  # noqa: ARG005
    g.player.pending_level_ups = 9
    g.upgrade_choices = [UPGRADE_MAP["crit"]]
    g._select_upgrade(0)
    assert g.synergy_banner is None, "баннер без второго предмета"
    g.upgrade_choices = [UPGRADE_MAP["accuracy"]]
    g._select_upgrade(0)
    assert g.synergy_banner is not None, "баннер не появился при активации"
    assert g.synergy_banner["name"] == "Точный выстрел"
    assert abs(float(g.synergy_banner["t"]) - 2.0) < 1e-9
    assert played.count("combo_milestone") == 1, f"стингер: {played}"

    # повторная прокачка: баннер и звук не повторяются
    g.synergy_banner = None
    played.clear()
    g.upgrade_choices = [UPGRADE_MAP["crit"]]
    g._select_upgrade(0)
    assert g.synergy_banner is None and played == [], "синергия объявилась второй раз"


def test_banner_expires_in_play() -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.synergy_banner = {"name": "Ветер", "effect": "тест", "t": 2.0}
    g.state = M.STATE_PLAYING
    for _ in range(60):  # 1 с
        g.update(1.0 / 60.0)
    assert g.synergy_banner is not None and float(g.synergy_banner["t"]) < 1.2
    for _ in range(90):  # ещё 1.5 с
        g.update(1.0 / 60.0)
    assert g.synergy_banner is None, "баннер не погас через 2 с"


def test_banner_draws_without_error() -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.synergy_banner = {"name": "Кровавый расчёт", "effect": "вампиризм срабатывает всегда, пока HP ниже 50%", "t": 1.5}
    g.state = M.STATE_PLAYING
    g.draw()


def test_new_run_resets() -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.upgrades.apply("crit")
    g.player.upgrades.apply("accuracy")
    g.synergy_banner = {"name": "x", "effect": "y", "t": 1.0}
    g.start_new_run(level_idx=0, diff_idx=0)
    assert not g.player.upgrades.synergies
    assert g.synergy_banner is None


def test_card_notes_draw() -> None:
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    assert "crit" in SYNERGIES_BY_UPGRADE and "accuracy" in SYNERGIES_BY_UPGRADE
    g.upgrade_choices = [UPGRADE_MAP["crit"], UPGRADE_MAP["accuracy"], UPGRADE_MAP["regen"]]
    g.state = M.STATE_UPGRADE
    g.draw()  # пометка «синергия» на карточках участников, без исключений


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("pool_consistency", test_pool_consistency),
        ("needs_both_items", test_needs_both_items),
        ("once_per_run", test_once_per_run),
        ("effect_values", test_effect_values),
        ("banner_and_sound_once", test_banner_and_sound_once),
        ("banner_expires_in_play", test_banner_expires_in_play),
        ("banner_draws_without_error", test_banner_draws_without_error),
        ("new_run_resets", test_new_run_resets),
        ("card_notes_draw", test_card_notes_draw),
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
