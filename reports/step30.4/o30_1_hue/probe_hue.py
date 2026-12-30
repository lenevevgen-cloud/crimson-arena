"""O-30-1 (ход 31): замер кэша оттенка боссов. Запуск: python reports/step30.4/o30_1_hue/probe_hue.py
Что меряем: (а) промахи _hue_shifted за загрузку уровня с боссом (прогрев); (б) промахи и время
первых кадров босса в бою (sprite_frame); (в) для контраста — время первого сдвига без прогрева
(профиль без роли — путь, который в бою у боссов с ролью не используется)."""
import os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
import test_corpses as T
import monsters as mon
from monsters import Monster, BOSS_PROFILES, HUE_STATS

def fight_probe(level_idx: int, label: str) -> dict:
    g = T._game()
    g.start_new_run(level_idx=level_idx, diff_idx=0)
    g.load = None
    prof = g.level_rt.boss_profile
    miss_after_load = HUE_STATS["miss"]
    m = Monster("boss", 400.0, 300.0, boss_profile=prof)
    times, miss_before = [], HUE_STATS["miss"]
    for i in range(240):              # 4 с боя при 60 кадрах/с, фаза I и II
        if i == 120:
            m.phase = 2
        t0 = time.perf_counter()
        f = m.sprite_frame(g.assets["monsters"])
        times.append((time.perf_counter() - t0) * 1000.0)
        m.anim_timer += 0.2
    miss_fight = HUE_STATS["miss"] - miss_before
    times.sort()
    return dict(label=label, role=prof.role if prof else None, hue=prof.hue if prof else None,
                miss_load=miss_after_load, miss_fight=miss_fight,
                max_ms=round(times[-1], 2), p99_ms=round(times[int(len(times) * 0.99) - 1], 2))

if __name__ == "__main__":
    pygame.init(); pygame.display.set_mode((1280, 720))
    rows = []
    # уровни 6 (Рядовой), 8 (Ветеран), 10 (Кошмар) — боссы с ролями и оттенком
    for lvl, lab in [(5, "L6 Рядовой"), (7, "L8 Ветеран"), (9, "L10 Кошмар")]:
        rows.append(fight_probe(lvl, lab))
    for r in rows:
        print(r)
    # контраст: профиль без роли (L1-профиль, hue 35) без прогрева — первый сдвиг
    mon._HUE_CACHE.clear()
    base = BOSS_PROFILES[1]
    m = Monster("boss", 0.0, 0.0, boss_profile=base)
    sprites = T._game().assets["monsters"]
    t0 = time.perf_counter(); m.sprite_frame(sprites); cold = (time.perf_counter() - t0) * 1000.0
    print({"contrast_no_role_first_call_ms": round(cold, 2), "hue": base.hue})
