"""W1.2, срез 2: кадры ai_art2 для burrower / collector / wasp; контур P07; телеграфы не меняются по логике.

Проверки: ключи и размеры кадров, контур 1 px P07, нет чистого #000000, отрисовка без падений
(с кадрами и без), телеграфы вне своей фазы ничего не рисуют, процедурный резонатор с контуром.
Запуск: python tests/test_ai2_slice2.py (окно не открывается).
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import ai2_monsters as A  # noqa: E402
import monsters as MO  # noqa: E402
import monsters_new as MN  # noqa: E402

FAILS = []


def check(name, cond):
    print(("ok  " if cond else "FAIL"), name)
    if not cond:
        FAILS.append(name)


def pixels(surf):
    w, h = surf.get_size()
    return [surf.get_at((x, y)) for y in range(h) for x in range(w)]


sprites = A.build_slice2_states("wasp")
check("wasp: ключи flight/ground и зеркала", {"wasp_flight", "wasp_flight_l", "wasp_ground", "wasp_ground_l"} <= set(sprites))
check("wasp: 4 кадра полёта", len(sprites["wasp_flight"]) == 4)
check("кадры 56×56 (52 + поле под контур)", all(f.get_size() == (56, 56) for v in sprites.values() for f in v))
opaque = [p for p in pixels(sprites["wasp_flight"][0]) if p.a > 0]
check("нет чистого #000000 среди непрозрачных пикселей", all((p.r, p.g, p.b) != (0, 0, 0) for p in opaque))
check("контур 1 px P07 присутствует", any((p.r, p.g, p.b) == A.OUTLINE and p.a == 255 for p in opaque))

ALL = A.build_slice2_states("burrower")
check("burrower: leap / vuln", {"burrower_leap", "burrower_vuln"} <= set(ALL))
COL = A.build_slice2_states("collector")
check("collector: run / steal / full и зеркала", {"collector_run", "collector_steal", "collector_full", "collector_run_l"} <= set(COL))

# отрисовка без падений: с кадрами и без
surf = pygame.Surface((1280, 720))
for mtype in ("burrower", "collector", "wasp", "resonator"):
    m = MO.Monster(mtype, 400.0, 300.0, hp_scale=1.0, speed_scale=1.0)
    m.player_dir = (1.0, 0.0)
    try:
        m.draw(surf, 0.0, 0.0, {})
        m.draw(surf, 0.0, 0.0, {**sprites, **ALL, **COL})
        ok = True
    except Exception as exc:  # noqa: BLE001
        print("  исключение:", mtype, exc)
        ok = False
    check(f"{mtype}: draw с кадрами и без — без падений", ok)

# телеграф вне фазы ничего не рисует
s2 = pygame.Surface((1280, 720))
s2.fill((50, 50, 50))
before = pygame.image.tobytes(s2, "RGB")
m = MO.Monster("wasp", 400.0, 300.0, hp_scale=1.0, speed_scale=1.0)
m.nstate.phase = "orbit"
MN.draw_wasp_telegraph(m, s2, 0.0, 0.0, 400, 258)
check("wasp: телеграф вне фазы tele не рисует", pygame.image.tobytes(s2, "RGB") == before)
m = MO.Monster("burrower", 400.0, 300.0, hp_scale=1.0, speed_scale=1.0)
m.nstate.phase = "burrow"
MN.draw_burrower_telegraph(m, s2, 0.0, 0.0)
check("burrower: маркер вне warn/leap не рисует", pygame.image.tobytes(s2, "RGB") == before)
m = MO.Monster("resonator", 400.0, 300.0, hp_scale=1.0, speed_scale=1.0)
m.nstate.phase = "idle"
MN.draw_resonator_telegraph(m, s2, 400, 300)
check("resonator: круг вне charge не рисует", pygame.image.tobytes(s2, "RGB") == before)

# процедурный резонатор: контур P07 снаружи корпуса
s3 = pygame.Surface((200, 200))
s3.fill((0, 0, 0))
m = MO.Monster("resonator", 100.0, 100.0, hp_scale=1.0, speed_scale=1.0)
m.nstate.phase = "idle"
m.player_dir = (1.0, 0.0)
MN.draw_resonator(m, s3, 0.0, 0.0, 100, 100)
check("resonator: контур P07 сразу за тёмной кромкой корпуса", s3.get_at((100 + int(MN.RES_RADIUS), 100)) == pygame.Color(*MN.OUTLINE_RGB))

print("итого:", "все зелёные" if not FAILS else f"FAIL {len(FAILS)}")
sys.exit(1 if FAILS else 0)
