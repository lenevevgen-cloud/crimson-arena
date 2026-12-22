"""Порт reference/characters.ts (v1): четыре класса героев на движке engine.py.

СГЕНЕРИРОВАНО транспайлером transpile_characters.js из AST reference/characters.ts.
Не править вручную: исправлять транспайлер или источник и пересоздавать.
Проверка: verify_characters.py — побайтная сверка с оракулом (dump_v1_battle.ts).
"""
from engine import C, PixelGrid


def dots(p, pts, c=C["INK"]):
    for x, y in pts:
        p.dline(x, y, x, y, c)

def draw_vanguard(g, P):
    def _f1(p, *_args):
        p.poly([[12, 21], [23, 20], [24, 36], [13, 37], [11, 33], [11, 24]], C["SD"])
        p.rect(10, 24, 4, 10, C["SD"])
    def _f2(dp, lp, *_args):
        dp.rect(11, 22, 3, 2, C["OD"])
        lp.dline(14, 25, 22, 25, C["INK"])
        lp.dline(14, 31, 22, 31, C["INK"])
        dp.rect(17, 26, 3, 3, C["OD"])
        dots(lp, [[14, 22], [21, 22], [14, 35], [21, 35]])
        if P:
            lp.dline(14, 21, 22, 21, C["G"])
            lp.dline(22, 22, 22, 35, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f1, "details": _f2})
    def _f3(p, *_args):
        return p.poly([[21, 35], [30, 35], [28, 49], [24, 59], [16, 59], [17, 47]], C["SD"])
    def _f4(_dp, lp, *_args):
        lp.dline(20, 40, 19, 45, C["INK"])
        lp.dline(23, 40, 22, 44, C["SL"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f3, "details": _f4})
    def _f5(p, *_args):
        return p.poly([[16, 46], [24, 46], [25, 53], [16, 53]], C["SD"])
    def _f6(dp, *_args):
        dp.rect(18, 54, 6, 2, C["OD"])
        dots(dp, [[18, 48], [22, 48]])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f5, "details": _f6})
    def _f7(p, *_args):
        p.poly([[15, 57], [23, 56], [28, 60], [28, 63], [14, 63], [14, 60]], C["SD"])
        p.poly([[16, 58], [23, 58], [25, 60], [16, 60]], C["SL"])
    def _f8(_dp, lp, *_args):
        lp.dline(15, 61, 26, 61, C["INK"])
        if P:
            lp.dline(16, 57, 23, 57, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f7, "details": _f8})
    g.sole(14, 28)
    def _f9(p, *_args):
        return p.poly([[29, 38], [37, 38], [40, 48], [32, 50]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f9})
    def _f10(p, *_args):
        return p.poly([[31, 45], [40, 45], [41, 51], [32, 52]], C["SD"])
    def _f11(dp, *_args):
        dp.dline(33, 47, 38, 47, C["SL"])
        if P:
            dp.dline(33, 49, 38, 49, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f10, "details": _f11})
    def _f12(p, *_args):
        return p.poly([[32, 50], [41, 49], [42, 58], [33, 59]], C["SD"])
    def _f13(dp, lp, *_args):
        dp.rect(33, 53, 8, 2, C["OD"])
        lp.dline(35, 51, 35, 57, C["INK"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f12, "details": _f13})
    def _f14(p, *_args):
        p.poly([[32, 57], [41, 56], [47, 60], [47, 63], [32, 63]], C["SD"])
        p.poly([[34, 58], [41, 58], [44, 60], [34, 60]], C["SL"])
    def _f15(_dp, lp, *_args):
        lp.dline(33, 61, 45, 61, C["INK"])
        if P:
            lp.dline(33, 57, 41, 57, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f14, "details": _f15})
    g.sole(32, 47)
    def _f16(p, *_args):
        return p.poly([[23, 23], [36, 22], [40, 30], [38, 40], [24, 40], [21, 33]], C["SD"])
    def _f17(dp, lp, *_args):
        dp.poly([[29, 26], [37, 26], [38, 29], [30, 30]], C["OD"])
        dp.dline(30, 27, 36, 27, C["OL"])
        lp.dline(25, 33, 35, 33, C["INK"])
        for vx in [26, 29, 32]:
            lp.dline(vx, 34, vx, 37, C["INK"])
        if P:
            lp.dline(24, 24, 35, 23, C["G"])
            lp.dline(25, 39, 37, 39, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f16, "details": _f17})
    def _f18(p, *_args):
        return p.poly([[24, 20], [35, 20], [36, 25], [24, 25]], C["OD"])
    def _f19(_dp, lp, *_args):
        lp.dline(25, 22, 34, 22, C["INK"])
        lp.dline(28, 21, 28, 24, C["OL"])
    g.part({"mat": {"kind": "orange", "rim": False}, "draw": _f18, "details": _f19})
    def _f20(p, *_args):
        return p.poly([[23, 38], [39, 38], [39, 42], [23, 42]], C["SD"])
    def _f21(dp, *_args):
        return dp.rect(31, 39, 4, 3, (C["G"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f20, "details": _f21})
    def _f22(p, *_args):
        p.rect(24, 39, 4, 4, C["OD"])
        p.rect(28, 39, 3, 4, C["OD"])
    def _f23(_dp, lp, *_args):
        lp.dline(24, 41, 27, 41, C["INK"])
    g.part({"mat": {"kind": "orange", "rim": False}, "draw": _f22, "details": _f23})
    def _f24(p, *_args):
        return p.poly([[22, 27], [28, 28], [30, 33], [46, 32], [47, 36], [26, 37], [21, 32]], C["SD"])
    def _f25(_dp, lp, *_args):
        return lp.dline(26, 33, 31, 34, C["INK"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f24, "details": _f25})
    def _f26(p, *_args):
        return p.poly([[29, 27], [37, 27], [36, 38], [31, 40], [28, 35]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f26})
    def _f27(p, *_args):
        return p.poly([[25, 23], [38, 22], [42, 25], [41, 31], [29, 32], [24, 29]], C["SD"])
    def _f28(dp, lp, *_args):
        dp.poly([[33, 23], [37, 23], [35, 30], [31, 30]], C["OD"])
        dp.dline(34, 24, 32, 29, C["OL"])
        lp.dline(26, 30, 39, 30, C["INK"])
        dots(lp, [[27, 25], [39, 26]])
        if P:
            lp.dline(26, 23, 37, 22, C["G"])
            lp.dline(25, 24, 25, 28, C["G"])
            dp.rect(37, 25, 3, 2, C["CY"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f27, "details": _f28})
    def _f29(p, *_args):
        return p.rect(21, 13, 4, 7, C["SD"])
    def _f30(dp, *_args):
        return dp.dline(22, 15, 23, 15, C["SL"])
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f29, "details": _f30})
    def _f31(p, *_args):
        p.poly([[24, 8], [35, 7], [40, 10], [41, 16], [37, 21], [25, 21], [22, 17], [22, 11]], C["SD"])
        p.rect(26, 6, 9, 2, C["SD"])
    def _f32(dp, lp, *_args):
        dp.poly([[27, 9], [30, 9], [30, 20], [27, 20]], C["OD"])
        dp.dline(28, 10, 28, 19, C["OL"])
        lp.dline(25, 18, 26, 18, C["INK"])
        dots(lp, [[33, 9], [36, 9]])
        if P:
            lp.dline(25, 8, 35, 7, C["G"])
            dp.poly([[31, 8], [33, 9], [31, 10], [30, 9]], C["G"])
            dp.dline(27, 6, 33, 6, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f31, "details": _f32})
    def _f33(p, *_args):
        return (p.poly([[32, 11], [41, 11], [41, 14], [32, 14]], C["CY"]) if P else p.poly([[32, 12], [40, 12], [40, 14], [32, 14]], C["CY"]))
    g.part({"mat": {"kind": "visor", "rim": False}, "draw": _f33})
    def _f34(p, *_args):
        p.poly([[33, 15], [41, 15], [44, 18], [44, 22], [39, 24], [33, 21]], C["SD"])
        p.disc(40, 20, 2.9, C["OD"])
        p.disc(40, 20, 1.8, C["INK"])
    def _f35(dp, lp, *_args):
        dots(dp, [[40, 20]], C["OL"])
        lp.dline(34, 17, 37, 17, C["INK"])
        if P:
            lp.dline(34, 16, 40, 16, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f34, "details": _f35})
    def _f36(p, *_args):
        return p.poly([[30, 33], [40, 32], [41, 37], [31, 38]], C["SD"])
    def _f37(dp, *_args):
        dp.rect(37, 33, 2, 4, C["OD"])
        if P:
            dp.dline(31, 34, 36, 34, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f36, "details": _f37})
    def _f38(p, *_args):
        p.poly([[25, 28], [47, 27], [50, 29], [50, 35], [35, 36], [27, 35], [25, 33]], C["SD"])
        p.rect(28, 26, 19, 2, C["SD"])
    def _f39(dp, lp, *_args):
        dp.poly([[36, 29], [45, 28], [46, 32], [36, 33]], C["OD"])
        dp.dline(37, 30, 44, 29, C["OL"])
        for x in [30, 34, 42]:
            dp.dline(x, 26, x, 26, C["SL"])
        lp.dline(26, 32, 31, 32, C["INK"])
        if P:
            dp.dline(29, 26, 45, 26, C["G"])
            dp.rect(46, 33, 3, 1, C["CY"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f38, "details": _f39})
    def _f40(p, *_args):
        return p.rect(48, 28, 12, 5, C["SD"])
    def _f41(dp, lp, *_args):
        for vx in [50, 53, 56]:
            lp.dline(vx, 29, vx, 31, C["INK"])
        dp.dline(49, 28, 57, 28, C["SL"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f40, "details": _f41})
    def _f42(p, *_args):
        return p.poly([[59, 27], [62, 27], [62, 34], [59, 34]], C["SD"])
    def _f43(dp, *_args):
        dp.dline(61, 29, 61, 32, C["INK"])
        if P:
            dp.dline(60, 28, 60, 33, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f42, "details": _f43})
    def _f44(p, *_args):
        return p.poly([[38, 35], [43, 35], [43, 40], [38, 40]], C["SD"])
    def _f45(dp, *_args):
        return dp.dline(39, 38, 41, 38, (C["G"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f44, "details": _f45})
    def _f46(p, *_args):
        return p.poly([[29, 34], [33, 34], [32, 39], [28, 39]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f46})
    def _f47(p, *_args):
        p.rect(28, 34, 4, 4, C["SD"])
        p.rect(45, 32, 4, 4, C["SD"])
    def _f48(dp, *_args):
        dp.dline(29, 35, 30, 35, C["SL"])
        dp.dline(46, 33, 47, 33, C["SL"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f47, "details": _f48})


def draw_recon(g, P):
    def _f49(p, *_args):
        p.poly([[25, 20], [16, 19], [8, 20], [4, 19], [5, 23], [11, 24], [21, 23]], C["OD"])
        p.poly([[24, 24], [15, 27], [8, 31], [4, 34], [8, 34], [15, 30], [23, 27]], C["OD"])
    def _f50(dp, lp, *_args):
        dp.dline(6, 21, 13, 21, C["OL"])
        dp.dline(10, 30, 16, 27, C["OL"])
        lp.dline(13, 22, 20, 21, C["INK"])
        lp.dline(12, 28, 18, 26, C["INK"])
        if P:
            dp.dline(8, 22, 15, 22, C["G"])
            dp.dline(11, 31, 16, 28, C["G"])
    g.part({"mat": {"kind": "orange", "rim": False}, "draw": _f49, "details": _f50})
    def _f51(p, *_args):
        return p.poly([[21, 12], [23, 12], [17, 2], [16, 2]], C["SD"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f51})
    def _f52(p, *_args):
        return p.rect(14, 2, 3, 2, C["OD"])
    def _f53(dp, *_args):
        return dp.dline(15, 2, 15, 2, C["OL"])
    g.part({"mat": {"kind": "orange", "rim": False}, "draw": _f52, "details": _f53})
    def _f54(p, *_args):
        p.poly([[19, 25], [25, 25], [25, 35], [19, 35]], C["SD"])
        p.rect(18, 27, 2, 6, C["SD"])
    def _f55(dp, lp, *_args):
        lp.dline(20, 29, 24, 29, C["INK"])
        dp.dline(21, 31, 23, 31, (C["CY"] if P else C["OD"]))
        if P:
            dp.dline(20, 26, 23, 26, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f54, "details": _f55})
    def _f56(p, *_args):
        return p.poly([[24, 35], [30, 37], [23, 48], [17, 58], [11, 57], [15, 47], [19, 38]], C["SD"])
    def _f57(_dp, lp, *_args):
        return lp.dline(21, 40, 18, 47, C["INK"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f56, "details": _f57})
    def _f58(p, *_args):
        return p.poly([[14, 47], [22, 48], [18, 59], [11, 59]], C["SD"])
    def _f59(dp, *_args):
        return dp.rect(13, 52, 7, 2, C["OD"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f58, "details": _f59})
    def _f60(p, *_args):
        p.poly([[10, 57], [17, 57], [21, 60], [21, 63], [8, 63], [8, 60]], C["SD"])
        p.poly([[11, 58], [17, 58], [19, 60], [11, 60]], C["SL"])
    def _f61(_dp, lp, *_args):
        if P:
            lp.dline(11, 57, 17, 57, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f60, "details": _f61})
    g.sole(8, 21)
    def _f62(p, *_args):
        return p.poly([[28, 36], [36, 36], [42, 46], [36, 50], [31, 45]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f62})
    def _f63(p, *_args):
        return p.poly([[35, 44], [43, 44], [44, 50], [36, 51]], C["SD"])
    def _f64(dp, *_args):
        return dp.dline(37, 46, 41, 46, C["SL"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f63, "details": _f64})
    def _f65(p, *_args):
        return p.poly([[35, 49], [43, 49], [42, 59], [34, 59]], C["SD"])
    def _f66(dp, *_args):
        dp.rect(35, 53, 7, 2, C["OD"])
        if P:
            dp.dline(38, 50, 38, 52, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f65, "details": _f66})
    def _f67(p, *_args):
        p.poly([[34, 57], [41, 56], [49, 60], [49, 63], [33, 63], [33, 60]], C["SD"])
        p.poly([[36, 58], [41, 58], [45, 60], [36, 60]], C["SL"])
    def _f68(_dp, lp, *_args):
        if P:
            lp.dline(35, 57, 41, 57, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f67, "details": _f68})
    g.sole(33, 49)
    def _f69(p, *_args):
        return p.poly([[24, 23], [33, 23], [38, 33], [33, 39], [24, 37], [22, 29]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f69})
    def _f70(p, *_args):
        return p.poly([[27, 24], [34, 24], [38, 32], [31, 35], [26, 31]], C["SD"])
    def _f71(dp, lp, *_args):
        dp.poly([[30, 27], [35, 27], [34, 29], [29, 29]], C["OD"])
        lp.dline(28, 32, 33, 33, C["INK"])
        dots(lp, [[29, 25], [33, 25]])
        if P:
            lp.dline(28, 24, 34, 24, C["G"])
            lp.dline(27, 25, 27, 31, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f70, "details": _f71})
    def _f72(p, *_args):
        return p.poly([[23, 35], [34, 36], [34, 40], [23, 39]], C["SD"])
    def _f73(dp, *_args):
        return dp.rect(29, 36, 3, 3, (C["G"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f72, "details": _f73})
    def _f74(p, *_args):
        return p.poly([[24, 26], [30, 27], [32, 30], [47, 29], [48, 33], [28, 35], [23, 30]], C["SD"])
    def _f75(_dp, lp, *_args):
        return lp.dline(28, 31, 34, 31, C["INK"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f74, "details": _f75})
    def _f76(p, *_args):
        return p.poly([[23, 19], [35, 20], [36, 25], [24, 25]], C["SD"])
    def _f77(_dp, lp, *_args):
        lp.dline(24, 22, 34, 23, C["INK"])
        lp.dline(25, 20, 33, 21, C["SL"])
    g.part({"mat": {"kind": "suit", "rim": True}, "draw": _f76, "details": _f77})
    def _f78(p, *_args):
        return p.poly([[22, 13], [25, 6], [32, 5], [38, 9], [44, 13], [38, 15], [37, 21], [26, 22], [22, 18]], C["SD"])
    def _f79(_dp, lp, *_args):
        lp.dline(25, 8, 31, 7, C["SL"])
        lp.dline(24, 14, 25, 20, C["INK"])
        lp.dline(27, 15, 28, 20, C["INK"])
        if P:
            lp.dline(26, 7, 32, 6, C["G"])
            lp.dline(32, 6, 38, 10, C["G"])
    g.part({"mat": {"kind": "suit", "rim": True}, "draw": _f78, "details": _f79})
    def _f80(p, *_args):
        return p.poly([[31, 11], [44, 13], [42, 18], [37, 21], [30, 20]], C["SD"])
    def _f81(dp, lp, *_args):
        dp.poly([[33, 17], [41, 16], [40, 18], [33, 19]], C["OD"])
        lp.dline(32, 20, 37, 20, C["INK"])
        if P:
            lp.dline(32, 11, 42, 13, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f80, "details": _f81})
    def _f82(p, *_args):
        return (p.poly([[32, 11], [42, 13], [41, 15], [32, 14]], C["CY"]) if P else p.poly([[33, 12], [42, 14], [41, 15], [33, 14]], C["CY"]))
    g.part({"mat": {"kind": "visor", "rim": False}, "draw": _f82})
    def _f83(p, *_args):
        return p.poly([[25, 28], [31, 29], [30, 37], [37, 35], [38, 39], [28, 40], [24, 35]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f83})
    def _f84(p, *_args):
        return p.poly([[30, 33], [38, 32], [39, 37], [31, 38]], C["SD"])
    def _f85(dp, *_args):
        return dp.rect(32, 33, 2, 4, C["OD"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f84, "details": _f85})
    def _f86(p, *_args):
        return p.poly([[23, 27], [31, 26], [32, 32], [24, 33]], C["SD"])
    def _f87(dp, *_args):
        return dp.dline(26, 28, 29, 28, (C["G"] if P else C["SL"]))
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f86, "details": _f87})
    def _f88(p, *_args):
        return p.poly([[29, 26], [49, 25], [51, 27], [51, 31], [32, 32], [29, 30]], C["SD"])
    def _f89(dp, lp, *_args):
        dp.poly([[33, 28], [47, 27], [47, 29], [33, 30]], C["OD"])
        lp.dline(35, 25, 45, 25, C["INK"])
        if P:
            dp.dline(33, 27, 47, 26, C["G"])
            dp.dline(44, 30, 46, 30, C["CY"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f88, "details": _f89})
    def _f90(p, *_args):
        p.rect(49, 26, 13, 3, C["SD"])
        p.rect(50, 29, 8, 1, C["SD"])
    def _f91(dp, *_args):
        for cx in [51, 54, 57]:
            dp.dline(cx, 26, cx, 28, C["CY"])
        if P:
            dp.dline(50, 28, 59, 28, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f90, "details": _f91})
    def _f92(p, *_args):
        p.rect(58, 24, 4, 2, C["SD"])
        p.rect(58, 29, 4, 2, C["SD"])
    def _f93(dp, *_args):
        return dp.dline(60, 24, 61, 24, (C["CY"] if P else C["SL"]))
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f92, "details": _f93})
    def _f94(p, *_args):
        p.rect(35, 22, 14, 4, C["SD"])
        p.rect(48, 20, 4, 6, C["SD"])
        p.rect(40, 20, 3, 3, C["SD"])
    def _f95(dp, lp, *_args):
        dp.dline(50, 21, 50, 24, C["CY"])
        lp.dline(36, 23, 46, 23, C["SL"])
        if P:
            dp.dline(40, 20, 42, 20, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f94, "details": _f95})
    def _f96(p, *_args):
        return p.poly([[37, 31], [42, 31], [43, 37], [38, 37]], C["SD"])
    def _f97(dp, *_args):
        return dp.dline(39, 35, 41, 35, (C["G"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f96, "details": _f97})
    def _f98(p, *_args):
        p.rect(43, 29, 4, 4, C["SD"])
        p.rect(32, 32, 4, 4, C["SD"])
    def _f99(dp, *_args):
        dp.dline(44, 30, 45, 30, C["SL"])
        dp.dline(33, 33, 34, 33, C["SL"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f98, "details": _f99})


def draw_cerberus(g, P):
    def _f100(p, *_args):
        p.poly([[11, 5], [14, 5], [14, 24], [11, 24]], C["SD"])
        p.rect(10, 4, 5, 2, C["SD"])
    def _f101(dp, lp, *_args):
        dp.rect(11, 9, 3, 2, C["OD"])
        lp.dline(11, 14, 13, 14, C["INK"])
        lp.dline(11, 17, 13, 17, C["INK"])
        if P:
            dp.dline(11, 6, 13, 6, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f100, "details": _f101})
    def _f102(p, *_args):
        p.poly([[17, 4], [20, 4], [20, 23], [17, 23]], C["SD"])
        p.rect(16, 2, 5, 3, C["SD"])
    def _f103(dp, lp, *_args):
        dp.rect(17, 8, 3, 2, C["OD"])
        lp.dline(17, 13, 19, 13, C["INK"])
        lp.dline(17, 16, 19, 16, C["INK"])
        if P:
            dp.dline(17, 5, 19, 5, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f102, "details": _f103})
    def _f104(p, *_args):
        return p.poly([[11, 23], [20, 22], [22, 38], [11, 40], [8, 35], [8, 27]], C["SD"])
    def _f105(dp, lp, *_args):
        dp.rect(9, 29, 12, 4, C["OD"])
        dp.dline(10, 30, 19, 30, C["OL"])
        lp.dline(9, 35, 20, 35, C["INK"])
        if P:
            lp.dline(10, 24, 19, 23, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f104, "details": _f105})
    def _f106(p, *_args):
        return p.ellipse(19, 29, 6.5, 5.5, C["SD"])
    def _f107(dp, *_args):
        return dp.dline(15, 29, 19, 28, C["OD"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f106, "details": _f107})
    def _f108(p, *_args):
        return p.poly([[19, 39], [29, 39], [28, 58], [16, 58]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f108})
    def _f109(p, *_args):
        return p.poly([[15, 46], [27, 46], [27, 59], [15, 59]], C["SD"])
    def _f110(dp, lp, *_args):
        dp.rect(16, 50, 10, 2, C["OD"])
        lp.dline(18, 47, 18, 56, C["INK"])
        if P:
            lp.dline(24, 47, 24, 58, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f109, "details": _f110})
    def _f111(p, *_args):
        p.poly([[13, 57], [25, 57], [30, 61], [30, 63], [13, 63]], C["SD"])
        p.poly([[15, 58], [25, 58], [27, 60], [15, 60]], C["SL"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f111})
    g.sole(13, 30)
    def _f112(p, *_args):
        return p.poly([[30, 39], [40, 40], [42, 58], [30, 58]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f112})
    def _f113(p, *_args):
        return p.poly([[29, 45], [42, 45], [43, 58], [30, 59]], C["SD"])
    def _f114(dp, lp, *_args):
        dp.rect(30, 49, 12, 3, C["OD"])
        lp.dline(33, 53, 33, 58, C["INK"])
        if P:
            lp.dline(31, 46, 40, 46, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f113, "details": _f114})
    def _f115(p, *_args):
        p.poly([[29, 56], [41, 56], [49, 60], [49, 63], [29, 63]], C["SD"])
        p.poly([[31, 57], [41, 57], [45, 60], [31, 60]], C["SL"])
    def _f116(_dp, lp, *_args):
        if P:
            lp.dline(31, 56, 41, 56, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f115, "details": _f116})
    g.sole(29, 49)
    def _f117(p, *_args):
        return p.poly([[19, 24], [36, 23], [42, 31], [40, 42], [21, 42], [17, 33]], C["SD"])
    def _f118(dp, lp, *_args):
        dp.rect(34, 27, 4, 3, C["OD"])
        for vx in [24, 27, 30]:
            lp.dline(vx, 29, vx, 33, C["INK"])
        lp.dline(22, 35, 34, 36, C["INK"])
        dots(lp, [[21, 26], [37, 25]])
        if P:
            lp.dline(20, 25, 35, 24, C["G"])
            lp.dline(22, 41, 38, 41, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f117, "details": _f118})
    def _f119(p, *_args):
        return p.poly([[20, 39], [40, 40], [40, 44], [20, 43]], C["SD"])
    def _f120(dp, *_args):
        return dp.rect(24, 40, 4, 3, (C["G"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f119, "details": _f120})
    def _f121(p, *_args):
        p.poly([[19, 24], [24, 23], [35, 38], [30, 40]], C["OD"])
    def _f122(dp, lp, *_args):
        ticks = [[20, 26], [23, 28], [26, 31], [29, 33], [31, 36]]
        for tx, ty in ticks:
            dp.dline(tx, (ty + 2), (tx + 4), (ty - 1), C["INK"])
            lp.dline((tx + 1), (ty - 1), (tx + 2), (ty - 2), C["OL"])
        if P:
            lp.dline(21, 24, 34, 38, C["G"])
    g.part({"mat": {"kind": "orange", "rim": False}, "draw": _f121, "details": _f122})
    def _f123(p, *_args):
        return p.poly([[21, 29], [28, 29], [31, 35], [45, 35], [45, 39], [28, 39], [20, 34]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f123})
    def _f124(p, *_args):
        return p.ellipse(38, 30, 7, 5.5, C["SD"])
    def _f125(dp, lp, *_args):
        dp.poly([[36, 26], [39, 26], [41, 33], [38, 34]], C["OD"])
        dots(lp, [[33, 28], [42, 30]])
        if P:
            lp.dline(34, 26, 41, 27, C["G"])
            dp.rect(33, 31, 2, 2, C["CY"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f124, "details": _f125})
    def _f126(p, *_args):
        return p.ellipse(30, 18.5, 9.5, 7.5, C["SD"])
    def _f127(dp, lp, *_args):
        dp.poly([[25, 12], [30, 11], [33, 13], [32, 15], [26, 14]], C["OD"])
        dp.dline(27, 12, 30, 12, C["OL"])
        lp.dline(22, 19, 28, 20, C["INK"])
        dots(lp, [[24, 15], [35, 12]])
        if P:
            lp.dline(25, 11, 32, 12, C["G"])
            dp.dline(23, 13, 23, 17, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f126, "details": _f127})
    def _f128(p, *_args):
        return (p.poly([[30, 12], [40, 13], [40, 15], [30, 15]], C["CY"]) if P else p.poly([[31, 13], [40, 14], [40, 16], [31, 15]], C["CY"]))
    g.part({"mat": {"kind": "visor", "rim": False}, "draw": _f128})
    def _f129(p, *_args):
        p.poly([[32, 17], [41, 18], [41, 24], [33, 25]], C["SD"])
        p.poly([[33, 18], [40, 19], [40, 23], [34, 24]], C["OD"])
        p.poly([[34, 19], [39, 19], [39, 22], [34, 23]], C["OL"])
    def _f130(dp, lp, *_args):
        for gx in [35, 37, 39]:
            dp.dline(gx, 19, gx, 23, C["INK"])
        lp.dline(33, 24, 40, 23, C["INK"])
        if P:
            lp.dline(33, 18, 40, 18, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f129, "details": _f130})
    def _f131(p, *_args):
        return p.poly([[33, 32], [40, 33], [39, 40], [34, 41]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f131})
    def _f132(p, *_args):
        return p.ellipse(41, 42, 6.5, 6, C["SD"])
    def _f133(dp, lp, *_args):
        dp.disc(41, 42, 3.2, C["OD"])
        dp.dline(40, 41, 41, 41, C["OL"])
        dp.disc(41, 42, 1.2, C["INK"])
        lp.dline(37, 45, 44, 46, C["INK"])
        if P:
            dp.dline(39, 39, 42, 39, C["G"])
            dp.dline(44, 40, 44, 43, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f132, "details": _f133})
    def _f134(p, *_args):
        return p.poly([[31, 31], [50, 31], [52, 38], [33, 40], [30, 37]], C["SD"])
    def _f135(dp, lp, *_args):
        dp.rect(40, 33, 9, 4, C["OD"])
        dp.dline(41, 34, 48, 34, C["OL"])
        lp.dline(33, 34, 37, 34, C["INK"])
        if P:
            dp.dline(33, 32, 48, 32, C["G"])
            dp.rect(33, 35, 3, 3, C["CY"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f134, "details": _f135})
    def _f136(p, *_args):
        p.rect(50, 32, 11, 8, C["SD"])
        p.rect(49, 34, 12, 1, C["INK"])
        p.rect(49, 37, 12, 1, C["INK"])
        p.rect(59, 31, 3, 10, C["SD"])
    def _f137(dp, lp, *_args):
        for gx in [52, 55]:
            lp.dline(gx, 33, gx, 33, C["SL"])
            lp.dline(gx, 36, gx, 36, C["SL"])
        dp.dline(60, 32, 60, 39, C["INK"])
        if P:
            dp.dline(59, 32, 59, 39, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f136, "details": _f137})
    def _f138(p, *_args):
        p.rect(33, 38, 4, 4, C["SD"])
        p.rect(45, 38, 4, 4, C["SD"])
    def _f139(dp, *_args):
        dp.dline(34, 39, 35, 39, C["SL"])
        dp.dline(46, 39, 47, 39, C["SL"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f138, "details": _f139})


