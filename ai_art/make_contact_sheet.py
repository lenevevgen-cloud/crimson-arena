"""
make_contact_sheet.py - рисует всех существ и боссов рядами на тёмном полу, подписывает роли,
сохраняет contact_sheet.png и печатает отчёт автопроверок (размеры, поля, чёрный цвет, похожие силуэты).

    python make_contact_sheet.py
"""
import os
import sys
import traceback

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import numpy as np
import pygame

import ai_sprites as S

FLOOR = S.FLOOR
SCALE_ENEMY = 2
SCALE_BOSS = 1
GAP = 6
PAD = 14
SKIP_ON_SHEET = ('walk_rage',)          # есть в модуле, но на листе не показываем (нужна ширина)


def _font(size):
    try:
        pygame.font.init()
        return pygame.font.Font(None, size)
    except Exception:
        return None


def _floor_surface(w, h, seed=7):
    """тёмный пол #141018: плитка, шум, виньетка - освещение тусклое."""
    rng = np.random.default_rng(seed)
    a = np.empty((h, w, 3), dtype=np.float32)
    a[:] = FLOOR
    a += rng.integers(-2, 3, (h, w, 1))
    a[::32, :, :] += 5
    a[:, ::32, :] += 5
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
    a *= (1.05 - 0.22 * np.clip(d, 0, 1.2))[..., None]
    a = np.clip(a, 14, 255).astype(np.uint8)
    return pygame.image.frombuffer(a.tobytes(), (w, h), 'RGB').copy()


def generate_all(seed=S.SEED):
    out = {}
    for role, fn in S.GENERATORS.items():
        try:
            out[role] = fn(seed)
        except Exception:
            traceback.print_exc()
            out[role] = None
    return out


def build_sheet(width=1760, use_font=True, data=None):
    """-> (Surface, labels). labels = [(text, x, y, size, rgb)] - нужны, если шрифта нет (браузерный предпросмотр)."""
    data = data or generate_all()
    fnt = _font(15) if use_font else None
    fbig = _font(24) if use_font else None
    items, labels = [], []
    y = PAD
    for role, states in data.items():
        boss = role.startswith('boss_')
        sc = SCALE_BOSS if boss else SCALE_ENEMY
        if states is None:
            labels.append((role.upper() + '  - ERROR, see console', PAD, y, 24, (255, 90, 90)))
            y += 40
            continue
        first = next(iter(states))
        fw0, fh0 = states[first][0].get_size()
        labels.append((role.upper() + '   %dx%d' % (fw0, fh0) + ('   (x%d)' % sc if sc > 1 else ''), PAD, y, 24, (255, 224, 170)))
        y += 28
        groups = [(n, f) for n, f in states.items() if n not in SKIP_ON_SHEET]
        groups.append((first + ' (mirror)', S.mirror(states[first][:1])))
        x, rowh = PAD, 0
        for name, frs in groups:
            fw, fh = frs[0].get_size()
            fw, fh = fw * sc, fh * sc
            gw = len(frs) * (fw + GAP) + 12
            if x > PAD and x + gw > width - PAD:
                y += rowh + 10
                x, rowh = PAD, 0
            labels.append(('%s [%d]' % (name, len(frs)), x, y, 15, (150, 140, 170)))
            for i, f in enumerate(frs):
                items.append((pygame.transform.scale(f, (fw, fh)), x + i * (fw + GAP), y + 16, fw, fh))
            x += gw
            rowh = max(rowh, fh + 16)
        y += rowh + 22
    sheet = _floor_surface(width, y + PAD)
    for surf, ix, iy, fw, fh in items:
        pygame.draw.rect(sheet, (30, 25, 36), (ix - 1, iy - 1, fw + 2, fh + 2), 1)   # граница кадра (видно запас по краям)
        sheet.blit(surf, (ix, iy))
    if fnt:
        for text, lx, ly, size, col in labels:
            f = fbig if size >= 24 else fnt
            sheet.blit(f.render(text, False, col), (lx, ly))
    return sheet, labels


# ----------------------------------------------------------------------------------
# автопроверки
# ----------------------------------------------------------------------------------
def _alpha(surf):
    return S._to_arr(surf)[..., 3]


def validate(data):
    ok = True
    first_masks = {}
    tight = {}
    for role, states in data.items():
        if states is None:
            print('FAIL', role, 'generator crashed')
            ok = False
            continue
        boss = role.startswith('boss_')
        for name, frs in states.items():
            sizes = {f.get_size() for f in frs}
            if len(sizes) != 1:
                print('FAIL', role, name, 'frames differ in size', sizes)
                ok = False
            for i, f in enumerate(frs):
                arr = S._to_arr(f)
                a = arr[..., 3]
                black = int(((arr[..., :3].sum(axis=2) == 0) & (a > 0)).sum())
                if black:
                    print('FAIL', role, name, i, 'pure black pixels:', black)
                    ok = False
                # render() стирает 2 px по краю; если рисунок есть уже в 3-м пикселе - возможно, он обрезан
                if a[2].any() or a[-3].any() or a[:, 2].any() or a[:, -3].any():
                    tight[(role, name)] = tight.get((role, name), 0) + 1
        k0 = next(iter(states))
        if k0 in ('under',):
            k0 = 'emerge'
        w, h = states[k0][0].get_size()
        lim = (112, 140) if boss else (44, 56)
        if not (lim[0] <= max(w, h) <= lim[1]):
            print('WARN', role, 'frame size', (w, h), 'outside', lim)
        if not boss:
            m = _alpha(states[k0][0]) > 40
            big = np.zeros((80, 80), bool)
            oy, ox = (80 - m.shape[0]) // 2, (80 - m.shape[1]) // 2
            big[oy:oy + m.shape[0], ox:ox + m.shape[1]] = m
            first_masks[role] = big
    roles = list(first_masks)
    for i in range(len(roles)):
        for j in range(i + 1, len(roles)):
            a, b = first_masks[roles[i]], first_masks[roles[j]]
            iou = (a & b).sum() / max(1, (a | b).sum())
            if iou > 0.6:
                print('WARN similar silhouettes: %s / %s  IoU=%.2f' % (roles[i], roles[j], iou))
    for (role, name), n in sorted(tight.items()):
        print('WARN %s/%s: %d frame(s) have art within 3px of the border (possible clipping)' % (role, name, n))
    print('validation:', 'OK' if ok else 'PROBLEMS FOUND')
    return ok


def main(out='contact_sheet.png'):
    data = generate_all()
    validate(data)
    sheet, _ = build_sheet(data=data)
    pygame.image.save(sheet, out)
    print('saved', out, sheet.get_size())


if __name__ == '__main__':
    sys.exit(main())
