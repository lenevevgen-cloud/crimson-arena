"""Шаг 30.3, фон главного меню: иллюстрация menu_art/menu_bg_illustration.png (внешний ИИ).
Проверки: файл есть и совпадает с исходником отчёта; фон 1280×720; масштаб по высоте без
сглаживания (ближайший сосед, без промежуточных цветов); пропорции не искажены (обрезка по ширине
поровну слева и справа); scene_ai2 для фона не вызывается.
Глобальный random не трогается. Запуск: python tests/test_menu_background.py."""
import hashlib
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import assets as A  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))  # convert() в фоне требует дисплей, как в игре

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "menu_art", "menu_bg_illustration.png")
SRC = os.path.join(ROOT, "reports", "step30.3", "scene_integration", "menu_bg_illustration.png")


def _md5(path):
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def test_art_file_matches_report_copy():
    assert os.path.exists(ART), "menu_art/menu_bg_illustration.png отсутствует"
    assert _md5(ART) == _md5(SRC), "копия иллюстрации расходится с исходником отчёта"


def test_background_is_frame_size_and_uses_art():
    g_state = random.getstate()
    bg = A._generate_menu_background()
    assert random.getstate() == g_state, "фон меню трогает глобальный random"
    assert bg.get_size() == A.MENU_BG_SIZE == (1280, 720)


def test_scale_is_nearest_neighbour_and_centered_crop():
    src = pygame.image.load(ART).convert()
    sw, sh = src.get_size()
    H = 720
    new_w = max(1280, (sw * H + sh // 2) // sh)
    assert (sw, sh) == (1774, 887)
    scaled = pygame.transform.scale(src, (new_w, H))
    x0 = (new_w - 1280) // 2
    bg = A._generate_menu_background()
    # В кадре каждый пиксель — точная копия пикселя масштабированного источника (без смешивания)
    for (x, y) in ((0, 0), (640, 360), (1279, 719), (300, 500), (17, 233)):
        assert bg.get_at((x, y))[:3] == scaled.get_at((x + x0, y))[:3], f"пиксель ({x},{y}) не nearest"
    # Пропорции: высота кадра = высота источника, ширина по формуле
    assert new_w == 1440 and x0 == 80


def test_scene_is_not_used_for_menu_background():
    import scene_ai2

    called = {"n": 0}
    real = scene_ai2.render_menu_scene

    def spy(*a, **k):
        called["n"] += 1
        return real(*a, **k)

    scene_ai2.render_menu_scene = spy
    try:
        A._generate_menu_background()
    finally:
        scene_ai2.render_menu_scene = real
    assert called["n"] == 0, "фон меню всё ещё рендерит сцену ИИ2"


def main():
    tests = [test_art_file_matches_report_copy, test_background_is_frame_size_and_uses_art,
             test_scale_is_nearest_neighbour_and_centered_crop, test_scene_is_not_used_for_menu_background]
    fails = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not fails else 'FAIL'}: test_menu_background {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
