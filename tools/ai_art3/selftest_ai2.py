"""Самопроверка ai_art3-пайплайна на существующих спрайтах ai_art2 (ход 10).

1. Генераторы ai_art2 (ai_art2/ai_sprites.py) → кадры по состояниям.
2. Сверка состояний генератора с контрактом spec.STATES (несовпадения — в отчёт, не скрываются).
3. Экспорт в PNG-листы (строка = состояние, столбец = кадр, 52×52) — формат поставки автора.
4. Тот же check, что и для новой партии (acceptance.run_check).

Ожидаемый результат — честный: ai_art2 — утверждённый срез; палитра ai_art2 может не совпадать с ядром ui2
(это находка пайплайна, а не ошибка скрипта). Ничего в игру не подключается.
"""
import importlib.util
import json
import os
import sys
from typing import Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

import spec as SP  # noqa: E402
import acceptance as AC  # noqa: E402

GEN_FILE = os.path.join(ROOT, "ai_art2", "ai_sprites.py")
GENERATORS = {
    "flyer": "generate_flyer",
    "burrower": "generate_burrower",
    "shield": "generate_shieldbearer",
    "amplifier": "generate_amplifier",
    "collector": "generate_collector",
    "marksman": "generate_marksman",
}


def _load_gen():
    spec = importlib.util.spec_from_file_location("ai2_sprites_selftest", GEN_FILE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rect_frame(fill, contour=None, x=14, y=14, w=24, h=24, size=None, extra=None):
    """Синтетический кадр 52×52: прямоугольник тела (fill) с контуром 1 px (contour) и доп. пикселями."""
    size = size or SP.ORDINARY_CELL
    f = pygame.Surface((size, size), pygame.SRCALPHA)
    f.fill((0, 0, 0, 0))
    f.fill(fill, pygame.Rect(x, y, w, h))
    if contour:
        pygame.draw.rect(f, contour, pygame.Rect(x, y, w, h), 1)
    for px, col in (extra or []):
        f.set_at(px, col)
    return f


def controls(report_dir: str, floors) -> List[str]:
    """Контрольные кадры: годный и по одному нарушению на правило. Пайплайн обязан поймать каждое.

    Нет смысла доверять check на ai_art2 (там чужая палитра), пока не доказано, что он ловит нарушения.
    """
    allowed = AC.allowed_colors()
    fail_colors = {"P00": (0x14, 0x10, 0x18)}  # P00 — тон пола: контраст ~1:1, ожидаем FAIL
    rows: List[str] = []

    def line(name, expect, got, ok):
        rows.append(f"{'OK  ' if ok else 'MISS'} {name}: ожидалось {expect}, получено {got}")
        return ok

    good = [_rect_frame((0x4B, 0x58, 0x76), contour=SP.CONTOUR_RGB, x=14 + k, y=14) for k in range(4)]
    ok_all = True
    bad, semi, black = AC.check_palette(good[0], allowed)
    ok_all &= line("годный: палитра", "0 чужих цветов", len(bad), not bad and not semi and not black)
    ok_all &= line("годный: поле", ">=3 px", AC.check_margin(good[0]), AC.check_margin(good[0]) >= SP.MIN_MARGIN_PX)
    uniq = len(set(AC.walk_hashes(good)))
    ok_all &= line("годный: уникальные walk", ">=4", uniq, uniq >= SP.MIN_UNIQUE_WALK)
    c = min(AC.contrast_to_floors(good[0], floors).values())
    ok_all &= line("годный: контраст (информ.)", "число", round(c, 2), True)

    # нарушения палитры
    bad_black = _rect_frame((0x4B, 0x58, 0x76), extra=[((20, 20), (0, 0, 0, 255))])
    _, _, b = AC.check_palette(bad_black, allowed)
    ok_all &= line("#000000 в кадре", "black>=1", b, b >= 1)
    bad_p10 = _rect_frame((0x4B, 0x58, 0x76), extra=[((20, 20), (0xD4, 0xA4, 0x37, 255))])
    bp, _, _ = AC.check_palette(bad_p10, allowed)
    ok_all &= line("P10 (UI-золото) в арте", "чужой цвет", len(bp), len(bp) >= 1)
    bad_p08 = _rect_frame((0x4B, 0x58, 0x76), extra=[((20, 20), (0xE2, 0x65, 0x3F, 255))])
    bp8, _, _ = AC.check_palette(bad_p08, allowed)
    ok_all &= line("P08 (orange) в арте", "чужой цвет", len(bp8), len(bp8) >= 1)
    semi_px = _rect_frame((0x4B, 0x58, 0x76), extra=[((20, 20), (0x4B, 0x58, 0x76, 128))])
    _, sm, _ = AC.check_palette(semi_px, allowed)
    ok_all &= line("полупрозрачный пиксель", "semi>=1", sm, sm >= 1)

    # поле
    edge = _rect_frame((0x4B, 0x58, 0x76), x=1, y=14, w=24, h=24)
    ok_all &= line("силуэт у края (1 px)", "поле 1", AC.check_margin(edge), AC.check_margin(edge) == 1)

    # walk: 3 уникальных кадра из 4
    dup = [good[0], good[1], good[2], good[2]]
    u = len(set(AC.walk_hashes(dup)))
    ok_all &= line("walk: 3 уникальных из 4", "3", u, u == 3)

    # контраст: тело цветом пола
    flat = _rect_frame(fail_colors["P00"], contour=None)
    worst = min(AC.contrast_to_floors(flat, floors).values())
    ok_all &= line("тело цветом пола", "контраст < 2", round(worst, 2), worst < SP.MIN_CONTRAST_TO_FLOOR)

    rows.insert(0, ("ИТОГ: все контрольные сценарии пойманы" if ok_all else "ИТОГ: ЕСТЬ НЕПОЙМАННЫЕ НАРУШЕНИЯ")
                + " (пайплайн проверен на синтетике до доверия к отчёту по ai_art2)")
    os.makedirs(report_dir, exist_ok=True)
    with open(os.path.join(report_dir, "selftest_controls.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(rows) + "\n")
    return rows


def run(report_dir: str) -> int:
    """Экспорт генераторов ai_art2 в формат поставки (тело — лист, слои — полосы), сверка с контрактом, check."""
    os.makedirs(report_dir, exist_ok=True)
    sheets = os.path.join(report_dir, "sheets")
    os.makedirs(sheets, exist_ok=True)
    gen = _load_gen()
    mismatch: List[str] = []
    for role, fn in GENERATORS.items():
        states = getattr(gen, fn)(seed=1)
        body_want = SP.states_for(role)
        fx_want = SP.effects_for(role)
        want_all = {s: n for s, n in body_want} | {s: n for s, n, _ in fx_want}
        got_all = {k: len(v) for k, v in states.items()}
        if want_all != got_all:
            mismatch.append(f"{role}: контракт {want_all} ≠ генератор {got_all}")
        for s_, n_, size_ in fx_want:
            if s_ in states and states[s_][0].get_width() != size_:
                mismatch.append(f"{role}/{s_}: кадр {states[s_][0].get_width()} px ≠ {size_}")
        body_states = [(k, len(v)) for k, v in states.items() if k in dict(body_want)]
        cell = SP.cell_for(role)
        for k, v in states.items():
            if k in dict(body_want) and v[0].get_width() != cell:
                mismatch.append(f"{role}/{k}: кадр тела {v[0].get_width()} px ≠ {cell}")
        sheet = pygame.Surface((cell * max(n for _, n in body_states), cell * len(body_states)), pygame.SRCALPHA)
        for r, (state, n) in enumerate(body_states):
            for c, fr in enumerate(states[state]):
                sheet.blit(fr, (c * cell, r * cell))
        pygame.image.save(sheet, os.path.join(sheets, f"{role}.png"))
        for s_, n_, size_ in fx_want:
            if s_ not in states:
                continue
            strip = pygame.Surface((size_ * len(states[s_]), size_), pygame.SRCALPHA)
            for c, fr in enumerate(states[s_]):
                strip.blit(fr, (c * size_, 0))
            pygame.image.save(strip, os.path.join(sheets, f"{role}_fx_{s_}.png"))
    floors = AC.floor_tiles_by_theme()
    for line in controls(report_dir, floors):
        print(line)
    results = AC.run_check(sheets, report_dir, "ai_art3 — самопроверка пайплайна на ai_art2")
    with open(os.path.join(report_dir, "selftest_contract.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(mismatch or ["состояния и размеры генератора совпадают с контрактом"]) + "\n")
    print("\n".join(mismatch) or "контракт = генератор")
    print("\n".join(f"{r['role']}: {r['status']} {r['fails'][:3]}" for r in results))
    return 0


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((1280, 720))
    sys.exit(run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports", "step30.3", "ai_art3_pipeline")))
