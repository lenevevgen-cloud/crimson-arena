"""Инвентаризация поставки ИИ3 (ход 12/13): только чтение. Ничего не вырезает и не внедряет.

Проверяет: тип цвета PNG (альфа-канал по факту), размеры листов против конфига enemies.ts,
границы строк, полноту покрытия кадров состояниями, перекрытие строк, и по пикселям —
число видимых кадров в строке и выход содержимого за слот/за полосу строки.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/enemy3_intake/inventory.py
"""
import os, re, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ENEMY3 = os.path.normpath(os.path.join(HERE, "..", "enemy", "3"))
SRC = os.path.join(ENEMY3, "src", "data", "enemies.ts")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

def png_colortype(path):
    with open(path, "rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"
        ln, typ = struct.unpack(">I4s", f.read(8))
        w, h, bd, ct = struct.unpack(">IIBB", f.read(ln)[:10])
        f.read(4)
        rest = f.read(8)
        has_trns = False
        # ищем tRNS до IEND (листы небольшие по числу чанков)
        f.seek(0)
        f.read(8)
        while True:
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            l, t = struct.unpack(">I4s", hdr)
            f.read(l); f.read(4)
            if t == b"tRNS":
                has_trns = True
            if t == b"IEND":
                break
    names = {0: "gray", 2: "RGB", 3: "palette", 4: "gray+alpha", 6: "RGBA"}
    return w, h, bd, ct, names.get(ct, "?"), has_trns

def parse_rows():
    s = open(SRC, encoding="utf-8").read()
    out = []
    for m in re.finditer(r'id: "(\w+)".*?role: "([^"]*)".*?row: \{ src: "([^"]+)", w: (\d+), h: (\d+), y: (\d+), rh: (\d+), count: (\d+) \}.*?icon: (\d+)(.*?)(?=\n  \},)', s, re.S):
        body = m.group(10)
        states = [(k, [int(x) for x in v.split(",")]) for k, v in re.findall(r'key: "(\w+)".*?frames: \[([\d, ]+)\]', body, re.S)]
        out.append(dict(id=m.group(1), role=m.group(2), src=m.group(3), w=int(m.group(4)), h=int(m.group(5)),
                        y=int(m.group(6)), rh=int(m.group(7)), count=int(m.group(8)), icon=int(m.group(9)),
                        boss="boss: true" in body, states=states))
    return out

def runs(mask_1d, gap=3):
    """Отрезки True, разделённые разрывом не менее gap px."""
    idx = np.flatnonzero(mask_1d)
    if idx.size == 0:
        return []
    out, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - prev > gap:
            out.append((int(start), int(prev)))
            start = i
        prev = i
    out.append((int(start), int(prev)))
    return out

def main():
    pygame.init()
    rows = parse_rows()
    print(f"# Инвентаризация ИИ3 — {len(rows)} строк из enemies.ts (ENEMIES + BOSSES)")
    print("## 1. Файлы: тип цвета, альфа, размеры против конфига")
    sheets = sorted({r["src"] for r in rows})
    all_files = sorted(f for f in os.listdir(os.path.join(ENEMY3, "public", "sprites")) if f.endswith(".png"))
    for f in all_files:
        p = os.path.join(ENEMY3, "public", "sprites", f)
        w, h, bd, ct, name, trns = png_colortype(p)
        alpha = ct in (4, 6) or trns
        surf = pygame.image.load(p)
        a = pygame.surfarray.array3d(surf).transpose(1, 0, 2)
        mx = a.max(axis=2)
        dark = float((mx <= 24).mean()) * 100
        pure0 = float((a.sum(axis=2) == 0).mean()) * 100
        print(f"- {f}: {w}×{h}, {name}, bit {bd}, tRNS={trns}, альфа-канал: {'ДА' if alpha else 'НЕТ'}; "
              f"тёмных (max≤24) {dark:.1f}%, чисто #000000 {pure0:.1f}%")
    print("\n## 2. Строки: границы, полнота состояний, перекрытия")
    for sh in sheets:
        rs = [r for r in rows if r["src"] == sh]
        w, h = rs[0]["w"], rs[0]["h"]
        p = os.path.join(ENEMY3, "public", *sh.split("/"))
        pw, ph = pygame.image.load(p).get_size()
        print(f"- {sh}: конфиг {w}×{h}, файл {pw}×{ph} — {'совпадает' if (pw, ph) == (w, h) else 'НЕ совпадает'}")
        for r in rs:
            fr = sorted(i for _, lst in r["states"] for i in lst)
            cover = "полное" if fr == list(range(r["count"])) else f"РАСХОЖДЕНИЕ: {fr}"
            fw = r["w"] / r["count"]
            bounds = "в пределах" if r["y"] + r["rh"] <= r["h"] else "ЗА ПРЕДЕЛАМИ"
            print(f"  - {r['id']} ({'босс' if r['boss'] else 'враг'}): y={r['y']} rh={r['rh']} кадров={r['count']} "
                  f"ширина слота={fw:.2f} ({'целая' if abs(fw-round(fw))<1e-9 else 'дробная'}), полоса {bounds}, "
                  f"состояния {[(k, len(v)) for k, v in r['states']]}, покрытие кадров: {cover}")
        ys = sorted((r["y"], r["y"] + r["rh"], r["id"]) for r in rs)
        for (a0, a1, an), (b0, b1, bn) in zip(ys, ys[1:]):
            if b0 < a1:
                print(f"  ! перекрытие полос: {an} [{a0},{a1}) и {bn} [{b0},{b1})")
    print("\n## 3. По пикселям: видимые кадры в полосе строки (порог яркости > 24)")
    for sh in sheets:
        p = os.path.join(ENEMY3, "public", *sh.split("/"))
        a = pygame.surfarray.array3d(pygame.image.load(p)).transpose(1, 0, 2)
        mx = a.max(axis=2)
        for r in [x for x in rows if x["src"] == sh]:
            band = mx[r["y"]:r["y"] + r["rh"], :]
            col = band.max(axis=0) > 24
            seg = runs(col, gap=3)
            slot = r["w"] / r["count"]
            cross = []
            for (c0, c1) in seg:
                s0, s1 = int(c0 // slot), int(c1 // slot)
                if s0 != s1:
                    cross.append((c0, c1))
            rowv = band.max(axis=1) > 24
            rr = runs(rowv, gap=3)
            top, bot = (rr[0][0], rr[-1][1]) if rr else (None, None)
            edge = []
            if top == 0:
                edge.append("касается верхнего края полосы")
            if bot is not None and bot == r["rh"] - 1:
                edge.append("касается нижнего края полосы")
            print(f"- {r['id']}: видимых групп по X = {len(seg)} (ожидалось {r['count']}); "
                  f"группы, пересекающие границу слота = {len(cross)}; "
                  f"содержимое по Y: {top}–{bot} из {r['rh']} px"
                  + (f"; {', '.join(edge)}" if edge else ""))
    return 0

if __name__ == "__main__":
    sys.exit(main())
