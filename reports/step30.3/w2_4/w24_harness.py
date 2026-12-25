"""W2.4: дерево умений — узлы, шрифты, подписи рангов, контраст ≥3:1. Кадры 1280×720 и замер.
Запуск: python w24_harness.py before|after   (W24_REPO — корень репо; по умолчанию текущий)
Состояния: start (все ранги 0) и ranked (корень 1, часть детей купила — видны КУПЛЕНО/ДОСТУПНО/ТРЕБУЕТСЯ).
Замер: полный кадр минус кадр без текста (FONT_SMALL/FONT_TEXT → пустые маски того же размера) -> границы текста;
контраст — худший пиксель фона в области узла (или панели) против тонов, которыми там пишется текст.
"""
import os
import sys

REPO = os.environ.get("W24_REPO") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import hud as H  # noqa: E402
import hud_text as HT  # noqa: E402
import skilltree as ST  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MODE = sys.argv[1] if len(sys.argv) > 1 else "before"


class FakeSave:
    """Прокси сохранения: только ранги узлов (draw_skill_tree читает skill_rank)."""
    def __init__(self, ranks):
        self.ranks = ranks

    def skill_rank(self, uid):
        return self.ranks.get(uid, 0)


class Blank:
    def __init__(self, f):
        self.f = f

    def size(self, text):
        return self.f.size(text)

    def get_linesize(self):
        return self.f.get_linesize()

    def render(self, text, *a, **k):
        w, h = self.f.size(text)
        return pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)


def rgb(c):
    return tuple(c[:3]) if not isinstance(c, str) else tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def lum_arr(a):
    v = a / 255.0
    v = np.where(v <= 0.03928, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * v[..., 0] + 0.7152 * v[..., 1] + 0.0722 * v[..., 2]


def worst_ratio(bg_arr, mask, tones):
    lb = lum_arr(bg_arr)[mask]
    worst = None
    for t in tones:
        lt = lum_arr(np.array(rgb(t), dtype=float)[None, None, :])[0, 0]
        r = (np.maximum(lb, lt) + 0.05) / (np.minimum(lb, lt) + 0.05)
        m = float(r.min()) if r.size else float("inf")
        worst = m if worst is None else min(worst, m)
    return worst


def text_box(diff, rect, pad=2):
    """Bbox текста внутри rect (по разнице с/без текста) ±pad; кромка rect не попадает в фон."""
    sub = diff[rect.left:rect.right, rect.top:rect.bottom]
    xs = np.where(sub.any(axis=1))[0]
    ys = np.where(sub.any(axis=0))[0]
    if xs.size == 0:
        return sub, (rect.left, rect.top, rect.right, rect.bottom)
    x0 = max(0, xs.min() - pad); x1 = min(sub.shape[0], xs.max() + 1 + pad)
    y0 = max(0, ys.min() - pad); y1 = min(sub.shape[1], ys.max() + 1 + pad)
    X0, Y0 = rect.left + x0, rect.top + y0
    return sub[x0:x1, y0:y1], (X0, Y0, rect.left + x1, rect.top + y1)


def frame(g, save, base_color=(16, 19, 27)):
    surf = pygame.display.get_surface()
    g.hud.draw_skill_tree(surf, save, None)
    return surf.copy()


def main() -> int:
    g = M.Game()
    hud = g.hud
    out = [f"# W2.4 — дерево умений, режим `{MODE}`\n"]
    states = {"start": {}}
    # подбираем реальные uid: корень + два его ребёнка
    root = ST.SKILL_NODES[0].uid
    kids = [n.uid for n in ST.SKILL_NODES if n.parent_uid == root][:2]
    states["ranked"] = {root: 1}
    for k in kids[:1]:
        states["ranked"][k] = 1
    out.append(f"Состояния: start (все 0), ranked (корень `{root}` 1, ребёнок `{kids[0] if kids else '-'}` 1).\n")
    out.append("| состояние | узел | статус | — | тон имени | тон ранга | мин. контраст | итог |")
    out.append("|---|---|---|---|---|---|---|---|")
    fails = 0
    for sname, ranks in states.items():
        save = FakeSave(ranks)
        surf = pygame.display.get_surface()
        surf.fill((0, 0, 0))
        full = frame(g, save)
        pygame.image.save(full, os.path.join(HERE, f"w24_skill_{MODE}_{sname}.png"))
        # кадр без текста: шрифты узлов и панели подменяются пустыми масками
        orig = (H.FONT_SMALL, H.FONT_TEXT)
        H.FONT_SMALL = Blank(orig[0])
        H.FONT_TEXT = Blank(orig[1])
        nt = frame(g, save)
        H.FONT_SMALL, H.FONT_TEXT = orig
        a = pygame.surfarray.array3d(full).astype(float)
        b = pygame.surfarray.array3d(nt).astype(float)
        diff = np.abs(a - b).sum(axis=2) > 0
        bgarr = b  # фон без текста (w,h,3)
        for node in ST.SKILL_NODES:
            rect = hud.skill_node_rects[node.uid]
            st = ST.node_status(save, node.uid)
            skin, name_col, rank_col = H.SKILL_NODE_STYLE[st]
            d, (x0, y0, x1, y1) = text_box(diff, rect)
            if not d.any():
                continue
            mask = ~d
            bg = bgarr[x0:x1, y0:y1]
            mn = worst_ratio(bg, mask, [name_col, rank_col])
            ok = mn is not None and mn >= 3.0
            fails += 0 if ok else 1
            out.append(f"| {sname} | {node.name} | {st.value} | — | {name_col} | {rank_col} | {mn:.2f}:1 | {'PASS' if ok else 'FAIL'} |")
        # панель деталей: построчно (полоса на строку текста), тоны — только те, что панель реально пишет
        P = H.SKILL_PANEL.inflate(-12, -12)  # внутри рамки панели
        dP = diff[P.left:P.right, P.top:P.bottom]
        bgP = bgarr[P.left:P.right, P.top:P.bottom]
        rows = np.where(dP.any(axis=0))[0]
        bands = []
        if rows.size:
            st_r = prev = rows[0]
            for r in rows[1:]:
                if r > prev + 2:
                    bands.append((st_r, prev)); st_r = r
                prev = r
            bands.append((st_r, prev))
        tones = [H.HT.HEAD, H.HT.TEXT, H.HT.DIM, H.HT.GOLD, H.HT.INFO]
        worst_panel = None
        for (r0, r1) in bands:
            band = dP[:, max(0, r0 - 2):r1 + 3]
            cols = np.where(band.any(axis=1))[0]
            if cols.size == 0:
                continue
            x0, x1 = max(0, cols.min() - 2), min(dP.shape[0], cols.max() + 3)
            y0, y1 = max(0, r0 - 2), min(dP.shape[1], r1 + 3)
            mn = worst_ratio(bgP[x0:x1, y0:y1], ~dP[x0:x1, y0:y1], tones)
            worst_panel = mn if worst_panel is None else min(worst_panel, mn)
        if worst_panel is not None:
            ok = worst_panel >= 3.0
            fails += 0 if ok else 1
            out.append(f"| {sname} | ПАНЕЛЬ ДЕТАЛЕЙ ({len(bands)} строк) | — | — | HEAD/TEXT/DIM/GOLD/INFO | — | {worst_panel:.2f}:1 | {'PASS' if ok else 'FAIL'} |")
    out.append("")
    out.append(f"Итог: {'PASS' if fails == 0 else 'FAIL'} (FAIL {fails}).")
    open(os.path.join(HERE, f"check_w24_{MODE}.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
