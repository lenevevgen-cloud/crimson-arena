"""H + W3.4 — эскиз монеты: контраст на 10 полах, лист, замер траектории подбора (черновик).

Запуск: cd reports/step30.3/H_coin && SDL_VIDEODRIVER=dummy PYTHONUTF8=1 /tmp/venv_arena/bin/python h_sheet.py
Выход: sheet_coin_H.png, check_coin_contrast.txt, trajectory_H.txt, trajectory_H.png

Метрика — та же, что в reports/step30.3/w1_2/STANDARD_masks.md: WCAG между средним цветом маски
спрайта и средним кольца фона шириной 6 px вокруг bbox маски. Порог ≥ 2:1.
Полы — реальные тайлы игры (assets._ai1_theme_set), все варианты a/b/c, все 10 тем уровней.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

import assets  # noqa: E402
import coin_draft as C  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"  # отчётная графика — DejaVu Sans
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

THEMES = [assets.LEVEL_THEMES[i] for i in range(1, 11)]
LEVEL_NAME = {
    1: "Застава", 2: "Склад", 3: "Реакторная", 4: "Двор", 5: "Логово",
    6: "Лаборатория", 7: "Затопленный док", 8: "Пустошь", 9: "Криптохрам", 10: "Трон",
}


def lum(c):
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def wcag(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mean_color(pts):
    n = len(pts)
    return tuple(sum(p[i] for p in pts) / n for i in range(3))


def sprite_contrast(floor: pygame.Surface, frame_px, ox: int, oy: int):
    """Контраст спрайта к фону: маска = пиксели спрайта, кольцо 6 px вокруг bbox маски."""
    if not frame_px:
        return None
    xs = [x for x, _ in frame_px]
    ys = [y for _, y in frame_px]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    mask_cols = []
    for (x, y), c in frame_px.items():
        mask_cols.append(c)
    fw, fh = floor.get_width(), floor.get_height()
    ring = []
    for y in range(oy + y0 - 6, oy + y1 + 7):
        for x in range(ox + x0 - 6, ox + x1 + 7):
            if oy + y0 <= y <= oy + y1 and ox + x0 <= x <= ox + x1:
                continue
            c = floor.get_at((x % fw, y % fh))
            ring.append((c.r, c.g, c.b))
    spr = mean_color(mask_cols)
    bg = mean_color(ring)
    return wcag(spr, bg)


def current_coin_pixels(spin: float):
    """Текущая монета (main.py, отрисовка пикапа): эллипс 2·rx × 18, цвета вне палитры."""
    rx = max(2, int(8.0 * spin))
    out = {}
    edge = (255, 205, 70) if spin > 0.72 else (196, 148, 46)
    for y in range(-9, 9):
        for x in range(-rx, rx):
            if ((x + 0.5) / rx) ** 2 + ((y + 0.5) / 9) ** 2 <= 1.0:
                out[(x + 8, y + 9)] = edge
    if rx > 5:
        iw = rx - 3
        for y in range(-6, 6):
            for x in range(-iw, iw):
                if ((x + 0.5) / iw) ** 2 + ((y + 0.5) / 6) ** 2 <= 1.0:
                    out[(x + 8, y + 9)] = (255, 240, 185)
    return out


def floors_for(theme: str):
    tiles = assets._ai1_theme_set(theme)
    seen = []
    for i in range(assets.FLOOR_VARIANTS):
        s = tiles[f"floor_{i}"]
        if not any(pygame.image.tobytes(s, "RGB") == pygame.image.tobytes(t, "RGB") for t in seen):
            seen.append(s)
    return seen


def tile_bg(floor: pygame.Surface, w: int, h: int) -> pygame.Surface:
    out = pygame.Surface((w, h))
    fw, fh = floor.get_width(), floor.get_height()
    for y in range(0, h, fh):
        for x in range(0, w, fw):
            out.blit(floor, (x, y))
    return out


def main() -> int:
    os.makedirs(HERE, exist_ok=True)
    frames = [C.frame_pixels(k) for k in range(C.FRAMES)]
    rows = []
    worst_by_theme = {}
    lines = []
    lines.append("# check_coin_contrast — H (эскиз монеты), контраст спрайта к полу")
    lines.append("# метрика: STANDARD_masks.md; маска = пиксели кадра; кольцо 6 px; WCAG; порог ≥ 2:1")
    lines.append("# спрайт: черновик (coin_draft.py), 8 кадров вращения; «текущая» — main.py до внедрения")
    lines.append("")
    lines.append("theme\tlevel\tvariant\tdraft_min\tdraft_max\tcurrent_min\tverdict")
    for lvl, theme in enumerate(THEMES, start=1):
        fls = floors_for(theme)
        dmins, dmaxs, cmins = [], [], []
        for vi, fl in enumerate(fls):
            dvals = []
            for k in range(C.FRAMES):
                r = sprite_contrast(fl, frames[k], 40, 40)
                if r is not None:
                    dvals.append(r)
            cvals = []
            for k in range(C.FRAMES):
                spin = abs(math.cos(2 * math.pi * k / C.FRAMES * 0.9 + 0.3))
                r = sprite_contrast(fl, current_coin_pixels(spin), 40, 40)
                if r is not None:
                    cvals.append(r)
            dmins.append(min(dvals))
            dmaxs.append(max(dvals))
            cmins.append(min(cvals))
            lines.append(f"{theme}\t{lvl}\t{'abc'[vi] if vi < 3 else vi}\t{min(dvals):.2f}\t{max(dvals):.2f}\t{min(cvals):.2f}\t{'PASS' if min(dvals) >= 2.0 else 'FAIL'}")
        worst_by_theme[theme] = (min(dmins), min(cmins))
    lines.append("")
    lines.append("# итог по темам (худший вариант, худший кадр):")
    ok_all = True
    for theme, (dmin, cmin) in worst_by_theme.items():
        ok_all &= dmin >= 2.0
        lines.append(f"{theme}: черновик {dmin:.2f}:1, текущая {cmin:.2f}:1 -> {'PASS' if dmin >= 2.0 else 'FAIL'}")
    lines.append("")
    lines.append(f"ИТОГ: {'ВСЕ 10 ТЕМ PASS (≥2:1)' if ok_all else 'ЕСТЬ FAIL'}")
    with open(os.path.join(HERE, "check_coin_contrast.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # ------------------------------------------------------------------ лист эскиза (1280 px, DejaVu Sans)
    W, Hs = 1280, 1100
    cell_w, cell_h = 636, 210
    sheet = pygame.Surface((W, Hs))
    sheet.fill((20, 22, 32))
    f_lbl = pygame.font.Font(FONT_BOLD, 16)
    f_sm = pygame.font.Font(FONT, 13)
    title = pygame.font.Font(FONT_BOLD, 20)
    sheet.blit(title.render("H + W3.4 — эскиз монеты (черновик, не внедрён): 10 полов, контраст ≥ 2:1", True, (242, 246, 255)), (12, 10))
    sheet.blit(f_sm.render("Слева — текущая монета (main.py, цвета вне палитры). Справа — черновик: кадры вращения 0, 1, 2, 3 и блеск (P07). Масштаб ×4, nearest.", True, (140, 150, 173)), (12, 40))
    sheet.blit(f_sm.render("Лаборатория (6) и Пустошь (8) — обязательные; контраст в подписи — худший вариант пола и кадр.", True, (140, 150, 173)), (12, 60))
    for idx, theme in enumerate(THEMES):
        cx0 = (idx % 2) * (cell_w + 4) + 4
        cy0 = 90 + (idx // 2) * (cell_h + 8)
        lvl = idx + 1
        fl = floors_for(theme)[0]
        panel = tile_bg(fl, cell_w, cell_h - 30)
        # текущая монета ×4
        cur = pygame.Surface((16, 18), pygame.SRCALPHA)
        cur.fill((0, 0, 0, 0))
        for (x, y), c in current_coin_pixels(1.0).items():
            if 0 <= x < 16 and 0 <= y < 18:
                cur.set_at((x, y), (*c, 255))
        panel.blit(pygame.transform.scale(cur, (64, 72)), (30, 40))
        # кадры черновика ×4
        for j, k in enumerate((0, 1, 2, 3)):
            fs = pygame.transform.scale(C.frame_surface(k), (64, 64))
            panel.blit(fs, (150 + j * 84, 36))
        sheet_panel = panel
        sheet.blit(sheet_panel, (cx0, cy0 + 26))
        dmin, cmin = worst_by_theme[theme]
        sheet.blit(f_lbl.render(f"Ур. {lvl} · {LEVEL_NAME[lvl]} · {theme}", True, (242, 246, 255)), (cx0 + 2, cy0 + 2))
        sheet.blit(f_sm.render(f"черновик ≥ {dmin:.2f}:1 · текущая ≥ {cmin:.2f}:1", True, (140, 150, 173)), (cx0 + 2, cy0 + cell_h - 0))
    pygame.image.save(sheet, os.path.join(HERE, "sheet_coin_H.png"))

    # ------------------------------------------------------------------ траектория
    traj_lines = []
    traj_lines.append("# trajectory_H — подбор монеты: текущая тяга (main.py) против дуги (черновик)")
    traj_lines.append("# старт: d0 от игрока; магнит базовый 95 px → coin_rad = 155 px; шаг 1/60 с; игрок неподвижен")
    traj_lines.append("d0_px\tcur_time_s\tcur_max_speed_px_s\tcur_min_dist_px\tdraft_time_s\tdraft_max_speed_px_s\tdraft_peak_lift_px\tdraft_min_dist_px")
    samples = []
    for d0 in (40.0, 80.0, 120.0, 150.0):
        # текущая: прямая тяга, как в main.py (шаг dt, скорость по формуле)
        x, y = d0, 0.0
        dt = 1.0 / 60.0
        t = 0.0
        vmax = 0.0
        pts_cur = [(0.0, x, y)]
        rad = 155.0
        while True:
            d = math.hypot(x, y) or 1.0
            if d < 15.0 + 4.0:
                break
            v = C.current_pull_speed(d, rad)
            vmax = max(vmax, v)
            x -= (x / d) * v * dt
            y -= (y / d) * v * dt
            t += dt
            pts_cur.append((t, x, y))
            if t > 5:
                break
        cur_t = t
        # черновик: дуга по времени
        start = (d0, 0.0)
        tgt = (0.0, 0.0)
        t2 = 0.0
        pts = [(0.0, start[0], start[1])]
        last = start
        vmax2 = 0.0
        peak = 0.0
        min_d = d0
        while t2 < C.draft_duration(d0) + 1.0 / 60.0:
            t2 += dt
            px, py = C.draft_point(start, tgt, d0, t2)
            v2 = math.hypot(px - last[0], py - last[1]) / dt
            vmax2 = max(vmax2, v2)
            peak = max(peak, -(py - (start[1] + (tgt[1] - start[1]) * (min(1.0, t2 / C.draft_duration(d0))) ** 2)))
            last = (px, py)
            pts.append((t2, px, py))
            if math.hypot(px, py) <= 19.0:
                break
        traj_lines.append(f"{d0:.0f}\t{cur_t:.3f}\t{vmax:.0f}\t{min(math.hypot(p[1], p[2]) for p in pts_cur):.1f}\t{t2:.3f}\t{vmax2:.0f}\t{peak:.1f}\t{min(math.hypot(p[1], p[2]) for p in pts):.1f}")
        samples.append((d0, pts_cur, pts))
    traj_lines.append("")
    traj_lines.append("# читаемость: текущая дуга не строится (прямая, скорость растёт к цели); черновик — дуга высотой 10–22 px за 0.20–0.45 с")
    traj_lines.append("# цифры «min_dist» — расстояние до центра игрока на последнем кадре (≤ 19 px = подбор: радиус игрока 15 + монета 4)")
    with open(os.path.join(HERE, "trajectory_H.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(traj_lines) + "\n")

    # график траектории (экранные координаты: y вниз; дуга — отрицательный y, т.е. вверх)
    W, Hh = 900, 300
    g = pygame.Surface((W, Hh))
    g.fill((20, 22, 32))
    f_t = pygame.font.Font(FONT_BOLD, 15)
    g.blit(f_t.render("Подбор монеты со старта 150 px: текущая прямая (синяя) и дуга черновика (оранжевая)", True, (242, 246, 255)), (10, 8))
    ox, oy = 90, 200
    scale_px = 2.4
    pygame.draw.circle(g, (95, 205, 120), (ox, oy), 15, 2)
    for d0, pc, pd in samples:
        if d0 != 150.0:
            continue
        for t, x, y in pc[::3]:
            pygame.draw.circle(g, (95, 150, 255), (int(ox + x * scale_px), int(oy + y * scale_px)), 3)
        for t, x, y in pd[::2]:
            pygame.draw.circle(g, (232, 101, 63), (int(ox + x * scale_px), int(oy + y * scale_px)), 3)
    g.blit(pygame.font.Font(FONT, 13).render("игрок (зелёный круг, радиус 15 px)", True, (140, 150, 173)), (ox - 40, oy + 22))
    g.blit(pygame.font.Font(FONT, 13).render("ось X — px от игрока ×2.4; дуга поднимается на 17.5 px (макс.)", True, (140, 150, 173)), (ox + 190, oy + 44))
    pygame.image.save(g, os.path.join(HERE, "trajectory_H.png"))

    print("\n".join(lines[-14:]))
    print("\n".join(traj_lines[:8]))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
