"""I (W3.2): кадры телеграфа рыхлителя — маркер + тело через Monster.draw; до/после (запуск в любом дереве).
Кадры: начало WARN, середина WARN, середина LEAP, кадр перед приземлением. Герой — в центре маркера-края (70 px).
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python reports/step30.3/I_burrow/telegraph_frames.py <префикс>"""
import os, sys, math, random, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init(); pygame.display.set_mode((1280, 720))
import assets as A
import monsters as MON
import monsters_new as MN
prefix = sys.argv[1] if len(sys.argv) > 1 else "frame"
sprites = A.generate_all_assets()["monsters"]
DT = 1.0 / 60.0
px, py = 640.0, 360.0
m = MON.Monster("burrower", px + 110.0, py + 40.0, elite=False)
st = m.nstate
st.phase, st.t = "burrow", 0.0
marks = {}
t = 0.0
for _ in range(2000):
    dist = math.hypot(m.x - px, m.y - py)
    nx, ny = (m.x - px) / max(dist, 1e-6), (m.y - py) / max(dist, 1e-6)
    MN.burrower_step(m, DT, px, py, nx, ny, dist, 0.0, 0.0, 1280, 720)
    if st.phase == "warn" and "warn0" not in marks:
        marks["warn0"] = (t, [(m.x, m.y), (st.tx, st.ty)])
    if st.phase == "warn" and "warn_mid" not in marks and st.t <= MN.BURROW_WARN_S / 2:
        marks["warn_mid"] = (t, None)
    if st.phase == "leap" and "leap_mid" not in marks and st.t >= MN.BURROW_LEAP_S / 2:
        marks["leap_mid"] = (t, None)
    if st.phase == "leap" and st.t >= MN.BURROW_LEAP_S - 2 * DT and "pre_land" not in marks:
        marks["pre_land"] = (t, None)
    if m.events:
        marks["land"] = (t, None)
        break
    t += DT
# кадр: фон — лагерь-подобная пустая арена; каждый кадр — маркер + тело в текущей позиции
order = ["warn0", "warn_mid", "leap_mid", "pre_land"]
m2 = MON.Monster("burrower", px + 110.0, py + 40.0, elite=False)
m2.nstate.phase, m2.nstate.t = "burrow", 0.0
strip = pygame.Surface((4 * 320, 320)); strip.fill((30, 34, 46))
cursor = 0.0
frames_out = []
replay = MON.Monster("burrower", px + 110.0, py + 40.0, elite=False)
st2 = replay.nstate
st2.phase, st2.t = "burrow", 0.0
t = 0.0
captured = {}
for _ in range(2000):
    dist = math.hypot(replay.x - px, replay.y - py)
    nx, ny = (replay.x - px) / max(dist, 1e-6), (replay.y - py) / max(dist, 1e-6)
    MN.burrower_step(replay, DT, px, py, nx, ny, dist, 0.0, 0.0, 1280, 720)
    for key in order:
        if key in marks and key not in captured and abs(t - marks[key][0]) < DT / 2 + 1e-9:
            captured[key] = (replay.x, replay.y, replay.z, replay.burrowed, st2.phase, st2.tx, st2.ty)
    if replay.events:
        break
    t += DT
for i, key in enumerate(order):
    s = pygame.Surface((320, 320)); s.fill((30, 34, 46))
    if key in captured:
        x, y, z, bur, ph, tx, ty = captured[key]
        cam = (px - 160, py - 160)
        # маркер и тело — в координатах кадра (камера центрирована на герое)
        replay_draw = MON.Monster("burrower", x, y, elite=False)
        replay_draw.z = z; replay_draw.burrowed = bur
        replay_draw.nstate = replay.nstate  # фаза и маркер
        replay_draw.nstate.phase = ph; replay_draw.nstate.tx, replay_draw.nstate.ty = tx, ty
        MN.draw_burrower_telegraph(replay_draw, s, cam[0], cam[1])
        replay_draw.draw(s, cam[0], cam[1], sprites)
        pygame.draw.circle(s, (120, 220, 255), (int(px - cam[0]), int(py - cam[1])), 15, 2)  # герой (контур)
    pygame.image.save(s, os.path.join(HERE, f"{prefix}_tel_{key}.png"))
    strip.blit(s, (i * 320, 0))
pygame.image.save(strip, os.path.join(HERE, f"{prefix}_telegraph_strip.png"))
print("saved", f"{prefix}_telegraph_strip.png", {k: round(v[0], 3) for k, v in marks.items()})
