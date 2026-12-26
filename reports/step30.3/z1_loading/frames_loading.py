"""Зам. 1 — окно загрузки на полном экране: кадр перехода до/после (харнесс).

Запуск: cd reports/step30.3/z1_loading && PYTHONUTF8=1 SDL_VIDEODRIVER=dummy /tmp/venv_arena/bin/python frames_loading.py <out.png>

Что делает: полный экран (display.MODE_FULLSCREEN, раскладка fit_layout), фейковая сборка из 3 шагов
(без настоящих ассетов и без записи в кеш), снимок ДИСПЛЕЯ на первом и последнем flip окна загрузки.
Печатает среднюю яркость дисплея: 0 = чёрный экран.
"""
import inspect
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import display as D  # noqa: E402
import loading as L  # noqa: E402


class FakeBuild:
    """Минимальный интерфейс AssetBuild: total, index, done, run_next, label, notes, result."""

    def __init__(self):
        self.total = 3
        self.index = 0
        self.notes = []
        self._labels = ["Полы и препятствия", "Спрайты героев и врагов", "Звуки и музыка"]

    def label(self, i):
        return self._labels[min(i, len(self._labels) - 1)] if i < self.total else "Готово"

    def done(self):
        return self.index >= self.total

    def run_next(self):
        self.index += 1

    def result(self):
        return {}


def main() -> int:
    out_png = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "loading_fullscreen.png")
    pygame.init()
    disp = pygame.display.set_mode(D.desktop_size(), pygame.FULLSCREEN)
    size = disp.get_size()  # фактический размер поверхности (может отличаться от desktop_size)
    D.set_layout(D.fit_layout(*size))
    logical = pygame.Surface((D.LOGICAL_W, D.LOGICAL_H)).convert()

    shots = []
    real_flip = pygame.display.flip

    def flip_spy():
        surf = pygame.display.get_surface()
        shots.append(surf.copy())
        real_flip()

    pygame.display.flip = flip_spy
    # сохранение не трогаем: подменяем только запись в кеш ассетов
    L.assets_mod.store_built_assets = lambda store: None
    kwargs = dict(build=FakeBuild(), log_dir=tempfile.mkdtemp(), wait=lambda: None)
    if "show" in inspect.signature(L.run_loading).parameters:
        kwargs["show"] = lambda surf: D.present_to(disp, surf, D.get_layout())
    res = L.run_loading(logical, **kwargs)
    pygame.display.flip = real_flip

    def mean(surf):
        return sum(pygame.transform.average_color(surf)[:3]) / 3.0

    first, last = shots[0], shots[-1]
    pygame.image.save(first, out_png.replace(".png", "_first.png"))
    pygame.image.save(last, out_png.replace(".png", "_last.png"))
    print(f"размер дисплея {size}, раскладка {D.get_layout()}, ok={res.ok}, кадров={len(shots)}")
    print(f"средняя яркость дисплея: первый кадр {mean(first):.1f}, последний {mean(last):.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
