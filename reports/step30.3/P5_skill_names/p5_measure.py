"""п.5 (решение автора, вариант 1): замер названий узлов при ×2 (FONT_TEXT) по тем же правилам, что hud._draw_skill_node.
Запуск: python p5_measure.py [--names-from-code]  -> печатает строки переноса и ширины; проверка: каждая строка ≤ 106 px,
не больше 2 строк, вторая строка не пересекает плашку ранга (правый нижний угол)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402
pygame.init(); pygame.display.set_mode((10, 10))
import hud  # noqa: E402
import skilltree as S  # noqa: E402

INNER = hud.SKILL_NODE_W - 12          # 106
NODE_W, NODE_H = hud.SKILL_NODE_W, hud.SKILL_NODE_H
RANK_TXT = "0/2"

def check(face, names_face_name):
    bad = []
    rows = []
    for n in S.SKILL_NODES:
        lines = hud._face_lines(n.name, face, INNER)
        widths = [face.size(l)[0] for l in lines]
        ok = len(lines) <= 2 and all(w <= INNER for w in widths)
        rank_w = face.size(f"{n.max_rank and 0}/{n.max_rank}")[0]
        rank_x = NODE_W - rank_w - 6
        # вторая строка: y 6+lh+gap..; ранг: y = NODE_H - lh - 5
        lh = face.get_linesize()
        second_bottom = 4 + lh + 0 + lh if len(lines) == 2 else 4 + lh   # имя: y+4, gap 0 (ход 11)
        rank_top = NODE_H - lh - 3                                         # ранг: bottom-3 (ход 11)
        overlap = len(lines) == 2 and second_bottom > rank_top and widths[1] > rank_x - 6
        rows.append((n.uid, n.name, lines, widths, ok, overlap))
        if not ok or overlap:
            bad.append(n.uid)
    return rows, bad

if __name__ == "__main__":
    face = hud.FONT_TEXT
    rows, bad = check(face, "FONT_TEXT")
    for uid, name, lines, widths, ok, overlap in rows:
        print(f"{uid:15s} {name:22s} lines={lines} widths={widths} fit={'OK' if ok else 'FAIL'} rank_overlap={'YES' if overlap else 'no'}")
    print("BAD:", bad if bad else "none")
