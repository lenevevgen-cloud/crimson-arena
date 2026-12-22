"""Эталонный шрифт для проверок ширины текста в тестах (шаг 30.3, воспроизводимость прогона).

Почему нужен: игра рисует HUD через pygame.font.SysFont("arial", …). На машине с Arial это Arial,
без Arial — встроенный freesansbold pygame. Ширины строк отличаются на десятки процентов, поэтому
тест, который меряет «системным» шрифтом, даёт разный результат на разных машинах (см. REPORT 4е).

Тесты меряют явно загруженным шрифтом tests/fixtures/fonts/Arimo-Bold.ttf: Arimo метрически совместим
с Arial (Google Fonts, OFL-1.1, текст лицензии — Arimo-OFL.txt рядом). Результат одинаков на любой машине.
Игра по-прежнему рисует системным Arial, где он есть: эталон задаёт, как строки ведут себя при Arial.
"""
import os

import pygame

FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "fonts", "Arimo-Bold.ttf")


def arial_bold(size: int) -> pygame.font.Font:
    """Жирный шрифт эталона нужного кегля (та же роль, что SysFont('arial', size, bold=True))."""
    if not pygame.font.get_init():
        pygame.font.init()
    return pygame.font.Font(FONT_PATH, size)
