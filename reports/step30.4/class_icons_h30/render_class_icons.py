"""Ход 30, пункт 2: превью значков классов «до/после». Запуск: python reports/step30.4/class_icons_h30/render_class_icons.py
«До» — нарисованный шестиугольник из HEAD (файл /tmp/old_codex_icons.py, git show HEAD:codex_icons.py);
«После» — кадр класса из генератора assets (кадр покоя, индекс 8), тот же, что в бою. Оба — ×2 nearest, для просмотра."""
import importlib.util
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((10, 10))
import codex_icons as CI  # noqa: E402
from assets import AI3_CLASS_IDS, _ai3_body_frames  # noqa: E402

spec = importlib.util.spec_from_file_location("old_codex_icons", "/tmp/old_codex_icons.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)

OUT = os.path.join(os.path.dirname(__file__), "previews", "class_icons_before_after_x2.png")
S = 2
cell = 68 * S + 16          # ширина ячейки
ROW0 = 40                    # верх первого ряда (под подписью «ДО»)
ROW1 = ROW0 + 68 * S + 40    # верх второго ряда (подпись «ПОСЛЕ» — в 40 px над ним)
W = cell * len(AI3_CLASS_IDS) + 16
H = ROW1 + 68 * S + 22
canvas = pygame.Surface((W, H))
canvas.fill((24, 22, 30))
font = pygame.font.Font(None, 22)
canvas.blit(font.render("ДО: нарисованный шестиугольник (HEAD)", True, (230, 230, 230)), (12, 8))
canvas.blit(font.render("ПОСЛЕ: кадр класса из генератора (как в бою)", True, (230, 230, 230)), (12, ROW1 - 22))
for i, cid in enumerate(AI3_CLASS_IDS):
    x = 16 + i * cell
    before = old.make_class_badge(cid)
    after = CI.make_class_icon(_ai3_body_frames(cid)["down"][8])
    for top, img in ((ROW0, before), (ROW1, after)):
        big = pygame.transform.scale(img, (img.get_width() * S, img.get_height() * S))
        canvas.blit(big, (x, top))
    canvas.blit(font.render(cid, True, (200, 200, 200)), (x, H - 18))
pygame.image.save(canvas, OUT)
print("saved", OUT, canvas.get_size())
