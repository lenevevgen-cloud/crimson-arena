"""Ход 28, задача 3: читаемость препятствий на полях первой поставки + превью по биомам.
ДО = палитра ИИ1 без тона поля (obstacles_ai1 с field_rgb=None); ПОСЛЕ = с тоном поля уровня (как в игре).
Метрики — WCAG-контраст по пикселям спрайта к полю под ним (поле в масштабе арены, без монстров).
Запуск: /tmp/venv_arena/bin/python reports/step30.3/obstacles_restyle_h28/measure_restyle.py"""
import json
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import fields as F  # noqa: E402
import levels as L  # noqa: E402
import obstacles_ai1 as O  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "obstacles_restyle_h28")
PREV = os.path.join(OUT, "previews")
BIOME_OF = {1: "grave", 2: "grave", 3: "swamp", 4: "swamp", 5: "lab", 6: "lab", 7: "hogg", 8: "hogg", 9: "hogg", 10: "hogg"}


def lin(c):
    c = c / 255.0
    return np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum(rgb):  # rgb: (...,3) int array
    l = lin(rgb.astype(float))
    return 0.2126 * l[..., 0] + 0.7152 * l[..., 1] + 0.0722 * l[..., 2]


def wcag(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = np.maximum(la, lb), np.minimum(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def arr(surf):
    return pygame.surfarray.array3d(surf).transpose(1, 0, 2).astype(int)  # (y, x, 3)


def role_masks(sprite, palette):
    a = arr(sprite)
    alpha = pygame.surfarray.array_alpha(sprite).T > 0
    masks = {}
    for role in ("obstacle", "obstacleLight", "obstacleDetail", "obstacleShadow"):
        masks[role] = np.all(a == np.array(palette[role]), axis=2) & alpha
    masks["INK"] = np.all(a == np.array(O.INK), axis=2) & alpha
    return masks, a, alpha


def place_stats(sprite, palette, bg_arr, positions):
    masks, a, alpha = role_masks(sprite, palette)
    h, w = alpha.shape
    res = {k: [] for k in ("body", "shadow", "ink")}
    for (x, y) in positions:
        region = bg_arr[y:y + h, x:x + w]
        if region.shape[:2] != (h, w):
            continue
        cr = wcag(a, region)
        for role in ("obstacle", "obstacleLight", "obstacleDetail"):
            res["body"].append(cr[masks[role]])
        res["shadow"].append(cr[masks["obstacleShadow"]])
        res["ink"].append(cr[masks["INK"]])
    out = {}
    for k, v in res.items():
        vv = np.concatenate(v) if v else np.array([])
        out[k] = (round(float(np.median(vv)), 2), round(float(np.percentile(vv, 5)), 2)) if vv.size else (None, None)
    return out


def positions_for(aw, ah, w, h):
    xs = np.linspace(80, aw - w - 80, 5).astype(int)
    ys = np.linspace(80, ah - h - 80, 4).astype(int)
    return [(int(x), int(y)) for y in ys for x in xs]


def main() -> int:
    os.makedirs(PREV, exist_ok=True)
    rows = []
    cover = {}
    biome_tiles = {}
    for lvl in range(1, 11):
        theme = A.theme_for_level(lvl)
        fid = F.field_for_level(lvl)
        arena = L.LEVELS[lvl - 1]
        aw, ah = arena.arena_w, arena.arena_h
        surf, cov = F.field_surface(fid, aw, ah)
        cover[lvl] = {"field": fid, "arena": [aw, ah], "covered": [cov.w, cov.h], "full": cov.w == aw and cov.h == ah}
        rgb = F.field_mean_rgb(fid)
        bg = arr(surf)
        pal_before = O.obstacle_palette(theme, None)
        pal_after = O.obstacle_palette(theme, rgb)
        for kind, fn in (("crate", O.crate_surface), ("pillar", O.pillar_surface)):
            before = fn(theme, None)
            after = fn(theme, rgb)
            pos = positions_for(aw, ah, before.get_width(), before.get_height())
            sb = place_stats(before, pal_before, bg, pos)
            sa = place_stats(after, pal_after, bg, pos)
            rows.append({"level": lvl, "biome": BIOME_OF[lvl], "theme": theme, "field": fid, "kind": kind,
                         "field_mean": list(rgb), "before": sb, "after": sa})
        # превью: кроп поля 480×300 в центре арены, два спрайта рядом, ДО и ПОСЛЕ
        cx, cy = aw // 2 - 240, ah // 2 - 150
        tile = pygame.Surface((480, 300 * 2 + 10))
        tile.fill((10, 10, 14))
        for row, fnset in enumerate(((None,), (rgb,))):
            r = fnset[0]
            part = surf.subsurface(pygame.Rect(cx, cy, 480, 300)).copy()
            c = O.crate_surface(theme, r)
            p = O.pillar_surface(theme, r)
            part.blit(c, (90, 110))
            part.blit(p, (300, 120))
            tile.blit(part, (0, row * 310))
        biome_tiles.setdefault(BIOME_OF[lvl], []).append((lvl, tile))
    # сборка превью по биомам: строка = уровень, сверху ДО, снизу ПОСЛЕ (поле под спрайтом тонируется само)
    for biome, items in biome_tiles.items():
        w = sum(t.get_width() for _, t in items) + 10 * (len(items) - 1)
        sheet = pygame.Surface((w, items[0][1].get_height() + 24))
        sheet.fill((10, 10, 14))
        font = pygame.font.Font(None, 24)
        x = 0
        for lvl, t in items:
            sheet.blit(t, (x, 24))
            sheet.blit(font.render(f"L{lvl} {A.theme_for_level(lvl)}  ДО (сверху) / ПОСЛЕ (снизу)", True, (235, 235, 240)), (x, 4))
            x += t.get_width() + 10
        pygame.image.save(sheet, os.path.join(PREV, f"restyle_{biome}.png"))
        print("saved", f"restyle_{biome}.png", sheet.get_size())
    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"cover": cover, "rows": rows}, f, ensure_ascii=False, indent=1)
    print("level | theme | kind | field | body med/p5 ДО → ПОСЛЕ | shadow med/p5 ДО → ПОСЛЕ | ink med ДО → ПОСЛЕ")
    for r in rows:
        print(f"L{r['level']} | {r['theme']} | {r['kind']} | {r['field']} | {r['before']['body']} → {r['after']['body']} | "
              f"{r['before']['shadow']} → {r['after']['shadow']} | {r['before']['ink'][0]} → {r['after']['ink'][0]}")
    print("cover:", {k: v["full"] for k, v in cover.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
