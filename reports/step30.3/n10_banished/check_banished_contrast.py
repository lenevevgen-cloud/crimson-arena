"""N10: контраст плашки и рамки исключённой карточки (порог 4.5:1). Запуск из корня репозитория."""
import os, sys
sys.path.insert(0, os.getcwd())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import hud_text as HT

def lum(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)

def cr(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)

def h(code):
    c = HT.PALETTE[code].lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)

rows = [
    ("текст плашки «ИСКЛЮЧЕНО» P07 на заливке плашки P11", "P07", "P11"),
    ("рамка исключённой M03 на фоне карточки P01 (затемнение)", "M03", "P01"),
    ("рамка исключённой M03 на панели P02 (край без затемнения)", "M03", "P02"),
    ("контроль: P11 (прежняя диагональ/текст) на P01", "P11", "P01"),
    ("«Исключить (осталось: 0)» P05 на фоне P00 (серый, не красный)", "P05", "P00"),
]
print("контраст; порог 4.5:1")
ok = True
for name, a, b in rows:
    v = cr(h(a), h(b))
    print(f"{v:5.2f}:1  {name}  [{a} / {b}]")
print("плашка и рамка (строки 1–3): " + ("OK" if min(cr(h("P07"), h("P11")), cr(h("M03"), h("P01")), cr(h("M03"), h("P02"))) >= 4.5 else "НИЖЕ 4.5"))
