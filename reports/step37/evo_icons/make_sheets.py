"""Превью иконок эволюций (ход 37): лист «референс → сырьё → 48 ×1 → 48 ×2» по 10 эволюциям.
Запуск из корня репозитория: python reports/step37/evo_icons/make_sheets.py
Пишет reports/step37/evo_icons/sheet_refs_vs_art.png (до вставки) и крупные карточки (×4) для №2, №6, №10."""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import sys  # noqa: E402
import pygame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REF = os.path.join(ROOT, "reports", "step35", "evolutions", "ref")
KEYED = os.path.join(HERE, "keyed512")
ART = os.path.join(ROOT, "evolution_art")

# порядок — как в evolutions.EVOLUTIONS (номер в скобках — как в отчёте)
ORDER = [
    ("last_word", "crit", "1"),
    ("meat_grinder", "berserk", "2"),
    ("wildfire", "move_speed", "3"),
    ("bastion", "armor", "4"),
    ("gravedigger", "magnet", "5"),
    ("guillotine", "accuracy", "6"),
    ("absolute_zero", "luck", "7"),
    ("doom", "explosion", "8"),
    ("corona", "pierce", "9"),
    ("black_mold", "fire_rate", "10"),
]
BG = (28, 32, 42)
GOLD = (255, 226, 110)
ROW_H = 140
COLS = [("референс 64 px x2", 128), ("сырьё 512 - вырезка", 128), ("48 px x1 nearest", 48), ("48 px x2 nearest", 96)]


def load_art(uid):
    return pygame.image.load(os.path.join(ART, f"evo_{uid}.png"))


def main(sheet_path, big_path=None, with_art=True):
    import hud_text as HT  # шрифт ui2 (кириллица)
    pygame.init()
    pygame.display.set_mode((1, 1))
    font = None
    cw = [c[1] + 24 for c in COLS]
    W = 60 + sum(cw)
    H = 40 + ROW_H * len(ORDER)
    surf = pygame.Surface((W, H))
    surf.fill((18, 20, 28))
    x0 = [60 + sum(cw[:i]) for i in range(len(cw))]
    for i, (label, _) in enumerate(COLS):
        surf.blit(HT.render(label, "sm", HT.TEXT), (x0[i] + 6, 12))
    for r, (uid, ref, num) in enumerate(ORDER):
        y = 40 + r * ROW_H
        surf.blit(HT.render(num, "sm", HT.ACCENT), (14, y + ROW_H // 2 - 8))
        pygame.draw.rect(surf, BG, (x0[0], y + 4, sum(cw) - 8, ROW_H - 8), border_radius=6)
        refimg = pygame.transform.scale(pygame.image.load(os.path.join(REF, f"{ref}.png")), (128, 128))
        raw = pygame.transform.scale(pygame.image.load(os.path.join(KEYED, f"evo_{uid}.png")), (128, 128))
        surf.blit(refimg, (x0[0] + 12, y + 6))
        surf.blit(raw, (x0[1] + 12, y + 6))
        if with_art:
            art = load_art(uid)
            surf.blit(art, (x0[2] + 12, y + ROW_H // 2 - 24))
            surf.blit(pygame.transform.scale(art, (96, 96)), (x0[3] + 12, y + 22))
    pygame.image.save(surf, sheet_path)
    if big_path:
        big = [("№2 Мясорубка", "meat_grinder"), ("№6 Гильотина", "guillotine"), ("№10 Чёрная плесень", "black_mold")]
        bw = 3 * 230 + 20
        out = pygame.Surface((bw, 260))
        out.fill((18, 20, 28))
        for k, (label, uid) in enumerate(big):
            x = 10 + k * 230
            out.blit(HT.render(label, "sm", HT.TEXT), (x, 8))
            tile = pygame.Surface((208, 200))
            tile.fill(BG)
            art = load_art(uid)
            big4 = pygame.transform.scale(art, (art.get_width() * 4, art.get_height() * 4))
            tile.blit(big4, big4.get_rect(center=(104, 100)))
            out.blit(tile, (x, 30))
        pygame.image.save(out, big_path)


if __name__ == "__main__":
    import sys
    main(os.path.join(HERE, "sheet_refs_vs_art.png"), os.path.join(HERE, "big_2_6_10_x4.png"), with_art=os.path.isdir(ART) and "--noart" not in sys.argv)
