"""Замер тени Веспы на полах (решение автора, пункт 1, срез 2→3). Запуск из корня репо:
  /tmp/venv_arena/bin/python reports/step30.3/w1_2/slice2/wasp_shadow_probe.py
Метрика — как в check_visual.py: контраст среднего цвета маски спрайта (|Δ| ≥ 12 в окне ±64 px, тень входит в маску)
к кольцу пола 6 px. Варианты: тень текущая (rx 14, α 95, aspect 0.55), усиленная (до rx 26, α 240), без тени.
Результат (записан в REPORT_slice3.md): усиление тени ухудшает L06 (1.80 → 1.47–1.61); без тени L06 = 2.36.
"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, REPO)
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import juice  # noqa: E402
import monsters as MO  # noqa: E402
import assets  # noqa: E402

SPR = assets._generate_monster_sprites()
D = os.path.join(REPO, "reports", "step30.3", "w1_2", "slice2", "after")
SX, SY = 850, 470


def arr(s):
    return pygame.surfarray.array3d(s).astype(np.int16).transpose(1, 0, 2)


def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def contrast(level, shadow):
    """shadow: None — текущая тень juice; (rx, alpha, aspect) — заменяет тень Веспы в тесте; 'off' — без тени."""
    bgs = pygame.image.load(os.path.join(D, f"bg_L{level:02d}.png"))
    bg = arr(bgs)
    s = bgs.copy()
    m = MO.Monster("wasp", float(SX), float(SY), hp_scale=1.0, speed_scale=1.0)
    m.z = 42.0
    m.facing = "right"
    m.elite = False
    m.player_dir = (1.0, 0.0)
    orig = juice.shadow_sprite
    if shadow == "off":
        MO.shadow_sprite = lambda rx: pygame.Surface((2, 2), pygame.SRCALPHA)
    elif shadow is not None:
        rx, al, asp = shadow
        def custom(_r, rx=rx, al=al, asp=asp):
            ry = max(2, int(rx * asp))
            sf = pygame.Surface((rx * 2 + 2, ry * 2 + 2), pygame.SRCALPHA)
            pygame.draw.ellipse(sf, (0, 0, 0, al), (1, 1, rx * 2, ry * 2))
            return sf
        MO.shadow_sprite = custom
    try:
        m.draw(s, 0.0, 0.0, SPR)
    finally:
        MO.shadow_sprite = orig
    a = arr(s)
    mask = np.abs(a - bg).sum(axis=2) >= 12
    win = np.zeros_like(mask)
    win[SY - 64:SY + 64, SX - 64:SX + 64] = True
    m2 = mask & win
    ys, xs = np.nonzero(m2)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    ring = np.zeros_like(mask)
    ring[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = True
    ring &= ~m2
    return ratio(a[m2].mean(axis=0), bg[ring].mean(axis=0))


if __name__ == "__main__":
    for name, sh in (("текущая тень (14, 95, 0.55)", None),
                     ("усиленная (18, 150, 0.55)", (18, 150, 0.55)),
                     ("усиленная (26, 240, 0.8)", (26, 240, 0.8)),
                     ("без тени", "off")):
        vals = [contrast(L, sh) for L in range(1, 11)]
        print(f"{name:32s} min {min(vals):.2f}  L06 {vals[5]:.2f}  по уровням: " + " ".join(f"{v:.2f}" for v in vals))
