"""Побайтная сверка примитивов порта engine.py с оракулом TS (oracle/v1/engine_primitives.ts).

Запуск: python verify_v1_primitives.py /tmp/oracle_v1_prims.json
"""
import json
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from engine import Painter, compute_edge_dist, C  # noqa: E402


def run_case(case):
    W, S = case["W"], case["S"]
    buf = bytearray(W * W)
    p = Painter(W, W, S, buf)
    if case["withMask"]:
        p.mask = bytearray(case["mask"])
    if case["withDist"]:
        p.dist = list(case["dist"])
        p.minDist = case["minDist"]
    for o in case["ops"]:
        op = o["op"]
        if op == "px":
            p.px(o["x"], o["y"], o["c"])
        elif op == "rawRect":
            p.rawRect(o["x"], o["y"], o["w"], o["h"], o["c"])
        elif op == "rect":
            p.rect(o["x"], o["y"], o["w"], o["h"], o["c"])
        elif op == "poly":
            p.poly(o["pts"], o["c"])
        elif op == "ellipse":
            p.ellipse(o["cx"], o["cy"], o["rx"], o["ry"], o["c"])
        elif op == "disc":
            p.disc(o["cx"], o["cy"], o["r"], o["c"])
        elif op == "line":
            p.line(o["x0"], o["y0"], o["x1"], o["y1"], o["w"], o["c"])
        elif op == "dline":
            p.dline(o["x0"], o["y0"], o["x1"], o["y1"], o["c"])
        elif op == "rawLine":
            p.rawLine(o["x0"], o["y0"], o["x1"], o["y1"], o["c"])
        elif op == "strap":
            p.strap(o["x0"], o["y0"], o["x1"], o["y1"], o["w"], o["fill"], o["border"])
        else:
            raise ValueError(op)
    return bytes(buf)


def main(path):
    d = json.load(open(path))
    total = 0
    bad = []
    counts = {}
    for n, case in enumerate(d["cases"]):
        got = run_case(case)
        exp = bytes(case["expect"])
        total += 1
        for o in case["ops"]:
            counts[o["op"]] = counts.get(o["op"], 0) + 1
        if got != exp:
            diff = sum(1 for a, b in zip(got, exp) if a != b)
            bad.append(f"case {n} (W={case['W']}): {diff} px differ")
    for n, s in enumerate(d["samples"]):
        p = Painter(s["W"], s["W"], s["S"], bytearray(s["buf"]))
        pts = p.interiorSample(s["count"], s["seed"], bytearray(s["buf"]))
        total += 1
        if pts != s["pts"]:
            bad.append(f"sample {n}: got {pts} exp {s['pts']}")
    for n, e in enumerate(d["edge"]):
        got = compute_edge_dist(bytearray(e["solid"]), e["W"], e["W"])
        total += 1
        if got != e["dist"]:
            diff = sum(1 for a, b in zip(got, e["dist"]) if a != b)
            bad.append(f"edge {n}: {diff} px differ")
    print("ops:", counts)
    print(f"checked {total} (cases {len(d['cases'])}, samples {len(d['samples'])}, edge {len(d['edge'])})")
    if bad:
        print("MISMATCH")
        for b in bad:
            print("  ", b)
        sys.exit(1)
    print("OK: побайтно совпало")


if __name__ == "__main__":
    main(sys.argv[1])
