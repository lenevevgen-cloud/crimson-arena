"""Побайтная сверка порта characters.py (4 класса, база и премиум) с оракулом TS.

Оракул: reports/step30.3/oracle/v1/dump_v1_battle.ts > <json>  (RGBA и силуэт, 64 px).
Запуск:  python3 verify_characters.py /tmp/oracle_v1_battle.json
Выход 0 только если все RGBA и все силуэты совпали побайтно.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from characters import render_character  # noqa: E402


def first_diff(a, b):
    for i in range(0, min(len(a), len(b)), 4):
        if a[i:i + 4] != b[i:i + 4]:
            px = i // 4
            return px % 64, px // 64, tuple(a[i:i + 4]), tuple(b[i:i + 4])
    return None


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/oracle_v1_battle.json"
    data = json.load(open(path))
    all_ok = True
    for cls, variants in data["classes"].items():
        for kind, premium in (("base", False), ("premium", True)):
            ref = variants[kind]
            g = render_character(cls, premium=premium)
            rgba = bytes(g.to_rgba())
            sil = bytes(g.to_rgba(silhouette=True))
            ref_rgba = bytes(ref["rgba"])
            ref_sil = bytes(ref["silhouette"])
            opaque = sum(1 for i in range(3, len(rgba), 4) if rgba[i])
            d1 = first_diff(rgba, ref_rgba)
            d2 = first_diff(sil, ref_sil)
            ok = d1 is None and d2 is None and len(rgba) == len(ref_rgba)
            all_ok = all_ok and ok
            print(f"{cls:9s} {kind:8s} непрозр.={opaque:5d} RGBA: {'OK' if d1 is None else 'DIFF'} "
                  f"силуэт: {'OK' if d2 is None else 'DIFF'}")
            if d1:
                print(f"   первый RGBA: ({d1[0]},{d1[1]}) порт={d1[2]} эталон={d1[3]}")
            if d2:
                print(f"   первый силуэт: ({d2[0]},{d2[1]}) порт={d2[2]} эталон={d2[3]}")
    print("ИТОГ:", "ПОБАЙТНО СОВПАДАЕТ" if all_ok else "РАСХОЖДЕНИЕ")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
