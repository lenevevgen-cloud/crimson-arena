"""Примерка существующих лабораторных спрайтов на сцену arena_lab_scene (ход 41, «примерка LAB-спрайтов»).

Набор — тот, что стоит на L6 сейчас: field_art/arena_lab_ai4 (18 спрайтов s01–s18, схема lab-placements/v2).
Другой набор — reports/step30.4/biomes/lab/ (ai1/ai4 public) — на L6 не используется, в раскладку не входит.

Правила (как в grave):
  - якоря — люки и решётки мастера (anchors.json): у каждого по одному спрайту рядом, без перекрытия центра люка;
  - заполнение окон 400×400 вне центральных 28% (шаг 40): каждое окно пересекает хотя бы один предмет;
  - предметы не попадают в центральные 28% и не пересекаются (зазор 16 px); от стены — 28 px;
  - перебор сидов: покрытие окон, достижимость (скан по сетке 8 px), круг старта;
  - различие препятствие/декор: длинная сторона ≥ 64 px → препятствие с коллизией (прямоугольник, усадка 15%);
    мельче 64 px → декор без коллизии. В наборе все 18 спрайтов ≥ 64 px (s18 — ровно 64, авторская разметка h34 — препятствие).
Правка 1 (коллизия по силуэту): для вытянутых спрайтов и тех, у кого силуэт далёк от прямоугольника, коллизия —
по видимой части (альфа), тот же алгоритм, что у схемы v2 (arena_import.visible_rects). В схеме v1 это shrink = 0
(загрузчик уже выбирает видимую часть при shrink = 0). Остальные — прямоугольник с усадкой 15%.
Таблица «id → тип → усадка/источник» — в REPORT_props_fit.md, §9.

Правка 2 (эрозия на радиус героя 34 px): свободное пространство центра героя = клетки, где круг радиуса 34 px
не касается ни маски, ни коллизий. Требование: эта область связна (ни одного недостижимого кармана), из 40 стартов
достижима вся. Если карман есть — перебор сидов с этим условием.

Запись: field_art/arena_lab_scene/ — arena.png и mask.png не меняются; sprites/*.png и placements.json (схема v1) переписываются.
L1 и L6 не переключаются.

Запуск: python reports/step41/arena/lab/build_props.py
"""
import json
import math
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import arena_import as AI  # noqa: E402
import build_lab as LB  # noqa: E402  (интерьер, центр, маска — те же, что у сцены)

from PIL import Image  # noqa: E402

W, H = LB.W, LB.H
SET_DIR = os.path.join(ROOT, "field_art", "arena_lab_ai4")          # набор, стоящий на L6
PACK = os.path.join(ROOT, "field_art", "arena_lab_scene")           # оценочная сцена
COLLIDE_MIN = 64
SHRINK = 0.15
PLACE_MARGIN = 28
GAP = 16
WIN = 400
WIN_STEP = 40
HERO_R = 15
MAX_SEEDS = 400


# Тип коллизии по id (правка 1). SILHOUETTE — по видимой части (альфа), RECT — прямоугольник с усадкой 15%.
# Список автора: вытянутые (столы, колонны, стеллажи, цепи). Сверх списка: s01, s06, s15, s16 — силуэт далёк от
# прямоугольника (доля непрозрачного внутри габарита < 0.55): s01 0.52, s06 0.49, s15 0.34, s16 0.34.
# Остальные 6 — близки к прямоугольнику (≥ 0.55): s02 0.58, s05 0.65, s09 0.69, s10 0.64, s17 0.60, s18 0.58.
SILHOUETTE_IDS = {"s03", "s04", "s07", "s08", "s11", "s12", "s13", "s14", "s01", "s06", "s15", "s16"}
RECT_SHRINK = 0.15
EROSION_R = 34  # правка 2: радиус для эрозии свободного пространства (ARENA_INSET; сам герой — PLAYER_RADIUS 15)
EROSION_CELL = 8


def collision_mode(item_id: str) -> str:
    return "silhouette" if item_id in SILHOUETTE_IDS else "rect"


