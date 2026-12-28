"""Чек-скрипт визуала W1.2 (общий для срезов 1 и 2).

Запуск: /tmp/venv_arena/bin/python reports/step30.3/w1_2/check_visual.py <slice1|slice2>
Вход: reports/step30.3/w1_2/<slice>/{before,after}/L*.png и bg_L*.png (frames_levels.py).
Выход: reports/step30.3/w1_2/<slice>/check_visual_table.md

Метрики (решения автора):
1. Контраст силуэта к полу (WCAG, средние цвета спрайта и кольца пола 6 px), порог ≥ 2:1 (RULE).
   Маска спрайта = |Δ| ≥ 12 между кадром с монстрами и кадром без монстров (bg_L*.png).
   Тень летящего — отдельный слой juice под монстром, не часть силуэта (решение автора, W1.2a): маска и цвет
   спрайта берутся из контрольного прохода L*_ns.png (те же монстры, тень подменена прозрачной; frames_levels.py).
   Тот же контрольный кадр — для окклюзии телеграфов. Исключённая тень считается и выводится по уровням.
2. Касание границы окна слота (±64 px), перекрытие bbox соседей, спилл вне окон.
3. Телеграфы (пиксельно, решение автора 3): каждый телеграф рисуется реальным кодом игры на фоне без монстров
   (Monster._draw_telegraph для boss: nova, summon, charge; monsters_new: пунктир Веспы, маркер Рыхлителя, круг
   Резонатора). Видимые пиксели = телеграф минус маска спрайтов «после», вне окна своего слота.
   - контраст ключевого цвета телеграфа к полу ≥ 2:1 (ключевой цвет: точный цвет линии/кольца; заливка —
     декоративная, в контраст не входит);
   - видимая доля ≥ 80% (решение автора 2).
   Строка с видимой долей < 80% помечается «артефакт раскладки, не FAIL», если перекрытие создано спрайтами
   ПРОБНОЙ раскладки (соседи слотов, в которых стоит монстр в тестовой сцене); в таблице указаны перекрывшие слоты.
   Реальные игровые позиции этой проверкой не воспроизводятся — их проверяет живой прогон автора (решение 3).
"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import monsters as MO  # noqa: E402
import monsters_new as MN  # noqa: E402

LAYOUTS = {
    "slice1": (
        ["shield", "spitter", "toxic", "tank", "buffer", "zombie"],
        [(230, 230), (430, 230), (640, 230), (850, 230), (1050, 230), (640, 470)],
    ),
    "slice2": (
        ["shield", "spitter", "toxic", "tank", "buffer", "zombie", "burrower", "collector", "wasp", "resonator"],
        [(230, 230), (430, 230), (640, 230), (850, 230), (1050, 230),
         (640, 470), (230, 470), (430, 470), (850, 470), (1050, 470)],
    ),
}
WIN = 64
DIFF = 12
RULE = 2.0
TG_VIS_RULE = 0.8
TG_PHASES = (0.0, 0.5, 0.9)  # доля прошедшего времени телеграфа
TG_OFFSET = 120  # телеграф Веспы: точка на полу в 120 px от тела (синтетическая)
MARK_OFFSET = MN.BURROW_BLAST_R  # маркер Рыхлителя: центр на 70 px (синтетически)
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
BOSS_KINDS = {"nova": (216, 129, 143), "summon": (190, 120, 255), "charge": (221, 126, 121)}  # как в monsters.py
MN_KEY = {"wasp": MN.WASP_TELE_COLOR, "burrower": (255, 140, 40), "resonator": MN.RES_RING_RGB}


def lum(rgb):
    c = np.asarray(rgb, dtype=float) / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def arr(surf):
    return pygame.surfarray.array3d(surf).astype(np.int16).transpose(1, 0, 2)  # (y, x, rgb)


def window(sx, sy, w, h):
    x0, x1 = max(0, sx - WIN), min(w, sx + WIN)
    y0, y1 = max(0, sy - WIN), min(h, sy + WIN)
    m = np.zeros((h, w), dtype=bool)
    m[y0:y1, x0:x1] = True
    return m


def analyse_sprites(mode, types, slots):
    rows, overlaps = [], []
    for level in range(1, 11):
        fg = arr(pygame.image.load(os.path.join(HERE, slice_dir, mode, f"L{level:02d}_ns.png")))  # без тени
        bg = arr(pygame.image.load(os.path.join(HERE, slice_dir, mode, f"bg_L{level:02d}.png")))
        diff = np.abs(fg - bg).sum(axis=2) >= DIFF
        h, w = diff.shape
        boxes, covered = [], np.zeros_like(diff)
        for mtype, (sx, sy) in zip(types, slots):
            win = window(sx, sy, w, h)
            covered |= win
            m = diff & win
            ys, xs = np.nonzero(m)
            if len(xs) == 0:
                rows.append((level, mtype, 0, 0, 0, None, "FAIL", "—"))
                boxes.append(None)
                continue
            bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
            boxes.append((bx0, by0, bx1, by1))
            ring = np.zeros_like(diff)
            ring[max(0, by0 - 6):min(h, by1 + 7), max(0, bx0 - 6):min(w, bx1 + 7)] = True
            ring &= ~m
            s_rgb = fg[m].mean(axis=0)
            f_rgb = bg[ring].mean(axis=0) if ring.any() else bg[m].mean(axis=0)
            cr = ratio(s_rgb, f_rgb)
            touch = (bx0 == 0 or by0 == 0 or bx1 == w - 1 or by1 == h - 1)  # касание края кадра
            rows.append((level, mtype, int(m.sum()), int(bx1 - bx0 + 1), int(by1 - by0 + 1), round(cr, 2),
                         "PASS" if cr >= RULE else "FAIL", "да" if touch else "нет"))
        n = 0
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a and b and not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]):
                    n += 1
        spill = int((diff & ~covered).sum())
        overlaps.append((level, spill, n, "PASS" if spill == 0 and n == 0 else "FAIL"))
    return rows, overlaps


def shadow_audit(mode):
    """Пикселей тени, исключённых из маски, по уровням: отличие L*.png (с тенью) от L*_ns.png (без тени)."""
    out = []
    for level in range(1, 11):
        full = arr(pygame.image.load(os.path.join(HERE, slice_dir, mode, f"L{level:02d}.png")))
        ns = arr(pygame.image.load(os.path.join(HERE, slice_dir, mode, f"L{level:02d}_ns.png")))
        out.append((level, int((np.abs(full - ns).sum(axis=2) > 0).sum())))
    return out


def telegraph_cases(types, slots):
    """Кейсы телеграфов на каждом слоте: (слот, вид, ключевой цвет, функция рисования(surf, sx, sy), синт. точка)."""
    cases = []
    for idx, (mtype, (sx, sy)) in enumerate(zip(types, slots)):
        for kind in ("nova", "summon"):
            for ph in TG_PHASES:
                cases.append((mtype, idx, kind, BOSS_KINDS[kind], ("boss", kind, ph, (1, 0)), sx, sy))
        for d in DIRS:
            for ph in TG_PHASES:
                cases.append((mtype, idx, "charge", BOSS_KINDS["charge"], ("boss", "charge", ph, d), sx, sy))
        for d in DIRS:
            cases.append((mtype, idx, "wasp", MN_KEY["wasp"], ("wasp", d), sx, sy))
        for d in DIRS:
            cases.append((mtype, idx, "burrower", MN_KEY["burrower"], ("burrower", d), sx, sy))
        for ph in TG_PHASES:
            cases.append((mtype, idx, "resonator", MN_KEY["resonator"], ("resonator", ph), sx, sy))
    return cases


def draw_case(surf, spec, sx, sy):
    kind = spec[0]
    if kind == "boss":
        _, k, ph, d = spec
        m = MO.Monster("boss", float(sx), float(sy), hp_scale=1.0, speed_scale=1.0)
        m.tg_left = {k: MO.BOSS_TELEGRAPH_S * (1.0 - ph)}
        m.tg_dir = d
        m._draw_telegraph(surf, sx, sy)
    elif kind == "wasp":
        d = spec[1]
        m = MO.Monster("wasp", float(sx), float(sy), hp_scale=1.0, speed_scale=1.0)
        m.nstate.phase = "tele"
        m.nstate.tx, m.nstate.ty = sx + d[0] * TG_OFFSET, sy + d[1] * TG_OFFSET
        MN.draw_wasp_telegraph(m, surf, 0.0, 0.0, sx, sy - int(MN.WASP_Z))  # тело в полёте, как в бою
    elif kind == "burrower":
        d = spec[1]
        m = MO.Monster("burrower", float(sx), float(sy), hp_scale=1.0, speed_scale=1.0)
        m.nstate.phase = "warn"
        m.nstate.tx, m.nstate.ty = sx + d[0] * MARK_OFFSET, sy + d[1] * MARK_OFFSET
        MN.draw_burrower_telegraph(m, surf, 0.0, 0.0)
    elif kind == "resonator":
        _, ph = spec
        m = MO.Monster("resonator", float(sx), float(sy), hp_scale=1.0, speed_scale=1.0)
        m.nstate.phase = "charge"
        m.nstate.t = MN.RES_CHARGE_S * (1.0 - ph)
        MN.draw_resonator_telegraph(m, surf, sx, sy)


def analyse_telegraphs(mode, types, slots):
    out = {}  # (уровень, вид) -> dict(min_c, min_v, art, fail_v, n)
    for level in range(1, 11):
        fg = arr(pygame.image.load(os.path.join(HERE, slice_dir, mode, f"L{level:02d}_ns.png")))  # без тени
        bg_surf = pygame.image.load(os.path.join(HERE, slice_dir, mode, f"bg_L{level:02d}.png"))
        bg = arr(bg_surf)
        sprites = np.abs(fg - bg).sum(axis=2) >= DIFF
        h, w = sprites.shape
        slot_windows = [window(sx, sy, w, h) for sx, sy in slots]
        for mtype, idx, kind, key_rgb, spec, sx, sy in telegraph_cases(types, slots):
            surf = bg_surf.copy()
            draw_case(surf, spec, sx, sy)
            t_mask = np.abs(arr(surf) - bg).sum(axis=2) > 0
            n = int(t_mask.sum())
            if n == 0:
                continue
            floor = t_mask & ~sprites
            f_rgb = bg[floor].mean(axis=0) if floor.any() else bg[t_mask].mean(axis=0)
            c = ratio(key_rgb, f_rgb)
            own = slot_windows[idx]
            hid_mask = t_mask & sprites & ~own
            hid = int(hid_mask.sum())
            vis = 1.0 - hid / n
            occluders = [types[j] for j, win in enumerate(slot_windows) if j != idx and (hid_mask & win).any()]
            rec = out.setdefault((level, kind), {"c": 99.0, "v": 1.0, "art": 0, "fail": 0, "n": 0, "occ": set()})
            rec["n"] += 1
            rec["c"] = min(rec["c"], c)
            rec["v"] = min(rec["v"], vis)
            if vis < TG_VIS_RULE:
                if occluders:
                    rec["art"] += 1
                    rec["occ"].update(occluders)
                else:
                    rec["fail"] += 1
    return out


def main(slice_name):
    global slice_dir
    slice_dir = slice_name
    types, slots = LAYOUTS[slice_name]
    lines = [f"# Чек-скрипт визуала, {slice_name} (W1.2)", "",
             f"Порог контраста спрайта: ≥ {RULE}:1 (WCAG). Маска: |Δ| ≥ {DIFF}; окно слота ±{WIN} px.",
             f"Телеграф: контраст ключевого цвета ≥ {RULE}:1; видимая доля ≥ {int(TG_VIS_RULE * 100)}%; "
             "строки с долей ниже порога и перекрытием только от соседей пробной раскладки — «артефакт раскладки, не FAIL».",
             ""]
    summary = []
    for mode in ("before", "after"):
        rows, overlaps = analyse_sprites(mode, types, slots)
        lines.append(f"## Спрайты: {mode}\n")
        lines.append("| уровень | тип | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края кадра |")
        lines.append("|---|---|---|---|---|---|---|---|")
        fails = 0
        for r in rows:
            fails += r[6] == "FAIL"
            lines.append(f"| L{r[0]:02d} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5] if r[5] is not None else '—'} | {r[6]} | {r[7]} |")
        lines.append("\nТень исключена из маски (отличие L*.png от L*_ns.png), пикс.:\n")
        lines.append("| " + " | ".join(f"L{lv:02d}" for lv, _ in shadow_audit(mode)) + " |")
        lines.append("|" + "---|" * 10)
        lines.append("| " + " | ".join(str(n) for _, n in shadow_audit(mode)) + " |")
        lines.append("\nСпилл вне окон и перекрытие bbox соседей:\n")
        lines.append("| уровень | спилл, пикс. | перекрытий bbox | итог |")
        lines.append("|---|---|---|---|")
        for o in overlaps:
            fails += o[3] == "FAIL"
            lines.append(f"| L{o[0]:02d} | {o[1]} | {o[2]} | {o[3]} |")
        summary.append(f"- спрайты {mode}: строк {len(rows)}, FAIL {fails - sum(o[3] == 'FAIL' for o in overlaps)}; "
                       f"спилл/перекрытие FAIL {sum(o[3] == 'FAIL' for o in overlaps)}.")
        lines.append("")
    for mode in ("before", "after"):
        tg = analyse_telegraphs(mode, types, slots)
        lines.append(f"## Телеграфы (пиксельно): {mode}\n")
        lines.append("| уровень | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |")
        lines.append("|---|---|---|---|---|---|---|")
        t_fail = t_art = 0
        for (level, kind) in sorted(tg):
            r = tg[(level, kind)]
            ok_c = r["c"] >= RULE
            if r["fail"] or not ok_c:
                status = "FAIL"
                t_fail += 1
            elif r["art"]:
                status = f"артефакт раскладки, не FAIL (перекрыли: {', '.join(sorted(r['occ']))})"
                t_art += 1
            else:
                status = "PASS"
            vis = round(r["v"], 3)
            lines.append(f"| L{level:02d} | {kind} | {round(r['c'], 2)} | {'PASS' if ok_c else 'FAIL'} | {vis} | {r['n']} | {status} |")
        summary.append(f"- телеграфы {mode}: строк {len(tg)}, FAIL {t_fail}, артефакт раскладки {t_art}.")
        lines.append("")
    lines += ["## Итог", ""] + summary + [""]
    path = os.path.join(HERE, slice_name, "check_visual_table.md")
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(summary))
    print("saved", path)


if __name__ == "__main__":
    main(sys.argv[1])
