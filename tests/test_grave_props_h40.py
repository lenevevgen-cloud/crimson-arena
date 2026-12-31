"""Ход 40, пункт 4: предметы L1 (кладбище). Длинная сторона спрайта >= 64 px — коллизия (прямоугольник
с усадкой 15% по ширине и высоте), мельче — декор, проходимый. Запуск: python tests/test_grave_props_h40.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import arena_import as AI  # noqa: E402

GRAVE = os.path.join(HERE, "..", "field_art", "arena_grave_scene")
LONG_SIDE = 64
SHRINK = 0.15


def _pack():
    return AI.load(GRAVE)


def test_rule_long_side_collides_short_is_decor() -> None:
    """Каждый предмет: длинная сторона >= 64 px ⇔ layer obstacle, collide true, усадка 0.15."""
    pack = _pack()
    assert pack.placements, "пакет кладбища без предметов"
    n_obs = 0
    for p in pack.placements:
        long_side = max(p.w, p.h) >= LONG_SIDE
        if long_side:
            assert p.layer == "obstacle" and p.collide and abs(p.shrink - SHRINK) < 1e-9, (p.sprite, p.w, p.h)
            n_obs += 1
        else:
            assert not p.collide and p.shrink == 0.0, (p.sprite, p.w, p.h)
    assert n_obs > 0, "ни одного предмета с коллизией"
    print(f"  предметов {len(pack.placements)}, из них коллизия {n_obs} (длинная сторона >= {LONG_SIDE} px)")


def test_collision_box_is_shrunk_sprite_rect() -> None:
    """Прямоугольник коллизии — габарит спрайта, ужатый на 7.5% с каждой стороны (всего 15%), внутри габарита."""
    pack = _pack()
    coll = pack.collision_rects()
    assert len(coll) >= len([p for p in pack.placements if p.collide]), "каждый предмет с коллизией даёт прямоугольник"
    for p in pack.placements:
        if not (p.collide and p.layer == "obstacle"):
            continue
        x, y, w, h = p.collision_box()
        assert p.x <= x and p.y <= y and x + w <= p.x + p.w and y + h <= p.y + p.h, p.sprite
        assert abs(w - p.w * (1 - SHRINK)) <= 1 and abs(h - p.h * (1 - SHRINK)) <= 1, (p.sprite, w, h, p.w, p.h)
        assert abs((x + w / 2) - (p.x + p.w / 2)) <= 1 and abs((y + h / 2) - (p.y + p.h / 2)) <= 1, p.sprite
    print("  прямоугольники коллизии: центр тот же, размер −15% по каждой оси")


def test_validator_rejects_bad_shrink() -> None:
    """shrink вне [0, 0.5) отклоняется валидатором (не молча)."""
    import json
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp()
    try:
        shutil.copytree(GRAVE, os.path.join(tmp, "pack"), ignore=shutil.ignore_patterns("archive"))
        path = os.path.join(tmp, "pack", "placements.json")
        doc = json.load(open(path, encoding="utf-8"))
        doc["placements"][0]["shrink"] = 0.6
        json.dump(doc, open(path, "w", encoding="utf-8"))
        probs = AI.problems(os.path.join(tmp, "pack"))
        assert any("shrink" in p for p in probs), probs
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("  shrink=0.6 — нарушение валидатора")


def main() -> int:
    tests = [test_rule_long_side_collides_short_is_decor, test_collision_box_is_shrunk_sprite_rect,
             test_validator_rejects_bad_shrink]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
