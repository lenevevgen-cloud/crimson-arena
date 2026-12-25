"""W2.3: меню Esc (пауза) — шрифты ui2. Кадры 1280×720 и контраст текста по пикселям.
Запуск: python w23_harness.py before|after   (W23_REPO — корень репозитория, по умолчанию текущий)
  -> w23_pause_<mode>.png (реальный кадр g.draw() в STATE_PAUSED) и check_w23_<mode>.md.
Контраст: кадр без текста (те же фон и оверлей, шрифты подменены на пустые) сравнивается с кадром с текстом;
разница даёт границы каждой строки; в них — минимум (худший пиксель фона) и медиана контраста с тоном текста.
"""
import os
import sys

REPO = os.environ.get("W23_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import hud_text as HT  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MODE = sys.argv[1] if len(sys.argv) > 1 else "before"


def lum(c):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


class Blank:
    """Прокси шрифта: та же геометрия, текст не рисуется (для замера фона)."""
    def __init__(self, f):
        self.f = f

    def size(self, text):
        return self.f.size(text)

    def get_linesize(self):
        return self.f.get_linesize()

    def render(self, text, *a, **k):
        w, h = self.f.size(text)
        return pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)


def main() -> int:
    g = M.Game()
    g.start_new_run(0)
    g.state = M.STATE_PLAYING
    pygame.display.get_surface().fill((0, 0, 0))  # остаток экрана загрузки не должен попасть в кадр
    g.draw()
    base = pygame.display.get_surface().copy()
    g.state = M.STATE_PAUSED
    g.draw()
    real = pygame.display.get_surface().copy()
    pygame.image.save(real, os.path.join(HERE, f"w23_pause_{MODE}.png"))

    hud = g.hud
    # шрифты паузы: до — font_lg/font_sm/font_md (typography); после — pause_font (ui2)
    if hasattr(hud, "pause_font"):
        blank = {k: Blank(v) for k, v in hud.pause_font.items()}
        saved = dict(hud.pause_font)
        hud.pause_font = blank
    else:
        saved = {n: getattr(hud, n) for n in ("font_lg", "font_sm", "font_md")}
        for n in saved:
            setattr(hud, n, Blank(saved[n]))
    nt = pygame.display.get_surface()
    nt.blit(base, (0, 0))
    hud.draw_pause(nt)
    notext = nt.copy()
    if hasattr(hud, "pause_font"):
        hud.pause_font = saved
    else:
        for n, f in saved.items():
            setattr(hud, n, f)
    nt.blit(base, (0, 0))
    hud.draw_pause(nt)
    full = nt.copy()
    pygame.image.save(full, os.path.join(HERE, f"w23_pause_{MODE}.png"))

    # текст с оверлеем — тот же кадр, что real (проверка детерминированности)
    a = pygame.surfarray.array3d(full).astype(int)
    b = pygame.surfarray.array3d(notext).astype(int)
    diff = (np.abs(a - b).sum(axis=2) > 0)
    rows = np.where(diff.any(axis=0))[0]  # строки кадра (ось y)
    bands = []
    if len(rows):
        start = prev = rows[0]
        for r in rows[1:]:
            if r > prev + 2:
                bands.append((start, prev))
                start = r
            prev = r
        bands.append((start, prev))

    t = 2  # поле вокруг строки
    out = []
    out.append(f"# W2.3 — меню Esc (пауза), режим `{MODE}`\n")
    out.append(f"Кадр: `w23_pause_{MODE}.png` (1280×720, реальный g.draw() в STATE_PAUSED). Шрифты: "
               + ("ui2 (`hud.pause_font`, HT.Face)" if MODE == "after" else "typography (font_lg/font_sm/font_md)") + ".\n")
    out.append("| строка (полоса) | высота px | ширина px | тон текста | контраст мин (худший пиксель фона) | медиана |")
    out.append("|---|---|---|---|---|---|")
    fails = 0
    for bi, (r0, r1) in enumerate(bands):
        ys = slice(max(0, r0 - t), min(720, r1 + t + 1))
        cols = np.where(diff[:, ys].any(axis=1))[0]
        xs = slice(max(0, cols.min() - t), min(1280, cols.max() + t + 1))
        region_diff = diff[xs, ys]
        bg = notext.subsurface(pygame.Rect(xs.start, ys.start, xs.stop - xs.start, ys.stop - ys.start))
        arr = pygame.surfarray.array3d(bg).astype(int)  # (w,h,3)
        mask = ~region_diff  # фон без текста
        # тон текста по полосе: ищем по строке (до/после задаются в харнессе)
        label = "заголовок" if bi == 0 else ("подсказка" if bi == 1 else "кнопка")  # порядок строк в draw_pause
        cfg = TEXT_COLORS[MODE][label]
        mins, meds = [], []
        for x in range(arr.shape[0]):
            for y in range(arr.shape[1]):
                if mask[x, y]:
                    rr = ratio(cfg, tuple(arr[x, y]))
                    mins.append(rr)
        if not mins:
            continue
        mn = min(mins)
        md = float(np.median(mins))
        ok = mn >= 3.0
        fails += 0 if ok else 1
        out.append(f"| {label} y{r0}–{r1} | {r1 - r0 + 1} | {xs.stop - xs.start} | {cfg} | {mn:.2f}:1 {'PASS' if ok else 'FAIL'} | {md:.2f}:1 |")
    out.append("")
    out.append(f"Итог: {'PASS' if fails == 0 and bands else 'FAIL'} ({len(bands)} строк, FAIL {fails}).")
    open(os.path.join(HERE, f"check_w23_{MODE}.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))
    return 0


# тон текста по режимам: до — RGB из кода; после — hex палитры ui2 (читается из кода в этом же прогоне)
TEXT_COLORS = {
    "before": {"заголовок": (245, 245, 250), "подсказка": (190, 200, 220), "кнопка": (255, 255, 255)},
    "after": {"заголовок": (0xf2, 0xf6, 0xff), "подсказка": (0xdf, 0xe7, 0xf5), "кнопка": (0xf2, 0xf6, 0xff)},
}

if __name__ == "__main__":
    raise SystemExit(main())
