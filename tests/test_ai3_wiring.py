"""ИИ3 (ход 18e): подключение ролей e3_* автора — ключи словаря спрайтов, размеры, кадры, привязка боссов, тень движка."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import ai3_monsters as E3  # noqa: E402
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402


def _sprites():
    return A.generate_all_assets()["monsters"]


def test_supply_is_author_copy_minus_outline_and_shadow() -> None:
    """Игровая поставка = авторская (supply_h18d) минус снятые пиксели: цвет и форма не меняются, только альфа → 0."""
    src_dir = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "supply_h18d")
    for role in E3.E3_ROWS:
        a = pygame.image.load(os.path.join(src_dir, f"{role}.png"))
        b = pygame.image.load(os.path.join(ROOT, "ai3_supply", f"{role}.png"))
        assert a.get_size() == b.get_size(), role
        w, h = a.get_size()
        for y in range(h):
            for x in range(w):
                pa, pb = a.get_at((x, y)), b.get_at((x, y))
                if pa == pb:
                    continue
                assert pb.a == 0 and pa.a > 0, (role, x, y)  # единственное допустимое изменение — снятие в альфа 0


def test_no_white_contour_left_on_cell_edges() -> None:
    """Обводка P07 снята полностью: ни один непрозрачный пиксель P07 не касается прозрачности или края ячейки."""
    for role in E3.E3_ROWS:
        img = pygame.image.load(os.path.join(ROOT, "ai3_supply", f"{role}.png"))
        cell = E3.BOSS_CELL if role in E3.BOSS_ROLES else 52
        w, h = img.get_size()
        for oy in range(0, h, cell):
            for ox in range(0, w, cell):
                for y in range(cell):
                    for x in range(cell):
                        p = img.get_at((ox + x, oy + y))
                        if p.a == 0 or (p.r, p.g, p.b) != (242, 246, 255):
                            continue
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = x + dx, y + dy
                            if not (0 <= nx < cell and 0 <= ny < cell):
                                raise AssertionError((role, x, y))
                            if img.get_at((ox + nx, oy + ny)).a == 0:
                                raise AssertionError((role, x, y))


def test_sprinter_slot_uses_serpentine_frames() -> None:
    """Решение хода 19: тип sprinter — кадры serpentine; подмена ai2 для sprinter не существовала."""
    assert E3.REGULAR_ROLE["sprinter"] == "e3_serpentine"
    d = _sprites()
    assert len(d["sprinter"]["right"]) == 4


def test_shadow_anchor_is_bottom_centre_of_role_bbox() -> None:
    """Точка тени — нижняя-центральная точка bbox объединения кадров роли (без дрожания при анимации)."""
    frames = E3.load_body("e3_zombie")["walk"]
    canvases = [E3._place(f, 80, E3.NORMAL_OFFSET_Y) for f in frames]
    rect = None
    for f in canvases:
        r = f.get_bounding_rect()
        rect = r if rect is None else rect.union(r)
    dx, dy = E3.shadow_anchor(canvases)
    assert dx == int(round((rect.left + rect.right) / 2.0 - 40)), (dx, rect)  # центр bbox относительно центра холста 80
    assert dy == rect.bottom - 40 - E3.SHADOW_LIFT, (dy, rect)                # низ bbox относительно центра холста


def test_regular_types_use_e3_walk_frames() -> None:
    d = _sprites()
    for mtype, size in E3.REGULAR_ROLE.items():
        if mtype in E3.STATE_TYPES:
            continue
        entry = d[mtype]
        assert set(entry) == {"right", "left", "up", "down"}, mtype
        for direction, frames in entry.items():
            assert len(frames) == 4, (mtype, direction)
            k = A.MONSTER_BODY_SCALE  # ход 33, п.9.2: обычные виды ×2 (холст тоже ×2)
            assert frames[0].get_size() == ((MO.MONSTER_SIZES[mtype] + 32) * k,) * 2, (mtype, direction)


def test_state_types_keys_and_mirror() -> None:
    d = _sprites()
    for mtype, states in E3.STATE_MAP.items():
        for game_state in states:
            key = f"{mtype}_{game_state}"
            assert d[key] and d[key + "_l"], key
            if key == "resonator_idle":
                # ход 35, п.2: цикл sheet-06 (9 кадров) в игровом масштабе; холст — reports/step35/resonator/game_frames.json
                import json as _json
                gf = _json.load(open(os.path.join(ROOT, "reports", "step35", "resonator", "game_frames.json"), encoding="utf-8"))
                assert len(d[key]) == 9 and d[key][0].get_size() == tuple(gf["canvas"]), (key, d[key][0].get_size())
                continue
            assert len(d[key]) >= 1 and d[key][0].get_size() == (52 * A.MONSTER_BODY_SCALE,) * 2, key  # ход 33: ×2


def test_boss_roles_and_phases() -> None:
    d = _sprites()
    for level, role in E3.BOSS_E3_BY_LEVEL.items():
        assert MO.BOSS_PROFILES[level].role == role, level
        for key in (f"boss_{role}", f"boss_{role}_p2"):
            assert set(d[key]) == {"right", "left", "up", "down"}, key
            k = A.BOSS_BODY_SCALE  # ход 34: боссы ×1.5 (кадр 128 → 192)
            assert len(d[key]["right"]) == 4 and d[key]["right"][0].get_size() == (round(128 * k),) * 2, key
    # ход 26: L1 — резерв без роли; L2–L5 — роли расписания (по умолчанию); L6–L10 — как прежде
    assert MO.BOSS_PROFILES[1].role == ""
    assert all(MO.BOSS_PROFILES[n].role for n in range(2, 11))
    assert sorted(E3.BOSS_E3_BY_LEVEL) == [6, 7, 8, 9, 10]
    assert len(set(E3.BOSS_E3_BY_LEVEL.values())) == 5  # повторов ролей нет


def test_no_pixels_altered_in_frames() -> None:
    """Кадры в игре — пиксель в пиксель с листом поставки (контур и палитра не перерисовываются)."""
    body = E3.load_body("e3_zombie")
    sheet = pygame.image.load(os.path.join(ROOT, "ai3_supply", "e3_zombie.png"))
    walk = body["walk"]
    for i, fr in enumerate(walk):
        for y in range(52):
            for x in range(52):
                assert fr.get_at((x, y)) == sheet.get_at((x + 52 * i, y + 52 * 1)), (i, x, y)


def test_engine_shadow_covers_external_types() -> None:
    """Тень движка — для всех типов с внешними спрайтами (включая боссов); каждый тип игры с кадрами — в наборе."""
    for mtype in E3.REGULAR_ROLE:
        assert mtype in MO.ENGINE_SHADOW_TYPES, mtype
    assert "boss" in MO.ENGINE_SHADOW_TYPES


def test_boss_shadow_table_matches_frames() -> None:
    """Ход 25: таблица BOSS_SHADOW — то же, что пересчёт по кадрам (tools/ai_art3/boss_shadow_fit.py); 5 ролей боссов."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
    import boss_shadow_fit as BSF  # noqa: E402

    assert set(BSF.boss_roles()) == set(E3.BOSS_SHADOW) and len(E3.BOSS_SHADOW) == 5
    for role, (p1, p2) in BSF.boss_roles().items():
        f1, f2 = E3._four(p1), E3._four(p2)
        r = BSF.fit_role(role, f1, f2, BSF.third_width(f1 + f2))
        t = E3.BOSS_SHADOW[role]
        assert t["w_p1"] == r["w_p1"] and t["w_p2"] == r["w_p2"], (role, t["w_p1"], r["w_p1"], t["w_p2"], r["w_p2"])
        assert r["w_p1"] >= r["w_floor"] and r["w_p1"] >= BSF.W_MIN, role   # правило 3: не уже 70% нижней трети и 40 px
        assert r["w_p2"] >= r["w_floor"] and r["w_p2"] >= BSF.W_MIN, role
        for ph in ("p1", "p2"):
            for side in ("right", "left"):
                assert [tuple(v) for v in t[f"{ph}_{side}"]] == [tuple(v) for v in r[f"{ph}_{side}"]], (role, ph, side)


