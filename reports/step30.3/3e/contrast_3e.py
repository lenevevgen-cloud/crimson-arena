"""Шаг 30.3, пункт 3e: контраст маркеров смерти против фактических полов ВСЕХ тем.

Запуск из корня репозитория:  /tmp/venv_arena/bin/python reports/step30.3/3e/contrast_3e.py
Полы — реальные плитки игры (assets.generate_all_assets + level_tileset) для уровней 1…10,
варианты floor_0…floor_7 (как floor_variant_index в main.py). Для каждой темы берутся ВСЕ
различные цвета пикселей плиток всех её уровней: контраст считается по худшему цвету пола,
а не по среднему.

Метрика: худший контраст маркера против трёх опорных цветов пола темы — p10, p50 и p90 по
относительной яркости всех пикселей плиток темы (фактические пиксели, не усреднение).
Худший цвет по всем пикселям не используется: в любой текстуре есть пиксель почти той же яркости,
и контраст вырождается в ~1:1 для любого цвета. WCAG-яркость не учитывает оттенок: красный и
серо-синий при одинаковой яркости дают 1:1; это ограничение записано в отчёте.

Формулы (WCAG 2.x, относительная яркость sRGB):
  L = 0.2126 R_lin + 0.7152 G_lin + 0.0722 B_lin,  C = (L1 + 0.05) / (L2 + 0.05).
Эффективный цвет полупрозрачного маркера над полом f:  e = round(m·a + f·(1 − a)), a = alpha/255.
Порог для графики: 3:1 (WCAG 1.4.11). Значения записываются в отчёт, на глаз не менять.
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import assets as A  # noqa: E402

P01 = (0x1C, 0x1F, 0x2E)   # darkest / P01
P11 = (0xC8, 0x39, 0x4A)   # DANGER / P11
PAST_ALPHA = 120           # текущая прозрачность прошлых контуров (juice.DEATH_CONTOUR_ALPHA)
CUR_ALPHA = 255            # маркер текущей смерти — полный P11


def mix(a, b, t):
    """Формула палитры ui2 (palette.json mixFormula): round(A·(1−t) + B·t)."""
    return tuple(int(round(x * (1 - t) + y * t)) for x, y in zip(a, b))


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def lum(c):
    r, g, b = (lin(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(c1, c2):
    a, b = sorted((lum(c1), lum(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def effective(marker, floor, alpha):
    a = alpha / 255.0
    return tuple(int(round(m * a + f * (1 - a))) for m, f in zip(marker, floor))


def floor_colors_by_theme():
    assets = A.generate_all_assets()
    themes = {}
    for lvl in range(1, 11):
        tiles = A.level_tileset(assets, lvl)
        theme = A.theme_for_level(lvl)
        bucket = themes.setdefault(theme, [])
        for idx in range(8):
            surf = tiles[f"floor_{idx}"]
            w, h = surf.get_size()
            for y in range(h):
                for x in range(w):
                    r, g, b, _ = surf.get_at((x, y))
                    bucket.append((r, g, b))
    return themes


def reference_floors(pixels):
    """p10, p50, p90 по относительной яркости: возвращает фактические пиксели этих квантилей."""
    ordered = sorted(pixels, key=lum)
    n = len(ordered)
    return {q: ordered[min(n - 1, int(round(q * (n - 1))))] for q in (0.10, 0.50, 0.90)}


def worst(marker, alpha, refs):
    """Худший контраст из трёх опорных цветов пола: (контраст, {квантиль: контраст})."""
    per = {}
    for q, f in refs.items():
        per[q] = contrast(effective(marker, f, alpha), f)
    return min(per.values()), per, refs


def main() -> None:
    themes = floor_colors_by_theme()
    P06 = (0xDF, 0xE7, 0xF5)
    candidates = [
        ("СЕЙЧАС прошлые (205,80,90) α120", (205, 80, 90), PAST_ALPHA),
        ("P11 полный (маркер текущей смерти)", P11, CUR_ALPHA),
        ("P11 α120 (прошлые, если только прозрачность)", P11, PAST_ALPHA),
        ("mix(P11,P01,0.35) α120 (прошлые, кандидат A)", mix(P11, P01, 0.35), PAST_ALPHA),
        ("mix(P11,P01,0.50) α120 (прошлые, кандидат B)", mix(P11, P01, 0.50), PAST_ALPHA),
        ("ОБВОДКА P01 α255 (под маркером, для решения)", P01, CUR_ALPHA),
        ("mix(P11,P06,0.35) α255 (светлый вариант, для решения)", mix(P11, P06, 0.35), CUR_ALPHA),
    ]
    print(f"P01={P01} P11={P11} P06={P06} mix(P11,P01,0.35)={mix(P11, P01, 0.35)} mix(P11,P01,0.5)={mix(P11, P01, 0.5)} mix(P11,P06,0.35)={mix(P11, P06, 0.35)}")
    print(f"L(P11)={lum(P11):.4f}  L(P01)={lum(P01):.4f}")
    for theme in sorted(themes):
        refs = reference_floors(themes[theme])
        print(f"\n== {theme}: пикселей {len(themes[theme])}; опорные пола p10={refs[0.10]} p50={refs[0.50]} p90={refs[0.90]}")
        for name, m, a in candidates:
            c, per, _ = worst(m, a, refs)
            detail = " ".join(f"p{int(q*100)}={v:.2f}" for q, v in per.items())
            print(f"  {name:48s} марк={m} α={a:3d}  {detail}  ХУДШИЙ {c:5.2f}:1  {'OK' if c >= 3.0 else 'НЕ ПРОХОДИТ 3:1'}")


if __name__ == "__main__":
    main()
