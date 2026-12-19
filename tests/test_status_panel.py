"""
Полный перебор строк правой панели HUD (уровень, статус волны, счёт, монеты).

Проверяется каждое сочетание состояний на нескольких масштабах шрифта:
  - строка не шире PANEL_INNER_W и не выше PANEL_ROW_H;
  - строка целиком внутри правой панели;
  - ни одна пара строк не пересекается (в том числе со счётом и монетами).

Запуск: python tests/test_status_panel.py   (код выхода 0 — всё прошло)
Необязательно: ARENA_TEST_FONT=/путь/к/шрифту.ttf — дополнительно прогнать с этим шрифтом
(например, Arial или Arimo: метрики ближе к Windows, чем у шрифта по умолчанию).
"""
import itertools
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import pygame  # noqa: E402

import hud as H  # noqa: E402
import levels as L  # noqa: E402

SCALES = (1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5)
# (номер волны, всего волн): обычные, двузначные, финальная среди многих волн
WAVE_CASES = [(1, 4), (3, 4), (9, 10), (10, 10), (10, 11), (12, 13)]
# None — финальная волна дальше не ждёт таймера; числа — таймер, в т.ч. 0 и двузначные
NEXT_CASES = (None, 0.0, 0.3, 2.0, 9.5, 19.7, 35.0)
SCORE_COINS = ((0, 0), (12345, 9999), (99999, 99999))
ROW_COLORS = ((255, 215, 110), (255, 150, 110), (130, 245, 175), (255, 210, 80))


def make_font(size: int, bold: bool, font_path):
    if font_path:
        return pygame.font.Font(font_path, size)
    return pygame.font.SysFont("arial", size, bold=bold)


def make_hud(scale: float, font_path=None) -> H.HUD:
    """HUD с фонтами, умноженными на масштаб (как на машине с крупным шрифтом)."""
    hud = H.HUD(1280, 720)
    hud.font_xs = make_font(max(6, round(13 * scale)), True, font_path)
    hud.font_sm = make_font(max(6, round(16 * scale)), True, font_path)
    hud.font_tiny = make_font(max(6, round(11 * scale)), True, font_path)
    return hud


def check_rows(rows, panel_rect: pygame.Rect):
    """Возвращает список нарушений для набора строк (пусто — всё в порядке)."""
    problems = []
    rects = []
    for idx, (row_y, surf) in enumerate(rows):
        r = pygame.Rect(panel_rect.x + 12, row_y, surf.get_width(), surf.get_height())  # row_y — абсолютный y на экране
        rects.append((idx, r))
        if surf.get_width() > H.PANEL_INNER_W:
            problems.append(f"строка {idx} шире панели: {surf.get_width()}")
        if surf.get_height() > H.PANEL_ROW_H:
            problems.append(f"строка {idx} выше ячейки: {surf.get_height()}")
        if not panel_rect.contains(r):
            problems.append(f"строка {idx} вне панели: {r}")
    for (i, a), (j, b) in itertools.combinations(rects, 2):
        if a.colliderect(b):
            problems.append(f"наложение строк {i} и {j}")
    return problems


def run(font_path=None) -> int:
    levels = [ld.name for ld in L.LEVELS]
    longest = max(levels, key=len)
    panel_rect = pygame.Rect(1280 - 274, 14, 260, 104)
    total = 0
    failures = []
    for scale in SCALES:
        hud = make_hud(scale, font_path)
        for name in (longest, levels[0]):
            for wave_num, total_waves in WAVE_CASES:
                for next_in in NEXT_CASES:
                    for score, coins in SCORE_COINS:
                        total += 1
                        rows = hud.right_panel_rows(name, wave_num, total_waves, next_in, score, coins)
                        problems = check_rows(rows, panel_rect)
                        if problems:
                            failures.append((scale, name, wave_num, total_waves, next_in, score, coins, problems))
    label = font_path or "шрифт по умолчанию"
    print(f"[{label}] сочетаний: {total}, масштабов: {len(SCALES)}, ошибок: {len(failures)}")
    for f in failures[:8]:
        print("  ", f)
    return 1 if failures else 0


def main() -> int:
    code = run()
    extra = os.environ.get("ARENA_TEST_FONT")
    if extra:
        code |= run(extra)
    print("OK" if code == 0 else "FAIL")
    return code


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((1280, 720))
    sys.exit(main())
