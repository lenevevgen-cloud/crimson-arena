"""ИСТОРИЧЕСКИЙ тест порта v1 (шаг 30.3, раунд 1). Не гейт.

Гейт порта — tests/test_ui2_port.py (раунд 2, общий чексум 0x2d90a2f3). Данные ui2 обновлены
до раунда 2 (маски «Я», скобки [ ], новая карточка уровня, единые надписи), поэтому рендер v1
больше не воспроизводится. Здесь фиксируется только запись v1: файл ui2/data/checksums_r1.json
(origin/main 640eeee) с 15 чексуммами и общим чексумом 0x650b8440, по правилу харнесса.
Запуск: python tests/test_ui2_port_v1_historical.py.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui2 import engine as E  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R1 = os.path.join(ROOT, "ui2", "data", "checksums_r1.json")
TOTAL_V1 = "0x650b8440"


def _load():
    with open(R1, encoding="utf-8") as f:
        return json.load(f)


def test_v1_record_has_15_artifacts():
    assert len(_load()["artifacts"]) == 15


def test_v1_total_follows_harness_rule():
    s = "|".join(a["checksum"] for a in _load()["artifacts"])
    h = E.FNV_OFFSET
    for ch in s:
        h ^= int(ch) if ch in "0123456789" else 0
        h = (h * E.FNV_PRIME) & 0xFFFFFFFF
    assert "0x" + format(h, "08x") == TOTAL_V1


def main():
    tests = [test_v1_record_has_15_artifacts, test_v1_total_follows_harness_rule]
    fails = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not fails else 'FAIL'}: test_ui2_port_v1_historical {len(tests) - fails}/{len(tests)} (исторический, не гейт)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
