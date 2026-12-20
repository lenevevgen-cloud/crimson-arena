"""Склонение числительных по-русски (шаг 30, часть 2, п.6).

plural(n, one, few, many): 1 — one («монета»), 2–4 — few («монеты»), остальное — many («монет»);
11–14 всегда many; 21, 31… — one; 22–24 — few.
Использование: строки подбора в main.py и карточки бестиария в hud.py — одна функция, без дублей.
"""

FORMS_COIN = ("монета", "монеты", "монет")
FORMS_TIME = ("раз", "раза", "раз")
FORMS_AMMO = ("снаряд", "снаряда", "снарядов")


def plural(n: int, one: str, few: str, many: str) -> str:
    n = abs(int(n))
    if n % 100 in (11, 12, 13, 14):
        return many
    if n % 10 == 1:
        return one
    if n % 10 in (2, 3, 4):
        return few
    return many


def coins_word(n: int) -> str:
    return plural(n, *FORMS_COIN)


def times_word(n: int) -> str:
    return plural(n, *FORMS_TIME)


def ammo_word(n: int) -> str:
    return plural(n, *FORMS_AMMO)


def deaths_line(n: int) -> str:
    """Строка карточки бестиария: «от него умер: 2 раза»."""
    return f"от него умер: {n} {times_word(n)}"
