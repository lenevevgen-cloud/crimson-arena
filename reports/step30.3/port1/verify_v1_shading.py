"""Побайтная сверка затенения движка: shadeLayer, directionalDepth, maxYFromSolid, PixelGrid.part.

Оракул: oracle/v1/engine_shading.ts -> /tmp/oracle_v1_shading.json.
Фигуры part() здесь — зеркало функций из оракула (те же вызовы примитивов, те же координаты).
"""
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from engine import (C, Painter, PixelGrid, compute_edge_dist,  # noqa: E402
                    directional_depth, max_y_from_solid, shade_layer)


def shapes():
    def s0_draw(p):
        p.ellipse(32, 22, 11, 10, C["SD"]); p.rect(21, 30, 22, 14, C["SD"])

    def s0_det(p, l):
        p.rect(24, 36, 16, 2, C["SL"]); l.rawLine(22, 26, 40, 26, C["INK"])

    def s1_draw(p):
        p.poly([[10, 50], [24, 20], [40, 20], [54, 50]], C["SD"])

    def s1_det(p, l):
        l.dline(16, 46, 48, 30, C["INK"])

    def s2_draw(p):
        p.disc(32, 40, 9, C["OD"]); p.rect(26, 26, 12, 6, C["OD"])

    def s3_draw(p):
        p.ellipse(32, 36, 16, 22, C["SD"]); p.rect(18, 50, 28, 8, C["SD"])

    def s3_det(p, l):
        p.strap(20, 30, 44, 56, 2, C["SL"], C["INK"])

    def s4_draw(p):
        p.rect(28, 12, 8, 40, C["G"]); p.disc(32, 20, 6, C["G"])

    def s5_draw(p):
        p.rect(20, 24, 24, 8, C["CY"])

    def s6_draw(p):
        p.line(12, 12, 52, 52, 6, C["SD"])

    def s7_draw(p):
        p.ellipse(30, 30, 24, 24, C["SD"])

    def s7_det(p, l):
        p.rect(10, 28, 30, 2, C["INK"])

    return [
        ({"kind": "steel"}, s0_draw, s0_det),
        ({"kind": "steelDark"}, s1_draw, s1_det),
        ({"kind": "orange"}, s2_draw, None),
        ({"kind": "suit"}, s3_draw, s3_det),
        ({"kind": "gold"}, s4_draw, None),
        ({"kind": "visor"}, s5_draw, None),
        ({"kind": "plain", "rim": False}, s6_draw, None),
        ({"kind": "steel", "rim": False}, s7_draw, s7_det),
    ]


def main(path):
    d = json.load(open(path))
    bad = []
    n_dd = n_sh = n_part = 0

    for blk in d["dd"]:
        W = blk["W"]
        solid = bytearray(blk["solid"])
        if max_y_from_solid(solid, W, W) != blk["maxY"]:
            bad.append(f"maxYFromSolid W={W}")
        for q in blk["q"]:
            n_dd += 1
            got = directional_depth(q["x"], q["y"], q["ux"], q["uy"], solid, W, W, q["maxR"])
            if got != q["res"]:
                bad.append(f"directionalDepth W={W} q={q}: got {got} exp {q['res']}")

    for s in d["shade"]:
        W, S = s["W"], s["S"]
        tmp = bytearray(s["tmp"])
        solid = bytearray(s["solid"])
        dist = compute_edge_dist(solid, W, W)
        if dist != s["dist"]:
            bad.append("computeEdgeDist inside shade case")
        shade_layer(tmp, solid, dist, W, W, S, s["kind"], s["rim"], s["portrait"])
        n_sh += 1
        if bytes(tmp) != bytes(s["expect"]):
            diff = sum(1 for a, b in zip(tmp, s["expect"]) if a != b)
            bad.append(f"shadeLayer {s['kind']} portrait={s['portrait']} rim={s['rim']}: {diff} px")

    sh = shapes()
    for part in d["parts"]:
        mat, draw, det = sh[part["si"]]
        g = PixelGrid(part["grid"], part["premium"])
        g.part({"mat": mat, "draw": draw, "details": det})
        n_part += 1
        if bytes(g.buf) != bytes(part["expect"]):
            diff = sum(1 for a, b in zip(g.buf, part["expect"]) if a != b)
            bad.append(f"part grid={part['grid']} shape={part['si']} premium={part['premium']}: {diff} px")

    print(f"directionalDepth+maxY: {n_dd} запросов; shadeLayer: {n_sh} кейсов; part: {n_part} фигур")
    if bad:
        print("MISMATCH")
        for b in bad[:40]:
            print("  ", b)
        print("всего расхождений:", len(bad))
        sys.exit(1)
    print("OK: побайтно совпало")


if __name__ == "__main__":
    main(sys.argv[1])
