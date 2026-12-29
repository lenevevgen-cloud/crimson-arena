"""Лист оружия (ход 30, задача 3): один 16:9 PNG со всеми 10 видами.

Запуск из корня репозитория:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step30.4/render_weapons_sheet.py

Что делает:
- Спрайты — точные кропы авторского листа reports/step30.4/weapons_sheet.png (d676dfe), без пересэмплирования:
  большой (шаг пикселя 6 px, карточка кодекса), малый (2 px, список), мелкий (1 px, слот HUD),
  силуэт (6 px, «закрыто»). Один и тот же нативный рисунок — масштаб един для всех стволов.
- Характеристики — из weapons.WEAPONS (текущие данные игры), ничего не переписано вручную.
- Вывод: reports/step30.4/weapons_codex_sheet.png (авторский weapons_sheet.png не перезаписывается).
- Шрифт — hud_text (роли sm/md/lg/xs), палитра HUD.
"""
from __future__ import annotations

import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pygame  # noqa: E402
from PIL import Image  # noqa: E402

import hud_text as HT  # noqa: E402
from weapons import WEAPONS, WEAPON_ORDER  # noqa: E402

SRC = os.path.join(ROOT, "reports", "step30.4", "weapons_sheet.png")
OUT = os.path.join(ROOT, "reports", "step30.4", "weapons_codex_sheet.png")

W, H = 2560, 1440                      # 16:9
BG = (20, 16, 24)                      # фон авторского листа
CELL_BG = (30, 26, 38)
CELL_EDGE = (62, 58, 76)
COLS, ROWS = 2, 5
HEADER_H = 150
PAD = 16
GAP = 20

# колонки авторского листа (x-диапазоны), общие для всех строк
SPRITE_COLS = [(30, 191), (214, 267), (289, 315), (342, 503)]
CAPTIONS = ["кодекс", "список", "HUD", "закрыто"]
SPRITE_GAP = 12


def author_crops() -> list[list[pygame.Surface]]:
    """Кропы 10 строк × 4 версии: bbox переднего плана внутри ячейки сетки, без пересэмплирования."""
    a = np.array(Image.open(SRC).convert("RGB")).astype(int)
    bg = np.array([20, 16, 24])
    fg = np.abs(a - bg).sum(2) > 30
    rows_any = fg.any(1)
    bands, start = [], None
    for y, v in enumerate(rows_any):
        if v and start is None:
            start = y
        if not v and start is not None:
            bands.append((start, y - 1))
            start = None
    if start is not None:
        bands.append((start, len(rows_any) - 1))
    assert len(bands) == len(WEAPON_ORDER), f"строк в листе {len(bands)}, оружия {len(WEAPON_ORDER)}"
    out: list[list[pygame.Surface]] = []
    for y0, y1 in bands:
        row: list[pygame.Surface] = []
        for x0, x1 in SPRITE_COLS:
            sub = fg[y0:y1 + 1, x0:x1 + 1]
            ys, xs = np.where(sub)
            assert len(xs), "пустая ячейка листа"
            cx0, cx1 = x0 + xs.min(), x0 + xs.max()
            cy0, cy1 = y0 + ys.min(), y0 + ys.max()
            crop = a[cy0:cy1 + 1, cx0:cx1 + 1].astype("uint8")
            surf = pygame.image.frombuffer(crop.tobytes(), (crop.shape[1], crop.shape[0]), "RGB").copy()
            row.append(surf)
        out.append(row)
    return out


def stat_lines(wid: str) -> list[str]:
    s = WEAPONS[wid]
    rate = 1.0 / s.fire_interval
    lines = []
    if s.pellets > 1:
        lines.append(f"Урон: {s.damage:g} × {s.pellets} дробин · темп {rate:.2f}/с (интервал {s.fire_interval:.3f} с)")
    else:
        lines.append(f"Урон: {s.damage:g} · темп {rate:.2f}/с (интервал {s.fire_interval:.3f} с)")
    spread_deg = math.degrees(s.spread)
    spread_txt = f"разброс {spread_deg:.1f} град"
    if s.spread_max > 0:
        spread_txt += f", до {math.degrees(s.spread_max):.1f} град при разгоне {s.spinup_time:g} с"
    lines.append(spread_txt)
    lines.append(f"отдача {s.recoil:g} · толчок {s.knockback:g}")
    if s.infinite_ammo:
        lines.append("Патроны: бесконечно")
    else:
        lines.append(f"Патроны: старт {s.start_ammo} · макс {s.max_ammo} · ящик +{s.ammo_pickup} · {s.ammo_per_shot} на выстрел")
    feats = []
    if s.pierce > 1:
        feats.append(f"пробивает до {s.pierce} целей")
    if s.explosion_radius > 0:
        feats.append(f"взрыв R {s.explosion_radius:g} px")
    if s.homing > 0:
        feats.append(f"наведение {s.homing:g} рад/с")
    if s.ricochets > 0:
        feats.append(f"рикошетов {s.ricochets}")
    if s.slow_factor > 0:
        feats.append(f"замедление {s.slow_factor * 100:.0f} % на {s.slow_duration:g} с")
    if s.puddle:
        feats.append("кислотная лужа")
    lines.append("Особенности: " + (" · ".join(feats) if feats else "—"))
    return lines


