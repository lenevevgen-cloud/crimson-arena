"""Ход 18e: ростер ролей на арене-заглушке — «до» (ai2, без тени движка) и «после» (ИИ3 + тень движка).

Рисует через Monster.draw (код игры). Пол — однотонная заглушка (не арт уровня). Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/ai3_author/wiring_h18e/render_roster.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402
import ai3_monsters as E3  # noqa: E402

OUT = os.path.join("reports", "step30.3", "ai3_author", "wiring_h18e")
FLOOR = (38, 34, 44)
ROWS = [
    ["zombie", "sprinter", "tank", "spitter", "bomber", "shield", "toxic", "buffer"],
    ["burrower", "collector", "wasp", "resonator"],
]
BOSS_LEVELS = [1, 2, 3, 4, 8]


MO.ENGINE_SHADOW_TYPES_FULL = MO.ENGINE_SHADOW_TYPES


def roster(before: bool) -> pygame.Surface:
    if before:
        # «до»: как в текущей игре — ai2-спрайты без тени движка
        real = E3.override_ai3_sprites
        E3.override_ai3_sprites = lambda result, sizes: None
    sprites = A.generate_all_assets()["monsters"]
    if before:
        E3.override_ai3_sprites = real
    MO.ENGINE_SHADOW_TYPES = frozenset() if before else MO.ENGINE_SHADOW_TYPES_FULL
    W, H = 1280, 560
    surf = pygame.Surface((W, H))
    surf.fill(FLOOR)
    y = 110
    for row in ROWS:
        x = 90
        for mtype in row:
            m = MO.Monster(mtype, 0, 0, hp_scale=1.0, speed_scale=1.0)
            m.facing = "right"
            m.anim_timer = 0.5
            m.x, m.y = x, y
            m.draw(surf, 0, 0, sprites)
            x += 140
        y += 190
    x = 130
    for lvl in BOSS_LEVELS:
        prof = MO.BOSS_PROFILES[lvl]
        if before:  # «до» = текущая игра: роль босса по таблице ai2 (ai2_bosses.BOSS_ROLE_BY_LEVEL)
            from dataclasses import replace
            import ai2_bosses as B
            prof = replace(prof, role=B.BOSS_ROLE_BY_LEVEL[lvl])
        m = MO.Monster("boss", 0, 0, hp_scale=1.0, speed_scale=1.0, boss_profile=prof)
        m.facing = "right"
        m.anim_timer = 0.5
        m.phase = 1
        m.x, m.y = x, 470
        m.draw(surf, 0, 0, sprites)
        x += 240
    return surf


def main() -> int:
    # generate_all_assets кешируется на процесс: каждый вариант — отдельный запуск (иначе «после» вернёт кеш «до»)
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("before", "after"):
        print("usage: render_roster.py before|after")
        return 2
    name = sys.argv[2] if len(sys.argv) > 2 else f"roster_{mode}.png"  # ход 20: имя файла параметром
    pygame.image.save(roster(mode == "before"), os.path.join(OUT, name))
    print("saved", mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())
