"""ИИ3, ход 20: пайплайн поставки для игры — снятие светлой обводки и отдельных запечённых теней.

Вход:  reports/step30.3/ai3_author/supply_h18d/e3_<роль>.png — авторская поставка, НЕ меняется.
Выход: ai3_supply/e3_<роль>.png — игровая копия (то, что читает ai3_monsters.py) + лог снятий.

Правила (решения автора, ход 20):
1. Обводка: пиксели P07 #F2F6FF (242,246,255), непрозрачные, касающиеся прозрачного соседа (4-связность)
   или края ячейки, переводятся в альфа 0 одним проходом. Внутренние светлые блики (не на границе) не трогаются.
   Полупрозрачных пикселей в поставке нет (semi = 0), поэтому ореолов не возникает.
2. Запечённая тень: после шага 1 отдельная связная компонента под телом (не самая большая; её низ не выше
   низа тела на 6 px и выше; размер ≥ 20 px; высота ≤ 5 px; ≥ 80% пикселей чёрно-синие: яркость < 50, синий ≥ красный)
   переводится в альфа 0. Текстурные куски (обломки, крошка у ног) этим правилом не снимаются.
   Тень, соединённая с телом (например, sprinter в ходьбе), этим правилом НЕ снимается — только отчёт.
3. Пиксели тела не перекрашиваются и не сдвигаются. Цвет любого оставшегося пикселя = цвету автора.

Ход 21 (решение автора): уточнённое правило «плоская тёмная полоса» (шаг 4): тёмно-синие пиксели (яркость < 50,
синий ≥ красный), 4-связная компонента ≥ 20 px, высота ≤ 5 px, верх не выше низа тела на 6 px. Тень, соединённая с ногами,
ловится именно так (отдельная компонента — по тёмным пикселям, а не по всем непрозрачным). Режется ТОЛЬКО для кадров из
FLAT_BAND_APPROVED (одобренные автором). Остальные найденные кандидаты пишутся в лог как «на ок», не режутся.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python tools/ai_art3/supply_clean.py
Лог: reports/step30.3/ai3_author/clean_h21/clean_log.json (ход 20 — clean_h20/)
"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

SRC = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "supply_h18d")
DST = os.path.join(ROOT, "ai3_supply")
LOG = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "clean_h21", "clean_log.json")  # ход 20: clean_h20/clean_log.json
P07 = (242, 246, 255)
BOSS_CELL = 128
REG_CELL = 52
BOSS_ROLES = {"e3_bonebreaker", "e3_broodmother", "e3_demolisher", "e3_colossus", "e3_reaper"}
SHADOW_MIN_PX = 20
SHADOW_MAX_LUM = 50
SHADOW_MAX_H = 5           # высота плоской тени, px
SHADOW_DARK_SHARE = 0.8    # доля чёрно-синих пикселей в компоненте
SHADOW_BELOW_BODY = 6  # компонента не выше низа тела более чем на 6 px
# ход 21: кадры (роль, ряд, колонка), в которых уточнённое правило «плоская полоса» режется (решение автора)
FLAT_BAND_APPROVED = {("e3_sprinter", 1, 0)}  # sprinter walk0: плоская тень под ногами, соединённая с ногами
# ход 26 (остатки хода 21): bomber walk0 — предикат проходит (72 px), вырезан α=0 в ai3_supply (h26_remnants/cut_log.json); лог хода 21 не меняется
FLAT_BAND_APPROVED.add(("e3_bomber", 1, 0))


def _cell(role: str) -> int:
    return BOSS_CELL if role in BOSS_ROLES else REG_CELL


def _lum(c) -> float:
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def _components(surf: pygame.Surface):
    """Связные компоненты непрозрачных пикселей ячейки (4-связность): список (набор точек)."""
    w, h = surf.get_size()
    seen = [[False] * w for _ in range(h)]
    comps = []
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0][x0] or surf.get_at((x0, y0)).a == 0:
                continue
            stack = [(x0, y0)]
            seen[y0][x0] = True
            pts = []
            while stack:
                x, y = stack.pop()
                pts.append((x, y))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx] and surf.get_at((nx, ny)).a > 0:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            comps.append(pts)
    comps.sort(key=len, reverse=True)
    return comps


def _strip_outline(cell_surf: pygame.Surface, cell: int):
    """Шаг 1: P07-пиксели, касающиеся прозрачности или края ячейки, — в альфа 0.

    Проход повторяется, пока такие пиксели есть: первый ряд обводки снимается, второй ряд (там, где
    контур толще одного пикселя, у внутренних просветов между ногами) становится краевым и снимается
    следующим проходом. Внутренние блики, не касающиеся прозрачности, не трогаются.
    Возвращает список (x, y, проход) снятых пикселей."""
    removed = []
    pass_no = 0
    while True:
        pass_no += 1
        edge = []
        for y in range(cell):
            for x in range(cell):
                p = cell_surf.get_at((x, y))
                if p.a == 0 or (p.r, p.g, p.b) != P07:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < cell and 0 <= ny < cell) or cell_surf.get_at((nx, ny)).a == 0:
                        edge.append((x, y))
                        break
        if not edge:
            break
        for x, y in edge:
            cell_surf.set_at((x, y), (0, 0, 0, 0))
            removed.append((x, y, pass_no))
    return removed


def _strip_shadow(cell_surf: pygame.Surface, cell: int):
    """Шаг 2: отдельная тёмная компонента под телом — в альфа 0. Возвращает (число пикселей, список bbox)."""
    comps = _components(cell_surf)
    if len(comps) < 2:
        return 0, []
    body_bottom = max(y for _, y in comps[0])
    n_px = 0
    boxes = []
    for pts in comps[1:]:
        if len(pts) < SHADOW_MIN_PX:
            continue
        ymin = min(y for _, y in pts)
        if ymin < body_bottom - SHADOW_BELOW_BODY:  # компонента не лежит под телом
            continue
        ys = [y for _, y in pts]
        xs = [x for x, _ in pts]
        # тень — плоский тёмно-синий овал (#141018 и близкие): высота ≤ 5 px, ≥ 80% пикселей чёрно-синие
        if max(ys) - min(ys) + 1 > SHADOW_MAX_H:
            continue
        dark_blue = 0
        for p in pts:
            q = cell_surf.get_at(p)
            if _lum(q) < SHADOW_MAX_LUM and q.b >= q.r:
                dark_blue += 1
        if dark_blue < SHADOW_DARK_SHARE * len(pts):
            continue
        for x, y in pts:
            cell_surf.set_at((x, y), (0, 0, 0, 0))
        n_px += len(pts)
        boxes.append([min(xs), min(ys), max(xs), max(ys)])
    return n_px, boxes


def _flat_dark_bands(cell_surf: pygame.Surface, cell: int):
    """Шаг 4 (ход 21): кандидаты «плоская тёмная полоса» — тёмные пиксели, 4-связная компонента ≥ 20 px,
    высота ≤ 5 px, верх не выше низа тела на 6 px. Возвращает список (n_px, bbox, точки). Ничего не меняет."""
    def dark(p):
        return p.a > 0 and _lum(p) < SHADOW_MAX_LUM and p.b >= p.r
    opaque = [(x, y) for y in range(cell) for x in range(cell) if cell_surf.get_at((x, y)).a > 0]
    if not opaque:
        return []
    body_bottom = max(y for _, y in opaque)
    seen = set()
    found = []
    for y0 in range(cell):
        for x0 in range(cell):
            if (x0, y0) in seen or not dark(cell_surf.get_at((x0, y0))):
                continue
            stack = [(x0, y0)]
            seen.add((x0, y0))
            pts = []
            while stack:
                x, y = stack.pop()
                pts.append((x, y))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < cell and 0 <= ny < cell and (nx, ny) not in seen and dark(cell_surf.get_at((nx, ny))):
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            ys = [y for _, y in pts]
            xs = [x for x, _ in pts]
            if len(pts) >= SHADOW_MIN_PX and max(ys) - min(ys) + 1 <= SHADOW_MAX_H and min(ys) >= body_bottom - SHADOW_BELOW_BODY:
                found.append((len(pts), [min(xs), min(ys), max(xs), max(ys)], pts))
    return found


def clean_role(role: str):
    """Чистка одной роли: возвращает (поверхность листа, статистика). Лист автора не меняется."""
    out = pygame.image.load(os.path.join(SRC, f"{role}.png")).copy()
    cell = _cell(role)
    W, H = out.get_size()
    stats = {"role": role, "cell": cell, "outline_px": 0, "shadow_px": 0, "shadow_items": [], "frames": [],
             "flat_band_items": [], "flat_band_candidates": []}
    for r in range(H // cell):
        for c in range(W // cell):
            rect = pygame.Rect(c * cell, r * cell, cell, cell)
            work = out.subsurface(rect).copy()
            o = _strip_outline(work, cell)  # список (x, y, проход)
            n_sh, boxes = _strip_shadow(work, cell)
            bands = _flat_dark_bands(work, cell)
            approved = (role, r, c) in FLAT_BAND_APPROVED
            n_band = 0
            for n_px, bb, pts in bands:
                if approved:
                    for x, y in pts:
                        work.set_at((x, y), (0, 0, 0, 0))
                    n_band += n_px
                    stats["flat_band_items"].append({"frame_rc": [r, c], "px": n_px, "bbox_x0_y0_x1_y1": bb, "cut": True})
                else:
                    stats["flat_band_candidates"].append({"frame_rc": [r, c], "px": n_px, "bbox_x0_y0_x1_y1": bb, "cut": False})
            if o or n_sh or n_band:
                out.fill((0, 0, 0, 0), rect)
                out.blit(work, rect.topleft)
            stats["outline_px"] += len(o)
            stats["shadow_px"] += n_sh
            stats["flat_band_px"] = stats.get("flat_band_px", 0) + n_band
            for bb in boxes:
                stats["shadow_items"].append({"frame_rc": [r, c], "bbox_x0_y0_x1_y1": bb})
            stats["frames"].append({"row": r, "col": c, "outline": len(o), "shadow": n_sh, "flat_band": n_band,
                                    "outline_passes": max([p for _, _, p in o], default=0)})
    return out, stats


def main() -> int:
    pygame.init()
    pygame.display.set_mode((64, 64))
    os.makedirs(DST, exist_ok=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    report = []
    for fname in sorted(os.listdir(SRC)):
        if not (fname.startswith("e3_") and fname.endswith(".png")):
            continue
        role = fname[:-4]
        out, st = clean_role(role)
        pygame.image.save(out, os.path.join(DST, fname))
        report.append(st)
        print(f"{role:16s} outline_px={st['outline_px']:5d} shadow_px={st['shadow_px']:4d} shadow_items={len(st['shadow_items'])}")
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print("log:", os.path.relpath(LOG, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
