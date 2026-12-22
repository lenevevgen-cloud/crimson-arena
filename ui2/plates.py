"""Шаг 30.3, UI-пакет: группа 02 — схема 9-slice и витрина компонентов (порт artifacts.ts)."""

from __future__ import annotations

from . import engine as E
from .draws import T
from .engine import BASE, Buffer, fill_rect, set_pixel
from .ui import (
    C,
    NINE_SLICE,
    draw9slice,
    draw_button,
    draw_coin_counter,
    draw_plate,
    draw_progress_bar,
    draw_slot_frame,
    draw_text_panel,
    draw_title_plate,
)


def draw_nine_slice_spec(buf: Buffer) -> None:
    fill_rect(buf, 0, 0, buf.width, buf.height, BASE["ASHFLOOR"])
    T(buf, "9-SLICE · ЯВНЫЕ РАЗМЕРЫ ГРАНЕЙ", 20, 16, 3, C.text_hi)

    x, y, w, h = 20, 62, 300, 210
    draw9slice(buf, x, y, w, h, {})
    c = NINE_SLICE["corner"]

    def box(bx, by, bw, bh, col):
        for i in range(bw):
            set_pixel(buf, bx + i, by, col)
            set_pixel(buf, bx + i, by + bh - 1, col)
        for j in range(bh):
            set_pixel(buf, bx, by + j, col)
            set_pixel(buf, bx + bw - 1, by + j, col)

    box(x, y, c, c, C.cyan)
    box(x + w - c, y, c, c, C.cyan)
    box(x, y + h - c, c, c, C.cyan)
    box(x + w - c, y + h - c, c, c, C.cyan)
    box(x + c, y, w - 2 * c, c, C.ember)
    box(x + c, y + h - c, w - 2 * c, c, C.ember)
    box(x, y + c, c, h - 2 * c, C.ember)
    box(x + w - c, y + c, c, h - 2 * c, C.ember)
    box(x + c, y + c, w - 2 * c, h - 2 * c, C.gold)
    T(buf, "УГОЛ 8×8", x + 12, y + 24, 1, C.cyan)
    T(buf, "ГРАНЬ 8", x + w // 2 - 26, y + 3, 1, C.ember_light)
    T(buf, "ЦЕНТР — ЗАЛИВКА", x + w // 2 - 52, y + h // 2, 1, C.gold_light)

    rows = [
        ("УГОЛ", "8 × 8 px · не растягивается"),
        ("ГРАНЬ ВЕРХ / НИЗ", "8 px высота"),
        ("ГРАНЬ ЛЕВО / ПРАВО", "8 px ширина"),
        ("КРОМКА", "1 px · тон «edge»"),
        ("ВНУТР. СТУПЕНЬ", "1 px · сверху/слева «hi»"),
        ("ТЕНЬ СНИЗУ/СПРАВА", "1 px · тон «lo»"),
        ("СРЕЗ УГЛА", "3 px по диагонали"),
        ("ЗАКЛЁПКА", "3 × 3 px · отступ 4"),
        ("ШАГ ЗАКЛЁПОК", "22 px"),
        ("РАМКА СЛОТА", "6 px от края"),
        ("МИНИМУМ ПЛАШКИ", "16 × 16 px"),
        ("ЦЕНТР", "заливка тоном «face»"),
    ]
    for i, (k, v) in enumerate(rows):
        ry = 62 + i * 24
        T(buf, k, 350, ry, 1, C.cyan)
        T(buf, v, 520, ry, 1, C.text)
        kx = 350
        while kx < 340 + 560:
            set_pixel(buf, kx, ry + 12, C.sunk)
            kx += 4
    T(buf, "УГЛЫ ЗЕРКАЛЯТСЯ: TL → TR → BL → BR", 350, 62 + len(rows) * 24 + 8, 1, C.ash)
    T(buf, "МАСКА УГЛА — 8×8 ИНДЕКСОВ ТОНА, КАК У ГЛИФА", 350, 62 + len(rows) * 24 + 24, 1, C.ash)


def draw_plate_kit(buf: Buffer) -> None:
    fill_rect(buf, 0, 0, buf.width, buf.height, BASE["ASHFLOOR"])

    # ЛЕВАЯ КОЛОНКА
    draw_title_plate(buf, 20, 20, 436, 62, "ПЛАШКА ЗАГОЛОВКА", scale=2,
                     sub="АКЦЕНТНАЯ ПЛАНКА · ЗАКЛЁПКИ · ШОВ")
    draw_text_panel(buf, 20, 96, 436, 190, "ПАНЕЛЬ ТЕКСТА", [
        {"text": "Светлый текст на тёмной стали.", "color": C.text},
        {"text": "Вторичный уровень — зала.", "color": C.ash},
        {"text": "ИНФОРМАЦИОННЫЙ КОНТУР", "color": C.cyan},
        {"text": "ТЁПЛЫЙ АКЦЕНТ · ВАЖНОЕ", "color": C.ember},
        {"text": "ЗОЛОТО · ТОЛЬКО ИНТЕРФЕЙС", "color": C.gold},
        {"text": "МЕЛКИЙ СЛУЖЕБНЫЙ ТЕКСТ", "color": C.lo, "scale": 1},
    ])

    T(buf, "ПОЛОСЫ ПРОГРЕССА", 20, 300, 1, C.ash)
    draw_progress_bar(buf, 20, 316, 436, 24, 0.72, "hp", "ПРОЧНОСТЬ 72 / 100")
    draw_progress_bar(buf, 20, 350, 436, 24, 0.45, "xp", "ОПЫТ 45 / 100")
    draw_progress_bar(buf, 20, 384, 436, 24, 0.9, "gold", "К ЭЛИТНОМУ ТАРИФУ 90%")
    T(buf, "СЧЁТЧИК МОНЕТ", 20, 424, 1, C.ash)
    draw_coin_counter(buf, 20, 440, 436, 64, "12 480", "МОНЕТЫ · ЗОЛОТО P10")
    draw_coin_counter(buf, 20, 514, 210, 34, "240", "ПРЕМИУМ")
    draw_plate(buf, 240, 514, 216, 34, rivets=True)
    T(buf, "ПЛАШКА БЕЗ ПОДПИСИ", 254, 526, 1, C.ash)

    # ПРАВАЯ КОЛОНКА
    T(buf, "РАМКА СЛОТА · 4 СОСТОЯНИЯ", 490, 20, 1, C.ash)
    slots = [("available", "ДОСТУПЕН"), ("owned", "КУПЛЕН"), ("locked", "ЗАКРЫТ"), ("empty", "ПУСТ")]
    icons = ["blade", "shield", "lock", "flask"]
    for i, (state, label) in enumerate(slots):
        x = 490 + i * 112
        draw_slot_frame(buf, x, 38, 88, state, icons[i], label)
        if state == "owned":
            col = C.gold_light
        elif state == "available":
            col = C.cyan
        else:
            col = C.ash
        T(buf, label, x, 132, 1, col)
    T(buf, "КНОПКА · 4 СОСТОЯНИЯ", 490, 160, 1, C.ash)
    draw_button(buf, 490, 178, 214, 48, "ОБЫЧНАЯ", "normal", 2)
    draw_button(buf, 722, 178, 214, 48, "ОСНОВНАЯ", "primary", 2)
    draw_button(buf, 490, 236, 214, 48, "НАЖАТАЯ", "pressed", 2)
    draw_button(buf, 722, 236, 214, 48, "НЕАКТИВНАЯ", "disabled", 2)
    T(buf, "СВОДКА МАТЕРИАЛА", 490, 302, 1, C.ash)
    draw_text_panel(buf, 490, 318, 446, 230, "МАТЕРИАЛ ПЛАШКИ", [
        {"text": "ТЁМНАЯ СТАЛЬ · ОБЛОМОК КОРПУСА", "color": C.text_hi},
        {"text": "лицо   M08 = mix(P02,P05,0.18)", "color": C.ash, "scale": 1},
        {"text": "кромка P04 = #4b5876", "color": C.ash, "scale": 1},
        {"text": "тень   M12 = mix(P05,P01,0.45)", "color": C.ash, "scale": 1},
        {"text": "подсв. M10 = mix(P03,P07,0.42)", "color": C.ash, "scale": 1},
        {"text": "АКЦЕНТ P08 #e2653f — активное", "color": C.ember, "scale": 1},
        {"text": "КОНТУР P09 #9fd8f0 — информ.", "color": C.cyan, "scale": 1},
        {"text": "ЗОЛОТО P10 #d4a437 — ТОЛЬКО UI", "color": C.gold, "scale": 1},
        {"text": "ПЕРЕХОДЫ — СТУПЕНИ + БАЙЕР 4×4", "color": C.text, "scale": 1},
        {"text": "СГЛАЖИВАНИЕ ОТКЛЮЧЕНО", "color": C.text, "scale": 1},
    ])
