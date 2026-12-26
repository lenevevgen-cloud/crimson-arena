"""Единая система шрифтов (шаг 29б, блок «шрифты»).

Роли и размеры живут здесь, а не в каждом экране. Все шрифты интерфейса создаются через make_font(роль);
прямой pygame.font.SysFont вне этого модуля запрещён тестом tests/test_typography.py.

Размеры совпадают с прежними значениями HUD и частиц: вид экранов не меняется.
Меню и экран смерти не трогались (типографика там признана хорошей), подсказка на итогах — роль HINT.
"""
import pygame

FACE = "arial"  # семейство; на машинах без arial pygame подставит системный шрифт по умолчанию

# роль → размер в пикселях логического кадра (1280×720), жирный
ROLE_SIZES = {
    "tiny": 11,  # запасной для правой панели HUD
    "xs": 13,    # подписи, метки карточек
    "sm": 16,    # имена, строки списков, частицы
    "md": 24,    # заголовки кнопок и панелей
    "lg": 46,    # крупные заголовки
    "xl": 58,    # титулы экранов
}

# подсказка на итогах забега (шаг 29б): главный обучающий крючок — была xs (13), стала md (24).
# Самая длинная строка (100% урона + «открыть в Кодексе») — 833 px при 1232 доступных (тест test_typography).
HINT_ROLE = "md"


def make_font(role: str) -> pygame.font.Font:
    """Шрифт роли (жирный). Неизвестная роль — ошибка, чтобы опечатка не давала тихий дефолт."""
    if role not in ROLE_SIZES:
        raise KeyError(f"неизвестная роль шрифта: {role!r}")
    return pygame.font.SysFont(FACE, ROLE_SIZES[role], bold=True)


# N3 (живой прогон, зам. 6): стрелки ←→↑↓ в системном шрифте рисуются квадратами (в шрифте нет глифов).
# Маски стрелок уже есть в ui2 (ui2/data/glyphs.json, 5×9). render_text рисует стрелку маской ui2 того же тона,
# целым масштабом от высоты шрифта (1 для подписей ≤16 px, 2 для 24 px); остальной текст — font.render как раньше.
import re as _re

from ui2 import glyphs as _UG  # noqa: E402

ARROW_CHARS = "←→↑↓"
_ARROW_SPLIT = _re.compile("([←→↑↓])")


def arrow_scale(font: pygame.font.Font) -> int:
    return max(1, font.get_ascent() // 9)


def _arrow_surface(ch: str, font: pygame.font.Font, color) -> pygame.Surface:
    s = arrow_scale(font)
    mask = _UG.get_glyph(ch).mask
    surf = pygame.Surface((5 * s, 9 * s), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    rgba = (int(color[0]), int(color[1]), int(color[2]), 255)
    for y, row in enumerate(mask):
        for x, c in enumerate(row):
            if c == "#":
                surf.fill(rgba, pygame.Rect(x * s, y * s, s, s))
    return surf


def render_text(font: pygame.font.Font, text: str, color) -> pygame.Surface:
    """font.render с поддержкой стрелок ←→↑↓ (маска ui2). Без стрелок — тот же результат, что font.render(text, True, color)."""
    if not any(c in text for c in ARROW_CHARS):
        return font.render(text, True, color)
    pieces = []
    for part in _ARROW_SPLIT.split(text):
        if not part:
            continue
        if part in ARROW_CHARS:
            pieces.append(_arrow_surface(part, font, color))
        else:
            pieces.append(font.render(part, True, color))
    h = max(p.get_height() for p in pieces)
    out = pygame.Surface((sum(p.get_width() for p in pieces), h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    x = 0
    for p in pieces:
        out.blit(p, (x, (h - p.get_height()) // 2))
        x += p.get_width()
    return out
