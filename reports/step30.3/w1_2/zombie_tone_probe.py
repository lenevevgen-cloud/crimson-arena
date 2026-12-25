"""W1.2a: подбор тонов зомби по метрике чек-скрипта (решение: светлое тело на светлом полу L06 — FAIL 1.52 устранён тоном).

Запуск из корня репо: /tmp/venv_arena/bin/python reports/step30.3/w1_2/zombie_tone_probe.py
Метрика — та же, что check_visual.py: маска |Δ| ≥ 12 между кадром «после» (контрольный L*_ns, без тени)
и фоном bg_L*, окно ±64 px вокруг слота зомби (640, 470), кольцо 6 px, контраст WCAG. Все 10 полов, все кадры walk.
Результаты (минимум по 10 полам):
  текущая палитра до правки (MUD #4E5E4F, MOSS #8A9A7A)       1.51  (L06)
  V1 MUD (112,126,108)                                       1.66
  V2 MUD (126,142,118), MOSS (170,184,146)                   1.89
  V3 MUD (138,154,122), MOSS (190,200,168)                   2.04
  V4 V3 + INK (64,72,80)                                     2.27
  итог V4 + BONE (226,228,204)                               2.30  (L06)
"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import ai2_zombie as Z  # noqa: E402
import ai2_monsters as AM  # noqa: E402

D = os.path.join(HERE, "slice1", "after")
SX, SY = 640, 470


def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def arr(s):
    return pygame.surfarray.array3d(s).astype(np.int16).transpose(1, 0, 2)


BG = {L: pygame.image.load(os.path.join(D, f"bg_L{L:02d}.png")) for L in range(1, 11)}
BGA = {L: arr(BG[L]) for L in BG}


def sprite_canvas(frame):
    c = pygame.Surface((80, 80), pygame.SRCALPHA)
    c.fill((0, 0, 0, 0))
    c.blit(frame, (14, 14))
    return AM._outline(c, AM.OUTLINE)


def metric(level, canvas):
    s = BG[level].copy()
    s.blit(canvas, (SX - 40, SY - 40))
    a = arr(s)
    bg = BGA[level]
    m = np.abs(a - bg).sum(axis=2) >= 12
    win = np.zeros_like(m)
    win[SY - 64:SY + 64, SX - 64:SX + 64] = True
    m2 = m & win
    ys, xs = np.nonzero(m2)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    ring = np.zeros_like(m)
    ring[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = True
    ring &= ~m2
    return ratio(a[m2].mean(axis=0), bg[ring].mean(axis=0))


def evaluate(label):
    frames = Z.generate_zombie(seed=AM.SEED)["walk"]
    vals = [metric(L, sprite_canvas(f)) for L in range(1, 11) for f in frames]
    per = [min(vals[(L - 1) * 4:L * 4]) for L in range(1, 11)]
    print(f"{label:34s} min {min(vals):.2f}  по уровням: " + " ".join(f"{v:.2f}" for v in per))


if __name__ == "__main__":
    evaluate("текущая палитра (итог)")
