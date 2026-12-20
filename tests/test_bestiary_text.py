"""Тексты карточек новых видов бестиария (шаг 30, часть 3, п.1, п.5, п.7).

- тексты «опасен / контрится / роняет / цифры» — по редактуре автора; числа — из констант кода;
- во всех текстовых строках бестиария нет латиницы внутри русских слов;
- «Появляется»: подряд идущие уровни сжимаются в диапазоны, открытый конец — «+» при нехватке ширины;
- заголовок окна ОС; слова «гранатомёт» (не «гранатёр») в текстах.

Запуск: python tests/test_bestiary_text.py
"""
import os
import re
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import bestiary as B  # noqa: E402
import monsters as mon  # noqa: E402
import monsters_new as MN  # noqa: E402

LATIN_IN_RU = re.compile(r"[А-Яа-яЁё][A-Za-z]|[A-Za-z][А-Яа-яЁё]")


def test_new_kinds_texts_match_spec() -> None:
    """Тексты «опасен», «контрится», «роняет» — как в редактуре (часть 3, п.1)."""
    assert B.DANGER_TEXT["burrower"] == "Выпрыгивает из-под ног — следи за маркером на полу"
    assert B.COUNTER_TEXT["burrower"] == "Отходи с маркера. Взрывы бьют холмик (30% урона). После прыжка беззащитен 1,1 с"
    assert B.DANGER_TEXT["resonator"] == "Ускоряет соседей — толпа становится быстрой"
    assert B.COUNTER_TEXT["resonator"] == "Убей первым или держи дистанцию. Сам бьёт слабо"
    assert B.DANGER_TEXT["wasp"] == "Пикирует с воздуха по пунктиру"
    assert B.COUNTER_TEXT["wasp"] == "Шаг вбок от пунктира. Дробовик в упор, пока оглушена. Крио роняет на землю"
    assert B.DANGER_TEXT["collector"] == "Крадёт предметы с пола — забирай раньше или догоняй"
    assert B.COUNTER_TEXT["collector"] == "Урона не наносит. Смерть возвращает украденное на пол"
    assert B.GLOBAL_DROPS_TEXT == "Патроны и аптечка — как с любого врага"
    assert B.DROPS_TEXT["burrower"] == "Монеты. Патроны и аптечка — как с любого врага"


def test_drops_lines_match_code() -> None:
    """Строки «роняет» соответствуют дроп-логике: рыхлитель — монеты; резонатор, веспа, сборщик — монеты и оружие
    по общим шансам (monsters.roll_drops, ветка else); патроны и аптечка — с любого врага (main)."""
    # тексты по решению редактуры (часть 4): совпадают с кодом роняемости
    assert B.DROPS_TEXT["resonator"] == "Монеты и оружие. Патроны и аптечка — как с любого врага"
    assert B.DROPS_TEXT["wasp"] == "Монеты и оружие. Патроны и аптечка — как с любого врага"
    assert B.DROPS_TEXT["collector"] == "Украденное, монеты и оружие. Патроны и аптечка — как с любого врага"
    assert B.DROPS_TEXT["burrower"] == "Монеты. Патроны и аптечка — как с любого врага", "рыхлитель не менялся"
    for t in B.NEW_TYPES:
        assert B.GLOBAL_DROPS_TEXT in B.DROPS_TEXT[t], t


def test_numbers_come_from_constants() -> None:
    """Числа в «цифрах» — из констант monsters_new (формат строки — по редактуре)."""
    assert B.numbers_text("burrower") == (
        f"HP {B._ru(MN.BURROW_HP)} · скорость под землёй {B._ru(MN.BURROW_SPEED[0])}–{B._ru(MN.BURROW_SPEED[1])} "
        f"px/с · цикл {B._ru(MN.BURROW_TIME[0])}–{B._ru(MN.BURROW_TIME[1])} с · маркер ~{B._ru(MN.BURROW_BLAST_R)} px")
    assert B.numbers_text("resonator") == (
        f"HP {B._ru(MN.RES_HP)} · скорость {B._ru(MN.RES_SPEED)} px/с · импульс раз в ~{B._ru(MN.RES_PULSE_CYCLE)} с · "
        f"радиус {B._ru(MN.RES_EFFECT_R)} px")
    assert B.numbers_text("wasp") == (
        f"HP {B._ru(MN.WASP_HP)} · z {B._ru(MN.WASP_Z)} · пике раз в {B._ru(MN.WASP_CD[0])}–{B._ru(MN.WASP_CD[1])} с, "
        f"{B._ru(MN.WASP_DIVE_V)} px/с · удар {B._ru(MN.WASP_ZOMBIE_CONTACT * MN.WASP_HIT_MULT)}")
    assert B.numbers_text("collector") == (
        f"HP {B._ru(MN.COLLECTOR_HP)} · {B._ru(MN.COLLECTOR_SPEED)} px/с · канал подбора {B._ru(MN.COLLECTOR_CHANNEL_S)} с · "
        "без контакта")
    # числа, которые в ТЗ записаны словами, сверяются с кодом
    assert MN.BURROW_BLAST_MULT == 0.3 and MN.BURROW_VULN_S == 1.1 and MN.BURROW_BLAST_R == 70.0
    assert MN.RES_PULSE_CYCLE == 6.0 and MN.RES_EFFECT_R == 160.0
    assert MN.WASP_Z == 42.0 and MN.WASP_DIVE_V == 520.0 and MN.WASP_CD == (2.2, 3.0)
    assert MN.COLLECTOR_CHANNEL_S == 1.5


