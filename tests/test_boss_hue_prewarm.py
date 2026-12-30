"""O-30-1 (ход 31): прогрев кэша оттенка боссов при загрузке уровня.

Проверяем: (1) у боссов с ролью (уровни 2–10) прогрев ничего не сдвигает, и бой не даёт промахов кэша оттенка;
(2) путь без роли (оттенок в бою) — прогрев покрывает весь бой: 0 промахов за 4 с боя;
(3) прогрев ограничен ключом «boss» (не все ключи «boss*»).
Запуск: python tests/test_boss_hue_prewarm.py
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import monsters as mon  # noqa: E402
from monsters import BOSS_PROFILES, HUE_STATS, Monster  # noqa: E402
import test_corpses as T  # noqa: E402

FIGHT_FRAMES = 240  # 4 с боя при 60 кадрах/с


def _fight_misses(sprites, profile) -> int:
    m = Monster("boss", 400.0, 300.0, boss_profile=profile)
    before = HUE_STATS["miss"]
    for i in range(FIGHT_FRAMES):
        if i == FIGHT_FRAMES // 2:
            m.phase = 2
        m.sprite_frame(sprites)
        m.anim_timer += 0.2
    return HUE_STATS["miss"] - before


def test_role_bosses_need_no_prewarm_and_fight_has_no_misses() -> None:
    g = T._game()
    sprites = g.assets["monsters"]
    for lvl in range(2, 11):
        prof = BOSS_PROFILES[lvl]
        assert prof.role, f"L{lvl}: у босса есть роль"
        mon._HUE_CACHE.clear()
        t0 = time.perf_counter()
        n = mon.prewarm_boss_hue(sprites, prof.hue, prof.role)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        assert n == 0, f"L{lvl}: прогрев с ролью трогает {n} кадров"
        assert dt_ms < 20.0, f"L{lvl}: прогрев с ролью {dt_ms:.1f} мс"
        assert _fight_misses(sprites, prof) == 0, f"L{lvl}: промахи кэша в бою"


def test_roleless_fight_is_covered_by_prewarm() -> None:
    g = T._game()
    sprites = g.assets["monsters"]
    prof = BOSS_PROFILES[1]  # профиль без роли, hue 35 — путь, где бой сдвигает кадры
    assert not prof.role and prof.hue
    mon._HUE_CACHE.clear()
    n = mon.prewarm_boss_hue(sprites, prof.hue, prof.role)
    assert n > 0, "прогрев без роли должен сдвинуть кадры"
    assert _fight_misses(sprites, prof) == 0, "после прогрева в бою нет промахов кэша"


def test_prewarm_scope_is_boss_key_only() -> None:
    g = T._game()
    sprites = g.assets["monsters"]
    prof = BOSS_PROFILES[1]
    mon._HUE_CACHE.clear()
    n = mon.prewarm_boss_hue(sprites, prof.hue, "")
    entry = sprites["boss"]
    expect = sum(len(list(v)) if not isinstance(v, pygame.Surface) else 1
                 for v in (entry.values() if isinstance(entry, dict) else [entry]))
    assert n == expect, f"прогрев {n} кадров, ключ «boss» содержит {expect}"
    assert n < 100, f"прогрев {n} кадров — должны быть только кадры ключа «boss»"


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
