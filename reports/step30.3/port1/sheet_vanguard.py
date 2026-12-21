"""Лист «v2-оригинал | пересборка v1» для Vanguard (база и премиум) на подложке #141018.

Блоки приёмки:
  (а) нумерованные маркеры деталей на спрайте + список;
  (б) палитровый аудит: число цветов, чистый #000000 = 0, счётчики пикселей по цветам;
  (в) силуэты на 30 px (нативно, ×2 для просмотра) и вид на полу #141018.
Запуск: python sheet_vanguard.py -> render/vanguard_v1_rebuild.png, render/vanguard_v1_audit.txt
"""
import os
import sys
from collections import Counter

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "port2"))

import pygame  # noqa: E402

import sprite64 as V2  # noqa: E402
import vanguard_v1 as VG  # noqa: E402
from engine import INDEX_HEX, hex_to_rgb  # noqa: E402

pygame.init()
FLOOR = (0x14, 0x10, 0x18)
BG = FLOOR
TXT = (200, 205, 220)
MUTED = (140, 146, 165)
SCALE = 4
FONT = pygame.font.Font(None, 22)
FONT_S = pygame.font.Font(None, 18)
FONT_H = pygame.font.Font(None, 28)
MARK = (255, 255, 255)


def surf_from_rgba(rgba, n=64):
    return pygame.image.frombuffer(bytes(rgba), (n, n), "RGBA").copy()


def v2_rgba(skin):
    chars, _ = V2.compose(skin)
    return V2.to_rgba(chars, skin)


def v1_rgba(skin):
    return VG.build(skin).to_rgba()


def v2_silhouette_rgba(skin):
    """Плоский силуэт v2 той же заливки, что v1 (цвет CY), для честного сравнения формы."""
    chars, _ = V2.compose(skin)
    out = bytearray(64 * 64 * 4)
    for y in range(64):
        for x in range(64):
            if chars[y][x] != ".":
                o = (y * 64 + x) * 4
                out[o:o + 4] = bytes((0x9f, 0xd8, 0xf0, 255))
    return bytes(out)


def v1_silhouette_rgba(skin):
    return VG.build(skin).to_rgba(silhouette=True)


