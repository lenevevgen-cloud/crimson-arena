"""Шаг 30.3: кандидаты цветов телеграфов nova и charge для пола lab (тема 6). Только подбор, ничего не меняет.

Допустимо: смеси двух тонов ui2 (P00–P11, M01–M14; t = n/100, half-to-even), без orange, cyan, gold и #000000.
Сохранение характера: оттенок (HSV-hue) в окне исходного телеграфа.
Условия: контраст ≥2:1 ко всем уникальным цветам пола lab (floor_0..7 уровня 6); не ярче маркера E2:
  (а) светлота цвета ≤ светлоты маркера (235,186,146) и (б) min-контраст на lab ≤ min-контраста маркера E2 на lab.
Ранжирование: ближайшие к исходному цвету телеграфа по RGB (сохранить характер).
Запуск: PYTHONUTF8=1 /tmp/venv_arena/bin/python reports/step30.3/ai1_int/telegraph_lab_candidates.py
"""
import colorsys
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "reports", "step30.3", "3e"))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import contrast_3e as C  # noqa: E402
import assets as A  # noqa: E402
from recheck_3e import MARKER  # noqa: E402

ORIG = {"nova": (255, 80, 120), "charge": (255, 70, 60)}
# окна оттенка (градусы HSV) исходных телеграфов
HUE = {"nova": (320, 355), "charge": (350, 12)}  # charge: 350..360 и 0..12 (граница с orange ~15°)
EXCLUDE = {"P08", "P09", "P10", "M01", "M02", "M03", "M05", "M06", "M07"}  # orange / cyan / gold


def hue_deg(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    return h * 360, s, v


def in_hue(h, lo, hi):
    if lo <= hi:
        return lo <= h <= hi
    return h >= lo or h <= hi


def ui2_tones():
    d = json.load(open(os.path.join(REPO, "ui2", "data", "palette.json"), encoding="utf-8"))
    out = {}
    for p in d["palette"]:
        h = p["hex"].lstrip("#")
        out[p["code"]] = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    return out


def lab_floor_colors():
    assets = A.generate_all_assets()
    tiles = A.level_tileset(assets, 6)
    seen = set()
    for i in range(A.FLOOR_VARIANTS):
        s = tiles[f"floor_{i}"]
        for y in range(s.get_height()):
            for x in range(s.get_width()):
                seen.add(tuple(s.get_at((x, y)))[:3])
    return sorted(seen)


def candidates(tones):
    names = [k for k in tones if k not in EXCLUDE]
    out = {}
    for a in range(len(names)):
        for b in range(a, len(names)):
            for n in range(101):
                t = n / 100
                rgb = C.mix(tones[names[a]], tones[names[b]], t) if hasattr(C, "mix") else tuple(
                    int(round(tones[names[a]][i] * (1 - t) + tones[names[b]][i] * t)) for i in range(3))
                out.setdefault(rgb, (names[a], names[b], t))
    return out


def main():
    tones = ui2_tones()
    floor = lab_floor_colors()
    marker_min = min(C.contrast(C.effective(MARKER, f, 255), f) for f in floor)
    marker_lum = C.lum(MARKER)
    print(f"пол lab: {len(floor)} цветов {['#%02x%02x%02x' % c for c in floor]}")
    print(f"маркер E2 на lab: min-контраст {marker_min:.3f}, светлота {marker_lum:.4f}")
    cands = candidates(tones)
    lines = [f"пол lab: {['#%02x%02x%02x' % c for c in floor]}",
             f"маркер E2 на lab: min-контраст {marker_min:.3f}; светлота {marker_lum:.4f}", ""]
    for kind, orig in ORIG.items():
        lo, hi = HUE[kind]
        orig_min = min(C.contrast(C.effective(orig, f, 255), f) for f in floor)
        lines.append(f"## {kind}: исходный {'#%02x%02x%02x' % orig} min-контраст на lab {orig_min:.3f} (нарушение: {'да' if orig_min < 2 else 'нет'})")
        ok = []
        for rgb, (a, b, t) in cands.items():
            h, s, v = hue_deg(rgb)
            if not in_hue(h, lo, hi) or s < 0.35:
                continue
            m = min(C.contrast(C.effective(rgb, f, 255), f) for f in floor)
            if m < 2.0:
                continue
            if C.lum(rgb) > marker_lum or m > marker_min:
                continue
            dist = sum((rgb[i] - orig[i]) ** 2 for i in range(3)) ** 0.5
            ok.append((dist, rgb, (a, b, t), m, h, s))
        floor_lum = max(C.lum(f) for f in floor)
        light = [r for r in ok if C.lum(r[1]) > floor_lum]
        dark = [r for r in ok if C.lum(r[1]) < floor_lum]
        light.sort(key=lambda r: r[0])                 # светлые: ближе к исходному по RGB
        dark.sort(key=lambda r: -r[5])                 # тёмные: сохранить насыщенность
        lines.append(f"допустимых кандидатов: {len(ok)} (светлее пола: {len(light)}, темнее пола: {len(dark)})")
        for title, group, key in (("светлые — ближайшие к исходному (RGB-dist)", light, None),
                                  ("тёмные — максимальная насыщенность", dark, None)):
            lines.append(f"{title}: hex | смесь | min-контраст lab | оттенок° | насыщенность | RGB-dist | светлота")
            for dist, rgb, (a, b, t), m, h, sat in group[:6]:
                lines.append(f"  #{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x} | mix({a},{b},{t:.2f}) | {m:.3f} | {h:.1f} | {sat:.2f} | {dist:.1f} | {C.lum(rgb):.4f}")
        lines.append("")
    txt = "\n".join(lines)
    print(txt)
    open(os.path.join(HERE, "telegraph_lab_candidates.txt"), "w", encoding="utf-8").write(txt + "\n")


if __name__ == "__main__":
    main()
