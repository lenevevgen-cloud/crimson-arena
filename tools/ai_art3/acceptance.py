"""ai_art3 — приёмочный пайплайн спрайтов монстров (ход 10). Спрайты в игру НЕ внедряются этим скриптом.

Команды (из корня репо, PYTHONUTF8=1 SDL_VIDEODRIVER=dummy):
  python tools/ai_art3/acceptance.py check <каталог_поставки> <каталог_отчёта>
      нарезка по сетке → палитра → поля → уникальность walk → контраст к полу на всех 10 темах → отчёт
  python tools/ai_art3/acceptance.py selftest <каталог_отчёта>
      проверка пайплайна на существующих спрайтах ai_art2 (экспорт в PNG-листы, затем check)

Проверки (по бриф-правилам репо):
  1. Палитра: каждый непрозрачный пиксель — ядро ui2 P00–P11, M01–M14, контур P07, или смесь двух тонов
     (half-to-even, как в ui2/data/palette.json). Чёрного #000000 нет. Полупрозрачных пикселей нет (предупреждение).
  2. Поля: непрозрачный силуэт не ближе 3 px к краю ячейки.
  3. Walk-фазы: уникальных кадров (md5 RGBA) ≥ 4 — методика bomber (p5_bomber/hashes.txt).
  4. Контраст к полу: средний цвет спрайта и контур P07 к кольцу 6 px вокруг bbox на каждом полу
     (10 тем: уровни 1–10, все варианты floor_*) — порог ≥ 2:1.
  5. Размер: ячейка 52 (обычные) / 128 (босс), сетка без зазоров.
"""
import hashlib
import json
import os
import sys
from typing import Dict, List, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

import spec as SP  # noqa: E402

PALETTE_JSON = os.path.join(ROOT, "ui2", "data", "palette.json")