def draw_outline(surf: pygame.Surface, rect: pygame.Rect, color, width: int = 2, radius: int = 8) -> None:
    pygame.draw.rect(surf, color, rect, width, border_radius=radius)


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1, 1))
    sheet = pygame.Surface((W, H))
    sheet.fill(BG)

    # --- шапка ---
    title = HT.render("ОРУЖИЕ — 10 видов", "lg", HT.HEAD)
    sheet.blit(title, (PAD * 2, 24))
    sub = (
        "Спрайты — авторский лист (кропы без пересэмплирования): кодекс, список, слот HUD, силуэт «закрыто». "
        "Характеристики — из weapons.py."
    )
    sheet.blit(HT.render(sub, "sm", HT.DIM), (PAD * 2, 24 + HT.line_height("lg") + 10))
    # эталон масштаба: герой 68 px в логическом масштабе ×1 (как игровые иконки)
    hero_rect = pygame.Rect(W - 68 - 60, 30, 68, 68)
    pygame.draw.rect(sheet, (60, 58, 76), hero_rect, 2)
    sheet.blit(HT.render("герой 68 px", "xs", HT.DIM), (hero_rect.x - 130, hero_rect.y + 24))
    sheet.blit(HT.render("масштаб ×1 (логический)", "xs", HT.DIM), (hero_rect.x - 250, hero_rect.bottom + 8))

    crops = author_crops()
    cell_w = (W - PAD * 2 - GAP * (COLS - 1)) // COLS
    cell_h = (H - HEADER_H - PAD - GAP * (ROWS - 1)) // ROWS

    for i, wid in enumerate(WEAPON_ORDER):
        col_i, row_i = i % COLS, i // COLS
        x = PAD + col_i * (cell_w + GAP)
        y = HEADER_H + row_i * (cell_h + GAP)
        cell = pygame.Rect(x, y, cell_w, cell_h)
        pygame.draw.rect(sheet, CELL_BG, cell, border_radius=8)
        draw_outline(sheet, cell, CELL_EDGE, 2, 8)

        spec = WEAPONS[wid]
        sheet.blit(HT.render(f"{spec.slot}  {spec.name.upper()}", "md", HT.HEAD), (x + PAD, y + 12))
        sheet.blit(HT.render(f"id: {wid} · слот {spec.slot}", "xs", HT.DIM), (x + PAD, y + 12 + HT.line_height("md") + 4))

        # спрайты: четыре версии, нижняя линия — общая
        sprite_top = y + 62
        band_h = max(s.get_height() for s in crops[i])
        sx = x + PAD
        for ci, surf in enumerate(crops[i]):
            cap = HT.render(CAPTIONS[ci], "xs", HT.DIM)
            slot_w = max(surf.get_width(), cap.get_width()) + 8   # слот по самому широкому из спрайта и подписи
            sy = sprite_top + (band_h - surf.get_height())
            sheet.blit(surf, (sx + (slot_w - surf.get_width()) // 2, sy))
            sheet.blit(cap, (sx + (slot_w - cap.get_width()) // 2, sprite_top + band_h + 8))
            sx += slot_w + SPRITE_GAP
        # разделитель спрайтов и текста
        text_x = x + 530
        pygame.draw.line(sheet, CELL_EDGE, (text_x - 20, y + 20), (text_x - 20, y + cell_h - 20), 1)

        ty = y + 16
        for line in stat_lines(wid):
            color = HT.TEXT if not line.startswith(("Особенности",)) else HT.ACCENT_LT
            surf_line = HT.fit(line, "sm", color, cell_w - (text_x - x) - PAD)
            sheet.blit(surf_line, (text_x, ty))
            ty += HT.line_height("sm") + 10

    pygame.image.save(sheet, OUT)
    print(f"saved {OUT} {sheet.get_size()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
