"""Шаг 30.3, порт UI-пакета ui2: побайтная сверка артефактов с эталоном TS.

Эталон: reference/ui_ai2/artifacts/checksums.json (FNV-1a 32 по RGBA, offset 0x811c9dc5, prime 0x01000193).
Общий чексум: FNV-1a от строки чексумов артефактов через '|' (как tools/harness.ts) = 0x2d2946df (раунд 2, после правки маски 30.3-4).
Запуск из корня репозитория: python reports/step30.3/ui2_port/verify_ui2.py [id ...]
Расхождение любого артефакта = блокер (см. отчёт).
"""
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from ui2 import artifacts as A  # noqa: E402
from ui2 import engine as E  # noqa: E402

# Эталон раунда 2 (origin/main e7c652d, reference/ui_ai2/artifacts/checksums.json), скопирован в ui2/data
REF = os.path.join(ROOT, "ui2", "data", "checksums_r2.json")
TOTAL_EXPECTED = "0x2d2946df"


def main():
    ref = json.load(open(REF, encoding="utf-8"))
    ref_by_id = {a["id"]: a for a in ref["artifacts"]}
    only = set(sys.argv[1:])
    fails = 0
    done = []
    for a in A.registry():
        if only and a.id not in only:
            continue
        if a.draw is None:
            print(f"SKIP {a.code:6} {a.id:20} (модуль группы {a.group} ещё не портирован)")
            continue
        t0 = time.time()
        buf = A.render_artifact(a)
        h = E.fnv1a(buf.data)
        dt = time.time() - t0
        want = ref_by_id[a.id]["checksum"]
        ok = h == want
        fails += 0 if ok else 1
        done.append((a.id, h))
        print(f"{'OK  ' if ok else 'FAIL'} {a.code:6} {a.id:20} {h} эталон {want}  ({dt:.2f} с)")
    if not only and len(done) == len(ref["artifacts"]):
        # Как в tools/harness.ts: fnv1aRGBA(строка) — h ^= data[i] даёт ToNumber(символа):
        # цифра -> её значение, любой другой символ (буквы, '|', 'x') -> NaN -> 0.
        s = "|".join(h for _, h in done)
        hv = E.FNV_OFFSET
        for ch in s:
            hv ^= int(ch) if ch in "0123456789" else 0
            hv = (hv * E.FNV_PRIME) & 0xFFFFFFFF
        total = "0x" + format(hv, "08x")
        print(f"общий чексум: {total} (эталон {TOTAL_EXPECTED}) {'OK' if total == TOTAL_EXPECTED else 'FAIL'}")
        fails += 0 if total == TOTAL_EXPECTED else 1
    print(f"{'OK' if fails == 0 else 'FAIL'}: {len(done)} сверено, расхождений {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