def _hex(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def core_palette() -> Dict[str, Tuple[int, int, int]]:
    """Ядро ui2 P00–P11 и M01–M14 из ui2/data/palette.json (без выдумок), код → RGB."""
    with open(PALETTE_JSON, encoding="utf-8") as fh:
        data = json.load(fh)
    out = {}
    for e in data["palette"]:
        code = e["code"]
        if code.startswith("P") or code.startswith("M"):
            out[code] = _hex(e["hex"])
    return out


def allowed_colors() -> set:
    """Арт-палитра: ядро без ART_EXCLUDED (P08/P09/P10) + смеси двух тонов t=0.5 (round half-to-even)."""
    core = core_palette()
    base = [rgb for code, rgb in sorted(core.items()) if code not in SP.ART_EXCLUDED]
    allowed = set(base)
    for i in range(len(base)):
        for j in range(i + 1, len(base)):
            a, b = base[i], base[j]
            allowed.add(tuple(round((a[k] + b[k]) / 2.0) for k in range(3)))
    allowed.add(SP.CONTOUR_RGB)
    return allowed


def slice_sheet(path: str, cell: int, rows: List[Tuple[str, int]]) -> Dict[str, List[pygame.Surface]]:
    """Нарезка PNG-листа по сетке: строка = состояние (порядок rows), столбец = кадр."""
    sheet = pygame.image.load(path)
    w, h = sheet.get_size()
    need_h = cell * len(rows)
    need_w = cell * max(n for _, n in rows)
    if w < need_w or h < need_h:
        raise ValueError(f"{os.path.basename(path)}: лист {w}×{h} меньше сетки {need_w}×{need_h}")
    out: Dict[str, List[pygame.Surface]] = {}
    for r, (state, count) in enumerate(rows):
        frames = []
        for c in range(count):
            fr = pygame.Surface((cell, cell), pygame.SRCALPHA)
            fr.blit(sheet, (0, 0), pygame.Rect(c * cell, r * cell, cell, cell))
            frames.append(fr)
        out[state] = frames
    return out


def _bbox(surf: pygame.Surface) -> Tuple[int, int, int, int]:
    r = surf.get_bounding_rect()
    return r.x, r.y, r.right, r.bottom


def check_palette(frame: pygame.Surface, allowed: set) -> Tuple[List[Tuple[int, int, int]], int, int]:
    """Вернуть (чужие цвета, число полупрозрачных, число #000000)."""
    bad = {}
    semi = 0
    black = 0
    w, h = frame.get_size()
    for y in range(h):
        for x in range(w):
            c = frame.get_at((x, y))
            if c.a == 0:
                continue
            if 0 < c.a < 255:
                semi += 1
            rgb = (c.r, c.g, c.b)
            if rgb == (0, 0, 0):
                black += 1
            if rgb not in allowed:
                bad[rgb] = bad.get(rgb, 0) + 1
    return sorted(bad, key=lambda k: -bad[k]), semi, black


def check_margin(frame: pygame.Surface) -> int:
    """Минимальный отступ непрозрачного силуэта от края ячейки (px). Нет силуэта — 0."""
    x0, y0, x1, y1 = _bbox(frame)
    if x1 <= x0 or y1 <= y0:
        return 0
    w, h = frame.get_size()
    return min(x0, y0, w - x1, h - y1)


def walk_hashes(frames: List[pygame.Surface]) -> List[str]:
    return [hashlib.md5(pygame.image.tobytes(f, "RGBA")).hexdigest()[:10] for f in frames]


def _lum(c) -> float:
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b) -> float:
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def floor_tiles_by_theme() -> Dict[str, List[pygame.Surface]]:
    """Полы всех 10 тем: тайлы floor_* уровней 1–10 (как в игре: assets.level_tileset)."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import assets as A
    bundle = A.generate_all_assets()
    out: Dict[str, List[pygame.Surface]] = {}
    for lvl in range(1, 11):
        theme = A.theme_for_level(lvl)
        tiles = A.level_tileset(bundle, lvl)
        if theme in out:
            continue
        out[theme] = [tiles[k] for k in sorted(tiles) if k.startswith("floor_")]
    return out


def contrast_to_floors(frame: pygame.Surface, floors: Dict[str, List[pygame.Surface]], min_alpha: int = 255) -> Dict[str, float]:
    """Для каждой темы — худший контраст: средний цвет спрайта и контур P07 к полу.

    Пол — кольцо 6 px вокруг bbox в координатах тайла. Если кольцо не помещается в тайл (крупный слой
    телеграфа/радиуса), пол — средний цвет всего тайла. Пустой фон → 0.0 (провал, не PASS).
    """
    x0, y0, x1, y1 = _bbox(frame)
    if x1 <= x0 or y1 <= y0:
        return {t: 0.0 for t in floors}
    sprite_px = [frame.get_at((x, y)) for y in range(y0, y1) for x in range(x0, x1) if frame.get_at((x, y)).a >= min_alpha]
    if not sprite_px:
        return {t: 0.0 for t in floors}
    mean = tuple(sum(c[i] for c in sprite_px) // len(sprite_px) for i in range(3))
    has_contour = any((c.r, c.g, c.b) == SP.CONTOUR_RGB for c in sprite_px)
    bw, bh = x1 - x0, y1 - y0
    out: Dict[str, float] = {}
    for theme, tiles in floors.items():
        worst = 99.0
        for tile in tiles:
            tw, th = tile.get_size()
            cx, cy = tw // 2, th // 2
            ring = []
            for y in range(max(0, cy - bh // 2 - 6), min(th, cy + bh // 2 + 6)):
                for x in range(max(0, cx - bw // 2 - 6), min(tw, cx + bw // 2 + 6)):
                    if cx - bw // 2 <= x < cx + bw // 2 and cy - bh // 2 <= y < cy + bh // 2:
                        continue
                    c = tile.get_at((x, y))
                    ring.append((c.r, c.g, c.b))
            if ring:
                fl = tuple(sum(c[i] for c in ring) // len(ring) for i in range(3))
            else:  # кольцо не помещается в тайл — средний цвет тайла
                px = [tile.get_at((x, y)) for y in range(th) for x in range(tw)]
                fl = tuple(sum(c[i] for c in px) // len(px) for i in range(3))
            worst = min(worst, contrast(mean, fl))
            if has_contour:
                worst = min(worst, contrast(SP.CONTOUR_RGB, fl))
        out[theme] = worst
    return out


def slice_strip(path: str, count: int, size: int) -> List[pygame.Surface]:
    """Полоса кадров квадратом size×size (слой эффекта)."""
    sheet = pygame.image.load(path)
    w, h = sheet.get_size()
    if h != size or w < count * size:
        raise ValueError(f"{os.path.basename(path)}: полоса {w}×{h}, нужно {count}×{size}×{size}")
    frames = []
    for c in range(count):
        fr = pygame.Surface((size, size), pygame.SRCALPHA)
        fr.blit(sheet, (0, 0), pygame.Rect(c * size, 0, size, size))
        frames.append(fr)
    return frames


def visible_share(telegraph: pygame.Surface, body: pygame.Surface) -> float:
    """Доля непрозрачных пикселей телеграфа, не закрытых телом (тело — по центру ячейки телеграфа)."""
    tw, th = telegraph.get_size()
    bw, bh = body.get_size()
    ox, oy = (tw - bw) // 2, (th - bh) // 2
    total = vis = 0
    for y in range(th):
        for x in range(tw):
            if telegraph.get_at((x, y)).a == 0:
                continue
            total += 1
            bx, by = x - ox, y - oy
            covered = 0 <= bx < bw and 0 <= by < bh and body.get_at((bx, by)).a > 0
            if not covered:
                vis += 1
    return vis / total if total else 0.0


TELEGRAPH_ZONE_PAD = 2  # область телеграфа = bbox пикселей, отличающихся от покоя, +2 px (решение автора, ход 15)


def telegraph_zone(telegraph: pygame.Surface, idle: pygame.Surface):
    """bbox области телеграфа (x0, y0, x1, y1) в пределах кадра; None — если кадр не отличается от покоя."""
    tw, th = telegraph.get_size()
    a = pygame.image.tobytes(telegraph, "RGBA")
    b = pygame.image.tobytes(idle, "RGBA")
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    for i in range(tw * th):
        pa = a[4 * i:4 * i + 4]
        pb = b[4 * i:4 * i + 4]
        if pa == pb or (pa[3] == 0 and pb[3] == 0):
            continue
        x, y = i % tw, i // tw
        x0, x1 = min(x0, x), max(x1, x)
        y0, y1 = min(y0, y), max(y1, y)
    if x1 < 0:
        return None
    return (max(0, x0 - TELEGRAPH_ZONE_PAD), max(0, y0 - TELEGRAPH_ZONE_PAD),
            min(tw - 1, x1 + TELEGRAPH_ZONE_PAD), min(th - 1, y1 + TELEGRAPH_ZONE_PAD))


def visible_share_zone(telegraph: pygame.Surface, idle: pygame.Surface) -> float:
    """Видимость телеграфа В ОБЛАСТИ телеграфа (bbox +2 px): доля пикселей области, отличных от покоя,
    которые лежат вне силуэта покоя (α=0 в кадре покоя). Порог ≥ 80% — к этой области, не к полному кадру.
    Примечание (ход 15): отличия от покоя по определению лежат внутри своего bbox, поэтому значение совпадает
    с полнокадровым visible_share_body; различие в том, что порог теперь фиксирован на области телеграфа."""
    zone = telegraph_zone(telegraph, idle)
    if zone is None:
        return 0.0
    x0, y0, x1, y1 = zone
    tw = telegraph.get_width()
    a = pygame.image.tobytes(telegraph, "RGBA")
    b = pygame.image.tobytes(idle, "RGBA")
    delta = vis = 0
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            i = 4 * (y * tw + x)
            pa, pb = a[i:i + 4], b[i:i + 4]
            if pa == pb or (pa[3] == 0 and pb[3] == 0):
                continue
            delta += 1
            if pb[3] == 0:
                vis += 1
    return vis / delta if delta else 0.0


def visible_share_body(telegraph: pygame.Surface, idle: pygame.Surface) -> float:
    """Режим «эффекты в теле» (ИИ3, ход 14): видимость телеграфа по ПОЛНОМУ кадру.

    Телеграф = пиксели кадра телеграфа, которые отличаются от кадра покоя той же роли (цвет или α).
    Видимы — те из них, что лежат ВНЕ силуэта покоя (α=0 в кадре покоя). Доля видимых ≥ 80% (порог не менять).
    Ограничение: изменение позы тоже попадает в «телеграф» — завышает знаменатель; см. REPORT_check.
    """
    a = pygame.image.tobytes(telegraph, "RGBA")
    b = pygame.image.tobytes(idle, "RGBA")
    if len(a) != len(b):
        raise ValueError("кадры разного размера")
    ta = [a[i:i + 4] for i in range(0, len(a), 4)]
    ib = [b[i:i + 4] for i in range(0, len(b), 4)]
    delta = vis = 0
    for pa, pb in zip(ta, ib):
        if pa == pb:
            continue
        if pa[3] == 0 and pb[3] == 0:  # оба прозрачны — не телеграф
            continue
        delta += 1
        if pb[3] == 0:
            vis += 1
    return vis / delta if delta else 0.0


def check_effect(role: str, state: str, count: int, size: int, frames: List[pygame.Surface], body: pygame.Surface,
                 floors, allowed) -> dict:
    st = {"frames": len(frames), "size": size, "bad_colors": [], "black": 0, "min_contrast": None,
          "worst_theme": None, "visible": None}
    for f in frames:
        bad, _semi, black = check_palette(f, allowed)
        st["bad_colors"] += bad
        st["black"] += black
    st["bad_colors"] = sorted(set(st["bad_colors"]))
    worst = (99.0, None)
    for f in frames:  # слой эффекта полупрозрачен: цвет — по всем непустым пикселям (α>0)
        for theme, v in contrast_to_floors(f, floors, min_alpha=1).items():
            if v < worst[0]:
                worst = (v, theme)
    st["min_contrast"] = round(worst[0], 2)
    st["worst_theme"] = worst[1]
    fails = []
    if state in SP.TELEGRAPH_STATES:
        if st["min_contrast"] < SP.MIN_TELEGRAPH_CONTRAST:
            fails.append(f"{state}: контраст {st['min_contrast']} < {SP.MIN_TELEGRAPH_CONTRAST} ({worst[1]})")
        vis = min(visible_share(f, body) for f in frames)
        st["visible"] = round(vis, 2)
        if vis < SP.MIN_TELEGRAPH_VISIBLE:
            fails.append(f"{state}: видимая доля {st['visible']} < {SP.MIN_TELEGRAPH_VISIBLE}")
    if st["bad_colors"]:
        fails.append(f"{state}: цвета вне арт-палитры: {len(st['bad_colors'])}")
    if st["black"]:
        fails.append(f"{state}: #000000 пикселей: {st['black']}")
    return {"states": st, "fails": fails}


def check_role(role: str, sheet_path: str, report_dir: str, floors, allowed) -> dict:
    cell = SP.cell_for(role)
    rows = SP.states_for(role)
    res = {"role": role, "file": os.path.basename(sheet_path), "cell": cell, "states": {}, "fails": []}
    frames_by_state = slice_sheet(sheet_path, cell, rows)
    for state, frames in frames_by_state.items():
        st = {"frames": len(frames), "bad_colors": [], "semi": 0, "black": 0, "min_margin": 99,
              "unique": None, "hashes": [], "min_contrast": None, "worst_theme": None}
        for f in frames:
            bad, semi, black = check_palette(f, allowed)
            st["bad_colors"] += bad
            st["semi"] += semi
            st["black"] += black
            st["min_margin"] = min(st["min_margin"], check_margin(f))
        st["bad_colors"] = sorted(set(st["bad_colors"]))
        if state in SP.WALK_STATES:
            hs = walk_hashes(frames)
            st["hashes"] = hs
            st["unique"] = len(set(hs))
            if st["unique"] < SP.MIN_UNIQUE_WALK:
                res["fails"].append(f"{state}: уникальных {st['unique']} < {SP.MIN_UNIQUE_WALK}")
        worst = (99.0, None)
        for f in frames:
            for theme, v in contrast_to_floors(f, floors).items():
                if v < worst[0]:
                    worst = (v, theme)
        st["min_contrast"] = round(worst[0], 2)
        st["worst_theme"] = worst[1]
        if st["min_contrast"] < SP.MIN_CONTRAST_TO_FLOOR:
            msg = f"{state}: контраст {st['min_contrast']} < {SP.MIN_CONTRAST_TO_FLOOR} ({worst[1]})"
            if role in SP.E3_STATES and SP.E3_BODY_CONTRAST_WAIVED and state not in SP.TELEGRAPH_STATES:
                res.setdefault("waived", []).append(msg + " — " + SP.E3_WAIVER_NOTE)
            else:
                res["fails"].append(msg)
        if st["bad_colors"]:
            res["fails"].append(f"{state}: цвета вне арт-палитры: {len(st['bad_colors'])}")
        if st["black"]:
            res["fails"].append(f"{state}: #000000 пикселей: {st['black']}")
        if st["min_margin"] < SP.MIN_MARGIN_PX:
            res["fails"].append(f"{state}: поле {st['min_margin']} px < {SP.MIN_MARGIN_PX}")
        if role in SP.E3_STATES and state == SP.E3_TELEGRAPH_STATE:
            idle0 = frames_by_state[rows[0][0]][0]
            vis = min(visible_share_zone(f, idle0) for f in frames)
            st["visible"] = round(vis, 2)
            st["visible_full_frame"] = round(min(visible_share_body(f, idle0) for f in frames), 2)
            acc = SP.E3_ACCEPTED_DEVIATIONS.get(role)
            if vis < SP.MIN_TELEGRAPH_VISIBLE and acc is not None and vis >= acc - SP.E3_ACCEPTED_TOLERANCE:
                # accepted_deviation (ход 18): порог не меняется, отклонение — в отчёте со значением
                res.setdefault("accepted", []).append(
                    f"{state}: видимая доля телеграфа {st['visible']} < {SP.MIN_TELEGRAPH_VISIBLE} — "
                    f"accepted_deviation (решение автора, ход 18; записано {acc})")
            elif vis < SP.MIN_TELEGRAPH_VISIBLE:
                res["fails"].append(f"{state}: видимая доля телеграфа (в области телеграфа +2 px) {st['visible']} < {SP.MIN_TELEGRAPH_VISIBLE}")
        if st["semi"]:  # предупреждение, не провал: полупрозрачные крылья/мембраны — по DESIGN.md
            res.setdefault("warnings", []).append(f"{state}: полупрозрачных пикселей: {st['semi']} (проверить по DESIGN)")
        res["states"][state] = st
    # слои эффектов
    body_idle = frames_by_state[rows[0][0]][0]
    res["effects"] = {}
    for state, count, size in SP.effects_for(role):
        path = os.path.join(os.path.dirname(sheet_path), f"{role}_fx_{state}.png")
        if not os.path.exists(path):
            res["fails"].append(f"нет слоя эффекта {state} ({os.path.basename(path)})")
            continue
        try:
            frames = slice_strip(path, count, size)
        except ValueError as exc:
            res["fails"].append(str(exc))
            continue
        r = check_effect(role, state, count, size, frames, body_idle, floors, allowed)
        res["effects"][state] = r["states"]
        res["fails"] += r["fails"]
    res["status"] = "PASS" if not res["fails"] else "FAIL"
    return res


def write_report(results: List[dict], report_dir: str, title: str) -> str:
    os.makedirs(report_dir, exist_ok=True)
    lines = [f"# {title}", "", "| роль | состояние | кадров | уник. walk | контраст min | тема | поле min | палитра вне ядра | итог |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        for state, st in r["states"].items():
            uniq = "" if st["unique"] is None else str(st["unique"])
            lines.append(f"| {r['role']} | {state} | {st['frames']} | {uniq} | {st['min_contrast']} | "
                         f"{st['worst_theme']} | {st['min_margin']} | {len(st['bad_colors'])} | {r['status']} |")
    for r in results:
        for state, st in r.get("effects", {}).items():
            vis = "" if st.get("visible") is None else str(st["visible"])
            lines.append(f"| {r['role']} | fx:{state} | {st['frames']} | — | {st['min_contrast']} | "
                         f"{st['worst_theme']} | — | {len(st['bad_colors'])} | видимая доля {vis or '—'} |")
    lines += ["", "## Провалы", ""]
    for r in results:
        for f in r["fails"]:
            lines.append(f"- {r['role']}: {f}")
    for r in results:
        for w in r.get("warnings", []):
            lines.append(f"- предупреждение — {r['role']}: {w}")
    if all(not r["fails"] for r in results):
        lines.append("- провалов нет")
    path = os.path.join(report_dir, "REPORT_check.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(os.path.join(report_dir, "check.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=1, default=str)
    return path


def run_check(src_dir: str, report_dir: str, title: str, roles=None) -> List[dict]:
    floors = floor_tiles_by_theme()
    allowed = allowed_colors()
    results = []
    for role in (list(SP.STATES) if roles is None else roles):
        path = os.path.join(src_dir, f"{role}.png")
        if not os.path.exists(path):
            results.append({"role": role, "file": "—", "cell": 0, "states": {}, "fails": ["файл не передан"],
                            "status": "NO_FILE"})
            continue
        results.append(check_role(role, path, report_dir, floors, allowed))
    write_report(results, report_dir, title)
    return results


def main(argv: List[str]) -> int:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    pygame.init()
    pygame.display.set_mode((1280, 720))
    if len(argv) >= 4 and argv[1] == "check":
        res = run_check(argv[2], argv[3], "ai_art3 — приёмка спрайтов")
        bad = [r for r in res if r["status"] != "PASS"]
        print("\n".join(f"{r['role']}: {r['status']}" for r in res))
        return 1 if bad else 0
    if len(argv) >= 4 and argv[1] == "check-e3":  # ИИ3: роли e3_* (эффекты в теле)
        res = run_check(argv[2], argv[3], "ai_art3 — приёмка ИИ3 (эффекты в теле)", roles=list(SP.E3_STATES))
        bad = [r for r in res if r["status"] != "PASS"]
        print("\n".join(f"{r['role']}: {r['status']}" for r in res))
        return 1 if bad else 0
    if len(argv) >= 2 and argv[1] == "selftest":  # selftest <каталог_отчёта> — необязательный аргумент
        import selftest_ai2
        return selftest_ai2.run(argv[2] if len(argv) >= 3 else os.path.join(ROOT, "reports", "step30.3", "ai_art3_pipeline"))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
