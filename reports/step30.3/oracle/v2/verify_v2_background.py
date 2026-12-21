"""Сверка порта фона v2 (port2/background.py) с TS-оракулом побайтно.
Запуск: python reports/step30.3/oracle/v2/verify_v2_background.py /tmp/oracle_v2_bg.bin [seed]"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "port2"))
import numpy as np
import background as B

ref = open(sys.argv[1], "rb").read()
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 11
t0 = time.time()
got = B.render(seed)
dt = time.time() - t0
a = np.frombuffer(got, dtype=np.uint8)
b = np.frombuffer(ref, dtype=np.uint8)
diff = np.nonzero(a != b)[0]
print(f"time {dt:.1f}s, bytes {len(a)}, отличий байт: {len(diff)}")
if len(diff):
    px = diff // 4
    print("первое отличие: пиксель", (px[0] % 960, px[0] // 960), "канал", diff[0] % 4, "port", a[diff[0]], "ts", b[diff[0]])
    print("отличающихся пикселей:", len(np.unique(px)))
print("OK" if len(diff) == 0 else "MISMATCH")
