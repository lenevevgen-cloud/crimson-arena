"""Иконки ход 16: та же RGBA-вырезка, но без фиксированной сетки строк/колонок.
Связные компоненты непрозрачного на всём листе (4-связность); компонент относится к клетке 6×3 по центроиду.
Причина: фиксированная нарезка режет контактные тени у границ строк и даёт обрезки соседних иконок.
Выход: icons_author/<роль>.png (native-размер клетки 256×341, без квантования), review/icons_contact_components.png."""
import json, os, sys
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np, pygame
pygame.init(); pygame.display.set_mode((1, 1))
SRC = os.path.join(ROOT, "reports", "step30.3", "enemy3_author", "et_preview_url (1).png")
ORDER = ["zombie", "shield", "spitter", "toxic", "tank", "buffer",
         "bomber", "sprinter", "burrower", "collector", "wasp", "resonator",
         "serpentine", "bonebreaker", "broodmother", "demolisher", "colossus", "reaper"]


def label(mask):
    H, W = mask.shape
    lab = np.zeros((H, W), np.int32)
    n = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if lab[y0, x0]:
            continue
        n += 1
        q = deque([(y0, x0)]); lab[y0, x0] = n
        while q:
            y, x = q.popleft()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n; q.append((yy, xx))
    return lab, n


def main():
    s = pygame.image.load(SRC)
    W, H = s.get_size()
    rgb = pygame.surfarray.array3d(s).transpose(1, 0, 2).astype(np.uint8)
    a = pygame.surfarray.array_alpha(s).T.astype(np.uint8)
    mask = a > 0
    lab, n = label(mask)
    cw, ch = W / 6.0, H / 3.0
    keep = {r: [] for r in ORDER}
    sizes = np.bincount(lab.ravel())
    stats = {"components": int(n), "assigned": {}, "dropped_small": 0}
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        cy, cx = ys.mean(), xs.mean()
        c = min(5, int(cx // cw)); r = min(2, int(cy // ch))
        keep[ORDER[r * 6 + c]].append(i)
    out_dir = os.path.join(HERE, "icons_author"); os.makedirs(out_dir, exist_ok=True)
    cell_w, cell_h = int(round(cw)), int(round(ch))  # только для листа-просмотра
    contact = []
    for r_i, role in enumerate(ORDER):
        comps = keep[role]
        # крупнейший компонент — тело; мелкие компоненты (<2% тела) сохраняем только если они внутри клетки
        if not comps:
            stats["assigned"][role] = 0
            contact.append(pygame.Surface((cell_w, cell_h), pygame.SRCALPHA)); continue
        big = max(comps, key=lambda i: sizes[i])
        kept = [i for i in comps if i == big or sizes[i] >= 0.02 * sizes[big]]
        stats["dropped_small"] += len(comps) - len(kept)
        stats["assigned"][role] = len(kept)
        m = np.isin(lab, kept)
        c = ORDER.index(role) % 6; r = ORDER.index(role) // 6
        # кадр = bbox самой иконки (компонент может выходить за номинальную клетку — не режем по сетке)
        ys, xs = np.nonzero(m)
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        arr = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        sub_m = m[y0:y1, x0:x1]
        arr[sub_m, :3] = rgb[y0:y1, x0:x1][sub_m]; arr[sub_m, 3] = 255
        surf = pygame.Surface((x1 - x0, y1 - y0), pygame.SRCALPHA)
        pygame.surfarray.pixels3d(surf)[:] = arr[:, :, :3].transpose(1, 0, 2)
        pygame.surfarray.pixels_alpha(surf)[:] = arr[:, :, 3].T
        pygame.image.save(surf, os.path.join(out_dir, f"{role}.png"))
        stats.setdefault("bbox", {})[role] = [x0, y0, x1, y1]
        cell = pygame.Surface((cell_w, cell_h), pygame.SRCALPHA); cell.fill((0, 0, 0, 0))
        cell.blit(surf, ((cell_w - surf.get_width()) // 2, (cell_h - surf.get_height()) // 2))
        contact.append(cell)
    font = pygame.font.Font(None, 22)
    rev = os.path.join(HERE, "review"); os.makedirs(rev, exist_ok=True)
    sheet = pygame.Surface((cell_w * 6 + 6 * 8, cell_h * 3 + 3 * 8)); sheet.fill((50, 50, 60))
    for i, sf in enumerate(contact):
        x = (i % 6) * (cell_w + 8); y = (i // 6) * (cell_h + 8)
        sheet.blit(sf, (x, y)); sheet.blit(font.render(ORDER[i], True, (255, 230, 150)), (x + 4, y + 4))
    pygame.image.save(sheet, os.path.join(rev, "icons_contact_components.png"))
    with open(os.path.join(HERE, "icons_stats.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=1)
    print("components", n, "dropped_small", stats["dropped_small"], "assigned", stats["assigned"])


if __name__ == "__main__":
    main()
