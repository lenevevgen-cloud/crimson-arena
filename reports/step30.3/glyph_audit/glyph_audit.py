"""Шаг 30.3, аудит маски ASHEN-5×9 (блокирующая задача перед 3e): алфавит одним кадром + список похожих пар.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/glyph_audit/glyph_audit.py
Выход: alphabet_x6.png (крупно, для осмотра), alphabet_live.png (масштаб экрана: xs ×2 и md ×3),
       audit.txt (пары, плотность, отсутствующие символы). Ничего не меняет в маске.
"""
import itertools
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

import hud_text as HT  # noqa: E402
from ui2 import glyphs as G  # noqa: E402

OUT = os.path.join(REPO, "reports", "step30.3", "glyph_audit")
CYR_UP = "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯЁ"
CYR_LO = "абвгдежзийклмнопрстуфхцчшщъыьэюяё"
LAT = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"
PUNCT = ".,:;!?-()\"'«»%+/[]—–…"
ALL = CYR_UP + CYR_LO + LAT + DIGITS + PUNCT


def grid_png(path: str, chars: str, role: str, per_row: int) -> None:
    """Сетка: каждый символ отдельной ячейкой, роль шрифта HT (масштаб — целый, без сглаживания)."""
    sample = HT.render("Ж", role, HT.TEXT)
    cw, ch = sample.get_width() + 14, sample.get_height() + 14
    rows = (len(chars) + per_row - 1) // per_row
    surf = pygame.Surface((per_row * cw + 8, rows * ch + 8))
    surf.fill(HT.PALETTE["P00"])
    for i, c in enumerate(chars):
        x = 8 + (i % per_row) * cw
        y = 8 + (i // per_row) * ch
        pygame.draw.rect(surf, HT.PALETTE["P02"], (x, y, cw - 4, ch - 4))
        surf.blit(HT.render(c, role, HT.TEXT), (x + 7, y + 7))
    pygame.image.save(surf, path)


def hamming(a, b) -> int:
    return sum(1 for ra, rb in zip(a, b) for x, y in zip(ra, rb) if x != y)


def main() -> None:
    grid_png(os.path.join(OUT, "alphabet_x6.png"), CYR_UP + "\n" if False else CYR_UP + CYR_LO, "xl", 11)
    grid_png(os.path.join(OUT, "alphabet_x6_latin_digits.png"), LAT + DIGITS + PUNCT, "xl", 11)

    # живой масштаб: строки, как на экране (xs ×2 — подписи, md ×3 — заголовки)
    lines = [
        ("xs", CYR_UP), ("xs", CYR_LO), ("xs", LAT), ("xs", DIGITS + " " + PUNCT),
        ("md", "ИТОГИ ЗАБЕГА УБИЙСТВА ПО ТИПАМ"), ("md", "ВЫ ПОГИБЛИ ПОБЕДА! ЗАНОВО В МЕНЮ"),
        ("xs", "Погиб: Зомби (zombie), ур. 3, 17,4 с Счёт Убито Рекорд Уровень героя"),
        ("xs", "Гранатомёт Пистолет Дробовик Лазер Плазма Щитоносцы Эволюция Расходник"),
    ]
    surfs = [HT.render(t, r, HT.TEXT) for r, t in lines]
    w = max(s.get_width() for s in surfs) + 16
    h = sum(s.get_height() + 10 for s in surfs) + 10
    live = pygame.Surface((w, h))
    live.fill(HT.PALETTE["P00"])
    y = 10
    for s in surfs:
        live.blit(s, (8, y))
        y += s.get_height() + 10
    pygame.image.save(live, os.path.join(OUT, "alphabet_live.png"))

    # --- автоматический аудит ---
    masks = {c: G._GLYPHS[c] for c in ALL if c in G._GLYPHS}
    missing = [c for c in ALL if c not in G._GLYPHS and c != " "]
    lines_out = []
    lines_out.append(f"символов в маске: {len(G._GLYPHS)}; отсутствуют из проверяемого алфавита: {''.join(missing) or 'нет'}")
    lines_out.append("")
    lines_out.append("Пары одинаковых масок (Latin ↔ кириллица-двойник — по замыслу пакета, не дефект):")
    seen = {}
    for c, m in masks.items():
        seen.setdefault(tuple(m), []).append(c)
    for v in seen.values():
        if len(v) > 1:
            lines_out.append("  " + " = ".join(v))
    lines_out.append("")
    lines_out.append("Похожие пары внутри кириллицы (расстояние Хэмминга ≤ 3 пикселя; кириллица без двойников Latin):")
    cyr = [c for c in CYR_UP + CYR_LO if c in masks]
    near = []
    for a, b in itertools.combinations(cyr, 2):
        d = hamming(masks[a], masks[b])
        if 0 < d <= 3:
            near.append((d, a, b))
    for d, a, b in sorted(near):
        lines_out.append(f"  {a} ~ {b}  d={d}")
    lines_out.append("")
    lines_out.append("Плотность (число занятых пикселей; ниже 6 или выше 28 — проверить глаза):")
    dens = {c: sum(r.count("#") for r in m) for c, m in masks.items() if c in CYR_UP + CYR_LO}
    for c, n in sorted(dens.items(), key=lambda kv: kv[1]):
        if n < 6 or n > 28:
            lines_out.append(f"  {c}: {n}")
    with open(os.path.join(OUT, "audit.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines_out) + "\n")
    print("\n".join(lines_out))


if __name__ == "__main__":
    main()
