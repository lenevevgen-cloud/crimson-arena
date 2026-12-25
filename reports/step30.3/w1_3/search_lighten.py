"""W1.3: подбор осветления тонов героя (минимальное t, при котором min контраста по 10 полам и 8 кадрам ≥2:1).

Метод контраста — как в sheet_hero.py (check_visual). Скины: базовый (rifleman) и три класса из assets.CLASS_SKINS.
Выход: search_lighten.md. Значения LIGHTEN в hero_vanguard.py берутся отсюда.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/w1_3/search_lighten.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

import hero_vanguard as HV  # noqa: E402
import assets as A  # noqa: E402
from sheet_hero import contrast  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
THRESH = 2.0
CIDS = [("rifleman", None), ("saboteur", A.CLASS_SKINS["saboteur"]),
        ("drummer", A.CLASS_SKINS["drummer"]), ("berserker", A.CLASS_SKINS["berserker"])]


def min_contrast(cid, class_skin, t):
    HV.LIGHTEN[cid] = t
    skin = HV.skin_for(cid, class_skin)
    frames = HV.frames_right(skin)
    return min(contrast(f, l) for f in frames for l in range(1, 11))


def main():
    rows = ["# W1.3: подбор осветления тонов героя (порог ≥2:1 по 10 полам и 8 кадрам)", "",
            "| скин | t=0 (min) | минимальное t | min при t | худший пол/кадр при t=0 |", "|---|---|---|---|---|"]
    chosen = {}
    for cid, cs in CIDS:
        base = min_contrast(cid, cs, 0.0)
        t_found, m_found = None, None
        for k in range(0, 101):
            t = k / 100
            m = min_contrast(cid, cs, t)
            if m >= THRESH:
                t_found, m_found = t, m
                break
        chosen[cid] = t_found
        rows.append(f"| {cid} | {base:.2f} | {t_found if t_found is not None else 'нет (до 1.0)'} | "
                    f"{m_found:.2f} |  |" if t_found is not None else f"| {cid} | {base:.2f} | нет | — | |")
    HV.LIGHTEN.update({k: (v if v is not None else 1.0) for k, v in chosen.items()})
    rows += ["", "Значения LIGHTEN (для hero_vanguard.py): " + ", ".join(f"{k}={v}" for k, v in chosen.items()), ""]
    with open(os.path.join(HERE, "search_lighten.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