def load_set() -> list:
    with open(os.path.join(SET_DIR, "placements.json"), encoding="utf-8") as fh:
        items = json.load(fh)["placements"]
    out = []
    for it in items:
        with Image.open(os.path.join(SET_DIR, it["file"])) as im:
            w, h = im.size
        out.append({"id": it["id"], "name": it["name"], "file": it["file"], "w": w, "h": h})
    return out


def load_anchors() -> list:
    with open(os.path.join(HERE, "anchors.json"), encoding="utf-8") as fh:
        anchors = json.load(fh)["anchors"]
    # основные (круглые люки) — первыми
    return sorted(anchors, key=lambda a: (not a["primary"], a["name"]))


def _inter(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _gap_free(bb, others) -> bool:
    gx, gy, gw, gh = bb[0] - GAP, bb[1] - GAP, bb[2] + 2 * GAP, bb[3] + 2 * GAP
    return not any(_inter((gx, gy, gw, gh), o) for o in others)


def _disc_clear(bb, cx, cy, r) -> bool:
    x, y, w, h = bb
    dx = max(x - cx, 0.0, cx - (x + w))
    dy = max(y - cy, 0.0, cy - (y + h))
    return dx * dx + dy * dy >= r * r


def _valid(bb, rect, zone, placed_bbs, anchor_discs) -> bool:
    x0, y0, x1, y1 = rect
    if not (bb[0] >= x0 + PLACE_MARGIN and bb[1] >= y0 + PLACE_MARGIN
            and bb[0] + bb[2] <= x1 - PLACE_MARGIN and bb[1] + bb[3] <= y1 - PLACE_MARGIN):
        return False
    if _inter(bb, zone):
        return False
    if not _gap_free(bb, placed_bbs):
        return False
    return all(_disc_clear(bb, cx, cy, r) for cx, cy, r in anchor_discs)


def layout_once(seed: int, rect: tuple, items: list, anchors: list):
    rng = random.Random(seed)
    zone = LB.central_zone()
    discs = [(a["x"], a["y"], a["r"]) for a in anchors]  # r — по каждому якорю (build_lab.ANCHORS)
    pool = items[:]
    rng.shuffle(pool)
    used = set()
    placed = []  # (item, x, y)

    def take(skip=()):
        # спрайт считается использованным только когда он реально поставлен (а не когда его взяли для попытки)
        for it in pool:
            if it["id"] not in used and it["id"] not in skip:
                return it
        cands = [it for it in pool if it["id"] not in skip] or pool
        return rng.choice(cands)  # все спрайты уже стоят — повтор

    # 1) якоря: у каждого люка/решётки — один предмет рядом (кольцо вокруг центра люка)
    for a, (cx, cy, r) in zip(anchors, discs):
        it = take()
        spot = None
        angles = list(range(0, 360, 10))
        rng.shuffle(angles)
        for d in sorted(rng.sample(range(r + 40, r + 170, 10), 13)):
            for ang in angles:
                th = math.radians(ang)
                bx = cx + d * math.cos(th) - it["w"] / 2
                by = cy + d * math.sin(th) - it["h"] / 2
                bb = (round(bx), round(by), it["w"], it["h"])
                if _valid(bb, rect, zone, [p[3] for p in placed], discs):
                    spot = bb
                    break
            if spot:
                break
        if spot is None:
            return None
        used.add(it["id"])
        placed.append((it, spot[0], spot[1], spot))

    # 2) заполнение окон 400×400 вне центра
    x0, y0, x1, y1 = rect
    zx, zy, zw, zh = zone
    for wy in range(y0, y1 - WIN + 1, WIN_STEP):
        for wx in range(x0, x1 - WIN + 1, WIN_STEP):
            if wx >= zx and wy >= zy and wx + WIN <= zx + zw and wy + WIN <= zy + zh:
                continue
            win = (wx, wy, WIN, WIN)
            if any(_inter(win, p[3]) for p in placed):
                continue
            ok = False
            skip = set()
            for _ in range(400):
                it = take(skip)
                for _ in range(120):
                    bx = rng.randint(wx - it["w"] + 1, wx + WIN - 1)
                    by = rng.randint(wy - it["h"] + 1, wy + WIN - 1)
                    bb = (bx, by, it["w"], it["h"])
                    if not _inter(bb, win):
                        continue
                    if _valid(bb, rect, zone, [p[3] for p in placed], discs):
                        used.add(it["id"])
                        placed.append((it, bx, by, bb))
                        ok = True
                        break
                if ok:
                    break
                skip.add(it["id"])  # этот спрайт в это окно не встал — пробуем другой
            if not ok:
                return None
    return placed


def empty_windows(placed, rect) -> int:
    x0, y0, x1, y1 = rect
    zx, zy, zw, zh = LB.central_zone()
    bbs = [p[3] for p in placed]
    n = 0
    for wy in range(y0, y1 - WIN + 1, WIN_STEP):
        for wx in range(x0, x1 - WIN + 1, WIN_STEP):
            if wx >= zx and wy >= zy and wx + WIN <= zx + zw and wy + WIN <= zy + zh:
                continue
            if not any(_inter((wx, wy, WIN, WIN), b) for b in bbs):
                n += 1
    return n


def collision_rect(bb):
    x, y, w, h = bb
    dx, dy = round(w * RECT_SHRINK / 2), round(h * RECT_SHRINK / 2)
    return (x + dx, y + dy, w - 2 * dx, h - 2 * dy)


def item_collision(item, x, y) -> list:
    """Коллизии одного предмета: силуэт (видимая часть, как у v2) или прямоугольник с усадкой 15%."""
    if max(item["w"], item["h"]) < COLLIDE_MIN:
        return []  # декора нет в наборе; мелкие — без коллизии
    if collision_mode(item["id"]) == "silhouette":
        return list(AI.visible_rects(os.path.join(SET_DIR, item["file"]), x, y))
    return [collision_rect((x, y, item["w"], item["h"]))]


def eroded_components(rects, rect, radius=EROSION_R, cell=EROSION_CELL):
    """Свободное пространство центра героя: клетки (центры), где круг радиуса radius не касается прямоугольников.
    Возвращает (число свободных клеток, список размеров компонент по убыванию, маска связности)."""
    import numpy as np
    cols, rows = W // cell, H // cell
    X = (np.arange(cols) * cell + cell / 2)[None, :]
    Y = (np.arange(rows) * cell + cell / 2)[:, None]
    blocked = np.zeros((rows, cols), dtype=bool)
    for (x, y, w, h) in rects:
        dx = np.maximum(np.maximum(x - X, 0), X - (x + w))
        dy = np.maximum(np.maximum(y - Y, 0), Y - (y + h))
        blocked |= (dx * dx + dy * dy) < radius * radius
    free = ~blocked
    comp = np.full((rows, cols), -1, dtype=np.int32)
    sizes = []
    for r0 in range(rows):
        for c0 in range(cols):
            if not free[r0, c0] or comp[r0, c0] >= 0:
                continue
            cid = len(sizes)
            stack = [(r0, c0)]
            comp[r0, c0] = cid
            n = 0
            while stack:
                r, c = stack.pop()
                n += 1
                for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                    if 0 <= rr < rows and 0 <= cc < cols and free[rr, cc] and comp[rr, cc] < 0:
                        comp[rr, cc] = cid
                        stack.append((rr, cc))
            sizes.append(n)
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i])
    return int(free.sum()), [sizes[i] for i in order], comp


