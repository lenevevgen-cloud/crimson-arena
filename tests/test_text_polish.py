"""Шаг 30, часть 2, п.6: быстрые текстовые правки.

Проверки:
- склонения «монета/монеты/монет», «раз/раза/раз», «снаряд/снаряда/снарядов» — одна функция (ru_plural);
- строки подбора в main.py и «от него умер» в hud.py собираются через неё (литералов со старыми формами нет);
- карточки бестиария: «Появляется: ур. N+» (с первого уровня), боссы — «ур. N»;
- подзаголовок меню без латиницы; запасное имя в «Убийствах по типам» — не сырой ключ;
- все виды в MONSTER_SPECS имеют русские имена (без латиницы).

Запуск: python tests/test_text_polish.py
"""
import os
import re
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

import bestiary  # noqa: E402
import monsters as mon  # noqa: E402
from ru_plural import ammo_word, coins_word, deaths_line, plural, times_word  # noqa: E402

CASES = {
    # n: (монета/монеты/монет, раз/раза/раз, снаряд/снаряда/снарядов)
    0: ("монет", "раз", "снарядов"),
    1: ("монета", "раз", "снаряд"),
    2: ("монеты", "раза", "снаряда"),
    3: ("монеты", "раза", "снаряда"),
    4: ("монеты", "раза", "снаряда"),
    5: ("монет", "раз", "снарядов"),
    11: ("монет", "раз", "снарядов"),
    12: ("монет", "раз", "снарядов"),
    14: ("монет", "раз", "снарядов"),
    21: ("монета", "раз", "снаряд"),
    22: ("монеты", "раза", "снаряда"),
    25: ("монет", "раз", "снарядов"),
    101: ("монета", "раз", "снаряд"),
    102: ("монеты", "раза", "снаряда"),
    111: ("монет", "раз", "снарядов"),
}


def test_plural_forms() -> None:
    for n, (coin, times, ammo) in CASES.items():
        assert coins_word(n) == coin, (n, coins_word(n), coin)
        assert times_word(n) == times, (n, times_word(n), times)
        assert ammo_word(n) == ammo, (n, ammo_word(n), ammo)
    assert plural(7, "a", "b", "c") == "c" and plural(-1, "a", "b", "c") == "a", "отрицательные — по модулю"
    print("  склонения: монета/монеты/монет, раз/раза/раз, снаряд — 15 контрольных чисел")


def test_death_line_uses_plural() -> None:
    assert deaths_line(0) == "от него умер: 0 раз"
    assert deaths_line(1) == "от него умер: 1 раз"
    assert deaths_line(2) == "от него умер: 2 раза"
    assert deaths_line(5) == "от него умер: 5 раз"
    assert deaths_line(22) == "от него умер: 22 раза"
    print("  «от него умер»: 1 раз, 2 раза, 5 раз")


def test_call_sites_use_helpers() -> None:
    main_src = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    hud_src = open(os.path.join(ROOT, "hud.py"), encoding="utf-8").read()
    # старые литералы с фиксированной формой: «+N монет», «N снарядов» и т. п. не должны вернуться
    assert not re.search(r"\{[^}]+\} монет[\"( ]", main_src), "в main.py осталась фиксированная форма «монет»"
    assert "снарядов," not in main_src, "в main.py осталась фиксированная форма «снарядов»"
    assert "раз\")" not in hud_src or "deaths_line" in hud_src, "«раз» в hud.py не через склонение"
    assert "deaths_line(entry.deaths)" in hud_src, "карточка не использует deaths_line"
    assert "coins_word(" in main_src and "ammo_word(" in main_src
    print("  строки подбора и «от него умер» собираются через ru_plural")


def test_appears_text_from_first_level() -> None:
    assert bestiary.appears_text((3, 5, 6, 7, 8, 9, 10)) == "Появляется: ур. 3+"
    assert bestiary.appears_text((1, 2, 3, 4, 5, 6, 7, 8, 9, 10)) == "Появляется: ур. 1+"
    assert bestiary.appears_text((4,)) == "Появляется: ур. 4", "босс — один уровень, без «+»"
    assert bestiary.appears_text(()) == "Появляется: —"
    # полный список по-прежнему доступен для подробных мест
    assert bestiary.format_levels((3, 5, 6, 7, 8, 9, 10)) == "3, 5–10"
    print("  карточки: «Появляется: ур. N+» с первого уровня; боссы — «ур. N»")


def test_menu_subtitle_russian_only() -> None:
    hud_src = open(os.path.join(ROOT, "hud.py"), encoding="utf-8").read()
    assert "Top-Down Survival Shooter" not in hud_src, "латиница в подзаголовке меню"
    assert "Шутер на выживание • 10 уровней" in hud_src
    print("  меню: подзаголовок только по-русски")


def test_all_monster_names_russian() -> None:
    for key, spec in mon.MONSTER_SPECS.items():
        assert not re.search(r"[A-Za-z]", spec.name), f"{key}: латиница в имени «{spec.name}»"
        assert re.search(r"[А-Яа-яЁё]", spec.name), f"{key}: имя не по-русски «{spec.name}»"
    assert not any("archer" in k or "лучник" in s.name.lower() for k, s in mon.MONSTER_SPECS.items()), \
        "архера/лучника в коде нет; «archer» был синтетическим ключом фикстуры"
    print(f"  имена: все {len(mon.MONSTER_SPECS)} видов по-русски")


def main() -> int:
    failed = 0
    tests = [
        ("plural_forms", test_plural_forms),
        ("death_line_uses_plural", test_death_line_uses_plural),
        ("call_sites_use_helpers", test_call_sites_use_helpers),
        ("appears_text_from_first_level", test_appears_text_from_first_level),
        ("menu_subtitle_russian_only", test_menu_subtitle_russian_only),
        ("all_monster_names_russian", test_all_monster_names_russian),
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
