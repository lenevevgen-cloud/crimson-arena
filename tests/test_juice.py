"""Шаг 29 A: сок боя — флэш и кап продления, пул искр, блок щитом, тряска (trauma), hitstop с кулдауном,
виньетка, фоновые объекты. Запуск: python tests/test_juice.py"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

import juice as J
from monsters import Monster
from particles import ParticleSystem

pygame.init()
pygame.display.set_mode((64, 64))


def _mon(mtype="zombie"):
    m = Monster(mtype, 100.0, 100.0, elite=False)
    m.hp = 1e9
    return m


def test_hit_flash_extension_is_capped():
    m = _mon()
    m.take_damage(1.0)
    assert abs(m.hit_flash - J.HIT_FLASH_S) < 1e-9 and 0.06 <= J.HIT_FLASH_S <= 0.09
    for _ in range(10):
        m.take_damage(1.0)
    assert m.hit_flash <= J.HIT_FLASH_CAP_S + 1e-9, "повторные попадания не продлевают флэш дальше капа"


def test_spark_pool_bounded_and_short_lived():
    assert 300 <= J.SPARK_POOL <= 600
    ps = ParticleSystem()
    n_items = len(ps.sparks.items)
    ps.sparks.emit(10.0, 10.0, 0.0, (255, 255, 255))
    alive = sum(1 for it in ps.sparks.items if it[4] > 0.0)
    assert J.SPARK_MIN <= alive <= J.SPARK_MAX, f"искр на попадание {alive}"
    for _ in range(300):
        ps.sparks.emit(10.0, 10.0, 0.0, (255, 255, 255))
    assert len(ps.sparks.items) == n_items, "пул не растёт"
    ps.sparks.update(0.3)
    assert sum(1 for it in ps.sparks.items if it[4] > 0.0) == 0, "искры живут 0.10–0.25 с"


def test_shield_front_hit_is_detected():
    s = _mon("shield")
    fx, fy = s.face
    assert s.directional_mult(-fx * 10, -fy * 10) < 1.0, "удар спереди (против направления щита) — блок"
    assert s.directional_mult(fx * 10, fy * 10) > 1.0, "удар в спину — не блок"


def test_trauma_bounds_decay_and_offset():
    t = J.Trauma()
    for _ in range(20):
        t.add_intensity(16.0)
    assert t.t <= 1.0 + 1e-9
    worst = 0
    for _ in range(200):
        ox, oy = t.offset()
        worst = max(worst, abs(ox), abs(oy))
    assert worst <= J.TRAUMA_MAX_PX + 1, "смещение не больше ~14 px"
    t.t = 1.0
    t.update(0.5)
    assert abs(t.t - (1.0 - J.TRAUMA_DECAY * 0.5)) < 1e-9, "распад ~1.6/с"
    t.enabled = False
    assert t.offset() == (0, 0), "настройка «выключить тряску» гасит смещение"


def test_hitstop_durations_and_cooldown():
    h = J.Hitstop()
    assert h.request("boss") and h.world_scale() == 0.0
    h.update(0.09)
    assert h.world_scale() == 1.0 and not h.request("normal"), "кулдаун 120 мс: повтор отклонён"
    h.update(0.04)
    assert h.request("normal"), "после кулдауна — снова можно"
    assert J.HITSTOP_S == {"normal": 0.025, "elite": 0.050, "boss": 0.090}


def test_hitstop_off_in_visual_juice_off():
    old = J.VISUAL_JUICE
    try:
        J.VISUAL_JUICE = False
        h = J.Hitstop()
        assert not h.request("boss") and h.world_scale() == 1.0, "харнесс: time_scale = 1.0"
    finally:
        J.VISUAL_JUICE = old


def test_vignette_only_below_30_percent_and_pulses():
    assert J.vignette_alpha(0.31, 0.0) == 0 and J.vignette_alpha(1.0, 0.5) == 0
    vals = {J.vignette_alpha(0.2, t / 20.0) for t in range(20)}
    assert max(vals) > 0 and len(vals) > 1, "при HP < 30% виньетка пульсирует"
    assert J.vignette_alpha(0.05, 0.0) >= J.vignette_alpha(0.25, 0.0), "чем ниже HP, тем сильнее"


def test_juice_does_not_touch_global_random():
    py = random.getstate()
    np_st = np.random.get_state()
    ps = ParticleSystem()
    for _ in range(50):
        ps.sparks.emit(1.0, 1.0, 0.3, (200, 200, 200))
        ps.sparks.update(0.02)
        ps.arcs.emit(1.0, 1.0, 0.1)
        ps.trauma_probe = J.Trauma()
        ps.trauma_probe.add_intensity(8.0)
        ps.trauma_probe.offset()
    J.Ambient(1400, 1000, "lab", 3)
    assert random.getstate() == py and np.array_equal(np_st[1], np.random.get_state()[1])


def test_shield_block_sound_exists():
    from sound import SoundManager
    sm = SoundManager()
    assert "shield_block" in sm.sounds


def test_screen_shake_setting_migrates_and_persists():
    import json
    import tempfile
    from save_manager import PROGRESS_VERSION, SaveManager
    assert PROGRESS_VERSION >= 9  # версия растёт с шагами; миграция v8→v9 проверяется ниже
    d = tempfile.mkdtemp()
    path = os.path.join(d, "progress.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 8, "settings": {"music_volume": 0.5}}, f)  # файл до шага 29 A
    sm = SaveManager(path=path)
    assert sm.screen_shake is True, "миграция: поля нет — тряска включена"
    assert sm.set_screen_shake(False)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["settings"]["screen_shake"] is False and data["version"] == PROGRESS_VERSION
    assert SaveManager(path=path).screen_shake is False


def test_shake_moves_world_only_and_hud_rect_is_fixed():
    """Смещение применяется к миру (main.draw: cam + offset); HUD рисуется без него.
    Здесь проверяем источник смещения: ParticleSystem.get_shake_offset и отключение настройкой."""
    from particles import ParticleSystem
    ps = ParticleSystem()
    ps.add_shake(16.0, 0.4)
    offs = {ps.get_shake_offset() for _ in range(20)}
    assert any(o != (0, 0) for o in offs), "удар даёт тряску мира"
    ps.trauma.enabled = False
    assert ps.get_shake_offset() == (0, 0), "выключенная тряска не сдвигает мир"


def _game_level():
    import test_corpses as T
    return T._game()


def test_floor_is_prerendered_once_per_level():
    g = _game_level()
    assert g.floor_surf is not None
    if g.level_rt.pack is not None:  # ход 38: импортная арена (кладбище L1) — пол = arena.png 1:1, без плиточной сетки
        ld = g.level_rt.level_def
        # ход 39: пакет без фона — процедурный пол (как L2–L10), не меньше арены; стены и предметы — поверх
        assert g.floor_surf.get_width() >= ld.arena_w and g.floor_surf.get_height() >= ld.arena_h, g.floor_surf.get_size()
    else:
        cols, rows = len(g.floor_map[0]), len(g.floor_map)
        assert g.floor_surf.get_size() == (cols * 64, rows * 64), "пол — один пререндер на уровень"
    assert g.particles.floor_sink is not None


def test_blood_stamps_into_floor_not_a_decal_list():
    g = _game_level()
    x, y = 400.0, 300.0
    before = pygame.image.tostring(g.floor_surf.subsurface(pygame.Rect(300, 200, 200, 200)), "RGB")
    n_before = len(g.particles.decals)
    g.particles.spawn_blood(x, y, 0.0, count=8, is_kill=True)
    after = pygame.image.tostring(g.floor_surf.subsurface(pygame.Rect(300, 200, 200, 200)), "RGB")
    assert before != after, "кровь штампуется в пол"
    assert len(g.particles.decals) == n_before, "декали не копятся списком"


def test_explosion_crater_and_blend_flash():
    g = _game_level()
    g.particles.spawn_explosion(500.0, 400.0, 60.0)
    assert len(g.particles.flashes) == 1
    assert abs(g.particles.flashes[0][3] - J.FLASH_BLEND_S) < 1e-9 and 0.03 <= J.FLASH_BLEND_S <= 0.05
    g.particles.update(0.06)
    assert g.particles.flashes == [], "вспышка BLEND_ADD ~40 мс"


def test_decal_sprites_are_cached():
    a = J.decal_sprite("blood", 6)
    assert J.decal_sprite("blood", 6) is a and J.radial_blob(8, (1, 2, 3), 100) is J.radial_blob(8, (1, 2, 3), 100)


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    fails = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            fails += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not fails else 'FAILED'}: test_juice {len(tests) - fails}/{len(tests)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
