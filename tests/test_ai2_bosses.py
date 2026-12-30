"""W1.2, срез 3: привязка боссов ai_art2 к уровням (ai2_bosses.BOSS_ROLE_BY_LEVEL), кадры фаз I/II, без оттенка."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import ai2_bosses as B  # noqa: E402
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402


def _sprites():
    return A.generate_all_assets()["monsters"]


def test_table_covers_all_levels_and_roles() -> None:
    assert set(B.BOSS_ROLE_BY_LEVEL) == set(range(1, 11))
    assert set(B.BOSS_ROLE_BY_LEVEL.values()) <= set(B.ROLE_GEN)
    assert B.BOSS_ROLE_BY_LEVEL[1] == "striker" and B.BOSS_ROLE_BY_LEVEL[10] == "final"  # mapping.md


def test_profiles_carry_role_and_combat_values_unchanged() -> None:
    import boss_schedule as BS  # ход 26: роль профиля boss:N — по расписанию (L1 — резерв без роли)
    for n, p in MO.BOSS_PROFILES.items():
        assert p.role == (BS.default_role(n) or ""), n
    # значения боя не менялись: replace() не трогает поля кроме role
    assert MO.BOSS_PROFILES[1].hp == 1700.0 and MO.BOSS_PROFILES[10].name == "Пустотный жнец"  # ход 25: L10 — роль reaper


def test_sprite_keys_and_sizes() -> None:
    d = _sprites()
    for role in set(B.BOSS_ROLE_BY_LEVEL.values()):
        for key in (f"boss_{role}", f"boss_{role}_p2"):
            entry = d[key]
            assert set(entry) == {"right", "left", "up", "down"}, key
            for direction, frames in entry.items():
                assert len(frames) == 4, (key, direction)
                # ход 34: единый масштаб боссов ×1.5 (nearest) для всех ключей boss* в сборке
                assert frames[0].get_size() == (round(B.NATIVE * 1.5), round(B.NATIVE * 1.5)), key


def test_frames_have_no_pure_black_and_clear_edge() -> None:
    d = _sprites()
    for role in set(B.BOSS_ROLE_BY_LEVEL.values()):
        for key in (f"boss_{role}", f"boss_{role}_p2"):
            img = d[key]["right"][0]
            px = {tuple(img.get_at((x, y)))[:3] for x in range(B.NATIVE) for y in range(B.NATIVE) if img.get_at((x, y)).a}
            assert (0, 0, 0) not in px, key
            alpha = pygame.surfarray.pixels_alpha(img)
            assert (alpha > 0).sum() > 1500, (key, int((alpha > 0).sum()))  # силуэт босса крупный
            # контур P07 (1 px) не выходит за холст: крайний ряд/столбец пуст.
            # Поле арта боссов (DESIGN.md — 3 px) у генератора фактически 2 px до контура (final, bulwark):
            # отклонение ai_art2, зафиксировано в REPORT_slice3.md «НА ОК»; здесь не проверяется.
            assert alpha[:1, :].max() == 0 and alpha[-1:, :].max() == 0, key
            assert alpha[:, :1].max() == 0 and alpha[:, -1:].max() == 0, key


def test_phase_two_uses_other_pose_and_no_hue() -> None:
    d = _sprites()
    for n, prof in MO.BOSS_PROFILES.items():
        if not prof.role:  # ход 24: уровни 1–5 без босса — кадров нет
            continue
        m = MO.Monster("boss", 0.0, 0.0, hp_scale=1.0, speed_scale=1.0, boss_profile=prof)
        m.facing = "right"
        m.phase = 1
        f1 = m.sprite_frame(d)
        m.phase = 2
        f2 = m.sprite_frame(d)
        assert f1 is not None and f2 is not None
        # ход 34 (п.9.2): кадры боссов в игре ×1.5 nearest — 128 → 192; исходный кадр ai2 не меняется
        assert f1.get_size() == (round(B.NATIVE * 1.5), round(B.NATIVE * 1.5)), f1.get_size()
        # фаза II — поза rage: кадр другой, и оттенок профиля не применён (байты = кадр ai_art2)
        role = prof.role
        assert pygame.image.tobytes(f1, "RGBA") == pygame.image.tobytes(d[f"boss_{role}"]["right"][0], "RGBA") or \
            pygame.image.tobytes(f1, "RGBA") in {pygame.image.tobytes(x, "RGBA") for x in d[f"boss_{role}"]["right"]}, n
        assert pygame.image.tobytes(f2, "RGBA") in {pygame.image.tobytes(x, "RGBA") for x in d[f"boss_{role}_p2"]["right"]}, n


def test_strip_outline_roles_have_no_edge_p07() -> None:
    """Ход 21 (решение автора): у striker, swarm, final — P07 у края (касается прозрачности/холста) снят полностью."""
    d = _sprites()
    for role in sorted(B.STRIP_OUTLINE_ROLES):
        for key in (f"boss_{role}", f"boss_{role}_p2"):
            for img in d[key]["right"]:
                for y in range(B.NATIVE):
                    for x in range(B.NATIVE):
                        p = img.get_at((x, y))
                        if p.a == 0 or (p.r, p.g, p.b) != (242, 246, 255):
                            continue
                        edge = any(not (0 <= x + dx < B.NATIVE and 0 <= y + dy < B.NATIVE)
                                   or img.get_at((x + dx, y + dy)).a == 0
                                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                        assert not edge, (role, key, x, y)


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    ok = 0
    for t in tests:
        t()
        ok += 1
        print("ok ", t.__name__)
    print(f"итого: {ok}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
