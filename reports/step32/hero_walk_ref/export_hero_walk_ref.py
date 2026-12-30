"""Ход 32, пункт 3: экспорт референса героя (пилот анимации ходьбы — Рядовой = класс rifleman).

Берём кадры direction=down из player_classes. Раскладка — как в hero_vanguard.pick_frame:
[ходьба ×(len−4), покой ×2, выстрел ×2]. У Рядового len = 12: ходьба 0–7 (полушаги), покой 8–9, выстрел 10–11.
Выстрел НЕ экспортируется. Каждый кадр — PNG ×2 nearest с подписью (направление, кадр).
Общий лист — все кадры в ряд с подписями.
Запуск из корня:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step32/hero_walk_ref/export_hero_walk_ref.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

CLASS_ID = "rifleman"   # Рядовой
DIRECTION = "down"
SCALE = 2
LABEL_H = 22


def _caption(text: str, w: int) -> pygame.Surface:
    font = pygame.font.Font(None, 20)
    band = pygame.Surface((w, LABEL_H))
    band.fill((24, 24, 30))
    t = font.render(text, True, (230, 230, 235))
    band.blit(t, (6, (LABEL_H - t.get_height()) // 2))
    return band


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1, 1))
    import assets as A
    frames = A.generate_all_assets()["player_classes"][CLASS_ID][DIRECTION]
    n = len(frames)
    walk_n = n - 4                       # раскладка pick_frame
    idle_slots = [n - 4, n - 3]
    FRAMES = [(i, f"ходьба {i + 1}/{walk_n}") for i in range(walk_n)] + \
             [(idle_slots[0], "покой 1"), (idle_slots[1], "покой 2")]
    tiles = []
    names = {}
    for idx, label in FRAMES:
        names[label] = f"walk_{idx + 1:02d}" if label.startswith("ходьба") else f"idle_{label[-1]}"
    for idx, label in FRAMES:
        f = frames[idx]
        big = pygame.transform.scale(f, (f.get_width() * SCALE, f.get_height() * SCALE))  # ×2 nearest
        w = big.get_width()
        tile = pygame.Surface((w, big.get_height() + LABEL_H))
        tile.fill((40, 40, 46))
        tile.blit(_caption(f"{DIRECTION.upper()} · {label}", w), (0, 0))
        tile.blit(big, (0, LABEL_H))
        tiles.append(tile)
        fname = f"{DIRECTION}_{names[label]}_x2.png"
        out = pygame.Surface((w, big.get_height() + LABEL_H))
        out.blit(tile, (0, 0))
        pygame.image.save(out, os.path.join(HERE, fname))
    gap = 12
    W = sum(t.get_width() for t in tiles) + gap * (len(tiles) - 1) + 16
    H = max(t.get_height() for t in tiles) + 16
    sheet = pygame.Surface((W, H))
    sheet.fill((28, 28, 34))
    x = 8
    for t in tiles:
        sheet.blit(t, (x, 8))
        x += t.get_width() + gap
    pygame.image.save(sheet, os.path.join(HERE, "hero_walk_ref_sheet_x2.png"))
    print(f"кадров у {CLASS_ID}/{DIRECTION}: {n}; ходьба {walk_n}; покой {idle_slots}; выстрел не экспортируется")
    print("saved:", ", ".join(sorted(f for f in os.listdir(HERE) if f.endswith(".png"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
