"""Шаг 30.3, пункт 4п: кадры огня лагеря 1280×720 с героями в фазах 0 / T/4 / T/2 / 3T/4.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/anim/anim_shot.py
Выход: camp_anim_0.png, camp_anim_T4.png, camp_anim_T2.png, camp_anim_3T4.png (кадр целиком)
и fire_zoom_*.png (фрагмент огня ×6, ближайший сосед, для глаз; не масштаб игры).
Время кадра: t = k·T/4, T = 1.6 с. Кадр детерминирован: одна и та же сцена, меняется только огонь.
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import camp as CP  # noqa: E402
from assets import generate_all_assets  # noqa: E402
from player import CLASS_ORDER  # noqa: E402
from scene_ai2.animated_campfire import FIRE_PERIOD, FIRE_REGION  # noqa: E402
from scene_ai2.background import CANVAS  # noqa: E402
from save_manager import SaveManager  # noqa: E402


class _AllOpen:
    """Минимальная подмена сохранения: все классы открыты, подсказка не нужна."""

    def class_unlocked(self, cid):
        return True

    def class_unlock_hint(self, cid):
        return ""


OUT = os.path.join(REPO, "reports", "step30.3", "anim")
PHASES = [("0", 0.0), ("T4", 0.25 * FIRE_PERIOD), ("T2", 0.5 * FIRE_PERIOD), ("3T4", 0.75 * FIRE_PERIOD)]


def main() -> None:
    assets = generate_all_assets()
    scene = assets["camp_scene"]
    x0, y0, w, h = FIRE_REGION
    cx0, cy0 = x0 + CANVAS["ox"], y0 + CANVAS["oy"]
    for name, t in PHASES:
        surf = pygame.Surface((CP.FRAME_W, CP.FRAME_H))
        CP.draw_camp(surf, scene, assets, _AllOpen(), CLASS_ORDER, "rifleman", (0, 0), fire_t=t)
        pygame.image.save(surf, os.path.join(OUT, f"camp_anim_{name}.png"))
        zoom = pygame.Surface((w * 6, h * 6))
        zoom.blit(pygame.transform.scale(surf.subsurface(pygame.Rect(cx0, cy0, w, h)), (w * 6, h * 6)), (0, 0))
        pygame.image.save(zoom, os.path.join(OUT, f"fire_zoom_{name}.png"))
        print("сохранено:", name, "t =", round(t, 4))


if __name__ == "__main__":
    main()
