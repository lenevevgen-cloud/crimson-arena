"""N9: лист «концепт / текущее (до) / целевое (после)» — обязательный кадр отчёта.
Концепты: arena_art1/public/AI_ART3_ICONS/cards_concept{1,3}.png (1280×720). Кадры: before/after a_idle.png (1280×720).
Вырезка области карточек (x 100..1180, y 150..640), масштаб 0.5 nearest. Запуск из корня репозитория."""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
pygame.init()
ROOT = "reports/step30.3"
SRC = {
    "concept1": f"{ROOT}/arena_art1/public/AI_ART3_ICONS/cards_concept1.png",
    "concept3": f"{ROOT}/arena_art1/public/AI_ART3_ICONS/cards_concept3.png",
    "before": f"{ROOT}/n9_cards/before/a_idle.png",
    "after": f"{ROOT}/n9_cards/after/a_idle.png",
}
CROP = pygame.Rect(100, 150, 1080, 490)
S = 0.5
W = int(CROP.w * S)
H = int(CROP.h * S)
PAD = 20
LAB = 26
font = pygame.font.Font(None, 22)
sheet = pygame.Surface((2 * W + 3 * PAD, 2 * (H + LAB) + 3 * PAD), )
sheet.fill((12, 14, 22))
cells = [("КОНЦЕПТ 1 (тайл-медальон, заклёпки)", "concept1", 0, 0),
         ("КОНЦЕПТ 3 (кристалл, гекс-медальон)", "concept3", 1, 0),
         ("ТЕКУЩЕЕ (до N9, W2.9 часть 2)", "before", 0, 1),
         ("ЦЕЛЕВОЕ (после N9: скрещивание 1 и 3, плитка 96 px)", "after", 1, 1)]
for title, key, col, row in cells:
    img = pygame.image.load(SRC[key])
    crop = img.subsurface(CROP).copy()
    small = pygame.transform.scale(crop, (W, H))
    x = PAD + col * (W + PAD)
    y = PAD + row * (H + LAB + PAD)
    sheet.blit(font.render(title, True, (235, 235, 235)), (x, y))
    sheet.blit(small, (x, y + LAB))
out = f"{ROOT}/n9_cards/sheet_concept_current_target.png"
pygame.image.save(sheet, out)
print("saved", out, sheet.get_size())
