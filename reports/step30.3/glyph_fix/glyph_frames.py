"""Шаг 30.3, правка масок ASHEN-5×9 (аудит 3д): контрольные кадры «до» / «после».

Запуск из корня репозитория:  /tmp/venv_arena/bin/python reports/step30.3/glyph_fix/glyph_frames.py before|after
Кадры (PNG, без сглаживания): <prefix>_alphabet_x6.png  — кириллица, крупно;
  <prefix>_live.png — слова в боевом масштабе (xs ×2, md ×3, из экрана итогов и HUD);
  <prefix>_changed.png — исправляемые глифы в роли xl (×6), по одному ряду.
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

import hud_text as HT  # noqa: E402

OUT = os.path.join(REPO, "reports", "step30.3", "glyph_fix")
CYR_UP = "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯЁ"
CYR_LO = "абвгдежзийклмнопрстуфхцчшщъыьэюяё"
CHANGED = "БЗЮьШЩИЙОС"  # исправляемые по решению автора (Б, З, Ю, ь, Ш/Щ, И/Й, О/С)
WORDS_LIVE = [
    ("md", "ИТОГИ ЗАБЕГА   УБИЙСТВА ПО ТИПАМ"), ("md", "ЗАБЕГОВ ПОБЕДА! ЩИТ"),
    ("md", "ВЫ ПОГИБЛИ   ЗАНОВО   В МЕНЮ"),
    ("xs", "ИТОГИ ЗАБЕГА   Счёт: 12480   Убито: 69   Уровень героя: 7"),
    ("xs", "УБИЙСТВА ПО ТИПАМ   Зомби  Спринтер  Танк  Плевун  Щитоносцы"),
    ("xs", "Погиб: Зомби (zombie), ур. 3, 17,4 с   Гранатомёт   Эволюция"),
    ("xs", "ЗАБЕГОВ ПОБЕДА! ЩИТ ЩИТОНОСЦЫ ЦЕПЬ ЁЖ В ЪЬ Ю"),
]


def grid(chars: str, role: str, per_row: int, cell_scale_role: str = None):
    sample = HT.render("Ж", role, HT.TEXT)
    cw, ch = sample.get_width() + 14, sample.get_height() + 14
    rows = (len(chars) + per_row - 1) // per_row
    surf = pygame.Surface((per_row * cw + 8, rows * ch + 8))
    surf.fill(HT.PALETTE["P00"])
    for i, c in enumerate(chars):
        x, y = 8 + (i % per_row) * cw, 8 + (i // per_row) * ch
        pygame.draw.rect(surf, HT.PALETTE["P02"], (x, y, cw - 4, ch - 4))
        surf.blit(HT.render(c, role, HT.TEXT), (x + 7, y + 7))
    return surf


def main() -> None:
    prefix = sys.argv[1] if len(sys.argv) > 1 else "before"
    if prefix not in ("before", "after"):
        raise SystemExit("аргумент: before|after")
    pygame.image.save(grid(CYR_UP + CYR_LO, "xl", 11), os.path.join(OUT, f"{prefix}_alphabet_x6.png"))

    surfs = [HT.render(t, r, HT.TEXT) for r, t in WORDS_LIVE]
    w = max(s.get_width() for s in surfs) + 16
    h = sum(s.get_height() + 10 for s in surfs) + 10
    live = pygame.Surface((w, h))
    live.fill(HT.PALETTE["P00"])
    y = 10
    for s in surfs:
        live.blit(s, (8, y))
        y += s.get_height() + 10
    pygame.image.save(live, os.path.join(OUT, f"{prefix}_live.png"))

    # исправляемые глифы в одну строку, роль xl (×6)
    pygame.image.save(grid(CHANGED, "xl", len(CHANGED)), os.path.join(OUT, f"{prefix}_changed.png"))
    print("saved", prefix)


if __name__ == "__main__":
    main()