def all_rects(rect, placed) -> list:
    out = LB.mask_rects(rect)
    for it, x, y, _bb in placed:
        out.extend(item_collision(it, x, y))
    return out


def erosion_check(rect, placed) -> dict:
    """Правка 2: эрозия на 34 px поверх маски и коллизий; связность свободного пространства; старт свободен."""
    rects = all_rects(rect, placed)
    free, sizes, _comp = eroded_components(rects, rect)
    sx, sy = W // 2, H // 2
    cell = EROSION_CELL
    start_free = _comp[sy // cell, sx // cell] >= 0
    return {"free": free, "components": len(sizes), "pockets": len(sizes) - 1,
            "main": sizes[0] if sizes else 0, "small_sizes": sizes[1:6], "start_free": bool(start_free)}


def reach_check(rect, placed) -> dict:
    cell = AI.GRID_CELL
    cols, rows = W // cell, H // cell
    rects = all_rects(rect, placed)
    blocked = bytearray(cols * rows)
    AI._mark_rects(blocked, cols, rows, AI._inflate_all(rects, HERO_R))
    free = blocked.count(0)
    sx, sy = W // 2, H // 2
    cen = (sy // cell) * cols + (sx // cell)
    if blocked[cen]:
        return {"free": free, "reach": -1, "start_blocked": True}
    reach = AI._reach_stats(blocked, cols, rows, (sx // cell, sy // cell))[1]
    return {"free": free, "reach": reach, "start_blocked": False}


def write_pack(placed, rect) -> None:
    if os.path.isdir(os.path.join(PACK, "sprites")):
        shutil.rmtree(os.path.join(PACK, "sprites"))
    os.makedirs(os.path.join(PACK, "sprites"), exist_ok=True)
    items = []
    for it, x, y, bb in placed:
        big = max(it["w"], it["h"]) >= COLLIDE_MIN
        dst = os.path.join(PACK, "sprites", os.path.basename(it["file"]))
        shutil.copyfile(os.path.join(SET_DIR, it["file"]), dst)
        if big and collision_mode(it["id"]) == "rect":
            shrink = RECT_SHRINK
        else:
            shrink = 0.0  # силуэт: загрузчик берёт видимую часть по альфе (тот же visible_rects, что у v2)
        items.append({"sprite": "sprites/" + os.path.basename(it["file"]), "x": x, "y": y,
                      "layer": "obstacle" if big else "decor", "collide": bool(big),
                      "shrink": shrink})
    doc = {"version": 1, "arena": {"w": W, "h": H},
           "source": "ход 41, примерка набора arena_lab_ai4 (L6, s01–s18); раскладка по правилам grave; "
                     "все спрайты ≥ 64 px → препятствия; коллизия: силуэт (shrink 0) для 12 id, прямоугольник с усадкой 15% "
                     "для 6 id (правка 1)",
           "placements": items}
    with open(os.path.join(PACK, "placements.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)


def main() -> None:
    master_rect = LB.interior(LB.detect(LB.load_gray(LB.MASTER)))
    items = load_set()
    anchors = load_anchors()
    print("набор:", len(items), "спрайтов; якорей:", len(anchors), "интерьер:", master_rect)
    best = None
    tried = 0
    rejected_erosion = []
    for seed in range(MAX_SEEDS):
        tried += 1
        placed = layout_once(seed, master_rect, items, anchors)
        if placed is None:
            continue
        ew = empty_windows(placed, master_rect)
        if ew:
            continue
        if len({p[0]["id"] for p in placed}) < len(items):
            continue  # все спрайты набора должны стоять (sprites/ не меняется)
        rc = reach_check(master_rect, placed)
        if rc["start_blocked"] or rc["reach"] != rc["free"]:
            continue
        er = erosion_check(master_rect, placed)
        if er["pockets"] or not er["start_free"]:
            rejected_erosion.append((seed, er["pockets"], er["small_sizes"]))
            continue
        best = (seed, placed, rc, er)
        break
    if best is None:
        raise SystemExit(f"ни один сид из {tried} не прошёл покрытие и достижимость")
    seed, placed, rc, er = best
    ids = [p[0]["id"] for p in placed]
    repeats = len(ids) - len(set(ids))
    write_pack(placed, master_rect)
    print(json.dumps({
        "seed": seed, "tried": tried, "placements": len(placed),
        "unique_sprites": len(set(ids)), "repeats": repeats,
        "obstacles": sum(1 for p in placed if max(p[0]["w"], p[0]["h"]) >= COLLIDE_MIN),
        "decor": sum(1 for p in placed if max(p[0]["w"], p[0]["h"]) < COLLIDE_MIN),
        "empty_windows": 0, "reach": rc, "erosion34": er,
        "rejected_by_erosion": rejected_erosion[:10],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
