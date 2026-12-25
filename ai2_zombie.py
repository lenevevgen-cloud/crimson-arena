"""W1.2a: zombie в стиле ai_art2 (роли zombie в ai_art2 нет — эскиз по критериям стиля DESIGN.md).

Критерии стиля (из ai_art2/DESIGN.md, «Build Rules» и роли):
- тело 52×52 px на прозрачном фоне, поле ≥ 3 px по краю холста;
- жёсткие полигоны, эллипсы, линии и прямоугольники; без сглаживания и без внешней графики;
- 5 тонов палитры; самый тёмный — заливка тени, а не чистый чёрный (#000000 не используется);
- зерно (палитровые пиксели) — из локального random.Random(seed);
- контур 1 px P07 (#f2f6ff) добавляет ai2_monsters._outline, как у остальных ролей среза 1.

Силуэт: сутулая спина, голова вперёд и вниз, руки вытянуты вперёд, рваный подол, шаг — цикл 4 кадра
(walk), покачивание 2 кадра (idle), оседание 3 кадра (death). Направления — в ai2_monsters (право + зеркало).
"""
import random
from typing import Dict, List

import pygame

# Палитра зомби: пять тонов ai_art2 (тёмный → светлый) + ржавый акцент. Без #000000.
INK = (64, 72, 80)        # #404850 — тень, заливка тёмного
MUD = (138, 154, 122)    # #8A9A7A — тень на теле (левая сторона, подол)
MOSS = (190, 200, 168)   # #BEC8A8 — основной тон тела и кожи (светлее: контраст к полам L06 и др.)
BONE = (226, 228, 204)   # #E2E4CC — кости, зубы, белок глаза, блики
RUST = (181, 96, 78)      # #B5604E — ржавый акцент (раны, рваная ткань)
SIZE = 52
CX = 26


def _surface() -> pygame.Surface:
    image = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA, 32)
    image.fill((0, 0, 0, 0))
    return image


def _grain(image: pygame.Surface, rng: random.Random, colors, count: int, bounds) -> None:
    x0, y0, x1, y1 = bounds
    for _ in range(count):
        x = rng.randrange(x0, x1)
        y = rng.randrange(y0, y1)
        c = colors[rng.randrange(len(colors))]
        if image.get_at((x, y)).a:
            image.set_at((x, y), c)


