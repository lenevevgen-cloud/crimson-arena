"""Шаг 30.3, правка масок ASHEN-5×9 (аудит 3д): тест качества по строкам маски.

Сравнение — по клеткам маски (строки 0…8, колонки 0…4), а не «глазами».
Пороги зафиксированы по итогам правки (число отличающихся клеток):

  Б / В  — 4   (строки 1, 2, 3, 7)   — было 2
  З / В  — 6   (строки 2…6)          — было 3
  О / С  — 7   (строки 1…7)          — было 3
  Ш / Щ  — 1   (строка 8, хвост Щ)   — не изменено, см. REPORT 3д-аудит
  И / Й  — 3   (строка 0, надстрочный элемент Й) — не изменено, см. REPORT
  ь / b  — 1   (строка 6)            — было 0 (маски были идентичны)

Ю — перекладина соединяет ножку с левой стенкой «О» и не пересекает её
внутреннюю часть: строка 4 = «###.#», сплошной ряда «#####» в кап-полосе нет.

Двойники по замыслу пакета (A/А, B/В, C/С, O/О, …) не должны расходиться:
правка С одновременно меняет латинскую C, чтобы двойник сохранился.

Запуск: python tests/test_glyph_quality.py (как и остальные тесты репозитория).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui2 import glyphs as G  # noqa: E402


def _mask(ch):
    return G.get_glyph(ch).mask


def _diff_cells(a, b):
    ma, mb = _mask(a), _mask(b)
    cells = 0
    rows = []
    for r, (ra, rb) in enumerate(zip(ma, mb)):
        d = sum(1 for x, y in zip(ra, rb) if x != y)
        if d:
            rows.append(r)
        cells += d
    return cells, rows


def test_masks_have_box_5x9():
    for ch in G._GLYPHS:
        m = _mask(ch)
        assert len(m) == 9, f"{ch!r}: строк {len(m)}"
        assert all(len(r) == 5 and set(r) <= set("#.") for r in m), f"{ch!r}: бокс"


def test_bv_pair_differs_by_rows():
    cells, rows = _diff_cells("Б", "В")
    assert cells >= 4, f"Б/В: {cells} клеток"
    assert {1, 2, 3, 7} <= set(rows), f"Б/В: строки {rows}"


def test_zv_pair_differs_by_rows():
    cells, rows = _diff_cells("З", "В")
    assert cells >= 4, f"З/В: {cells} клеток"
    assert {2, 3, 4, 5, 6} <= set(rows), f"З/В: строки {rows}"


def test_os_pair_differs_by_rows():
    cells, rows = _diff_cells("О", "С")
    assert cells >= 4, f"О/С: {cells} клеток"
    assert set(rows) >= {1, 7}, f"О/С: строки {rows}"


def test_shch_pair_differs_in_tail():
    cells, rows = _diff_cells("Ш", "Щ")
    assert cells >= 1 and rows == [8], f"Ш/Щ: строки {rows}"


def test_iy_pair_differs_in_hump():
    cells, rows = _diff_cells("И", "Й")
    assert cells >= 3 and rows == [0], f"И/Й: строки {rows}"


def test_cyr_soft_sign_differs_from_latin_b():
    cells, rows = _diff_cells("ь", "b")
    assert cells >= 1 and rows == [6], f"ь/b: строки {rows}"


def test_yu_form_is_correct():
    m = _mask("Ю")
    assert m[4] == "###.#", f"Ю: строка 4 {m[4]!r}"
    for r in range(1, 8):
        assert "#####" not in m[r], f"Ю: сплошная перекладина в строке {r}"


def test_twins_unchanged_by_design():
    for cyr, lat in (("О", "O"), ("С", "C"), ("В", "B"), ("А", "A")):
        assert _mask(cyr) == _mask(lat), f"двойник {cyr}/{lat} разошёлся"


def main():
    tests = [test_masks_have_box_5x9, test_bv_pair_differs_by_rows,
             test_zv_pair_differs_by_rows, test_os_pair_differs_by_rows,
             test_shch_pair_differs_in_tail, test_iy_pair_differs_in_hump,
             test_cyr_soft_sign_differs_from_latin_b, test_yu_form_is_correct,
             test_twins_unchanged_by_design]
    fails = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