def test_boss_shadow_seat_below_fraction_every_frame() -> None:
    """Ход 26, правило 1: линия подошвы — через верхнюю треть эллипса; доля эллипса ниже подошвы ∈ [0.60, 2/3], каждый кадр, обе стороны."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
    import boss_shadow_fit as BSF  # noqa: E402

    for role, (p1, p2) in BSF.boss_roles().items():
        t = E3.BOSS_SHADOW[role]
        for ph, frames in (("p1", E3._four(p1)), ("p2", E3._four(p2))):
            for side in ("right", "left"):
                for i, f in enumerate(frames):
                    img = pygame.transform.flip(f, True, False) if side == "left" else f
                    foot = BSF.foot_of(role, ph, img)   # ход 26 (решение автора): broodmother фаза II — по корпусу
                    dy = t[f"{ph}_{side}"][i][1]
                    top = dy + BSF.CANVAS // 2 - BSF.SHADOW_H // 2
                    frac = BSF.below_fraction(top, foot)
                    assert BSF.BELOW_LO - 1e-9 <= frac <= BSF.BELOW_HI + 1e-9, (role, ph, side, i, round(frac, 3))


def test_boss_shadow_draw_adds_no_second_offset() -> None:
    """Ход 26: в Monster.draw подошва кадра и верх эллипса — в одной системе координат (без двойного смещения)."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
    import boss_shadow_fit as BSF  # noqa: E402
    import pygame as pg  # noqa: E402

    d = A.generate_all_assets()["monsters"]
    real = MO._draw_shadow
    rec = []
    MO._draw_shadow = lambda surf, cx, cy, w, h: rec.append((cx, cy, w, h))
    try:
        for role, lvl in (("e3_bonebreaker", 6), ("e3_reaper", 10)):
            for ph in (1, 2):
                m = MO.Monster("boss", 0.0, 0.0, hp_scale=1.0, speed_scale=1.0, boss_profile=MO.BOSS_PROFILES[lvl])
                m.phase = ph
                m.facing = "right"
                m.anim_timer = 0.0
                surf = pg.Surface((200, 200))
                rec.clear()
                m.draw(surf, -100, -100, d)  # монстр в (100, 100)
                cx, cy, w, h = rec[-1]
                frame = m.sprite_frame(d)
                rect = frame.get_rect(center=(100, 100))
                foot = rect.top + BSF.foot_of(role, "p2" if ph == 2 else "p1", frame)   # ход 26b: корпус для broodmother/bonebreaker фаза II
                top = cy - h // 2  # _draw_shadow: верх эллипса = cy − h//2
                # ход 34: тело и тень ×1.5 — высота эллипса в метрике тоже ×1.5 (SHADOW_H — в координатах 128 px)
                kk = A.BOSS_BODY_SCALE
                frac = (top + BSF.SHADOW_H * kk - (foot + 1)) / (BSF.SHADOW_H * kk)
                assert BSF.BELOW_LO - 1e-9 <= frac <= BSF.BELOW_HI + 1e-9, (role, ph, foot, top, frac)
    finally:
        MO._draw_shadow = real


