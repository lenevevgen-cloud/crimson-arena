"""П.7/11: эскиз спрайта sprinter в стиле ai_art2 (только показ, в игру не внедряется).
Палитра — ядро ai_art2 (роль Rammer): ink, hide, coral, pale; gold/orange/cyan не используются.
Кадры: walk x4 (52×52, прозрачный фон). Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python sprinter_sketch.py"""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
from ai_art2.ai_sprites import _surface, _poly, _ell, _line, _circle

INK, HIDE, CORAL, PALE = (58, 39, 58), (130, 76, 88), (195, 127, 103), (184, 200, 186)

def frame(phase):
    img = _surface(52)
    # ноги: два цикла, фаза 0..3 — передняя и задняя пара в противофазе
    fa = [(-3, 0), (0, 2), (3, 0), (0, -2)][phase]   # смещение передней стопы
    ba = [(3, 0), (0, -2), (-3, 0), (0, 2)][phase]   # смещение задней стопы
    hips = [(22, 31), (30, 31)]
    feet = [(14 + ba[0], 45 + ba[1]), (40 + fa[0], 45 + fa[1])]
    for hip, foot in zip(hips, feet):
        _line(img, [hip, foot], INK, 5)
        _line(img, [hip, foot], HIDE, 3)
        _line(img, [foot, (foot[0] + 3, foot[1] + 1)], INK, 3)   # когти-стопа
    # корпус: длинный клин, наклон вперёд
    body = [(10, 27), (34, 16), (44, 22), (36, 34), (14, 34)]
    _poly(img, body, INK)
    _poly(img, [(12, 27), (32, 19), (41, 23), (34, 31), (14, 31)], HIDE)
    _poly(img, [(14, 27), (30, 22), (34, 24), (20, 29)], CORAL)     # верхний блик
    # голова и гребень
    _circle(img, (42, 20), 6, HIDE, INK)
    _poly(img, [(37, 15), (33, 9), (41, 13)], CORAL, INK)           # гребень
    _circle(img, (44, 19), 1, PALE)                                  # глаз
    _line(img, [(45, 23), (48, 24)], INK, 1)                         # пасть
    return img

if __name__ == "__main__":
    frames = [frame(i) for i in range(4)]
    sheet = pygame.Surface((4 * 52 * 4 + 30, 52 * 4 + 10), pygame.SRCALPHA)
    sheet.fill((40, 44, 58, 255))
    for i, f in enumerate(frames):
        sheet.blit(pygame.transform.scale(f, (52 * 4, 52 * 4)), (i * (52 * 4 + 10), 5))
    pygame.image.save(sheet, os.path.join(HERE, "sprinter_walk_sheet.png"))
    frames[0] and pygame.image.save(pygame.transform.scale(frames[0], (52 * 6, 52 * 6)), os.path.join(HERE, "sprinter_show_frame.png"))
    print("ok", len({pygame.image.tobytes(f, "RGBA") for f in frames}), "unique frames")
