"""Ход 41, сборка сцен кладбища L1 — детерминированный пайплайн из исходников автора.

Этапы (запуск из корня: /tmp/venv_arena/bin/python reports/step41/arena/grave/build_scenes.py [этап]):
  upscale  — ai1_v1/v2/v3 (1280×720 JPG): кроп окна 1248×702+16+9 → 2560×1440 (LANCZOS) → умеренная резкость;
             ai2_v1 (уже 2560×1440 PNG): без кропа и апскейла, копия PNG. Результат: out/*.png.
  mask     — маска по пикселям фона: стена по периметру (светлая кладка) = непроходимо, грунт = проходимо.
  layout   — placements декора по правилу «нет пустых квадов 400×400», якорные ориентиры, коллизии ≥64 px с усадкой 15%.
  pack     — папки пакетов: field_art/arena_grave_scene/ (игра, мастер ai1_v3) и variants/<v>/ (отчёт).

Параметры резкости и кропа зафиксированы здесь (в репозитории нет прежних параметров ИИ1): меняются только в CONST ниже.
"""
import os
import sys

from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)  # arena_import, levels — из корня репозитория
SRC = HERE  # исходники автора лежат рядом со скриптом
OUT = os.path.join(HERE, "out")
W, H = 2560, 1440
CROP = (16, 9, 16 + 1248, 9 + 702)  # 1248×702 с отступами +16 +9 из кадра 1280×720 (16:9)
SHARP = dict(radius=1.0, percent=35, threshold=2)  # умеренная резкость после апскейла
SOURCES = {
    "v1": ("ai1_v1.jpg", "crop"),
    "v2": ("ai1_v2.jpg", "crop"),
    "v3": ("ai1_v3.jpg", "crop"),  # мастер
    "ai2": ("ai2_v1.png", "native"),
}


def upscale_one(name: str, kind: str) -> str:
    """Кадр → 2560×1440 PNG в out/. kind: 'crop' — 1280×720 с кропом; 'native' — уже 2560×1440."""
    src = os.path.join(SRC, SOURCES[name][0])
    im = Image.open(src).convert("RGB")
    if kind == "crop":
        assert im.size == (1280, 720), (name, im.size)
        im = im.crop(CROP).resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(**SHARP))
    else:
        assert im.size == (W, H), (name, im.size)
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, f"ai1_{name}_2560.png" if name != "ai2" else "ai2_v1_2560.png")
    im.save(dst, optimize=True)
    return dst


def stage_upscale() -> None:
    for name, (_, kind) in SOURCES.items():
        print("upscale", name, "->", os.path.relpath(upscale_one(name, kind), ROOT))


# ---------------------------------------------------------------- этап mask: стены по пикселям фона
from PIL import ImageFilter as _IF  # noqa: E402
import numpy as np  # noqa: E402

WALL_MARGIN = 6          # запас внутрь от найденной границы кладки, px (холст 2560×1440)
EDGE_WINDOW = (10, 170)  # где искать границу кладки от края, px
EDGE_K = 8               # ширина сравнения по обе стороны от границы, px


def _side_edge(prof) -> int:
    """Внутренняя граница кладки: индекс с самым резким спадом яркости от стены к грунту (наружу → внутрь)."""
    p = np.asarray(prof, float)
    lo, hi = EDGE_WINDOW
    best = max(range(lo, hi), key=lambda i: p[max(0, i - EDGE_K):i].mean() - p[i:i + EDGE_K].mean())
    return best


def wall_rect(name: str) -> tuple:
    """Внутренний прямоугольник арены (x0, y0, x1, y1) по пикселям: стены — светлая кладка по периметру."""
    img = Image.open(os.path.join(OUT, f"{name}_2560.png")).convert("L").filter(_IF.GaussianBlur(2))
    im = np.asarray(img).astype(float)
    h, w = im.shape
    top = _side_edge(im[:, 300:w - 300].mean(axis=1))
    bot = _side_edge(im[:, 300:w - 300].mean(axis=1)[::-1])
    left = _side_edge(im[300:h - 300, :].mean(axis=0))
    right = _side_edge(im[300:h - 300, :].mean(axis=0)[::-1])
    return (left + WALL_MARGIN, top + WALL_MARGIN, w - right - WALL_MARGIN, h - bot - WALL_MARGIN)


def make_mask(rect: tuple) -> Image.Image:
    """Маска 2560×1440: белое (255) = непроходимо (кладка и всё за ней), чёрное = проходимо (внутренний прямоугольник)."""
    x0, y0, x1, y1 = rect
    m = Image.new("L", (W, H), 255)
    m.paste(0, (x0, y0, x1, y1))
    return m


