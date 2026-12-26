"""N9: контраст текстов карточки улучшений к фону панели (P02) и к светлой подложке (P03). Порог 4.5:1.
Запуск из корня репозитория: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n9_cards/check_card_contrast.py"""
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

def rgb(code):
    h = HT.PALETTE[code].lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

texts = {"HEAD (название)": HT.HEAD, "TEXT (описание)": HT.TEXT, "DIM (ранг, подписи)": HT.DIM,
         "M05 (синергия, неактивна)": HT.PALETTE["M05"], "P09 (синергия, активна)": HT.PALETTE["P09"],
         "P08 (атака)": HT.PALETTE["P08"], "P09 (защита)": HT.PALETTE["P09"], "M07 (утилита)": HT.PALETTE["M07"]}
fills = {"P02 (панель)": rgb("P02"), "P01 (подложка)": rgb("P01")}
worst = 99.0
print("текст → фон: контраст; порог 4.5:1")
for tn, tc in texts.items():
    c = HT.PALETTE[tc] if tc in HT.PALETTE else tc
    col = c if isinstance(c, tuple) else (lambda h: (int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)))(c.lstrip("#"))
    row = []
    for fn, fc in fills.items():
        v = cr(col, fc)
        worst = min(worst, v)
        row.append(f"{fn}: {v:.2f}")
    print(f"{tn:30} " + " | ".join(row))
print(f"минимум: {worst:.2f}:1 — {'OK' if worst >= 4.5 else 'НИЖЕ 4.5'}")
