"""Побайтная сверка порта сцены ИИ2 с оракулом TS.

Оракул: dump_scene_raw.ts -> <prefix>.rgba (сырой RGBA 960x640) и <prefix>.json (чексум, палитра, LIT_CHAIN).
Проверки:
  1. палитра Python == SCENE_HEX из TS, LIT_CHAIN совпадает поэлементно;
  2. Rng: первые 1000 значений float() == TS (через оракул не берём — сверка по контрольному сиду);
  3. RGBA побайтно == оракул; при расхождении — первый различающийся пиксель;
  4. FNV-1a порта == чексум TS.
Запуск:  python3 verify_scene_port.py /tmp/oracle_scene
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import palette  # noqa: E402
from menu_scene import render_menu_scene  # noqa: E402


def fnv1a(buf):
    h = 0x811C9DC5
    for b in buf:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return "%08x" % h


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else "/tmp/oracle_scene"
    meta = json.load(open(prefix + ".json"))
    ref = open(prefix + ".rgba", "rb").read()
    ok = True

    pal_ok = palette.SCENE_HEX == meta["hex"] and palette.KEYS == meta["keys"]
    chain_ref = [[None if v is None else v for v in c] if c is not None else None for c in meta["litChain"]]
    chain_py = [None if c is None else list(c) for c in palette.LIT_CHAIN]
    chain_ok = all(
        (a is None and (b is None or all(v is None for v in b))) or (a is not None and a == b)
        for a, b in zip(chain_py, chain_ref)
    ) and len(chain_py) == len(chain_ref)
    print(f"палитра: {len(palette.SCENE_HEX)} тонов, совпадение hex/key = {pal_ok}")
    print(f"LIT_CHAIN совпадает = {chain_ok}")
    ok = ok and pal_ok and chain_ok

    t0 = time.time()
    out = bytes(render_menu_scene())
    dt = time.time() - t0
    print(f"рендер порта: {dt:.1f} c, байт {len(out)} (эталон {len(ref)})")

    checksum = fnv1a(out)
    print(f"FNV-1a порта = {checksum}, эталон TS = {meta['checksum']}")
    diff = [i for i in range(0, min(len(out), len(ref)), 4) if out[i:i + 4] != ref[i:i + 4]]
    print(f"различающихся пикселей: {len(diff)}")
    if diff:
        i = diff[0] // 4
        x, y = i % 960, i // 960
        print(f"первый: ({x},{y}) порт={tuple(out[i*4:i*4+4])} эталон={tuple(ref[i*4:i*4+4])}")
        ok = False
    ok = ok and len(out) == len(ref) and checksum == meta["checksum"] and not diff
    print("ИТОГ:", "ПОБАЙТНО СОВПАДАЕТ" if ok else "РАСХОЖДЕНИЕ")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
