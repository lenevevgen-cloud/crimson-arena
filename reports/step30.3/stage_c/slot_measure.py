"""Этап C, пункт 2 (слот оружия): замер ширин подписей «[N] Имя» маской ui2 в роли xs.

Запуск из корня репозитория:  python reports/step30.3/stage_c/slot_measure.py
Поле слота: slot_w = 178 (hud.py), подпись — HT.fit(..., slot_w - 12) → максимум 166 px.
Выводит ширину для каждого ствола в обоих вариантах: с префиксом «[N]» (как сейчас) и без него.
"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import hud_text as HT  # noqa: E402
from weapons import WEAPONS  # noqa: E402

SLOT_W = 178
MAX_W = SLOT_W - 12


def main() -> None:
    rows = []
    for wid, spec in WEAPONS.items():
        with_prefix = f"[2] {spec.name}"
        rows.append((HT.measure(with_prefix, "xs"), HT.measure(spec.name, "xs"), wid, spec.name))
    rows.sort(reverse=True)
    print(f"поле подписи: {MAX_W} px (slot_w {SLOT_W} − 12)")
    print(f"{'ширина с [N]':>13} {'без [N]':>8}  {'wid':10} название")
    for w_full, w_name, wid, name in rows:
        mark = "  ОБРЕЗАЕТСЯ" if w_full > MAX_W else ""
        print(f"{w_full:>13} {w_name:>8}  {wid:10} {name}{mark}")
    over = [r for r in rows if r[0] > MAX_W]
    print(f"обрезаются (с [N]): {len(over)} из {len(rows)}")


if __name__ == "__main__":
    main()