def test_no_latin_inside_russian_words() -> None:
    """Во всех текстовых строках бестиария — ни одной латинской буквы, слипшейся с русской."""
    texts = []
    for t in B.NEW_TYPES:
        texts += [B.DANGER_TEXT[t], B.COUNTER_TEXT[t], B.DROPS_TEXT[t], B.numbers_text(t), B.monster_mechanic(t)]
        texts.append(B.new_card_rows(t, 25)[0][1])
    texts.append(B.GLOBAL_DROPS_TEXT)
    for key in B.BESTIARY_MONSTERS:
        if key not in B.NEW_TYPES:
            texts.append(B.monster_mechanic(key))
        texts.append(mon.MONSTER_SPECS[key].name) if key in mon.MONSTER_SPECS else None
    for p in mon.BOSS_PROFILES.values():
        texts.append(B.boss_mechanic(p))
        texts.append(p.name)
    for t in texts:
        assert not LATIN_IN_RU.search(t), f"латиница внутри русского слова: {t!r}"


def test_appears_ranges() -> None:
    """Диапазоны подряд идущих уровней; полный список помещается — показываем его целиком."""
    wide = lambda s: True  # noqa: E731
    assert B.appears_text((3, 5, 6, 7, 8, 9, 10), wide) == "Появляется: ур. 3, 5–10"
    assert B.appears_text((1, 2, 3, 4, 5, 6, 7, 8, 9, 10), wide) == "Появляется: ур. 1–10"
    assert B.appears_text((5, 8, 9, 10), wide) == "Появляется: ур. 5, 8–10"
    assert B.appears_text((9, 10), wide) == "Появляется: ур. 9–10"
    assert B.appears_text((4,), wide) == "Появляется: ур. 4", "один уровень — без «+»"
    assert B.appears_text((), wide) == "Появляется: —"


def test_appears_shortens_to_open_range_when_too_wide() -> None:
    """Нет ширины — сокращаем до диапазона «N+» с первого уровня."""
    narrow = lambda s: len(s) < 20  # noqa: E731
    assert B.appears_text((3, 5, 6, 7, 8, 9, 10), narrow) == "Появляется: ур. 3+"
    assert B.appears_text((4,), narrow) == "Появляется: ур. 4"


def test_appears_fits_real_card_font() -> None:
    """С реальным шрифтом карточки каждая строка «Появляется» помещается в правую часть карточки."""
    pygame.init()
    pygame.display.set_mode((1280, 720))
    import hud as H
    hud = H.HUD(1280, 720)
    avail = 536 - 12 - 12 - 120  # ширина карточки минус поля и место под метку «ВСТРЕЧЕН»
    for key in B.BESTIARY_MONSTERS:
        lv = B._monster_levels(key)
        text = B.appears_text(lv, lambda s: hud.font_xs.size(s)[0] <= avail)
        assert hud.font_xs.size(text)[0] <= avail, f"{key}: «{text}» не помещается"


def test_window_title_and_names() -> None:
    """Заголовок окна ОС — по-русски; «гранатомёт» (не «гранатёр») в текстах."""
    import main as M  # noqa: E402
    assert M.WINDOW_TITLE == "Crimson Arena — шутер на выживание"
    M.Game()
    assert pygame.display.get_caption()[0] == "Crimson Arena — шутер на выживание"
    for name in ("main.py", "hud.py", "upgrades.py", "monsters_new.py", "bestiary.py", "weapons.py"):
        src = open(os.path.join(ROOT, name), encoding="utf-8").read()
        assert "гранатёр" not in src, f"{name}: «гранатёр»"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
