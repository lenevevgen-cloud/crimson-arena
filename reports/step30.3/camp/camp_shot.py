"""Шаг 30.3, лагерь: кадр экрана лагеря для проверки композиции (детерминированный, без случайности и времени).

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/camp/camp_shot.py [имя_файла.png]
Кадр: сцена scene_ai2 1:1 в 1280×720, герои у костра, кнопки. Класс забега — Рядовой,
все классы открыты (кадр для проверки раскладки; закрытые классы рисуются приглушённо отдельно).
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
from save_manager import SaveManager  # noqa: E402


class _AllOpen:
    """Минимальная подмена сохранения для кадра: все классы открыты, подсказка не нужна."""

    def class_unlocked(self, cid):
        return True

    def class_unlock_hint(self, cid):
        return ""


def main() -> None:
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "reports", "step30.3", "camp", "camp_frame.png")
    assets = generate_all_assets()
    surf = pygame.Surface((1280, 720))
    CP.draw_camp(surf, assets["camp_scene"], assets, _AllOpen(), CLASS_ORDER, "rifleman", (0, 0))
    pygame.image.save(surf, out)
    print("сохранено:", out)


if __name__ == "__main__":
    main()
