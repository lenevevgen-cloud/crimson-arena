"""Режимы экрана (шаг 29б; W1.1 — целочисленный вывод).

Три режима: окно 1:1 (1280×720), без рамки и полный экран — оба на весь монитор. Мир и интерфейс рисуются
в логическом 1280×720. Кадр выводится на монитор с сохранением пропорций: масштаб s = min(W/1280, H/720),
размер вывода (tw, th) = round(1280·s) × round(720·s), кадр по центру, поля только по одной оси. Масштабирование
равномерное (pygame.transform.smoothscale, линейная фильтрация) — без неравных пикселей у пиксельного шрифта.
Решение автора W1.1 — вариант B (см. reports/step30.3/w1/REPORT.md). Мышь переводится в логические координаты
тем же преобразованием (map_point, map_event).

Чистая логика без состояния, кроме текущей раскладки (set_layout): порядок режимов, названия, флаги pygame,
раскладка и пересчёт координат. Применяет их main.py.
"""
from typing import Optional, Tuple

import pygame

MODE_WINDOW = 0      # окно 1:1, рамка ОС, 1280×720
MODE_BORDERLESS = 1  # без рамки на весь монитор, целый масштаб
MODE_FULLSCREEN = 2  # полный экран на весь монитор, целый масштаб (по умолчанию с шага W1.1)

LOGICAL_W = 1280
LOGICAL_H = 720

MODE_ORDER = (MODE_WINDOW, MODE_BORDERLESS, MODE_FULLSCREEN)
MODE_NAMES = {MODE_WINDOW: "Окно", MODE_BORDERLESS: "Без рамки", MODE_FULLSCREEN: "Полный экран"}

# текущая раскладка вывода: (tw, th, ox, oy) или None в окне 1:1
_LAYOUT: Optional[Tuple[int, int, int, int]] = None


def valid_mode(value: object) -> bool:
    """Целое из {0, 1, 2}; bool и прочий мусор — нет."""
    return isinstance(value, int) and not isinstance(value, bool) and value in MODE_ORDER


def next_mode(mode: int) -> int:
    """Следующий режим по кругу: окно → без рамки → полный экран → окно. Неизвестный — окно."""
    if not valid_mode(mode):
        return MODE_WINDOW
    return MODE_ORDER[(MODE_ORDER.index(mode) + 1) % len(MODE_ORDER)]


def flag_candidates(mode: int) -> list:
    """Флаги pygame.display.set_mode по предпочтению. Без SCALED: вывод делает сам модуль (целый k)."""
    if mode == MODE_BORDERLESS:
        return [pygame.NOFRAME]
    if mode == MODE_FULLSCREEN:
        return [pygame.FULLSCREEN]
    return [0]


def desktop_size() -> Tuple[int, int]:
    """Размер монитора; если pygame не сообщил — логический 1280×720 (без масштаба)."""
    try:
        w, h = pygame.display.get_desktop_sizes()[0]
        if w >= LOGICAL_W and h >= LOGICAL_H:
            return int(w), int(h)
    except (pygame.error, AttributeError, IndexError):
        pass
    return LOGICAL_W, LOGICAL_H


def fit_layout(win_w: int, win_h: int, lw: int = LOGICAL_W, lh: int = LOGICAL_H) -> Tuple[int, int, int, int]:
    """Раскладка вывода: (tw, th, ox, oy) — размер кадра на мониторе с сохранением пропорций и смещение по центру.
    s = min(W/lw, H/lh); поля появляются только по одной оси (на 16:9 — нет)."""
    s = min(win_w / lw, win_h / lh)
    tw = min(win_w, int(lw * s + 0.5))
    th = min(win_h, int(lh * s + 0.5))
    return tw, th, (win_w - tw) // 2, (win_h - th) // 2


def set_layout(layout: Optional[Tuple[int, int, int, int]]) -> None:
    global _LAYOUT
    _LAYOUT = layout


def present_to(display: pygame.Surface, logical: pygame.Surface, layout: Optional[Tuple[int, int, int, int]]) -> None:
    """Вывод логического кадра 1280×720 на дисплей — один путь для игры и окна загрузки (зам. 1).

    Без раскладки (окно 1:1) логический кадр и есть дисплей — только flip. С раскладкой (полный экран,
    без рамки) кадр масштабируется линейно с сохранением пропорций и кладётся по центру; без этого копирования
    дисплей остаётся чёрным (окно загрузки на полном экране — так и было до исправления).
    """
    if layout is not None:
        tw, th, ox, oy = layout
        display.fill((0, 0, 0))
        frame = logical if (tw, th) == (LOGICAL_W, LOGICAL_H) else pygame.transform.smoothscale(logical, (tw, th))
        display.blit(frame, (ox, oy))
    pygame.display.flip()


def get_layout() -> Optional[Tuple[int, int, int, int]]:
    return _LAYOUT


def map_point(x: int, y: int) -> Tuple[int, int]:
    """Координаты окна → логические 1280×720 (с зажимом в пределах кадра)."""
    if _LAYOUT is None:
        return int(x), int(y)
    tw, th, ox, oy = _LAYOUT
    lx = (int(x) - ox) * LOGICAL_W // tw
    ly = (int(y) - oy) * LOGICAL_H // th
    return max(0, min(LOGICAL_W - 1, lx)), max(0, min(LOGICAL_H - 1, ly))


def mouse_pos() -> Tuple[int, int]:
    """Позиция курсора в логических координатах (замена pygame.mouse.get_pos в игре)."""
    return map_point(*pygame.mouse.get_pos())


_MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)


def map_event(ev: pygame.event.Event) -> pygame.event.Event:
    """Событие мыши с координатами окна → с логическими координатами; прочие события — без изменений."""
    if _LAYOUT is None or ev.type not in _MOUSE_EVENTS or "pos" not in ev.dict:
        return ev
    d = dict(ev.dict)
    d["pos"] = map_point(*ev.pos)
    return pygame.event.Event(ev.type, d)
