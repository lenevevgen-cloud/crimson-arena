"""Шаг 30.3, пункт 3b: расчёт координат сцены лагеря для 1280×720 и схема компоновки.

Масштабы осей разные: SX = 1280/960 = 1.3333, SY = 720/640 = 1.125. Пиксели НЕ растягиваются:
здесь координаты пересчитываются, а сцена на схеме вставлена 1:1 (сдвиг), как в текущем кадре.
Схема — не финальный рендер: финальная сцена 1280×720 строится отдельным TS/Python-проходом после
решения автора по кадру.

Запуск из корня репозитория: /tmp/venv_arena/bin/python reports/step30.3/camp/layout_1280/layout_mock.py
Пишет layout_1280_mock.png и печатает координаты.
"""
import math
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import hud_text as HT  # noqa: E402
from scene_ai2 import render_menu_scene  # noqa: E402

FW, FH = 1280, 720
SW, SH = 960, 640
SX, SY = FW / SW, FH / SH  # 1.3333 и 1.125 — разные, пиксели не растягиваются

# якорь и круг костра (старые 480,438 и rx96 ry48 → пересчёт по осям)
ANCHOR = (round(480 * SX), round(438 * SY))          # (640, 493)
CLEARING = (round(96 * SX), round(48 * SY))          # (128, 54)

# кольцо героев вокруг костра: 4 угла эллипса, огонь в центре группы
RING_RX, RING_RY = 300, 140
RING_ANGLES = (225, 315, 45, 135)                     # верх-лево, верх-право, низ-право, низ-лево (y вниз)
HERO_BOX = 88                                        # как в camp.py (44 × HERO_SCALE 2)

# отступы: ноги героев не ниже этой линии (ряд кнопок с y=640)
FEET_MAX_Y = 620


def hero_feet():
    out = []
    for deg in RING_ANGLES:
        a = math.radians(deg)
        x = ANCHOR[0] + RING_RX * math.cos(a)
        y = ANCHOR[1] + RING_RY * math.sin(a)
        out.append((round(x), round(y)))
    # порядок классов слева направо, при равном x — сверху вниз
    out.sort(key=lambda p: (p[0], p[1]))
    return out


def main():
    feet = hero_feet()
    print(f"масштаб: SX={SX:.4f} SY={SY:.4f}")
    print(f"якорь костра (480,438) → {ANCHOR}")
    print(f"круг у костра rx96 ry48 → rx{CLEARING[0]} ry{CLEARING[1]}")
    print(f"кольцо героев: rx{RING_RX} ry{RING_RY}, углы {RING_ANGLES}")
    for i, (x, y) in enumerate(feet):
        box = (x - HERO_BOX // 2, y - HERO_BOX, HERO_BOX, HERO_BOX)
        print(f"герой {i}: ноги ({x},{y}), рамка {box}, ноги ≤ {FEET_MAX_Y}: {y <= FEET_MAX_Y}")
    # слоты дуги (в v1 — u ∈ {-0.88,-0.36,0.36,0.88}): пересчёт
    slots = []
    for u in (-0.88, -0.36, 0.36, 0.88):
        slots.append((round(FW / 2 + 280 * SX * u), round(340 * SY - 48 * SY * (1 - u * u))))
    print("слоты дуги v1 → 1280×720:", slots)
    print("полоса тихой зоны героев (v1 rise 64, fall 12) → rise", round(64 * SY), "fall", round(12 * SY))

    pygame.init()
    pygame.display.set_mode((FW, FH))
    scene = render_menu_scene()
    surf_scene = pygame.image.frombuffer(bytes(scene), (SW, SH), "RGBA")
    frame = pygame.Surface((FW, FH))
    frame.fill(_rgb("P00"))
    off = (round(ANCHOR[0] - 480), round(ANCHOR[1] - 438))  # сцена 1:1 со сдвигом, чтобы костёр совпал с якорем
    frame.blit(surf_scene, off)
    # маркеры: якорь, круг, кольцо, герои, кнопки
    pygame.draw.ellipse(frame, _rgb("P04"), pygame.Rect(ANCHOR[0] - CLEARING[0], ANCHOR[1] - CLEARING[1], 2 * CLEARING[0], 2 * CLEARING[1]), 1)
    ring = pygame.Rect(ANCHOR[0] - RING_RX, ANCHOR[1] - RING_RY, 2 * RING_RX, 2 * RING_RY)
    pygame.draw.ellipse(frame, _rgb("P05"), ring, 1)
    pygame.draw.line(frame, _rgb("P08"), (ANCHOR[0] - 8, ANCHOR[1]), (ANCHOR[0] + 8, ANCHOR[1]), 1)
    pygame.draw.line(frame, _rgb("P08"), (ANCHOR[0], ANCHOR[1] - 8), (ANCHOR[0], ANCHOR[1] + 8), 1)
    face = HT.Face(2)
    for i, (x, y) in enumerate(feet):
        rect = pygame.Rect(x - HERO_BOX // 2, y - HERO_BOX, HERO_BOX, HERO_BOX)
        pygame.draw.rect(frame, _rgb("P09"), rect, 1)
        frame.blit(face.render(str(i + 1), True, HT.HEAD), (rect.x + 4, rect.y + 4))
    for label, rect in (("ДЕРЕВО", pygame.Rect(FW // 2 - 250, 640, 240, 44)),
                        ("УРОВЕНЬ", pygame.Rect(FW // 2 + 10, 640, 240, 44)),
                        ("НАЗАД", pygame.Rect(24, 640, 160, 44))):
        pygame.draw.rect(frame, _rgb("P02"), rect, border_radius=6)
        pygame.draw.rect(frame, _rgb("P04"), rect, 1, border_radius=6)
        frame.blit(face.render(label, True, HT.TEXT), (rect.x + 8, rect.y + 14))
    # подпись схемы
    frame.blit(HT.Face(1).render("СХЕМА КОМПОНОВКИ 1280x720: сцена 1:1 со сдвигом, не финальный рендер", True, HT.DIM), (24, 16))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layout_1280_mock.png")
    pygame.image.save(frame, out)
    print("сохранено:", out, "сдвиг сцены:", off)


def _rgb(code):
    h = HT.PALETTE[code]
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


if __name__ == "__main__":
    main()
