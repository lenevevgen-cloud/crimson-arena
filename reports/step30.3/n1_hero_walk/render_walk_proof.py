"""Ход 30, задача 4 (замечание автора: ноги дёргаются) — доказательство плавности ходьбы.

Берёт кадры героя из ТЕКУЩЕГО генератора игры (assets._generate_player_class_sprites) и выбирает их
той же функцией, что игра (hero_vanguard.pick_frame) при ходьбе: фаза шага 0,1,2,... — по одному кадру на шаг.

Выход в этой папке:
  walk_strip_<метка>.png — лента кадров ходьбы, увеличение ×4 (целое, пиксель-арт не сглаживается);
  walk_<метка>.gif       — анимация; время кадра задано аргументом (по скорости игры).
Запуск: .venv/bin/python reports/step30.3/n1_hero_walk/render_walk_proof.py <метка> <мс_на_кадр> [класс]
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp(prefix="walk_proof_"))

import pygame  # noqa: E402
from PIL import Image  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))
import assets  # noqa: E402
import hero_vanguard as HV  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "n1_hero_walk")
LABEL = sys.argv[1] if len(sys.argv) > 1 else "after"
FRAME_MS = int(sys.argv[2]) if len(sys.argv) > 2 else 100
CID = sys.argv[3] if len(sys.argv) > 3 else "rifleman"
SCALE = 4
BG = (40, 44, 58)


def main() -> int:
    res = assets._generate_player_class_sprites({})
    frames = res[CID]["right"]
    walk_n = len(frames) - 4                      # кадры ходьбы: 4 до правки, 8 после
    seq = [HV.pick_frame(frames, float(step), True, False, 0.0) for step in range(walk_n)]
    seq = seq + [seq[0]]                          # замыкаем цикл для просмотра
    w, h = seq[0].get_size()
    cell = w * SCALE
    strip = pygame.Surface((len(seq) * (cell + 12) + 12, h * SCALE + 24))
    strip.fill(BG)
    for i, f in enumerate(seq):
        strip.blit(pygame.transform.scale(f, (cell, h * SCALE)), (12 + i * (cell + 12), 12))
    pygame.image.save(strip, os.path.join(OUT, f"walk_strip_{LABEL}.png"))

    imgs = []
    for f in seq:
        big = pygame.transform.scale(f, (cell, h * SCALE))
        imgs.append(Image.frombytes("RGB", (cell, h * SCALE), pygame.image.tobytes(big, "RGB")))
    imgs[0].save(os.path.join(OUT, f"walk_{LABEL}.gif"), save_all=True, append_images=imgs[1:],
                 duration=FRAME_MS, loop=0, disposal=2)
    print(f"{LABEL}: кадров цикла {walk_n}, кадр {FRAME_MS} мс, файлы walk_strip_{LABEL}.png / walk_{LABEL}.gif")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
