"""Режимы экрана (шаг 29б, блок «полный экран»).

Три режима: окно, окно без рамки, полный экран. Мир и интерфейс рисуются в логическом 1280×720
(SCREEN_W × SCREEN_H); в режимах без окна SCALED масштабирует этот кадр на монитор с сохранением пропорций
(letterbox), поэтому мир, HUD и меню используют один коэффициент масштаба.

Чистая логика без состояния: порядок режимов, названия и наборы флагов pygame. Применяет их main.py.
"""
import pygame

MODE_WINDOW = 0      # окно 1:1, рамка ОС
MODE_BORDERLESS = 1  # окно без рамки (NOFRAME) с масштабом SCALED
MODE_FULLSCREEN = 2  # полный экран (FULLSCREEN|SCALED; без SCALED — обычный FULLSCREEN)

MODE_ORDER = (MODE_WINDOW, MODE_BORDERLESS, MODE_FULLSCREEN)
MODE_NAMES = {MODE_WINDOW: "Окно", MODE_BORDERLESS: "Без рамки", MODE_FULLSCREEN: "Полный экран"}


def valid_mode(value: object) -> bool:
    """Целое из {0, 1, 2}; bool и прочий мусор — нет."""
    return isinstance(value, int) and not isinstance(value, bool) and value in MODE_ORDER


def next_mode(mode: int) -> int:
    """Следующий режим по кругу: окно → без рамки → полный экран → окно. Неизвестный — окно."""
    if not valid_mode(mode):
        return MODE_WINDOW
    return MODE_ORDER[(MODE_ORDER.index(mode) + 1) % len(MODE_ORDER)]


def flag_candidates(mode: int) -> list:
    """Варианты флагов для pygame.display.set_mode по убыванию предпочтения.

    Если первый вариант не применился (нет SCALED или полноэкранного режима на машине), пробуем следующий.
    Пустой список не возвращается: окно всегда имеет вариант 0.
    """
    if mode == MODE_BORDERLESS:
        return [pygame.NOFRAME | pygame.SCALED, pygame.NOFRAME]
    if mode == MODE_FULLSCREEN:
        return [pygame.FULLSCREEN | pygame.SCALED, pygame.FULLSCREEN]
    return [0]
