"""Кеш тяжёлой генерации на процесс (шаг 29б, блок «тесты»).

Что кешируется: спрайты (assets.generate_all_assets, ~0.7 с), синтез музыки (music._cached_sound, ~1.9 с),
буферы SFX (sound.SoundManager, ~0.17 с). Игра создаёт один Game на процесс; тесты создают сотни. Кеш даёт
Game() ~10 мс вместо ~2.2 с. Проверяется, что это не меняет результат и не разделяет изменяемое состояние:
- кешированные спрайты совпадают с заново сгенерированными пиксель в пиксель;
- два Game не делят поверхности (правка одного не видна другому);
- Sound у двух менеджеров SFX разные объекты, громкость у каждого своя;
- буферы SFX совпадают с заново синтезированными.

Запуск: python tests/test_build_cache.py
"""
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import assets as A  # noqa: E402
import main as M  # noqa: E402
import music as Mu  # noqa: E402
import sound as S  # noqa: E402


def _walk_surfaces(obj, out, seen=None):
    """Собирает (путь, поверхность) из дерева словарей/списков/кортежей."""
    if seen is None:
        seen = set()
    if id(obj) in seen:
        return out
    seen.add(id(obj))
    if isinstance(obj, pygame.Surface):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            _walk_surfaces(v, out, seen)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _walk_surfaces(v, out, seen)
    return out


def _px(surf: pygame.Surface) -> bytes:
    return pygame.image.tobytes(surf, "RGBA")


def test_cached_assets_match_fresh_generation() -> None:
    """Кешированный результат совпадает с заново сгенерированным: те же ключи, размеры и пиксели."""
    cached = A.generate_all_assets()
    fresh = A._build_all_assets()
    assert cached.keys() == fresh.keys(), "набор ключей тот же"
    c_surfs = _walk_surfaces(cached, [])
    f_surfs = _walk_surfaces(fresh, [])
    assert len(c_surfs) == len(f_surfs) and len(c_surfs) > 100, f"поверхностей: {len(c_surfs)} vs {len(f_surfs)}"
    for c, f in zip(c_surfs, f_surfs):
        assert c.get_size() == f.get_size(), "размер совпадает"
        assert _px(c) == _px(f), "пиксели совпадают"


def test_two_games_do_not_share_surfaces() -> None:
    """Правка поверхности в одном Game не видна в другом (объекты разные, пиксели одинаковые до правки)."""
    g1 = M.Game()
    g2 = M.Game()
    w1 = _walk_surfaces(g1.assets, [])  # одинаковая структура в обоих экземплярах: берём одну и ту же поверхность
    w2 = _walk_surfaces(g2.assets, [])
    s1, s2 = w1[5], w2[5]
    assert s1 is not s2, "поверхности не разделяются между Game"
    before = _px(s2)
    assert _px(s1) == before, "до правки пиксели одинаковые"
    s1.fill((255, 0, 255, 255))
    assert _px(s2) == before, "правка g1 не меняет g2"


def test_sfx_managers_independent_and_match_fresh() -> None:
    """Sound у двух менеджеров — разные объекты, громкость у каждого своя; буферы совпадают с синтезом заново.

    Шум SFX берётся из глобального np.random (как и раньше), поэтому для сравнения сид фиксируется перед
    синтезом и перед повторной генерацией; геймплей np.random не использует (см. sound._noise)."""
    S._SFX_CACHE = None
    np.random.seed(7)
    a = S.SoundManager()
    b = S.SoundManager()
    assert a.sounds.keys() == b.sounds.keys() and "shoot_pistol" in a.sounds
    snd_a = a.sounds["shoot_pistol"]
    snd_b = b.sounds["shoot_pistol"]
    assert snd_a is not snd_b, "Sound-объекты не разделяются"
    snd_a.set_volume(0.2)
    snd_b.set_volume(0.9)
    assert abs(snd_a.get_volume() - 0.2) < 0.01 and abs(snd_b.get_volume() - 0.9) < 0.01, "громкость независима"
    np.random.seed(7)
    fresh = S.SoundManager.__new__(S.SoundManager)
    fresh.sounds, fresh.variants = {}, {}
    fresh._generate_all()
    assert fresh.sounds.keys() == a.sounds.keys(), "набор SFX тот же"
    for name, snd in fresh.sounds.items():
        assert snd.get_raw() == a.sounds[name].get_raw(), f"буфер {name} совпадает"
    for name, lst in fresh.variants.items():
        assert [x.get_raw() for x in lst] == [x.get_raw() for x in a.variants[name]], f"варианты {name} совпадают"


def test_music_sounds_cached_and_managers_work() -> None:
    """Синтез музыки кешируется по ключу; каждый MusicManager включается и получает свои каналы."""
    m1 = Mu.MusicManager()
    m2 = Mu.MusicManager()
    for key in ("menu", "combat", "tension", "fin_victory", "fin_death", "fin_level_clear"):
        assert key in Mu._SOUND_CACHE, f"в кеше музыки есть {key}"
    assert m1.enabled == m2.enabled
    assert m1._channels is not m2._channels, "каналы — у каждого менеджера свои"


def test_camp_base_disk_cache_matches_fresh_render() -> None:
    """G (ускорение run_all): база сцены лагеря из дискового кэша совпадает с заново отрендеренной пиксель в пиксель.
    Кэш — pickle в каталоге $ARENA_SCENE_CACHE (или tmp); здесь каталог — временный, промах и попадание проверяются оба."""
    import camp as Cm
    from scene_ai2.background import CANVAS
    from scene_ai2.scene import FIRE_HEARTH, palette_rgb, render_menu_surface
    os.environ["ARENA_SCENE_CACHE"] = tempfile.mkdtemp()
    try:
        pal = palette_rgb()
        fresh = render_menu_surface(CANVAS, FIRE_HEARTH)
        first = Cm._render_base_cached()        # промах: рендер и запись
        second = Cm._render_base_cached()       # попадание: чтение pickle
        assert first.to_rgba(pal) == fresh.to_rgba(pal), "первый вызов кэша не совпадает с рендером"
        assert second.to_rgba(pal) == fresh.to_rgba(pal), "кэш (чтение) не совпадает с рендером"
        assert second is not first, "кэш отдаёт новый объект (нет общей поверхности между процессами)"
        assert len(os.listdir(os.environ["ARENA_SCENE_CACHE"])) == 1, "ровно один файл кэша"
    finally:
        del os.environ["ARENA_SCENE_CACHE"]


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