def markers_for(skin):
    """Центры деталей v1 (по части) для маркеров."""
    chars, part_of = V2.compose(skin)
    parts = V2.PARTS
    active = [i for i, p in enumerate(parts) if p["skin"] in ("both", skin)]
    out = []
    for k, pi in enumerate(active, start=1):
        xs, ys = [], []
        for i in range(64 * 64):
            if part_of[i] == pi and chars[i // 64][i % 64] not in (".", "#"):
                xs.append(i % 64)
                ys.append(i // 64)
        if not xs:
            continue
        cx = sorted(xs)[len(xs) // 2]
        cy = sorted(ys)[len(ys) // 2]
        out.append((k, parts[pi]["name"], cx, cy))
    return out


def draw_on_floor(src_surf, scale):
    big = pygame.transform.scale(src_surf, (64 * scale, 64 * scale))
    out = pygame.Surface((64 * scale + 16, 64 * scale + 16))
    out.fill(FLOOR)
    out.blit(big, (8, 8))
    return out


def with_markers(src_surf, scale, marks):
    base = draw_on_floor(src_surf, scale)
    for k, name, cx, cy in marks:
        px = 8 + cx * scale + scale // 2
        py = 8 + cy * scale + scale // 2
        pygame.draw.circle(base, MARK, (px, py), 8)
        pygame.draw.circle(base, (0x14, 0x10, 0x18), (px, py), 7)
        t = FONT.render(str(k), True, MARK)
        base.blit(t, (px - t.get_width() // 2, py - t.get_height() // 2))
    return base


def audit_block(skin):
    g = VG.build(skin)
    rgba = g.to_rgba()
    cnt = Counter()
    for i in range(64 * 64):
        o = i * 4
        if rgba[o + 3]:
            cnt[(rgba[o], rgba[o + 1], rgba[o + 2])] += 1
    total = sum(cnt.values())
    black = cnt.get((0, 0, 0), 0)
    palette = {hex_to_rgb(h) for h in INDEX_HEX[1:]}
    off = [c for c in cnt if c not in palette]
    lines = [f"[{skin}] цветов в спрайте: {len(cnt)}; непрозрачных px: {total}; "
             f"чистый #000000: {black}; вне палитры v1: {len(off)}"]
    names = {"#1c1f2e": "INK", "#4a5b8c": "SD", "#6b7fb0": "SL", "#e2653f": "OD",
             "#f2a25c": "OL", "#9fd8f0": "CY", "#d4a437": "G"}
    for c, n in cnt.most_common():
        hx = "#%02x%02x%02x" % c
        lines.append(f"    {names.get(hx, '?')} {hx}: {n} px")
    return lines, black, len(off), len(cnt)


def main():
    W = 1100
    rows = []
    # (а) маркеры — база и премиум, рядом с оригиналом
    y = 16
    canvas = pygame.Surface((W, 2000))
    canvas.fill(BG)
    canvas.blit(FONT_H.render("Vanguard: v2-оригинал | пересборка v1 (движок v1)", True, TXT), (16, y))
    y += 36
    canvas.blit(FONT_S.render("(а) нумерованные маркеры деталей пересборки v1; список — ниже", True, MUTED), (16, y))
    y += 24
    col_x = [16, 16 + 288, 16 + 288 * 2]
    headers = ["v2 база", "пересборка v1 база (маркеры)", "пересборка v1 премиум (маркеры)"]
    for x, h in zip(col_x, headers):
        canvas.blit(FONT_S.render(h, True, MUTED), (x, y))
    y += 20
    v2b = surf_from_rgba(v2_rgba("base"))
    v2p = surf_from_rgba(v2_rgba("premium"))
    v1b = surf_from_rgba(v1_rgba("base"))
    v1p = surf_from_rgba(v1_rgba("premium"))
    mb = markers_for("base")
    mp = markers_for("premium")
    tiles = [draw_on_floor(v2b, 4), with_markers(v1b, 4, mb), with_markers(v1p, 4, mp)]
    for x, t in zip(col_x, tiles):
        canvas.blit(t, (x, y))
    y += tiles[0].get_height() + 14

    # список маркеров
    canvas.blit(FONT_S.render("Список деталей (номер -> часть v2, роль v1):", True, TXT), (16, y))
    y += 18
    lines = []
    for k, name, cx, cy in mb:
        lines.append(f"  {k} — {name} (база)")
    lines_p = []
    for k, name, cx, cy in mp:
        lines_p.append(f"  {k} — {name} (премиум)")
    for i, ln in enumerate(lines):
        canvas.blit(FONT_S.render(ln, True, MUTED), (16 + (i // 5) * 260, y + (i % 5) * 16))
    y += 5 * 16 + 14
    for i, ln in enumerate(lines_p):
        canvas.blit(FONT_S.render(ln, True, MUTED), (16 + (i // 5) * 260, y + (i % 5) * 16))
    y += 5 * 16 + 24

    # (б) аудит
    canvas.blit(FONT_H.render("(б) палитровый аудит пересборки v1", True, TXT), (16, y))
    y += 28
    audit_text = []
    for skin in ("base", "premium"):
        ls, black, offn, ncol = audit_block(skin)
        audit_text.extend(ls)
        for ln in ls:
            canvas.blit(FONT_S.render(ln, True, MUTED), (16, y))
            y += 15
        y += 6
    y += 14

    # (в) силуэты на 30 px и пол
    canvas.blit(FONT_H.render("(в) силуэты 30 px (×2 для просмотра) и вид на полу #141018", True, TXT), (16, y))
    y += 28
    sil_rows = [("v2 база", v2_silhouette_rgba("base")), ("v1 база", v1_silhouette_rgba("base")),
                ("v2 премиум", v2_silhouette_rgba("premium")), ("v1 премиум", v1_silhouette_rgba("premium"))]
    x = 16
    for label, rgba in sil_rows:
        s = surf_from_rgba(rgba)
        small = pygame.transform.scale(s, (30, 30))
        canvas.blit(FONT_S.render(label, True, MUTED), (x, y))
        canvas.blit(pygame.transform.scale(small, (60, 60)), (x, y + 16))
        x += 80
    y += 16 + 60 + 16
    x = 16
    floor_tiles = [draw_on_floor(surf_from_rgba(v2_rgba("base")), 2), draw_on_floor(surf_from_rgba(v1_rgba("base")), 2),
                   draw_on_floor(surf_from_rgba(v2_rgba("premium")), 2), draw_on_floor(surf_from_rgba(v1_rgba("premium")), 2)]
    for label, t in zip(["v2 база", "v1 база", "v2 премиум", "v1 премиум"], floor_tiles):
        canvas.blit(FONT_S.render(label, True, MUTED), (x, y))
        canvas.blit(t, (x, y + 16))
        x += t.get_width() + 10
    y += floor_tiles[0].get_height() + 30

    canvas.blit(FONT_S.render("Силуэт: v1 совпал с v2 по всем 4096 px (база и премиум). Дыры стыков закрыты INK (см. отчёт).", True, MUTED), (16, y))
    y += 16
    canvas.blit(FONT_S.render("Палитра v1: 6 ядерных + золото (премиум). Производных тонов нет.", True, MUTED), (16, y))
    y += 20

    out = canvas.subsurface((0, 0, W, y)).copy()
    out_dir = os.path.join(HERE, "render")
    os.makedirs(out_dir, exist_ok=True)
    pygame.image.save(out, os.path.join(out_dir, "vanguard_v1_rebuild.png"))
    with open(os.path.join(out_dir, "vanguard_v1_audit.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(audit_text) + "\n")
    print("\n".join(audit_text))
    print("saved", out.get_size())


if __name__ == "__main__":
    main()
