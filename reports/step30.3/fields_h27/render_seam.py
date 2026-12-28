"""Ход 27, п.3: стык L9 (hogg_01 с клампом по x≥2048) — крупно, рядом с вариантом hogg_02 (дубликатом). Только превью.
Камера у правого края арены (x_cam = 2100−1280). Фрагмент экрана вокруг стыка, ×2 (целый).
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/render_seam.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp(prefix="seam_"))
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import fields as F  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "fields_h27", "previews")


def frame(field_id: str) -> pygame.Surface:
    F.ENABLED = True
    F.LEVEL_FIELD[9] = field_id
    g = M.Game()
    g.save = SaveManager(path="/tmp/seam_progress.json")
    g.start_new_run(level_idx=8, diff_idx=0)
    g.monsters = []
    g.corpses = []
    g.player.x = 2100 - 60
    g.player.y = 750
    g.cam_x = 2100 - 1280
    g.cam_y = 750 - 360
    g.state = M.STATE_PLAYING
    g.draw()
    return g.screen.copy()


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    real = F.LEVEL_FIELD[9]
    a = frame("hogg_01")  # как у автора: клампа
    b = frame("hogg_02")  # вариант-дубликат
    F.LEVEL_FIELD[9] = real
    crop = pygame.Rect(1000, 150, 280, 420)  # вокруг стыка (экран x≈1228 = мировой x 2048)
    sheet = pygame.Surface((2 * crop.w * 2 + 30, crop.h * 2 + 40))
    sheet.fill((20, 20, 26))
    f = pygame.font.Font(None, 26)
    for i, (surf, title) in enumerate([(a, "L9 hogg_01 + кламп (x≥2048)"), (b, "L9 hogg_02 (вариант)")]):
        part = surf.subsurface(crop)
        big = pygame.transform.scale(part, (crop.w * 2, crop.h * 2))  # ×2, целый
        x = i * (crop.w * 2 + 30)
        sheet.blit(big, (x, 40))
        sheet.blit(f.render(title, True, (235, 220, 160)), (x + 6, 10))
        # метка стыка: вертикальная линия на x мира 2048 (экран 2048−820 = 1228 → в кропе 228 → ×2 = 456)
        mx = x + (1228 - crop.x) * 2
        pygame.draw.line(sheet, (80, 200, 255), (mx, 40), (mx, 40 + crop.h * 2), 1)
    pygame.image.save(sheet, os.path.join(OUT, "L9_seam_clamp_vs_hogg02.png"))
    pygame.image.save(a, os.path.join(OUT, "L9_right_edge_clamp.png"))
    print("saved L9_seam_clamp_vs_hogg02.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
