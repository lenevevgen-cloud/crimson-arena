"""Типографика (шаг 29б, блок «шрифты»): единая система, подсказка крупнее, строгие тесты ширины.

- все шрифты интерфейса берутся из typography.make_font; прямого SysFont вне модуля нет;
- размеры ролей не изменились (вид экранов сохранён), неизвестная роль — ошибка;
- подсказка на итогах: самая длинная строка (100% урона, любой вид в «Тебя сбил») помещается по ширине кадра;
- строка режима экрана в настройках (подпись + значение) помещается в строку 600 px.

Запуск: python tests/test_typography.py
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

import typography as T  # noqa: E402
import hints  # noqa: E402
import display as D  # noqa: E402

W, H = 1280, 720
HINT_MARGIN = 24  # поле слева и справа у подсказки на итогах


def _hud():
    from hud import HUD
    return HUD(W, H)


def test_no_direct_sysfont_outside_typography() -> None:
    """Все шрифты игры — через typography.make_font: единая система, без разнобоя по экранам."""
    offenders = []
    for name in sorted(os.listdir(ROOT)):
        if not name.endswith(".py") or name == "typography.py":
            continue
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if re.search(r"SysFont\(|font\.Font\(", line):
                    offenders.append(f"{name}:{n}")
    assert not offenders, f"прямые шрифты вне typography.py: {offenders}"


def test_role_sizes_unchanged() -> None:
    """Размеры ролей совпадают с прежними значениями экранов: вид не меняется."""
    assert T.ROLE_SIZES == {"tiny": 11, "xs": 13, "sm": 16, "md": 24, "lg": 46, "xl": 58}
    assert T.HINT_ROLE == "md", "подсказка на итогах крупнее прежней роли xs (13)"


def test_unknown_role_raises() -> None:
    try:
        T.make_font("huge")
    except KeyError:
        return
    raise AssertionError("неизвестная роль должна давать KeyError, а не тихий дефолт")


def test_hud_fonts_come_from_roles() -> None:
    pygame.init()
    pygame.display.set_mode((W, H))
    h = _hud()
    assert h.font_xs.get_height() == T.make_font("xs").get_height()
    assert h.font_md.get_height() == T.make_font("md").get_height()
    assert h.font_hint.get_height() == T.make_font(T.HINT_ROLE).get_height()


def test_hint_fits_screen_width_in_worst_case() -> None:
    """Подсказка на итогах (крупный шрифт) — строгая проверка: самый длинный вариант не выходит за кадр."""
    pygame.init()
    pygame.display.set_mode((W, H))
    h = _hud()
    names = {"zombie": "Зомби", "sprinter": "Спринтер", "tank": "Танк", "spitter": "Плевунья", "bomber": "Подрывник",
             "shield": "Щитоносец", "toxic": "Токсичный", "buffer": "Усилитель", "burrower": "Рыхлитель",
             "resonator": "Резонатор", "wasp": "Веспа", "collector": "Сборщик"}
    worst = 0
    for pct_blocked in (100,):  # 100% — самая длинная цифра
        run = {"shield_dmg_total": 100.0, "shield_dmg_blocked": float(pct_blocked), "shield_hits": 30}
        hint = hints.pick_hint(run, names)
        assert hint is not None and f"{pct_blocked}%" in hint["text"]
        worst = max(worst, h.font_hint.size(f"{hint['text']}   — открыть в Кодексе")[0])
    for mtype, name in names.items():  # «Тебя сбил: …» — все виды
        run = {"death": {"killer": mtype}, "run_time": 120.0}
        hint = hints.pick_hint(run, names)
        assert hint is not None, mtype
        worst = max(worst, h.font_hint.size(f"{hint['text']}   — открыть в Кодексе")[0])
    avail = W - 2 * HINT_MARGIN
    assert worst <= avail, f"подсказка {worst} px шире кадра {avail} px"
    print(f"  подсказка на итогах: самая длинная строка {worst} px из {avail}")


def test_display_row_text_fits_row() -> None:
    """Строка «Режим экрана» (подпись + значение) — в строке 600 px с полями, для каждого режима."""
    pygame.init()
    pygame.display.set_mode((W, H))
    h = _hud()
    label = h.font_sm.size("Режим экрана (Alt+Enter):")[0]
    for mode, name in D.MODE_NAMES.items():
        state = h.font_sm.size(name.upper())[0]
        assert label + state + 14 * 2 <= 600, f"режим {mode} «{name}»: {label}+{state} px не влезает в 600 px"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