def _body(image: pygame.Surface, rng: random.Random, s: int, lift: int, dy: int, spread: int, slump: int) -> None:
    """Один кадр тела. s ∈ {-1,0,1} — фаза шага; lift — подъём головы; dy — оседание; spread — раскид ног при смерти."""
    # --- ноги (тёмные штаны, светлая внутренняя полоса) ---
    lf = (21 - spread + 3 * s, 44 + dy - 2 * max(0, s))
    rf = (31 + spread - 3 * s, 44 + dy - 2 * max(0, -s))
    for hip, foot in (((22, 38 + dy), lf), ((30, 38 + dy), rf)):
        pygame.draw.line(image, INK, hip, foot, 6)
        pygame.draw.line(image, MUD, hip, foot, 3)
        pygame.draw.ellipse(image, INK, (foot[0] - 4, foot[1] - 1, 9, 4))

    # --- торс: сутулая спина (трапеция с наклоном вперёд) ---
    torso = [(16, 24 + dy + slump), (36, 24 + dy + slump), (39, 33 + dy), (35, 40 + dy),
             (17, 40 + dy), (13, 33 + dy)]
    pygame.draw.polygon(image, INK, torso)
    pygame.draw.polygon(image, MUD, [(17, 25 + dy + slump), (35, 25 + dy + slump), (37, 33 + dy),
                                     (33, 38 + dy), (19, 38 + dy), (15, 33 + dy)])
    pygame.draw.polygon(image, MOSS, [(28, 27 + dy + slump), (35, 27 + dy + slump), (37, 33 + dy),
                                      (33, 37 + dy), (28, 37 + dy)])
    # ржавые пятна и обнажённые рёбра (левая сторона — тень)
    pygame.draw.ellipse(image, RUST, (29, 29 + dy, 6, 4))
    pygame.draw.ellipse(image, RUST, (19, 36 + dy, 4, 3))
    pygame.draw.line(image, BONE, (18, 29 + dy), (25, 31 + dy), 1)
    pygame.draw.line(image, BONE, (18, 34 + dy), (25, 36 + dy), 1)

    # --- рваный подол ---
    hem = [(15, 38 + dy), (37, 38 + dy), (39, 42 + dy), (34, 40 + dy), (30, 43 + dy), (26, 39 + dy),
           (21, 43 + dy), (17, 40 + dy)]
    pygame.draw.polygon(image, INK, hem)
    pygame.draw.polygon(image, RUST, [(21, 41 + dy), (26, 40 + dy), (25, 42 + dy)])

    # --- руки: вытянуты вперёд-вниз; шаг качает кисти ---
    hl = (7, 36 + dy + s)
    hr = (44, 36 + dy - s) if slump == 0 else (44, 40 + dy)
    for shoulder, elbow, hand in (((17, 27 + dy), (10, 32 + dy), hl),
                                  ((35, 27 + dy), (41, 32 + dy), hr)):
        pygame.draw.line(image, INK, shoulder, elbow, 6)
        pygame.draw.line(image, MUD, shoulder, elbow, 3)
        pygame.draw.line(image, INK, elbow, hand, 6)
        pygame.draw.line(image, MUD, elbow, hand, 3)
        pygame.draw.circle(image, INK, hand, 4)
        pygame.draw.circle(image, MOSS, hand, 3)

    # --- голова: вперёд и вниз (наклон), кожа — MOSS, тень слева — MUD ---
    hy = 17 + dy - lift
    pygame.draw.ellipse(image, INK, (19, hy - 8, 16, 15))
    pygame.draw.ellipse(image, MUD, (20, hy - 7, 14, 14))
    pygame.draw.ellipse(image, MOSS, (22, hy - 7, 13, 14))
    # пряди
    for (ax, ay), (bx, by) in (((22, hy - 7), (21, hy - 4)), ((27, hy - 8), (27, hy - 5)),
                               ((32, hy - 6), (33, hy - 4))):
        pygame.draw.line(image, INK, (ax, ay), (bx, by), 1)
    # глаза: левый — мёртвый белок, правый — тёмная глазница с ржавым бликом
    pygame.draw.rect(image, BONE, (21, hy - 3, 3, 3))
    pygame.draw.rect(image, INK, (23, hy - 2, 1, 1))
    pygame.draw.ellipse(image, INK, (28, hy - 4, 4, 4))
    pygame.draw.rect(image, RUST, (29, hy - 3, 1, 1))
    # рот: тёмная пасть с зубами
    pygame.draw.ellipse(image, INK, (22, hy + 3, 10, 5))
    for tx in (23, 26, 29):
        pygame.draw.rect(image, BONE, (tx, hy + 3, 2, 2))
    _grain(image, rng, (MUD, RUST, INK), 3, (17, 20 + dy, 36, 42 + dy))


def _zombie_frame(image: pygame.Surface, frame: int, rng: random.Random, state: str) -> None:
    if state == "walk":
        s = (-1, 0, 1, 0)[frame % 4]
        lift = (0, 1, 0, 1)[frame % 4]
        _body(image, rng, s, lift, 0, 0, 0)
    elif state == "idle":
        _body(image, rng, 0, frame % 2, 0, 0, 0)
    elif state == "death":
        k = frame % 3
        _body(image, rng, 0, 0, k, k, k)  # оседание 1 px на кадр: поле ≥ 3 px сохраняется


def _states(seed: int) -> Dict[str, List[pygame.Surface]]:
    rng = random.Random(seed)
    out: Dict[str, List[pygame.Surface]] = {}
    for state, count in (("walk", 4), ("idle", 2), ("death", 3)):
        frames = []
        for i in range(count):
            img = _surface()
            _zombie_frame(img, i, rng, state)
            frames.append(img)
        out[state] = frames
    return out


def generate_zombie(seed: int = 0) -> Dict[str, List[pygame.Surface]]:
    """Кадры по состояниям, холст 52×52 (контур P07 добавляет ai2_monsters). Форма фиксирована; seed — зерно."""
    return _states(seed)
