"""O-30-1 (ход 31): стоимость прогрева кэша оттенка при загрузке уровня с боссом — ДО и ПОСЛЕ.

ДО  = прежний прогрев (коммит 7465152): все ключи «boss*», без учёта роли.
ПОСЛЕ = текущая monsters.prewarm_boss_hue(sprites, hue, role) из main.py.
Для каждого уровня с боссом: число прогретых кадров, время, промахи кэша в 240 кадрах боя.
Запуск: python reports/step30.4/o30_1_hue/measure_load.py
"""
import dataclasses, os, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
import test_corpses as T
import monsters as mon
from monsters import BOSS_PROFILES, HUE_STATS, Monster


def old_prewarm(sprites, hue_deg):
    """Прежний прогрев (7465152): все ключи «boss*», без роли."""
    n = 0
    for key, entry in sprites.items():
        if not str(key).startswith("boss"):
            continue
        if isinstance(entry, pygame.Surface):
            frames = [entry]
        elif isinstance(entry, dict):
            frames = []
            for v in entry.values():
                frames.extend([v] if isinstance(v, pygame.Surface) else list(v))
        else:
            frames = list(entry)
        for f in frames:
            if isinstance(f, pygame.Surface):
                mon._hue_shifted(f, hue_deg); n += 1
    return n


def fight_misses(sprites, profile):
    m = Monster("boss", 400.0, 300.0, boss_profile=profile)
    before = HUE_STATS["miss"]
    for i in range(240):
        if i == 120:
            m.phase = 2
        m.sprite_frame(sprites)
        m.anim_timer += 0.2
    return HUE_STATS["miss"] - before


def load_case(lvl, mode, no_role=False):
    mon._HUE_CACHE.clear()
    g = T._game()
    g.start_new_run(level_idx=lvl, diff_idx=0)   # как при загрузке уровня: спрайты босса уровня
    sprites = g.assets["monsters"]               # базовые спрайты без оттенка
    prof = BOSS_PROFILES[lvl + 1]
    if no_role:                                  # путь без роли: оттенок в бою (контроль прогрева)
        prof = dataclasses.replace(prof, role="")
    t0 = time.perf_counter()
    if mode == "old":
        n = old_prewarm(sprites, prof.hue)
    else:
        n = mon.prewarm_boss_hue(sprites, prof.hue, prof.role)
    ms = (time.perf_counter() - t0) * 1000.0
    misses = fight_misses(sprites, prof)
    return dict(level=lvl + 1, role=prof.role, no_role=no_role, mode=mode, frames=n, load_ms=round(ms, 1), fight_misses_240=misses)


if __name__ == "__main__":
    pygame.init(); pygame.display.set_mode((1280, 720))
    rows = []
    for lvl in (5, 7, 9):   # L6, L8, L10 — боссы с ролью (как в игре)
        for mode in ("old", "new"):
            r = load_case(lvl, mode); rows.append(r); print(r)
    for mode in ("old", "new"):   # контроль: тот же уровень, роль снята — прогрев обязан покрыть бой
        r = load_case(5, mode, no_role=True); rows.append(r); print(r)
    print("ДО/ПОСЛЕ по уровням:")
    for lvl in (6, 8, 10):
        o = next(r for r in rows if r["level"] == lvl and r["mode"] == "old")
        n = next(r for r in rows if r["level"] == lvl and r["mode"] == "new")
        print(f"  L{lvl}: кадров {o['frames']} -> {n['frames']}; загрузка {o['load_ms']} мс -> {n['load_ms']} мс; промахи боя {o['fight_misses_240']} -> {n['fight_misses_240']}")
