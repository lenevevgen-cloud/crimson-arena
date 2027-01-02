"""Сборка сцены лаборатории (ход 41, «сборка сцены LAB»).

Мастер — ai4_v1 (смена мастера пола, ход 41: ai3_v1 давал фасад у верхней кромки; ai4_v1 — чистая ортогональ,
плоский бордюр без фасадов). 2560×1440, альфа 255 везде: arena.png — копия файла байт в байт.
Прежний мастер ai3_v1 — в истории (сцена v1, REPORT_scenes.md); в пакете больше не используется.

Алгоритм детектора и константы — те же, что в reports/step41/arena/grave/build_scenes.py:
  спад яркости от края к полу в окне 10–170 px (blur 2, полосы по 8 px), запас стены WALL_MARGIN = 6 px внутрь.
Маска: 255 = непроходимо (вне внутреннего прямоугольника), 0 = проходимо.

Раскладка: спрайтов лаборатории пока нет (решение автора) — предметов 0. Коллизии предметов придут со спрайтами.
Якоря (люки и решётки мастера) записываются в anchors.json рядом с отчётом, в пакет не входят.
Окна 400×400 вне центра 28% без предметов считаются и пишутся в отчёт (правило покрытия отложено до спрайтов).

Этапы: python build_lab.py detect | pack
  detect — края, контраст по сторонам, интерьер, якоря, скан достижимости (не пишет пакет);
  pack   — пакет field_art/arena_lab_scene (arena.png, mask.png, placements.json; только PNG и JSON схемы v1).
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import arena_import as AI  # noqa: E402

W, H = 2560, 1440
MASTER = os.path.join(HERE, "ai4_v1.png")
GAME_PACK = os.path.join(ROOT, "field_art", "arena_lab_scene")
WALL_MARGIN = 6
EDGE_WINDOW = (10, 170)
EDGE_K = 8
CENTRAL_SHARE = 0.28
WIN = 400
WIN_STEP = 40
HERO_R = 15
CONTRAST_BAND = 20  # полоса для контраста в отчёте (как в grave)

# Люки и решётки ai4_v1 (решение автора: 6 якорей вместо 8 — пластины крепежа 40–60 px не якоря).
# Центры — по полноразмерным квадрантам (±10 px). r — радиус зоны, куда предмет не заходит:
# половина габарита люка/решётки по большей стороне + запас. Круглые — primary (основные).
ANCHORS = [
    {"name": "round_hatch_top_right", "x": 2150, "y": 305, "primary": True, "r": 125},
    {"name": "round_hatch_bottom_left", "x": 255, "y": 1095, "primary": True, "r": 100},
    {"name": "grate_top", "x": 1350, "y": 180, "primary": False, "r": 80},
    {"name": "grate_left", "x": 225, "y": 570, "primary": False, "r": 100},
    {"name": "grate_right", "x": 2310, "y": 800, "primary": False, "r": 100},
    {"name": "grate_bottom", "x": 1145, "y": 1250, "primary": False, "r": 95},
]


def load_gray(path: str) -> np.ndarray:
    return np.asarray(Image.open(path).convert("L").filter(ImageFilter.GaussianBlur(2))).astype(float)


def side_edge(prof) -> int:
    p = np.asarray(prof, float)
    lo, hi = EDGE_WINDOW
    return max(range(lo, hi), key=lambda i: p[max(0, i - EDGE_K):i].mean() - p[i:i + EDGE_K].mean())


def detect(gray: np.ndarray) -> dict:
    """Расстояния от края до внутренней границы стены: top, bottom, left, right (как в grave)."""
    h, w = gray.shape
    top = side_edge(gray[:, 300:w - 300].mean(axis=1))
    bottom = side_edge(gray[:, 300:w - 300].mean(axis=1)[::-1])
    left = side_edge(gray[300:h - 300, :].mean(axis=0))
    right = side_edge(gray[300:h - 300, :].mean(axis=0)[::-1])
    return {"top": top, "bottom": bottom, "left": left, "right": right}


def contrast(gray: np.ndarray, e: dict) -> dict:
    """Яркость полосы за стеной минус яркость полосы у пола (полоса 20 px, между границей и краем кадра)."""
    h, w = gray.shape
    b = CONTRAST_BAND
    t, bo, le, ri = e["top"], e["bottom"], e["left"], e["right"]
    top_y, bot_y = t, h - bo  # внутренние границы по строкам
    left_x, right_x = le, w - ri
    return {
        "top": round(gray[t - b:t, 300:w - 300].mean() - gray[t:t + b, 300:w - 300].mean(), 1),
        "bottom": round(gray[bot_y:bot_y + b, 300:w - 300].mean() - gray[bot_y - b:bot_y, 300:w - 300].mean(), 1),
        "left": round(gray[300:h - 300, left_x - b:left_x].mean() - gray[300:h - 300, left_x:left_x + b].mean(), 1),
        "right": round(gray[300:h - 300, right_x:right_x + b].mean() - gray[300:h - 300, right_x - b:right_x].mean(), 1),
    }


def interior(e: dict) -> tuple:
    """Внутренний прямоугольник (x0, y0, x1, y1) с запасом стены внутрь."""
    return (e["left"] + WALL_MARGIN, e["top"] + WALL_MARGIN,
            W - e["right"] - WALL_MARGIN, H - e["bottom"] - WALL_MARGIN)


def mask_rects(rect: tuple) -> list:
    x0, y0, x1, y1 = rect
    return [(0, 0, W, y0), (0, y1, W, H - y1), (0, y0, x0, y1 - y0), (x1, y0, W - x1, y1 - y0)]


def make_mask(rect: tuple) -> Image.Image:
    x0, y0, x1, y1 = rect
    m = Image.new("L", (W, H), 255)
    m.paste(0, (x0, y0, x1, y1))
    return m


def central_zone() -> tuple:
    s = CENTRAL_SHARE ** 0.5
    cw, ch = round(W * s), round(H * s)
    return ((W - cw) // 2, (H - ch) // 2, cw, ch)


def empty_windows(rect: tuple) -> int:
    """Окна 400×400 (шаг 40) вне центра, без предметов. Предметов нет — все окна пусты; число пишем в отчёт."""
    x0, y0, x1, y1 = rect
    zx, zy, zw, zh = central_zone()
    n = 0
    for wy in range(y0, y1 - WIN + 1, WIN_STEP):
        for wx in range(x0, x1 - WIN + 1, WIN_STEP):
            if wx >= zx and wy >= zy and wx + WIN <= zx + zw and wy + WIN <= zy + zh:
                continue
            n += 1
    return n


def reach_scan(rect: tuple, starts_n: int = 40) -> dict:
    """Скан достижимости: сетка 8 px, стены — маска, радиус героя раздувает стены; старт — центр; 40 стартов."""
    cell = AI.GRID_CELL
    cols, rows = W // cell, H // cell
    blocked = bytearray(cols * rows)
    AI._mark_rects(blocked, cols, rows, AI._inflate_all(mask_rects(rect), HERO_R))
    free = blocked.count(0)
    x0, y0, x1, y1 = rect
    import random
    rng = random.Random(41)
    starts = []
    for _ in range(20000):
        x, y = rng.randint(x0 + 40, x1 - 40), rng.randint(y0 + 40, y1 - 40)
        if not blocked[(y // cell) * cols + (x // cell)]:
            starts.append((x, y))
            if len(starts) == starts_n:
                break
    worst = free
    for x, y in starts:
        reach = AI._reach_stats(blocked, cols, rows, (x // cell, y // cell))[1]
        worst = min(worst, reach)
        assert reach == free, f"старт ({x}, {y}): достижимо {reach} из {free}"
    return {"free": free, "starts": len(starts), "worst_reach": worst}


def stage_detect() -> dict:
    gray = load_gray(MASTER)
    e = detect(gray)
    rect = interior(e)
    c = contrast(gray, e)
    scan = reach_scan(rect)
    out = {"edges_from_outer_border": e, "interior": rect, "contrast_20px": c,
           "empty_windows_outside_center": empty_windows(rect), "reach": scan,
           "center_zone": central_zone()}
    print(json.dumps(out, ensure_ascii=False))
    return out


def stage_pack() -> None:
    info = stage_detect()
    rect = tuple(info["interior"])
    if os.path.isdir(GAME_PACK):
        shutil.rmtree(GAME_PACK)
    os.makedirs(GAME_PACK)
    shutil.copyfile(MASTER, os.path.join(GAME_PACK, "arena.png"))
    make_mask(rect).save(os.path.join(GAME_PACK, AI.MASK_NAME), optimize=True)
    doc = {
        "version": 1,
        "arena": {"w": W, "h": H},
        "source": "ход 41: ai4_v1 (2560×1440, смена мастера пола); стены по пикселям фона, WALL_MARGIN 6 px; "
                  "предметов нет — спрайты лаборатории ещё не поставлены",
        "placements": [],
    }
    with open(os.path.join(GAME_PACK, "placements.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "anchors.json"), "w", encoding="utf-8") as fh:
        json.dump({"master": "ai4_v1", "anchors": ANCHORS,
                   "note": "ориентиры люков и решёток ai4_v1 (6 шт., решение автора), центры ±10 px, r — зона без предметов; в пакет не входят"},
                  fh, ensure_ascii=False, indent=1)
    print("pack", os.path.relpath(GAME_PACK, ROOT), "interior", rect)


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "detect"
    if stage == "detect":
        stage_detect()
    elif stage == "pack":
        stage_pack()
    else:
        raise SystemExit(f"неизвестный этап: {stage}")