def torches(name: str) -> dict:
    """Позиции тёплых огней у боковых стен (центроид тёплых ярких пикселей в полосе у края). Нет — None."""
    arr = np.asarray(Image.open(os.path.join(OUT, f"{name}_2560.png")).convert("RGB")).astype(int)
    out = {}
    for side, band in (("left", arr[400:1040, :220]), ("right", arr[400:1040, W - 220:])):
        r, g, b = band[..., 0], band[..., 1], band[..., 2]
        warm = (r > 140) & (r - b > 50) & (r + g + b > 420)
        ys, xs = np.nonzero(warm)
        if len(ys) < 20:
            out[side] = None
            continue
        cy = int(round(float(ys.mean()))) + 400
        cx = int(round(float(xs.mean()))) + (0 if side == "left" else W - 220)
        out[side] = (cx, cy)
    return out


def stage_mask() -> None:
    for name in ("ai1_v1", "ai1_v2", "ai1_v3"):
        rect = wall_rect(name)
        print(name, "внутренний прямоугольник", rect, "торчи", torches(name))


# ---------------------------------------------------------------- этап layout: предметы декора
import json  # noqa: E402
import random  # noqa: E402
import shutil  # noqa: E402

SPRITE_SRC = os.path.join(ROOT, "field_art", "arena_grave_ai3", "sprites")  # спрайты набора кладбища (без изменений)
COLLIDE_MIN = 64          # длинная сторона спрайта >= 64 px → коллизия (правило хода 40)
SHRINK = 0.15             # усадка коллизии по ширине и высоте (правило хода 40)
CENTRAL_SHARE = 0.28      # центральные 28% площади кадра — без крупных объектов (бриф)
WIN = 400                 # «пустой квад» — 400×400 px (правило ход 41)
WIN_STEP = 40             # шаг проверки окон
PLACE_MARGIN = 28         # bbox спрайта — от внутреннего края стены, px
GAP = 16                  # зазор между bbox предметов, px
HERO_R = 15               # радиус героя, px (для скана достижимости)
ANCHOR_FILES = ("06_sarcophagus.png", "12_ledger_slab.png")  # 1–2 якорных ориентира у боковых стен
MAX_SEEDS = 300


