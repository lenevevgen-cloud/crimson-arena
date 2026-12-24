"""Шаг 30.3: расширенный пересчёт 3e по ВСЕМ уникальным цветам пола, все 10 тем.

Для каждой темы — пол floor_0..floor_7 из A.level_tileset (как в игре, с учётом фиксированного варианта пустоши).
Считаем: маркер E2 (α255), контур смерти (juice.DEATH_CONTOUR_STYLE[тема], сейчас P07 α120) и телеграфы
nova / charge / summon (α255) — минимум по всем уникальным цветам пола и штатный минимум по трём опорным
(p10/p50/p90 из contrast_3e.reference_floors, как в recheck_3e.py).
Выводит: таблицу тем, списки нарушений (ниже 3:1 маркер, ниже 2:1 контур, контур ярче маркера) и таблицу телеграфов.
Ничего не меняет в коде и ассетах.
Запуск: PYTHONUTF8=1 /tmp/venv_arena/bin/python reports/step30.3/ai1_int/recheck_3e_allcolors.py
"""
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
import juice  # noqa: E402
import assets as A  # noqa: E402
from recheck_3e import MARKER, TELEGRAPH, TELEGRAPH_BANG, THEMES  # noqa: E402

REPO_CWD = REPO
os.chdir(REPO_CWD)


def theme_pixel_counts():
    """{тема: {цвет: число пикселей}} по floor_0..7 каждого уровня этой темы (как в игре)."""
    assets = A.generate_all_assets()
    out = {}
    for lvl in range(1, 11):
        th = A.theme_for_level(lvl)
        tiles = A.level_tileset(assets, lvl)
        bucket = out.setdefault(th, {})
        for i in range(A.FLOOR_VARIANTS):
            surf = tiles[f"floor_{i}"]
            for y in range(surf.get_height()):
                for x in range(surf.get_width()):
                    c = tuple(surf.get_at((x, y)))[:3]
                    bucket[c] = bucket.get(c, 0) + 1
    return out


def min_over(colors, tone, alpha):
    return min(C.contrast(C.effective(tone, f, alpha), f) for f in colors)


def main():
    lines = []
    out = lambda s="": (lines.append(s), print(s))  # noqa: E731
    counts_by_theme = theme_pixel_counts()
    out("# Расширенный пересчёт 3e: все уникальные цвета пола, все 10 тем (шаг 30.3)")
    out("Пол — floor_0..7 каждого уровня темы (как в игре; пустошь — фиксированный вариант b).")
    out("Контраст — WCAG (contrast_3e.py). «штатно» — три опорных цвета p10/p50/p90 (recheck_3e.py).")
    out("")

    out("## 1. Опорные цвета и минимумы по темам")
    out("тема | цветов | p10 | p50 | p90 | маркер E2 штатно | маркер E2 все цвета | контур штатно | контур все цвета | контур (стиль)")
    rows = {}
    violations = []
    tele_rows = []
    for th in THEMES:
        counts = counts_by_theme[th]
        colors = sorted(counts)
        pixels = [c for c in colors for _ in range(counts[c])]
        ref = C.reference_floors(pixels)
        refs = [ref[0.10], ref[0.50], ref[0.90]]
        tone_c, alpha_c = juice.DEATH_CONTOUR_STYLE.get(th, juice.DEATH_CONTOUR_STYLE["default"])
        assert tone_c == (242, 246, 255) and alpha_c == 120, (th, tone_c, alpha_c)  # P07 α120 — проверка допущения
        m_ref = min_over(refs, MARKER, 255)
        m_all = min_over(colors, MARKER, 255)
        c_ref = min_over(refs, tone_c, alpha_c)
        c_all = min_over(colors, tone_c, alpha_c)
        rows[th] = (colors, refs, m_ref, m_all, c_ref, c_all)
        out(f"{th} | {len(colors)} | {'#%02x%02x%02x' % ref[0.10]} | {'#%02x%02x%02x' % ref[0.50]} | "
            f"{'#%02x%02x%02x' % ref[0.90]} | {m_ref:.3f} | {m_all:.3f} | {c_ref:.3f} | {c_all:.3f} | P07 α120")
        # нарушения по всем цветам
        for c in colors:
            mk = C.contrast(C.effective(MARKER, c, 255), c)
            ct = C.contrast(C.effective(tone_c, c, alpha_c), c)
            if mk < 3.0:
                violations.append(f"маркер E2 < 3:1 | {th} | {'#%02x%02x%02x' % c} | {mk:.3f}")
            if ct < 2.0:
                violations.append(f"контур < 2:1 | {th} | {'#%02x%02x%02x' % c} | {ct:.3f}")
            if ct > mk:
                violations.append(f"контур ярче маркера | {th} | {'#%02x%02x%02x' % c} | контур {ct:.3f} > маркер {mk:.3f}")
        # телеграфы
        tg = {k: (min_over(refs, v, 255), min_over(colors, v, 255)) for k, v in TELEGRAPH.items()}
        tele_rows.append((th, tg))
        # порог автора ≥2:1 для телеграфов (все цвета пола) и для маркера «!» (не менялся)
        for k, v in TELEGRAPH.items():
            for c in colors:
                t = C.contrast(C.effective(v, c, 255), c)
                if t < 2.0:
                    violations.append(f"телеграф {k} < 2:1 | {th} | {'#%02x%02x%02x' % c} | {t:.3f}")
        for k, v in TELEGRAPH_BANG.items():
            for c in colors:
                b = C.contrast(C.effective(v, c, 255), c)
                if b < 2.0:
                    violations.append(f"«!» {k} < 2:1 | {th} | {'#%02x%02x%02x' % c} | {b:.3f}")
    out("")

    out("## 2. Нарушения (ниже порога или ярче маркера) — по всем цветам пола")
    if violations:
        out("нарушение | тема | цвет пола | число")
        for v in violations:
            out(v)
    else:
        out("нет")
    out("")

    out("## 3. Телеграфы: минимумы контраста (α255); порог автора ≥2:1 (шаг 30.3)")
    out("тема | nova штатно | nova все цвета | charge штатно | charge все цвета | summon штатно | summon все цвета")
    for th, tg in tele_rows:
        out(f"{th} | {tg['nova'][0]:.3f} | {tg['nova'][1]:.3f} | {tg['charge'][0]:.3f} | {tg['charge'][1]:.3f} | "
            f"{tg['summon'][0]:.3f} | {tg['summon'][1]:.3f}")
    out("")
    out("Цвета телеграфов (шаг 30.3, вариант A): nova (216, 129, 143), charge (221, 126, 121), summon (190, 120, 255).")
    out("Маркер «!» над боссом (шаг 30.3, как телеграф): nova (216, 129, 143), charge (221, 126, 121). Порог автора для телеграфов ≥2:1 без исключений.")

    with open(os.path.join(HERE, "recheck_3e_allcolors.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
