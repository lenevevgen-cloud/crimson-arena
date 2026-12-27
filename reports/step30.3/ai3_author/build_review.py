"""Ход 16: кадры 4× до/после (zombie, shield, bonebreaker), метрики светлой кости, иконки той же вырезкой.
Источник: авторские листы RGBA (reports/step30.3/enemy3_author). Только чтение исходника; выход — рядом с этим файлом."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame
pygame.init(); pygame.display.set_mode((1, 1))
import cutout as C
import spec as SP

SRC = os.path.join(ROOT, "reports", "step30.3", "enemy3_author")
SUP = os.path.join(HERE, "supply_author")
REV = os.path.join(HERE, "review")
os.makedirs(REV, exist_ok=True)
SCALE = 4
DARK = (20, 16, 24)  # P00 — самый тёмный тон ядра (кандидат тёмной кромки только для bonebreaker)


def checker(w, h, cell=8):
    c = pygame.Surface((w, h)); c.fill((70, 70, 70))
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if (x // cell + y // cell) % 2 == 0:
                pygame.draw.rect(c, (120, 120, 120), (x, y, cell, cell))
    return c


def grid(rows, scale=SCALE, pad=12):
    """rows — список строк; строка — список поверхностей одинакового размера внутри строки."""
    cw = max(s.get_width() for r in rows for s in r) * scale + pad
    ch = max(s.get_height() for r in rows for s in r) * scale + pad
    out = pygame.Surface((cw * max(len(r) for r in rows), ch * len(rows)))
    out.fill((30, 30, 36))
    for ri, r in enumerate(rows):
        for ci, s in enumerate(r):
            w, h = s.get_size()
            bg = checker(w, h); bg.blit(s, (0, 0))
            out.blit(pygame.transform.scale(bg, (w * scale, h * scale)), (ci * cw, ri * ch))
    return out


def row_rects(role):
    row = [r for r in C.parse_rows() if r["id"] == role][0]
    return row


def source_frames(role):
    """До: исходные RGBA-кадры строки (без обработки), по порядку состояний; возвращает список строк по состояниям."""
    row = row_rects(role)
    s = pygame.image.load(os.path.join(SRC, os.path.basename(row["src"])))
    edges = C.frame_edges(row["w"], row["count"])
    frames = []
    for i in range(row["count"]):
        frames.append(s.subsurface(pygame.Rect(edges[i], row["y"], edges[i + 1] - edges[i], row["rh"])).copy())
    # группировка по состояниям
    out, idx = [], 0
    for state, n in row["states"]:
        out.append(frames[idx: idx + n]); idx += n
    return out, row


def union_crop(rows_frames):
    """Общий bbox непрозрачного тела по всем кадрам строки (чтобы кадры не прыгали)."""
    x0 = y0 = 10 ** 9; x1 = y1 = -1
    for r in rows_frames:
        for f in r:
            a = pygame.surfarray.pixels_alpha(f).T
            ys, xs = np.nonzero(a > 0)
            if ys.size == 0:
                continue
            x0, x1 = min(x0, xs.min()), max(x1, xs.max() + 1)
            y0, y1 = min(y0, ys.min()), max(y1, ys.max() + 1)
    return pygame.Rect(int(x0), int(y0), int(x1 - x0), int(y1 - y0))


def after_rows(role):
    s = pygame.image.load(os.path.join(SUP, f"e3_{role}.png"))
    row = row_rects(role)
    cell = SP.cell_for(f"e3_{role}")
    out = []
    for ri, (state, n) in enumerate(row["states"]):
        out.append([s.subsurface(pygame.Rect(c * cell, ri * cell, cell, cell)).copy() for c in range(n)])
    return out


def bright_share(surf_list, skip_outline=False):
    """Доля «светлых» тел-пикселей (яркость ≥ 0.80 × 255 по Rec.709) среди непрозрачных; кромка P07 исключается."""
    tot = bright = 0
    for s in surf_list:
        a = pygame.surfarray.pixels_alpha(s).T
        rgb = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(float)
        m = a > 0
        if skip_outline:
            m = m & ~np.all(rgb == np.array(SP.CONTOUR_RGB, float), axis=2)
        lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
        tot += int(m.sum()); bright += int(((lum >= 0.80 * 255) & m).sum())
    return round(bright / tot, 4) if tot else 0.0


def dark_outline(surf):
    """Тёмная кромка 1 px (кандидат только для bonebreaker)."""
    arr = pygame.surfarray.pixels3d(surf).transpose(1, 0, 2).copy()
    a = pygame.surfarray.pixels_alpha(surf).T.copy()
    occ = a > 0
    h, w = occ.shape
    pad = np.zeros((h + 2, w + 2), bool); pad[1:-1, 1:-1] = occ
    near = np.zeros((h, w), bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near |= pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
    ring = near & ~occ
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    pygame.surfarray.pixels3d(out)[:] = arr
    pygame.surfarray.pixels_alpha(out)[:] = (a * 255 // 255).astype(np.uint8)
    pix3 = pygame.surfarray.pixels3d(out)
    pixa = pygame.surfarray.pixels_alpha(out)
    rr = np.nonzero(ring)
    for y, x in zip(*rr):
        pix3[x, y] = DARK
        pixa[x, y] = 255
    return out


def main():
    metrics = {}
    for role in ["zombie", "shield", "bonebreaker"]:
        before_rows, row = source_frames(role)
        crop = union_crop(before_rows)
        def place(s):
            out = pygame.Surface((crop.w, crop.h), pygame.SRCALPHA)
            out.fill((0, 0, 0, 0))
            out.blit(s, (-crop.x, -crop.y))
            return out
        before_c = [[place(s) for s in r] for r in before_rows]
        after = after_rows(role)
        pygame.image.save(grid(before_c), os.path.join(REV, f"{role}_before_4x.png"))
        pygame.image.save(grid(after), os.path.join(REV, f"{role}_after_4x.png"))
        flat_b = [s for r in before_c for s in r]
        flat_a = [s for r in after for s in r]
        metrics[role] = {"frames_src": row["count"], "frames_out": len(flat_a),
                         "bright_share_src": bright_share(flat_b),
                         "bright_share_out_body": bright_share(flat_a, skip_outline=True)}
        if role == "bonebreaker":
            dk = [[dark_outline(s) for s in r] for r in after]
            pygame.image.save(grid(dk), os.path.join(REV, "bonebreaker_darkcontour_4x.png"))
            metrics[role]["darkcontour_note"] = "кандидат тёмной кромки P00 1 px только для bonebreaker (решение автора)"
        print(role, metrics[role])
    # иконки: та же вырезка (RGBA-ветка), native-размер клетки, раскладка 6×3
    s = pygame.image.load(os.path.join(SRC, "et_preview_url (1).png"))
    W, H = s.get_size()
    names = [r["id"] for r in C.parse_rows()]
    order = ["zombie", "shield", "spitter", "toxic", "tank", "buffer",
             "bomber", "sprinter", "burrower", "collector", "wasp", "resonator",
             "serpentine", "bonebreaker", "broodmother", "demolisher", "colossus", "reaper"]
    rgb, alpha, mode = C.load_sheet(os.path.join(SRC, "et_preview_url (1).png"))
    rows = []
    for r in range(3):
        y0, y1 = round(r * H / 3), round((r + 1) * H / 3)
        for c in range(6):
            x0, x1 = round(c * W / 6), round((c + 1) * W / 6)
            rows.append(dict(id=order[r * 6 + c], role=f"e3_{order[r * 6 + c]}", src=os.path.basename("et_preview_url (1).png"),
                             w=x1 - x0, h=y1 - y0, x=x0, y=y0, rh=y1 - y0, count=1, states=[("icon", 1)]))
    cut = C.cut_sheet(rgb, rows, alpha)
    icon_dir = os.path.join(HERE, "icons_author")
    os.makedirs(icon_dir, exist_ok=True)
    contact = []
    for rw in rows:
        f = C.role_frames(cut, rw)[0]
        mask, rgb2 = f[0], f[1]
        h, w = mask.shape
        arr = np.dstack([rgb2, (mask * 255).astype(np.uint8)])
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.surfarray.pixels3d(surf)[:] = arr[:, :, :3].transpose(1, 0, 2)
        pygame.surfarray.pixels_alpha(surf)[:] = arr[:, :, 3].T
        pygame.image.save(surf, os.path.join(icon_dir, f"{rw['id']}.png"))
        contact.append(surf)
    cols = 6
    cw = max(s.get_width() for s in contact) + 8; ch = max(s.get_height() for s in contact) + 8
    sheet = pygame.Surface((cw * cols, ch * 3)); sheet.fill((50, 50, 60))
    font = pygame.font.Font(None, 22)
    for i, sf in enumerate(contact):
        x = (i % cols) * cw; y = (i // cols) * ch
        sheet.blit(sf, (x + 4, y + 4))
        sheet.blit(font.render(order[i], True, (255, 230, 150)), (x + 6, y + 6))
    pygame.image.save(sheet, os.path.join(REV, "icons_contact_mapping.png"))
    metrics["icons"] = {"mode": mode, "alpha_partial_share": round(float(((pygame.surfarray.array_alpha(s).T > 0) & (pygame.surfarray.array_alpha(s).T < 255)).mean()), 4),
                        "cell": [W // 6, H // 3], "order": order, "cut_enclosed_px": cut["enclosed"], "decontaminated_px": cut["changed"]}
    with open(os.path.join(HERE, "review_metrics.json"), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, ensure_ascii=False, indent=1)
    print("icons", metrics["icons"]["mode"], "done")


if __name__ == "__main__":
    main()
