"""Ход 30, 9.3: каркас импорта арены ИИ (arena.png 1280×720 + placements.json + спрайты с альфой).

Проверяем: положительный путь на фикстуре; каждое нарушение формата даёт свою запись; прямоугольники
коллизий (collide=true); сухой прогон на текущем наборе лаборатории — что именно не совпадает.
Запуск: python tests/test_arena_import.py
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

import arena_import as AI  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _make_arena(folder: str, bg_size=(1280, 720), placements=None, sprite_alpha=True, sprite_mode="RGBA",
                mask_size=(1280, 720), mask=True):
    os.makedirs(os.path.join(folder, "sprites"), exist_ok=True)
    Image.new("RGB", bg_size, (40, 40, 50)).save(os.path.join(folder, "arena.png"))
    if mask:  # ход 31: маска проходимости — белое внутри, чёрный периметр 34 px
        m = Image.new("L", mask_size, 255)
        if mask_size == (1280, 720):
            m.paste(0, (0, 0, 1280, 34)); m.paste(0, (0, 686, 1280, 720))
            m.paste(0, (0, 0, 34, 720)); m.paste(0, (1246, 0, 1280, 720))
        m.save(os.path.join(folder, "mask.png"))
    sp = Image.new(sprite_mode, (48, 48), (200, 120, 60, 255) if sprite_mode == "RGBA" else (200, 120, 60))
    if sprite_alpha and sprite_mode == "RGBA":
        for x in range(24):
            for y in range(24):
                sp.putpixel((x, y), (200, 120, 60, 0))
    sp.save(os.path.join(folder, "sprites", "crate.png"))
    doc = {"version": AI.FORMAT_VERSION, "arena": {"w": 1280, "h": 720},
           "placements": placements if placements is not None else [
               {"sprite": "sprites/crate.png", "x": 100, "y": 200, "layer": "obstacle", "collide": True},
               {"sprite": "sprites/crate.png", "x": 400, "y": 300, "layer": "decor", "collide": False},
           ]}
    with open(os.path.join(folder, "placements.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False)


def test_valid_import_and_collisions() -> None:
    d = tempfile.mkdtemp(prefix="arena_ok_")
    _make_arena(d)
    assert AI.problems(d) == [], AI.problems(d)
    a = AI.load(d)
    assert (a.arena_w, a.arena_h) == (1280, 720)
    assert a.collision_rects() == [(100, 200, 48, 48)], a.collision_rects()
    assert len(a.placements) == 2
    # периметр маски — четыре полосы (сверху, снизу, слева, справа), в коллизиях вместе со спрайтом
    assert sorted(a.mask_rects) == sorted([(0, 0, 1280, 34), (0, 686, 1280, 34), (0, 34, 34, 652), (1246, 34, 34, 652)]), a.mask_rects
    assert (100, 200, 48, 48) in a.all_collision_rects() and len(a.all_collision_rects()) == 1 + 4
    sx, sy = a.start
    assert 34 <= sx <= 1246 and 34 <= sy <= 686 and not (sx < 34), a.start
    print("  импорт: 1280×720; коллизия спрайта + периметр маски (4 полосы); декор без коллизии; старт в проходимом")


def test_each_violation_reported() -> None:
    cases = {
        "размер фона": dict(bg_size=(1024, 1024)),
        "спрайт без альфы": dict(sprite_mode="RGB"),
        "альфа без прозрачности": dict(sprite_alpha=False),
        "выход за арену": dict(placements=[{"sprite": "sprites/crate.png", "x": 1260, "y": 10,
                                            "layer": "obstacle", "collide": True}]),
        "неизвестный слой": dict(placements=[{"sprite": "sprites/crate.png", "x": 10, "y": 10,
                                              "layer": "sky", "collide": False}]),
        "нецелые координаты": dict(placements=[{"sprite": "sprites/crate.png", "x": 1.5, "y": 10,
                                                "layer": "decor", "collide": False}]),
        "нет спрайта": dict(placements=[{"sprite": "sprites/nope.png", "x": 10, "y": 10,
                                         "layer": "decor", "collide": False}]),
        "нет маски": dict(mask=False),
        "маска не 1280×720": dict(mask_size=(1024, 1024)),
    }
    for name, kw in cases.items():
        d = tempfile.mkdtemp(prefix="arena_bad_")
        _make_arena(d, **kw)
        probs = AI.problems(d)
        assert probs, f"{name}: нарушение не найдено"
        try:
            AI.load(d)
            raise AssertionError(f"{name}: load() должен падать")
        except AI.ArenaImportError as e:
            assert e.problems == probs
    print(f"  нарушения: {len(cases)} видов — каждое даёт запись, load() падает")


def test_missing_files_and_version() -> None:
    d = tempfile.mkdtemp(prefix="arena_empty_")
    probs = AI.problems(d)
    assert "нет arena.png" in probs and "нет placements.json" in probs and "нет mask.png" in probs, probs
    d2 = tempfile.mkdtemp(prefix="arena_ver_")
    _make_arena(d2)
    with open(os.path.join(d2, "placements.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 99, "placements": []}, f)
    assert any("version" in p for p in AI.problems(d2))
    print("  нет файлов и неверная версия — отдельные записи")


def test_dry_run_on_current_lab_set() -> None:
    """Сухой прогон на текущем наборе лаборатории: поле lab_01 (1024×1024) — не формат 1280×720.
    Фиксируем, что именно не совпадает; арену из этого набора не строим (правило: только импорт)."""
    field = os.path.join(ROOT, "field_art", "field_lab_01.png")
    assert os.path.isfile(field), field
    d = tempfile.mkdtemp(prefix="arena_lab_")
    shutil.copy(field, os.path.join(d, "arena.png"))
    probs = AI.problems(d)
    assert any("1024×1024" in p and "1280×720" in p for p in probs), probs
    assert any("placements.json" in p for p in probs), probs
    assert "нет mask.png" in probs, probs
    print("  лаборатория (field_lab_01, 1024×1024): не формат 1280×720; нет placements.json и mask.png —")
    for p in probs:
        print(f"    · {p}")


def test_cover_rects_is_exact_union() -> None:
    """Прямоугольники покрытия — точное объединение непроходимых пикселей (проверка по каждому пикселю)."""
    import random
    rnd = random.Random(31)
    w, h = 61, 37
    for _ in range(12):
        walk = bytes(0 if rnd.random() < 0.35 else 1 for _ in range(w * h))
        rects = AI.cover_rects(walk, w, h)
        cov = [[0] * w for _ in range(h)]
        for (x, y, rw, rh) in rects:
            assert rw > 0 and rh > 0 and 0 <= x and 0 <= y and x + rw <= w and y + rh <= h
            for yy in range(y, y + rh):
                for xx in range(x, x + rw):
                    cov[yy][xx] += 1
        for yy in range(h):
            for xx in range(w):
                blocked = walk[yy * w + xx] == 0
                assert cov[yy][xx] == (1 if blocked else 0), (xx, yy, cov[yy][xx], blocked)
    print("  покрытие маски: 12 случайных масок — объединение точно совпадает с непроходимыми пикселями")


def main() -> int:
    test_cover_rects_is_exact_union()
    test_valid_import_and_collisions()
    test_each_violation_reported()
    test_missing_files_and_version()
    test_dry_run_on_current_lab_set()
    print("OK: test_arena_import")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
