"""N3 (зам. 6): стрелки в строках системного шрифта — до (font.render, квадраты) и после (typography.render_text, маска ui2).
Лист: сверху «до», снизу «после». Проверка: строки без стрелок дают те же пиксели, что font.render.
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n3_glyphs/render_after.py"""
import os, sys, hashlib
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
pygame.init(); pygame.display.set_mode((10, 10))
import typography as T
f_sm, f_xs, f_md = T.make_font("sm"), T.make_font("xs"), T.make_font("md")
COL = (245, 245, 250)
CASES = [(f_sm, "Заменено: Пистолет \u2192 Ракеты"), (f_xs, "Ранг 1 \u2192 2: Урон 5 \u2192 6"), (f_md, "\u2190 \u2191 \u2192 \u2193 клавиши"), (f_sm, "Заменено: Пистолет")]
sheet = pygame.Surface((760, 260)); sheet.fill((40, 44, 58))
lines = []
y_before, y_after = 10, 140
for i, (f, t) in enumerate(CASES):
    before = f.render(t, True, COL)
    after = T.render_text(f, t, COL)
    sheet.blit(before, (10, y_before)); sheet.blit(after, (10, y_after))
    y_before += before.get_height() + 10; y_after += after.get_height() + 10
    same = hashlib.md5(pygame.image.tobytes(before, "RGBA")).hexdigest()[:10] == hashlib.md5(pygame.image.tobytes(after, "RGBA")).hexdigest()[:10]
    lines.append(f"{t!r:45s} size before={before.get_size()} after={after.get_size()} байты_совпали={same}")
pygame.image.save(pygame.transform.scale(sheet, (760 * 1, 260)), os.path.join(HERE, "arrows_before_after.png"))
open(os.path.join(HERE, "check.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("\n".join(lines))
