"""Ход 26 (решение автора): расписание боссов по сложности — пороги, L1 без босса, множители, роли, HP на пути игры."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import boss_schedule as BS  # noqa: E402
import levels as LV  # noqa: E402
import main as M  # noqa: E402
import monsters as MO  # noqa: E402

LADDER = [BS.BONEBREAKER, BS.BROODMOTHER, BS.DEMOLISHER, BS.COLOSSUS, BS.REAPER]


def test_thresholds_by_difficulty() -> None:
    assert BS.boss_levels(0) == [6, 7, 8, 9, 10]          # Рядовой — с L6
    assert min(BS.boss_levels(1)) == 4                     # Ветеран — с L4
    assert min(BS.boss_levels(2)) == 2                     # Кошмар — с L2


def test_level_one_has_no_boss_on_any_difficulty() -> None:
    for d in range(len(LV.DIFFICULTIES)):
        assert BS.boss_entry(d, 1) is None
        eff = LV.with_difficulty(LV.LEVELS[0], d)
        assert eff.boss_role == "" and not any(w.has_boss for w in eff.waves)
        assert LV.LevelRuntime(0, d).boss_profile is None
    assert MO.BOSS_PROFILES[1].role == ""  # резерв: профиль без роли


def test_final_boss_is_reaper_on_level_ten() -> None:
    for d in BS.SCHEDULE:
        assert BS.boss_entry(d, 10)[0] == BS.REAPER, d


def test_ladder_order_is_kept() -> None:
    for d in BS.SCHEDULE:
        roles = [BS.boss_entry(d, n)[0] for n in BS.boss_levels(d)]
        first_seen = [r for i, r in enumerate(roles) if r not in roles[:i]]
        assert first_seen == [r for r in LADDER if r in first_seen], (d, first_seen)


def test_multipliers_match_decision() -> None:
    # решение автора (ход 26, по таблице): повтор роли — ×1.2 на Ветеране, ×1.3 на Кошмаре;
    # финальный Жнец L10 — множитель своей сложности
    mults = {d: {n: BS.boss_entry(d, n)[1] for n in BS.boss_levels(d)} for d in BS.SCHEDULE}
    assert all(v == 1.0 for v in mults[0].values())
    assert mults[1] == {4: 1.0, 5: 1.0, 6: 1.0, 7: 1.0, 8: 1.0, 9: 1.2, 10: 1.2}
    assert mults[2] == {2: 1.0, 3: 1.0, 4: 1.0, 5: 1.0, 6: 1.0, 7: 1.3, 8: 1.3, 9: 1.3, 10: 1.3}


def test_effective_levels_flag_exactly_the_scheduled_boss_waves() -> None:
    for d in range(len(LV.DIFFICULTIES)):
        for lvl in LV.LEVELS:
            n = lvl.level_num
            eff = LV.with_difficulty(lvl, d)
            flags = sum(1 for w in eff.waves if w.has_boss)
            entry = BS.boss_entry(d, n)
            if entry is None:
                assert flags == 0 and eff.boss_role == "", (d, n)
            else:
                assert flags == 1 and eff.waves[-1].has_boss, (d, n, flags)
                assert eff.boss_role == entry[0] and eff.boss_hp_mult == entry[1]


def test_profiles_are_role_profiles_with_role_names() -> None:
    for role, name in BS.ROLE_NAME.items():
        assert MO.ROLE_BOSS_PROFILE[role].name == name, role
        assert MO.ROLE_BOSS_PROFILE[role].role == role
    for n in range(2, 11):
        assert MO.BOSS_PROFILES[n].role == BS.default_role(n), n


def test_boss_hp_on_game_path_includes_schedule_multiplier() -> None:
    g = M.Game()
    for d, n in ((1, 9), (2, 10), (0, 7)):
        g.start_new_run(level_idx=n - 1, diff_idx=d)
        m = MO.Monster("boss", 300.0, 300.0, hp_scale=1.0, speed_scale=1.0, elite=False,
                       boss_profile=g.level_rt.boss_profile)
        base = m.max_hp
        g._apply_difficulty(m)
        want = base * g._diff().hp_mult * g.level_rt.level_def.hp_scale * BS.boss_entry(d, n)[1]
        assert abs(m.max_hp - want) < 1e-6, (d, n, m.max_hp, want)


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