def draw_specter(g, P):
    def _f140(p, *_args):
        return p.poly([[25, 25], [24, 19], [8, 12], [12, 22], [19, 29]], C["SD"])
    def _f141(dp, lp, *_args):
        lp.dline(20, 21, 11, 15, C["INK"])
        dp.dline(18, 20, 12, 16, (C["G"] if P else C["OD"]))
        if P:
            dp.dline(11, 14, 13, 15, C["CY"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f140, "details": _f141})
    def _f142(p, *_args):
        return p.poly([[23, 30], [21, 25], [5, 23], [11, 30], [19, 35]], C["SD"])
    def _f143(dp, lp, *_args):
        lp.dline(19, 28, 10, 26, C["INK"])
        dp.dline(8, 25, 11, 26, (C["CY"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f142, "details": _f143})
    def _f144(p, *_args):
        return p.poly([[19, 31], [25, 33], [22, 47], [17, 52], [15, 48], [10, 50], [13, 39]], C["SD"])
    def _f145(dp, lp, *_args):
        dp.poly([[15, 35], [21, 36], [19, 45], [14, 46]], C["OD"])
        lp.dline(20, 35, 18, 46, C["INK"])
        if P:
            dp.dline(16, 37, 15, 44, C["G"])
            dp.dline(20, 37, 18, 44, C["G"])
    g.part({"mat": {"kind": "suit", "rim": True}, "draw": _f144, "details": _f145})
    def _f146(p, *_args):
        return p.poly([[21, 26], [27, 26], [27, 35], [21, 35]], C["SD"])
    def _f147(dp, *_args):
        return dp.rect(22, 28, 2, 4, (C["CY"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f146, "details": _f147})
    def _f148(p, *_args):
        return p.poly([[23, 37], [30, 39], [24, 48], [25, 58], [18, 59], [16, 47]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f148})
    def _f149(p, *_args):
        return p.poly([[17, 48], [25, 48], [25, 59], [17, 59]], C["SD"])
    def _f150(dp, *_args):
        return dp.rect(18, 52, 6, 2, C["OD"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f149, "details": _f150})
    def _f151(p, *_args):
        p.poly([[17, 57], [24, 56], [29, 61], [29, 63], [16, 63]], C["SD"])
        p.poly([[18, 58], [24, 58], [26, 60], [18, 60]], C["SL"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f151})
    g.sole(16, 29)
    def _f152(p, *_args):
        return p.poly([[30, 38], [37, 38], [43, 46], [36, 50], [31, 44]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f152})
    def _f153(p, *_args):
        p.poly([[35, 48], [43, 47], [42, 59], [34, 59]], C["SD"])
        p.poly([[35, 49], [32, 55], [35, 56]], C["SD"])
    def _f154(dp, lp, *_args):
        dp.rect(36, 51, 6, 2, C["OD"])
        lp.dline(40, 48, 40, 57, C["INK"])
        if P:
            lp.dline(36, 49, 36, 57, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f153, "details": _f154})
    def _f155(p, *_args):
        p.poly([[33, 57], [41, 56], [50, 60], [50, 63], [33, 63]], C["SD"])
        p.poly([[35, 58], [41, 58], [46, 60], [35, 60]], C["SL"])
    def _f156(_dp, lp, *_args):
        if P:
            lp.dline(34, 57, 41, 57, C["G"])
    g.part({"mat": {"kind": "steelDark", "rim": True}, "draw": _f155, "details": _f156})
    g.sole(33, 50)
    def _f157(p, *_args):
        return p.poly([[25, 24], [35, 24], [38, 34], [34, 40], [24, 38], [21, 30]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f157})
    def _f158(p, *_args):
        return p.poly([[28, 25], [36, 25], [38, 33], [31, 36], [26, 31]], C["SD"])
    def _f159(dp, lp, *_args):
        dp.line(31, 27, 33, 32, 1.2, (C["CY"] if P else C["OD"]))
        lp.dline(28, 32, 31, 34, C["INK"])
        if P:
            lp.dline(29, 25, 35, 25, C["G"])
            lp.dline(36, 26, 37, 31, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f158, "details": _f159})
    def _f160(p, *_args):
        return p.poly([[23, 36], [35, 37], [35, 41], [23, 40]], C["SD"])
    def _f161(dp, *_args):
        return dp.rect(26, 37, 3, 3, (C["G"] if P else C["OD"]))
    g.part({"mat": {"kind": "steelDark", "rim": False}, "draw": _f160, "details": _f161})
    def _f162(p, *_args):
        return p.poly([[23, 26], [29, 27], [28, 34], [36, 36], [35, 40], [25, 38], [21, 32]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f162})
    def _f163(p, *_args):
        return p.poly([[26, 23], [36, 23], [39, 26], [35, 30], [26, 29]], C["SD"])
    def _f164(dp, lp, *_args):
        dp.rect(29, 25, 5, 2, C["OD"])
        lp.dline(27, 28, 33, 28, C["INK"])
        if P:
            lp.dline(27, 23, 35, 23, C["G"])
            dp.rect(34, 26, 2, 2, C["CY"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f163, "details": _f164})
    def _f165(p, *_args):
        return p.poly([[15, 4], [27, 8], [33, 10], [40, 13], [43, 17], [39, 21], [28, 22], [23, 18], [21, 12]], C["SD"])
    def _f166(dp, lp, *_args):
        lp.dline(18, 6, 32, 11, C["INK"])
        lp.dline(28, 19, 37, 20, C["INK"])
        dp.dline(25, 11, 30, 12, (C["G"] if P else C["OD"]))
        if P:
            lp.dline(17, 5, 29, 9, C["G"])
            lp.dline(31, 10, 39, 13, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f165, "details": _f166})
    def _f167(p, *_args):
        return (p.poly([[32, 12], [42, 14], [41, 17], [32, 15]], C["CY"]) if P else p.poly([[33, 13], [41, 15], [41, 17], [33, 15]], C["CY"]))
    g.part({"mat": {"kind": "visor", "rim": False}, "draw": _f167})
    def _f168(p, *_args):
        return p.poly([[30, 27], [37, 28], [36, 38], [31, 40], [29, 35]], C["SD"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f168})
    def _f169(p, *_args):
        return p.poly([[30, 33], [38, 32], [39, 38], [31, 39]], C["SD"])
    def _f170(dp, *_args):
        return dp.dline(32, 34, 36, 34, (C["G"] if P else C["SL"]))
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f169, "details": _f170})
    def _f171(p, *_args):
        return p.poly([[38, 32], [45, 27], [52, 22], [59, 16], [62, 13], [57, 21], [50, 27], [43, 33], [37, 35]], C["SD"])
    def _f172(dp, lp, *_args):
        if P:
            dp.dline(40, 33, 44, 30, C["CY"])
            dp.dline(46, 29, 50, 25, C["CY"])
            dp.dline(52, 24, 57, 19, C["CY"])
        else:
            dp.dline(43, 31, 48, 28, C["SL"])
            dp.dline(52, 25, 56, 21, C["SL"])
        lp.dline(41, 30, 47, 26, (C["G"] if P else C["INK"]))
        if P:
            lp.dline(50, 25, 56, 20, C["G"])
    g.part({"mat": {"kind": "steel", "rim": True}, "draw": _f171, "details": _f172})
    def _f173(p, *_args):
        return p.poly([[34, 32], [38, 30], [41, 35], [37, 38]], (C["G"] if P else C["OD"]))
    g.part({"mat": {"kind": ("gold" if P else "orange"), "rim": False}, "draw": _f173})
    def _f174(p, *_args):
        p.line(36, 35, 29, 42, 2.4, C["SD"])
        p.disc(29, 42, 1.7, C["SD"])
    def _f175(dp, *_args):
        return dp.dline(29, 41, 29, 41, (C["G"] if P else C["OL"]))
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f174, "details": _f175})
    def _f176(p, *_args):
        p.rect(30, 38, 4, 4, C["SD"])
        p.rect(34, 35, 4, 4, C["SD"])
    def _f177(dp, *_args):
        dp.dline(31, 39, 32, 39, C["SL"])
        dp.dline(35, 36, 36, 36, C["SL"])
    g.part({"mat": {"kind": "suit", "rim": False}, "draw": _f176, "details": _f177})


def render_character(class_id, premium=False, portrait=False):
    """renderCharacter(classId, {premium, portrait}) из characters.ts (только battle, 64 px)."""
    g = PixelGrid(192 if portrait else 64, premium)
    P = premium
    if class_id == "vanguard":
        draw_vanguard(g, P)
    elif class_id == "recon":
        draw_recon(g, P)
    elif class_id == "cerberus":
        draw_cerberus(g, P)
    else:
        draw_specter(g, P)
    g.center_horizontally()
    return g
