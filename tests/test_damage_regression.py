"""
Регрессия боя (шаг 24 B): единая точка урона не меняет ни одного числа.

tests/golden/damage_baseline.json снят ДО правки (см. tests/damage_baseline.py): TTK всех типов
монстров и боссов, урон по игроку и урон от каждого источника. Тест сравнивает текущий код с ним.
Любое расхождение — это изменение боя; его нужно осознанно внести в эталон, а не подгонять тест.

Ход 32: уровень 6 перенесён на арену набора лаборатории (1280×720, препятствия-тайлы убраны).
Эталон обновлён осознанно только для двух строк boss6: player_hp_lost d1 4852.8 → 4822.8, d2 8791.6 → 8811.6.
Смерть босса, ttk (кадры) и число выстрелов не изменились.
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import damage_baseline as D  # noqa: E402

GOLDEN = os.path.join(HERE, "golden", "damage_baseline.json")


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    pygame.init()
    with open(GOLDEN, encoding="utf-8") as fh:
        golden = json.load(fh)
    now = json.loads(json.dumps(D.collect()))  # то же представление, что в файле (ключи строками)
    diffs = []
    for key in sorted(set(golden) | set(now)):
        if golden.get(key) != now.get(key):
            diffs.append(f"{key}: было {golden.get(key)} стало {now.get(key)}")
    assert not diffs, "бой изменился:\n  " + "\n  ".join(diffs[:20])
    assert len(now) == len(golden) >= 30, f"сценариев {len(now)}, эталон {len(golden)}"
    print(f"OK: {len(now)} сценариев совпадают с эталоном")


if __name__ == "__main__":
    main()
