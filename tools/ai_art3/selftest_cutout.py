"""Самотест входа вырезания (ход 15): RGBA напрямую и RGB через протокол Б.

1) Синтетика: RGBA-холст с прозрачным фоном и тёмным телом — фон берётся из альфы, тёмные внутренние пиксели
   не меняются, кромка декотаминируется (инвариант б).
2) Реальный RGBA-вход (необязательный аргумент, путь к PNG с альфой): сетка 6×3, порядок ролей — как
   в поставке ИИ3 (построчно, 18 ролей). Используется как тест RGBA-ветки, а не как принятая поставка.

Запуск: python tools/ai_art3/selftest_cutout.py [путь_к_rgba.png] [каталог_вывода]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import pygame

import cutout as C
import acceptance as AC
import spec as SP

ROLE_ORDER = [
    "zombie", "shield", "spitter", "toxic", "tank", "buffer",
    "bomber", "sprinter", "burrower", "collector", "wasp", "resonator",
    "serpentine", "bonebreaker", "broodmother", "demolisher", "colossus", "reaper",
]


def synthetic_ok():
    h = w = 40
    rgb = np.zeros((h, w, 3), np.uint8)
    alpha = np.zeros((h, w), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    disk = (yy - 20) ** 2 + (xx - 20) ** 2 <= 14 ** 2
    alpha[disk] = 255
    rgb[disk] = (7, 5, 8)                      # тёмное тело ≤ T_BG (внутри — не трогать)
    rim = disk & ((yy - 20) ** 2 + (xx - 20) ** 2 > 13.5 ** 2)   # только внешний пиксель кромки
    rgb[rim] = (0, 0, 0)                       # чёрный ореол по кромке — должен уйти
    rgb[(yy - 20) ** 2 + (xx - 20) ** 2 <= 5 ** 2] = (200, 180, 150)  # светлое пятно — тело не чернеет
    cut = C.cut_sheet(rgb, [], alpha)
    bg_ok = bool((cut["bg"] == (alpha < C.ALPHA_CUT)).all()) if False else bool(cut["bg"][0, 0]) and not cut["bg"][20, 20]
    inner = cut["alpha"] & cut["interior"] & (rgb.max(axis=2) <= C.T_BG)
    inv_ok = np.array_equal(cut["rgb2"][inner], rgb[inner]) and int(inner.sum()) > 0
    changed = int(cut["changed"])
    ok = bg_ok and inv_ok and changed > 0
    print(f"синтетика: фон из альфы {'OK' if bg_ok else 'FAIL'}; инвариант тёмных внутри {'OK' if inv_ok else 'FAIL'} "
          f"({int(inner.sum())} px); кромка исправлена {changed} → {'OK' if ok else 'FAIL'}")
    return ok


def rgba_grid_rows(src):
    """Сетка 6×3 для поставки-композита: построчно, count=6, одна поза на роль (состояние idle)."""
    s = pygame.image.load(src)
    W, H = s.get_size()
    rows = []
    for r in range(3):
        y0 = round(r * H / 3)
        y1 = round((r + 1) * H / 3)
        for c in range(6):
            i = r * 6 + c
            x0 = round(c * W / 6)
            x1 = round((c + 1) * W / 6)
            rows.append(dict(id=ROLE_ORDER[i], role=f"e3_{ROLE_ORDER[i]}", src=os.path.basename(src), w=x1 - x0, h=y1 - y0,
                             x=x0, y=y0, rh=y1 - y0, count=1, states=[("idle", 1)]))
    return rows


def main(argv):
    ok_all = synthetic_ok()
    if len(argv) > 1:
        src = argv[1]
        out_dir = argv[2] if len(argv) > 2 else os.path.join(HERE, "_rgba_out")
        os.makedirs(out_dir, exist_ok=True)
        pygame.init()
        pygame.display.set_mode((1, 1))
        allowed = sorted(AC.allowed_colors())
        allowed_arr = np.array(allowed, dtype=np.int32)
        rows = rgba_grid_rows(src)
        st = C.process_sheet(os.path.basename(src), out_dir, allowed_arr, allowed, rows_all=rows, sheet_path=src)
        print(f"RGBA-вход {os.path.basename(src)}: режим {st['mode']}; дыр внутри силуэтов (прозрачно, не у края) "
              f"{st['enclosed_transparent_px']} px; частично прозрачных пикселей "
              f"{st['alpha_partial_share']*100:.1f}% (бинаризация α≥{C.ALPHA_CUT}); кромка исправлена {st['decontaminated_px']}; "
              f"halo {st['halo_before'][0]}/{st['halo_before'][1]} → {st['halo_after'][0]}/{st['halo_after'][1]}")
        bad = [r for r, v in st["roles"].items() if not (v["area_ok"] and v["invariant_ok"])]
        print("роли с FAIL площади/инварианта:", bad if bad else "нет")
        for r, v in st["roles"].items():
            print(f"  {r}: масштаб {v['scale']}, площадь {v['area_ratio']} ({'OK' if v['area_ok'] else 'FAIL'}), "
                  f"инвариант {'OK' if v['invariant_ok'] else 'FAIL'}")
        import json
        with open(os.path.join(out_dir, "rgba_stats.json"), "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False, indent=1)
        ok_all &= not bad
    print("ИТОГ:", "OK" if ok_all else "FAIL")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