def test_boss_shadow_left_mirrors_right() -> None:
    """Зеркало кадра: dx для «влево» = −dx_вправо − 1 (±1 px округления по опоре)."""
    for role, t in E3.BOSS_SHADOW.items():
        for ph in ("p1", "p2"):
            for (dr, _), (dl, _) in zip(t[f"{ph}_right"], t[f"{ph}_left"]):
                assert abs(dl - (-dr - 1)) <= 1, (role, ph, dr, dl)


def test_regular_shadow_unchanged_zombie() -> None:
    """Инвариант хода 22: обычные роли — геометрия тени хода 20 (зомби: anchor (-3, 15), без таблицы боссов)."""
    d = _sprites()
    frames = E3.load_body("e3_zombie")
    anchor = E3.shadow_anchor([E3._place(f, 80, E3.NORMAL_OFFSET_Y) for f in frames["walk"]])
    assert anchor == (-3, 15), anchor
    m = MO.Monster("zombie", 0.0, 0.0, hp_scale=1.0, speed_scale=1.0)
    assert MO._boss_shadow_geometry(m, d) is None
    # ход 24: взгляд влево — точка тени зеркальна (dx меняет знак, dy тот же)
    # ход 33, п.9.2: тело зомби ×2 — точка тени масштабируется вместе с кадром (якорь ×2 по bbox кадра 160 px)
    m.facing = "left"
    assert MO._engine_shadow_offset(m, d, MO.MONSTER_SIZES.get("zombie", 48) * 2) == (6, 32)
    m.facing = "right"
    assert MO._engine_shadow_offset(m, d, MO.MONSTER_SIZES.get("zombie", 48) * 2) == (-6, 32)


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
