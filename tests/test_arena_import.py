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
    if mask:  # ход 32: БЕЛОЕ = непроходимо (стены), чёрное = проходимо; периметр 34 px белый
        m = Image.new("L", mask_size, 0)
        if mask_size == (1280, 720):
            m.paste(255, (0, 0, 1280, 34)); m.paste(255, (0, 686, 1280, 720))
            m.paste(255, (0, 0, 34, 720)); m.paste(255, (1246, 0, 1280, 720))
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
    # ход 34: коллизия — по видимой части спрайта, а не по прямоугольнику кадра
    import os as _os
    crate = _os.path.join(d, "sprites", "crate.png")
    assert a.collision_rects() == AI.visible_rects(crate, 100, 200), a.collision_rects()
    cov = sum(w * h for _, _, w, h in a.collision_rects())
    assert 0 < cov <= 48 * 48, cov
    assert all(100 <= x and x + w <= 148 and 200 <= y and y + h <= 248 for x, y, w, h in a.collision_rects())
    assert len(a.placements) == 2
    # периметр маски — четыре полосы (сверху, снизу, слева, справа), в коллизиях вместе со спрайтом
    assert sorted(a.mask_rects) == sorted([(0, 0, 1280, 34), (0, 686, 1280, 34), (0, 34, 34, 652), (1246, 34, 34, 652)]), a.mask_rects
    assert set(a.collision_rects()) <= set(a.all_collision_rects()) and len(a.all_collision_rects()) == len(a.collision_rects()) + 4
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
    # ход 39: arena.png необязателен (пол строит игра); без маски и placements — нарушения
    assert "нет placements.json" in probs and "нет mask.png" in probs, probs
    assert not any("arena.png" in p for p in probs), probs
    d2 = tempfile.mkdtemp(prefix="arena_ver_")
    _make_arena(d2)
    with open(os.path.join(d2, "placements.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 99, "placements": []}, f)
    assert any("version" in p for p in AI.problems(d2))
    print("  нет файлов и неверная версия — отдельные записи")


LAB_AI4 = os.path.join(ROOT, "field_art", "arena_lab_ai4")


def test_lab_ai4_adapter_v2() -> None:
    """Ход 32, основной набор лаборатории lab/ai4 (схема lab-placements/v2).
    Адаптер: разметка obstacle с коллизией (ход 34), фон не нужен (ход 39), периметр маски — стены.
    Поставка reports/step30.4/biomes/lab/ai4 не переписана; копия — field_art/arena_lab_ai4."""
    assert AI.problems(LAB_AI4) == [], AI.problems(LAB_AI4)
    a = AI.load(LAB_AI4)
    # ход 39: холст 2560×1440, arena.png перенесён в archive/ — фон не используется, предметы печатаются поверх пола
    assert a.schema == "v2" and not a.composed and a.background is None, (a.schema, a.composed, a.background)
    assert (a.arena_w, a.arena_h) == (2560, 1440), (a.arena_w, a.arena_h)
    # ход 34: игровая копия — 18 предметов s01–s18 (s19–s24 удалены из игры), разметка obstacle в placements.json
    assert len(a.placements) == 18, len(a.placements)
    assert {p.layer for p in a.placements} == {"obstacle"} and all(p.collide for p in a.placements)
    assert a.collision_rects() and all(w > 0 and h > 0 for _, _, w, h in a.collision_rects()), "коллизии по видимой части"
    assert sorted(a.mask_rects) == sorted([(0, 0, 2560, 144), (2416, 144, 144, 1152), (0, 144, 144, 1152), (0, 1296, 2560, 144)]), a.mask_rects
    assert a.start == (1280, 720), a.start  # центр — проходим по маске (чёрное)
    print("  лаборатория ai4 (2560×1440): v2 принята; 18 предметов — obstacle с коллизией, фон не нужен; периметр маски 144 px — стены")


def test_v2_violations_reported() -> None:
    d = tempfile.mkdtemp(prefix="arena_v2_")
    shutil.copytree(LAB_AI4, d, dirs_exist_ok=True)
    with open(os.path.join(d, "placements.json"), encoding="utf-8") as f:
        doc = json.load(f)
    doc["canvas"] = {"width": 1024, "height": 720}
    doc["placements"][0]["file"] = "sprites/nope.png"
    with open(os.path.join(d, "placements.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f)
    probs = AI.problems(d)
    assert any("холст 1024×720" in p for p in probs), probs
    assert any("нет спрайта" in p or "спрайт не найден: sprites/nope.png" in p for p in probs), probs
    print(f"  v2 с нарушениями: холст и спрайт — {len(probs)} записей, load() падает")


def test_mask_white_is_blocked() -> None:
    """Решение автора (ход 32): белое = непроходимо. Проверка на одном пикселе, без рамок."""
    d = tempfile.mkdtemp(prefix="arena_pol_")
    _make_arena(d)
    walk = AI.walkable_bytes(os.path.join(d, "mask.png"))
    assert walk[10 * 1280 + 10] == 0, "периметр (белое) — непроходим"
    assert walk[360 * 1280 + 640] == 1, "центр (чёрное) — проходим"
    print("  маска: белое = непроходимо, чёрное = проходимо")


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


def test_fractured_mask_guard() -> None:
    """Ход 39: предохранитель MAX_MASK_RECTS. Шахматка 2560x1440 (тысячи прямоугольников) — ошибка импорта;
    готовые маски кладбища и лаборатории проходят (замер: 5 и 4 прямоугольника)."""
    import random as _random
    field = os.path.join(ROOT, "field_art")
    d = tempfile.mkdtemp(prefix="arena_frac_")
    folder = os.path.join(d, "arena_lab_ai4")
    shutil.copytree(os.path.join(field, "arena_lab_ai4"), folder)
    W, H = 2560, 1440
    img = Image.new("L", (W, H), 255)
    px = img.load()
    for y in range(0, H, 32):
        for x in range(0, W, 32):
            if ((x // 32) + (y // 32)) % 2 == 0:
                for yy in range(y, y + 32):
                    for xx in range(x, x + 32):
                        px[xx, yy] = 0
    img.save(os.path.join(folder, AI.MASK_NAME))
    try:
        AI.random_scene(folder, rng=_random.Random(1))
    except AI.ArenaImportError as e:
        assert "дробн" in str(e), str(e)
    else:
        raise AssertionError("дробная маска прошла импорт: предохранитель не сработал")
    for name in ("arena_grave_ai3", "arena_lab_ai4"):
        walk = AI.walkable_bytes(os.path.join(field, name, AI.MASK_NAME), W, H)
        n = len(AI.cover_rects(walk, W, H))
        assert n <= AI.MAX_MASK_RECTS, (name, n)
    print(f"  предохранитель маски: шахматка отклонена, готовые маски в пределе {AI.MAX_MASK_RECTS}")


def main() -> int:
    test_cover_rects_is_exact_union()
    test_fractured_mask_guard()
    test_valid_import_and_collisions()
    test_each_violation_reported()
    test_missing_files_and_version()
    test_lab_ai4_adapter_v2()
    test_v2_violations_reported()
    test_mask_white_is_blocked()
    print("OK: test_arena_import")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
