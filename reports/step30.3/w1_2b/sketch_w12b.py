"""W1.2b: эскизы bomber, resonator и холмика burrower — НА ОК АВТОРА (внедрения в игру нет).

Запуск из корня репо: /tmp/venv_arena/bin/python reports/step30.3/w1_2b/sketch_w12b.py
Выход: sketch_<тип>.png (кадры ×4 по строкам), sketch_sheet.png (лист), таблица контраста в stdout и в sketch_contrast.md.
Стиль: ai_art2 — жёсткие полигоны/эллипсы/линии, палитра 5 тонов (тёмный — заливка), контур P07 1 px (ai2_monsters._outline),
без #000000. Холст 52×52 (тела) и 72×72 (холмик). Контраст — тот же метод, что check_visual.py (маска |Δ|≥12, кольцо 6 px).
"""
import os
import random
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
import ai2_monsters as AM  # noqa: E402

OUTLINE = AM.OUTLINE  # P07 #f2f6ff

# --- палитры (5 тонов, тёмный — заливка) ---
BOMB = dict(ink=(74, 66, 76), iron=(190, 166, 158), steel=(228, 210, 196), ember=(232, 140, 92), spark=(250, 228, 160))  # подбор по метрике: min 2.40 (варианты — в отчёте W1.2b)
RES = dict(ink=(36, 54, 74), dark=(63, 109, 138), mid=(127, 196, 214), body=(223, 231, 245), ring=(110, 220, 255))  # body — P06 решение автора
MOUND = dict(ink=(48, 38, 62), dirt=(115, 81, 110), clay=(165, 121, 103), sand=(215, 181, 140), moss=(185, 225, 208))