def central_zone() -> tuple:
    s = CENTRAL_SHARE ** 0.5
    cw, ch = round(W * s), round(H * s)
    return ((W - cw) // 2, (H - ch) // 2, cw, ch)


def _inter(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def _gap_free(bb, others) -> bool:
    gx, gy, gw, gh = bb[0] - GAP, bb[1] - GAP, bb[2] + 2 * GAP, bb[3] + 2 * GAP
    return not any(_inter((gx, gy, gw, gh), o) for o in others)


def sprite_sizes() -> dict:
    out = {}
    for f in sorted(os.listdir(SPRITE_SRC)):
        if f.endswith(".png"):
            with Image.open(os.path.join(SPRITE_SRC, f)) as im:
                out[f] = im.size
    return out


def _inside_field(bb, rect) -> bool:
    x0, y0, x1, y1 = rect
    return (bb[0] >= x0 + PLACE_MARGIN and bb[1] >= y0 + PLACE_MARGIN
            and bb[0] + bb[2] <= x1 - PLACE_MARGIN and bb[1] + bb[3] <= y1 - PLACE_MARGIN)


def _outside_central(bb, zone) -> bool:
    return not _inter(bb, zone)


def layout_once(name: str, rect: tuple, sizes: dict, seed: int) -> list:
    """Одна попытка раскладки. Возвращает список (file, x, y) или None, если окно нельзя закрыть."""
    rng = random.Random(seed * 1000003 + sum(ord(c) for c in name))
    zone = central_zone()
    tor = torches(name)
    placed = []  # (file, bbox)
    # якоря: по одному у боковых стен, у факела (если найден), иначе по середине высоты
    x0, y0, x1, y1 = rect
    for file, side in zip(ANCHOR_FILES, ("left", "right")):
        w, h = sizes[file]
        ty = tor[side][1] if tor[side] is not None else H // 2
        bx = x0 + PLACE_MARGIN if side == "left" else x1 - PLACE_MARGIN - w
        bb = (bx, ty - h // 2, w, h)
        if not _inside_field(bb, rect) or not _outside_central(bb, zone):
            return None
        placed.append((file, bb))
    # окна 400×400: пустое окно (не целиком в центре) должно пересекать какой-нибудь предмет
    pool = [f for f in sorted(sizes) if f not in ANCHOR_FILES]
    last = None
    for wy in range(y0, y1 - WIN + 1, WIN_STEP):
        for wx in range(x0, x1 - WIN + 1, WIN_STEP):
            win = (wx, wy, WIN, WIN)
            if not _inter(win, zone) or _inter(win, zone) and not _window_inside(win, zone):
                pass
            if _window_inside(win, zone):
                continue  # окно целиком в центре — пусто по брифу
            if any(_inter(win, bb) for _, bb in placed):
                continue
            ok = False
            for _ in range(60):
                f = rng.choice(pool)
                if f == last and len(pool) > 1:
                    continue
                w, h = sizes[f]
                for _ in range(200):
                    bx = rng.randint(wx - w + 1, wx + WIN - 1)
                    by = rng.randint(wy - h + 1, wy + WIN - 1)
                    bb = (bx, by, w, h)
                    if not _inside_field(bb, rect) or not _outside_central(bb, zone) or not _inter(bb, win):
                        continue
                    if not _gap_free(bb, [o for _, o in placed]):
                        continue
                    placed.append((f, bb))
                    last = f
                    ok = True
                    break
                if ok:
                    break
            if not ok:
                return None
    return [(f, bb[0], bb[1]) for f, bb in placed]


def _window_inside(win, zone) -> bool:
    wx, wy, ww, wh = win
    zx, zy, zw, zh = zone
    return wx >= zx and wy >= zy and wx + ww <= zx + zw and wy + wh <= zy + zh


def coverage_violations(placements: list, sizes: dict, rect: tuple) -> int:
    """Число окон 400×400 (шаг 40), не лежащих целиком в центре, без единого пересекающего предмета."""
    x0, y0, x1, y1 = rect
    zone = central_zone()
    bbs = [(f, x, y, sizes[f][0], sizes[f][1]) for f, x, y in placements]
    bad = 0
    for wy in range(y0, y1 - WIN + 1, WIN_STEP):
        for wx in range(x0, x1 - WIN + 1, WIN_STEP):
            win = (wx, wy, WIN, WIN)
            if _window_inside(win, zone):
                continue
            if not any(_inter(win, (x, y, w, h)) for _, x, y, w, h in bbs):
                bad += 1
    return bad


def collision_rects(placements: list, sizes: dict) -> list:
    out = []
    for f, x, y in placements:
        w, h = sizes[f]
        if max(w, h) >= COLLIDE_MIN:
            dx, dy = round(w * SHRINK / 2), round(h * SHRINK / 2)
            out.append((x + dx, y + dy, w - 2 * dx, h - 2 * dy))
    return out


def reach_check(name: str, rect: tuple, placements: list, sizes: dict) -> dict:
    """Сетка 8 px: стены — маска, предметы — коллизии, раздутые на радиус героя (квадрат — консервативно).
    Старт — ближайшая точка к центру, круг героя свободен. Возвращает свободные и достижимые клетки."""
    import arena_import as AI  # noqa: E402  (импорт из корня репозитория)
    cell = AI.GRID_CELL
    cols, rows = W // cell, H // cell
    mask_rects = _mask_rects(rect)
    rects = mask_rects + collision_rects(placements, sizes)
    blocked = bytearray(cols * rows)
    AI._mark_rects(blocked, cols, rows, AI._inflate_all(rects, HERO_R))
    free = blocked.count(0)
    start = _start_point(rect, rects)
    sc, sr = int(start[0]) // cell, int(start[1]) // cell
    blocked[sr * cols + sc] = 0  # старт проверен по кругу (см. _start_point)
    reach = AI._reach_stats(blocked, cols, rows, (sc, sr))[1]
    return {"free": free, "reach": reach, "start": start}


def _mask_rects(rect: tuple) -> list:
    x0, y0, x1, y1 = rect
    return [(0, 0, W, y0), (0, y1, W, H - y1), (0, y0, x0, y1 - y0), (x1, y0, W - x1, y1 - y0)]


def _circle_clear(rects, cx, cy, r) -> bool:
    for (x, y, w, h) in rects:
        dx = max(x - cx, 0.0, cx - (x + w))
        dy = max(y - cy, 0.0, cy - (y + h))
        if dx * dx + dy * dy < r * r:
            return False
    return True


def _start_point(rect: tuple, rects) -> tuple:
    """Ближайшая к центру точка, где круг героя не касается коллизий и стен (по пикселю, шаг 4 px)."""
    cx, cy = W / 2, H / 2
    best = None
    for yy in range(int(rect[1]) + HERO_R + 4, int(rect[3]) - HERO_R - 4, 4):
        for xx in range(int(rect[0]) + HERO_R + 4, int(rect[2]) - HERO_R - 4, 4):
            d = (xx - cx) ** 2 + (yy - cy) ** 2
            if best is not None and d >= best[0]:
                continue
            if _circle_clear(rects, xx, yy, HERO_R):
                best = (d, float(xx), float(yy))
    return (best[1], best[2])


def build_layout(name: str, rect: tuple, sizes: dict) -> dict:
    """Перебор сидов: первый, где окна 400×400 закрыты и вся свободная площадь достижима от старта."""
    tried = []
    for seed in range(MAX_SEEDS):
        pl = layout_once(name, rect, sizes, seed)
        if pl is None:
            tried.append((seed, "окно не закрыто"))
            continue
        bad = coverage_violations(pl, sizes, rect)
        if bad:
            tried.append((seed, f"пустых окон {bad}"))
            continue
        rc = reach_check(name, rect, pl, sizes)
        if rc["reach"] != rc["free"]:
            tried.append((seed, f"недостижимо {rc['free'] - rc['reach']}"))
            continue
        return {"seed": seed, "placements": pl, "reach": rc, "tried": tried}
    raise RuntimeError(f"{name}: ни один сид не прошёл проверки, {tried[-3:]}")


def stage_layout() -> None:
    sizes = sprite_sizes()
    for name in ("ai1_v1", "ai1_v2", "ai1_v3"):
        rect = wall_rect(name)
        res = build_layout(name, rect, sizes)
        print(name, "seed", res["seed"], "предметов", len(res["placements"]),
              "свободно/достижимо", res["reach"]["free"], res["reach"]["reach"],
              "старт", res["reach"]["start"], "отброшено сидов", len(res["tried"]))


# ---------------------------------------------------------------- этап pack: папки пакетов
GAME_PACK = os.path.join(ROOT, "field_art", "arena_grave_scene")  # игра: мастер ai1_v3, только PNG
VARIANTS = os.path.join(HERE, "variants")                          # отчёт: три варианта ai1 (v3 — тот же мастер)
MASTER = "ai1_v3"


def write_pack(folder: str, name: str, rect: tuple, sizes: dict, lay: dict) -> dict:
    os.makedirs(os.path.join(folder, "sprites"), exist_ok=True)
    shutil.copyfile(os.path.join(OUT, f"{name}_2560.png"), os.path.join(folder, "arena.png"))
    make_mask(rect).save(os.path.join(folder, "mask.png"), optimize=True)
    items = []
    used = sorted({f for f, _, _ in lay["placements"]})
    for f in used:
        shutil.copyfile(os.path.join(SPRITE_SRC, f), os.path.join(folder, "sprites", f))
    for f, x, y in lay["placements"]:
        w, h = sizes[f]
        big = max(w, h) >= COLLIDE_MIN
        items.append({"sprite": f"sprites/{f}", "x": x, "y": y,
                      "layer": "obstacle" if big else "decor", "collide": bool(big),
                      "shrink": SHRINK if big else 0.0})
    doc = {"version": 1, "arena": {"w": W, "h": H},
           "source": (f"ход 41: {name} из reports/step41/arena/grave/; кроп 1248×702+16+9 → 2560×1440; "
                      f"стены по пикселям фона; раскладка seed {lay['seed']}"),
           "placements": items}
    with open(os.path.join(folder, "placements.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    return {"name": name, "rect": rect, "seed": lay["seed"], "placements": len(items),
            "anchors": list(ANCHOR_FILES), "free": lay["reach"]["free"], "reach": lay["reach"]["reach"],
            "start": lay["reach"]["start"], "torches": torches(name)}


def stage_pack() -> None:
    sizes = sprite_sizes()
    report = []
    layouts = {}
    for name in ("ai1_v1", "ai1_v2", "ai1_v3"):
        rect = wall_rect(name)
        lay = build_layout(name, rect, sizes)
        layouts[name] = (rect, lay)
        info = write_pack(os.path.join(VARIANTS, name), name, rect, sizes, lay)
        report.append(info)
        print("variant", name, info["rect"], "seed", info["seed"], "предметов", info["placements"])
    rect, lay = layouts[MASTER]
    if os.path.isdir(GAME_PACK):
        shutil.rmtree(GAME_PACK)
    info = write_pack(GAME_PACK, MASTER, rect, sizes, lay)
    print("game pack", os.path.relpath(GAME_PACK, ROOT), info["placements"], "предметов")
    with open(os.path.join(HERE, "layout_report.json"), "w", encoding="utf-8") as fh:
        json.dump({"variants": report}, fh, ensure_ascii=False, indent=1, default=list)


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "upscale"
    if stage == "upscale":
        stage_upscale()
    elif stage == "mask":
        stage_mask()
    elif stage == "layout":
        stage_layout()
    elif stage == "pack":
        stage_pack()
    else:
        raise SystemExit(f"неизвестный этап: {stage}")
