"""Q21 (ход 31): зеркало поля L9 (hogg_02 по горизонтали) не влияет на логику (подземный режим рыхлителя,
коллизии, спавн). Зеркало — только пиксели пола и отладочная маска.

Проверяем: (1) препятствия L9 не зависят от зеркала, а пол меняется (зеркало действует); (2) модули логики
не ссылаются на поле, маску и пол; модуль obstacles — только в рисовании/тестах/ассетах.
Запуск: python tests/test_mirror_l9_logic.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import fields as F  # noqa: E402
import levels as LV  # noqa: E402

LOGIC_MODULES = ("monsters.py", "player.py", "levels.py", "weapons.py", "weapons_w35.py", "upgrades.py",
                 "shop.py", "evolutions.py", "boss_schedule.py", "damage.py")
FIELD_TOKENS = re.compile(r"\b(level_field_layers|field_surface|is_mirrored|grid_for_level|floor_surf|LEVEL_MIRROR)\b")


def test_mirror_changes_floor_not_obstacles() -> None:
    idx = 8  # L9
    lvl = LV.LEVELS[idx]
    assert F.is_mirrored(lvl.level_num), "L9 зеркальный (решение автора, ход 28)"
    rt_mirror = LV.LevelRuntime(idx, 0)
    obs_mirror = rt_mirror.obstacle_rects
    layers_mirror = F.level_field_layers(lvl.level_num, lvl.arena_w, lvl.arena_h)
    saved = F.LEVEL_MIRROR
    try:
        F.LEVEL_MIRROR = frozenset()
        rt_plain = LV.LevelRuntime(idx, 0)
        obs_plain = rt_plain.obstacle_rects
        layers_plain = F.level_field_layers(lvl.level_num, lvl.arena_w, lvl.arena_h)
    finally:
        F.LEVEL_MIRROR = saved
    assert obs_mirror == obs_plain, "препятствия L9 не зависят от зеркала"
    assert len(obs_mirror) > 0
    sm, _ = layers_mirror
    sp, _ = layers_plain
    assert pygame.image.tobytes(sm, "RGB") != pygame.image.tobytes(sp, "RGB"), "зеркало меняет пол"


def test_logic_modules_do_not_touch_field_mask_or_floor() -> None:
    bad = []
    for name in LOGIC_MODULES:
        path = os.path.join(ROOT, name)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if FIELD_TOKENS.search(line):
                    bad.append(f"{name}:{n}")
    assert not bad, f"модули логики ссылаются на поле/маску/пол: {bad}"


def test_obstacles_module_only_for_draw_and_tests() -> None:
    allowed = {"main.py", "fields.py", "obstacles.py", "assets.py"}
    users = []
    for name in os.listdir(ROOT):
        if not name.endswith(".py") or name in allowed:
            continue
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            text = f.read()
        if re.search(r"^\s*(import obstacles\b|from obstacles\b)", text, re.M) and name != "obstacles_ai1.py":
            users.append(name)
    assert not users, f"модуль obstacles импортирует логика: {users}"


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
