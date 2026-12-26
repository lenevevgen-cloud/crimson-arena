"""Шаг 30.3, порт UI-пакета ui2 (ASHEN-5×9), раунд 2: побайтная сверка с эталоном reference/ui_ai2.

Эталон: origin/main e7c652d, reference/ui_ai2/artifacts/checksums.json (раунд 2 — ui2/data/checksums_r2.json; раунд 3 — checksums_r3.json после правки маски «б»).
Гейт: FNV-1a 32 по RGBA каждого из 15 артефактов == эталон; общий чексум == 0x2d2946df (раунд 2, после правки маски 30.3-4)
(правило харнесса: символы строки приводятся к числу). Расхождение — блокер.
Запуск: python tests/test_ui2_port.py (как и остальные тесты репозитория).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui2 import artifacts as A  # noqa: E402
from ui2 import engine as E  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "ui2", "data", "checksums_r3.json")  # раунд 3 (W2.6-A3: маска «б»); r2 — история
PALETTE_REF = os.path.join(ROOT, "ui2", "data", "palette.json")
TOTAL = "0xe5d95496"  # раунд 3 (W2.6-A3); раунд 2 был 0x2d2946df


def _ref():
    with open(REF, encoding="utf-8") as f:
        return json.load(f)


def test_every_artifact_matches_reference():
    ref = {a["id"]: a for a in _ref()["artifacts"]}
    reg = A.registry()
    assert len(reg) == len(ref) == 15, "реестр артефактов расходится с эталоном"
    bad = []
    for a in reg:
        h = E.fnv1a(A.render_artifact(a).data)
        if h != ref[a.id]["checksum"]:
            bad.append((a.id, h, ref[a.id]["checksum"]))
    assert not bad, f"расхождения с эталоном: {bad}"


def test_total_checksum_matches_harness_rule():
    s = "|".join(a["checksum"] for a in _ref()["artifacts"])
    h = E.FNV_OFFSET
    for ch in s:
        h ^= int(ch) if ch in "0123456789" else 0
        h = (h * E.FNV_PRIME) & 0xFFFFFFFF
    assert "0x" + format(h, "08x") == TOTAL


def test_palette_matches_reference():
    with open(PALETTE_REF, encoding="utf-8") as f:
        pal = json.load(f)["palette"]
    got = {p["code"]: p["hex"] for p in E.PALETTE}
    for p in pal:
        assert got.get(p["code"]) == p["hex"], f"палитра {p['code']}"


def test_no_pure_black_in_palette():
    assert all(E.hex_to_rgb(p["hex"]) != (0, 0, 0) for p in E.PALETTE)


def test_no_placeholder_glyphs_for_brackets():
    # раунд 2: скобки [ ] есть в таблице глифов, заплатки MISSING_MASK для них быть не должно
    from ui2 import glyphs as G
    for ch in "[]":
        assert G.has_glyph(ch), f"нет маски для {ch!r}"
        assert G.get_glyph(ch).mask != G.MISSING_MASK


def main():
    tests = [test_every_artifact_matches_reference, test_total_checksum_matches_harness_rule,
             test_palette_matches_reference, test_no_pure_black_in_palette,
             test_no_placeholder_glyphs_for_brackets]
    fails = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not fails else 'FAIL'}: test_ui2_port {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