def surf(n):
    s = pygame.Surface((n, n), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def bomber_frame(f, kind):
    """kind: 'idle' (2 кадра: искра мигает) | 'walk' (4 кадра: ноги шагают, искра мигает)."""
    s = surf(52)
    c = BOMB
    walk = kind == "walk"
    lift = (0, 1, 0, -1)[f % 4] if walk else 0
    # ноги (короткие)
    lf = (19 + (-2 if f % 2 else 0), 46 + (lift if walk else 0))
    rf = (33 + (2 if f % 2 else 0), 46 - (lift if walk else 0))
    for foot in (lf, rf):
        pygame.draw.line(s, c["ink"], (26, 36), foot, 5)
        pygame.draw.ellipse(s, c["ink"], (foot[0] - 4, foot[1] - 2, 9, 5))
    # корпус: круглая бомба
    pygame.draw.ellipse(s, c["ink"], (9, 12, 34, 34))
    pygame.draw.ellipse(s, c["iron"], (10, 13, 32, 32))
    pygame.draw.ellipse(s, c["steel"], (17, 15, 18, 16))          # блик справа вверху
    pygame.draw.polygon(s, c["iron"], [(12, 30), (26, 26), (40, 30), (26, 42)])  # теневая сторона
    # пояс с заклёпками
    pygame.draw.rect(s, c["ink"], (11, 27, 30, 4))
    for x in (15, 25, 35):
        pygame.draw.rect(s, c["steel"], (x, 28, 2, 2))
    # глаза и злой оскал
    pygame.draw.rect(s, c["spark"], (19, 20, 4, 4))
    pygame.draw.rect(s, c["spark"], (29, 20, 4, 4))
    pygame.draw.rect(s, c["ink"], (21, 21, 2, 2))
    pygame.draw.rect(s, c["ink"], (31, 21, 2, 2))
    pygame.draw.line(s, c["ink"], (18, 18), (23, 20), 2)
    pygame.draw.line(s, c["ink"], (34, 18), (29, 20), 2)
    pygame.draw.polygon(s, c["ink"], [(20, 34), (32, 34), (26, 38)])
    # запал: ножка и искра (мигает по кадрам)
    pygame.draw.line(s, c["ink"], (26, 12), (30, 5), 3)
    pygame.draw.line(s, c["steel"], (26, 12), (30, 5), 1)
    spark_on = f % 2 == 0
    if spark_on:
        pygame.draw.circle(s, c["ember"], (31, 4), 4)
        pygame.draw.circle(s, c["spark"], (31, 4), 2)
    else:
        pygame.draw.circle(s, c["ember"], (31, 4), 2)
    return s


def resonator_frame(f):
    """2 кадра: кольцо пульсирует по радиусу, ядро-кристалл P06."""
    s = surf(52)
    c = RES
    cx, cy = 26, 26
    r = 14 + f * 2  # кольцо
    pygame.draw.circle(s, c["ring"], (cx, cy), r, 1)
    # кристалл-ядро: ромб с гранями
    body = [(cx, cy - 13), (cx + 12, cy), (cx, cy + 13), (cx - 12, cy)]
    pygame.draw.polygon(s, c["ink"], body)
    pygame.draw.polygon(s, c["dark"], [(cx - 10, cy), (cx, cy - 11), (cx, cy + 11)])
    pygame.draw.polygon(s, c["body"], [(cx + 9, cy - 1), (cx, cy - 11), (cx, cy + 1)])   # светлая грань (корпус P06)
    pygame.draw.polygon(s, c["mid"], [(cx + 7, cy + 2), (cx, cy + 1), (cx, cy + 11)])
    pygame.draw.line(s, c["body"], (cx, cy - 13), (cx, cy + 13), 1)
    # три узла на кольце (вращение по кадрам)
    for k in range(3):
        a = (k * 120 + f * 40) * 3.14159 / 180.0
        nx, ny = cx + int(r * np.cos(a)), cy + int(r * np.sin(a))
        pygame.draw.circle(s, c["ring"], (nx, ny), 2)
    return s


def mound_frame(f):
    """Холмик 72×72: пульсирующий край, комья грунта; 2 кадра."""
    s = pygame.Surface((72, 72), pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    c = MOUND
    rim = 2 + f
    pygame.draw.ellipse(s, c["ink"], (12, 30, 48, 24))
    pygame.draw.ellipse(s, c["dirt"], (13, 31, 46, 22))
    pygame.draw.polygon(s, c["clay"], [(16, 46), (36, 30), (56, 46), (36, 52)])   # теневая сторона
    pygame.draw.ellipse(s, c["sand"], (24, 26, 24, 14))                             # светлая шапка
    pygame.draw.ellipse(s, c["moss"], (26, 28, 6, 3))                               # метка
    for (x, y, rr) in ((18, 44, 3), (52, 42, 2), (34, 52, 2), (46, 50, 3)):          # комья
        pygame.draw.circle(s, c["clay"], (x, y), rr)
        pygame.draw.circle(s, c["ink"], (x, y), rr, 1)
    pygame.draw.ellipse(s, c["ink"], (30 - rim, 18 - rim // 2, 12 + 2 * rim, 8 + rim), 1)  # пульсирующий край
    return s


def outline(img, canvas_n=None):
    n = canvas_n or img.get_width()
    canvas = pygame.Surface((n, n), pygame.SRCALPHA)
    canvas.fill((0, 0, 0, 0))
    canvas.blit(img, (0, 0))
    return AM._outline(canvas, OUTLINE)


def build():
    frames = {
        "bomber_idle": [outline(bomber_frame(f, "idle")) for f in range(2)],
        "bomber_walk": [outline(bomber_frame(f, "walk")) for f in range(4)],
        "resonator": [outline(resonator_frame(f)) for f in range(2)],
        "burrower_mound": [outline(mound_frame(f), 72) for f in range(2)],
    }
    return frames


def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def contrast(sprite, level):
    """Контраст спрайта к полу по методу check_visual.py: кадр «фон + спрайт» против фона."""
    bg_surf = pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", f"bg_L{level:02d}.png"))  # фон по уровням
    bg = pygame.surfarray.array3d(bg_surf).astype(np.int16).transpose(1, 0, 2)
    s = bg_surf.copy()
    sx, sy = 640, 470
    s.blit(sprite, (sx - sprite.get_width() // 2, sy - sprite.get_height() // 2))
    a = pygame.surfarray.array3d(s).astype(np.int16).transpose(1, 0, 2)
    m = np.abs(a - bg).sum(axis=2) >= 12
    win = np.zeros_like(m)
    win[sy - 64:sy + 64, sx - 64:sx + 64] = True
    m2 = m & win
    ys, xs = np.nonzero(m2)
    if len(xs) == 0:
        return 0.0
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    ring = np.zeros_like(m)
    ring[max(0, y0 - 6):y1 + 7, max(0, x0 - 6):x1 + 7] = True
    ring &= ~m2
    return ratio(a[m2].mean(axis=0), bg[ring].mean(axis=0))


def main():
    frames = build()
    rows = []
    for name, fr in frames.items():
        for i, img in enumerate(fr):
            pygame.image.save(pygame.transform.scale(img, (img.get_width() * 4, img.get_height() * 4)),
                              os.path.join(HERE, f"sketch_{name}_{i}.png"))
    # лист: строка = тип, кадры слева направо; фон — пол L01 (тёмный), масштаб ×3, подпись над кадром
    cell = 236
    types = list(frames.items())
    sheet = pygame.Surface((cell * 4, cell * len(types) + 4))
    sheet.fill((18, 20, 28))
    font = pygame.font.Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    bg1 = pygame.image.load(os.path.join(REPO, "reports", "step30.3", "w1_2", "slice1", "after", "bg_L01.png"))
    for r, (name, fr) in enumerate(types):
        for i, img in enumerate(fr):
            x, y = i * cell, r * cell
            tile = pygame.Surface((cell - 6, cell - 26))
            tile.blit(bg1, (0, 0), pygame.Rect(525, 360, cell - 6, cell - 26))  # окно вокруг слота (640, 470)
            big = pygame.transform.scale(img, (img.get_width() * 3, img.get_height() * 3))
            tile.blit(big, ((tile.get_width() - big.get_width()) // 2, (tile.get_height() - big.get_height()) // 2))
            sheet.blit(tile, (x + 3, y + 22))
            sheet.blit(font.render(f"{name} · кадр {i + 1}", True, (235, 240, 250)), (x + 4, y + 4))
    out = os.path.join(HERE, "sketch_sheet.png")
    pygame.image.save(sheet, out)
    lines = ["# Контраст эскизов к полам, 10 уровней (метод check_visual.py, слот (640, 470))", "",
             "| эскиз | кадр | " + " | ".join(f"L{l:02d}" for l in range(1, 11)) + " | min |",
             "|---|---|" + "---|" * 10 + "---|"]
    for name, fr in frames.items():
        for i, img in enumerate(fr):
            vals = [contrast(img, l) for l in range(1, 11)]
            lines.append(f"| {name} | {i + 1} | " + " | ".join(f"{v:.2f}" for v in vals) + f" | {min(vals):.2f} |")
    open(os.path.join(HERE, "sketch_contrast.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("saved", out)


if __name__ == "__main__":
    main()
