"""I = W3.2 (зам. 15): скорость выползания рыхлителя — замеры реальным автоматом monsters_new.burrower_step.
Для 200 сценариев: старт под землёй в 40–130 px от игрока, маркер прыжка (70 px от игрока), фазы WARN → LEAP.
Меряем: px/с выхода (расстояние старт→маркер / BURROW_LEAP_S), окно от начала WARN до приземления,
и уход героя из зоны взрыва (радиус BURROW_BLAST_R + радиус героя) при скорости BASE_SPEED в худшем направлении
(прямо через маркер). Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/I_burrow/emerge.py"""
import os, sys, math, random, statistics, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init(); pygame.display.set_mode((1280, 720))
import monsters as MON
import monsters_new as MN
import player as P

HERE = os.path.dirname(os.path.abspath(__file__))
ARENA_W, ARENA_H = 1280, 720
DT = 1.0 / 60.0
PR = P.PLAYER_RADIUS  # радиус героя из player.py (15 px)
rng = random.Random(7)
rows = []
for k in range(200):
    px, py = rng.uniform(300, 980), rng.uniform(200, 520)
    spd = rng.choice([0.0, P.BASE_SPEED])
    ang_p = rng.uniform(0, math.tau)
    pvx, pvy = math.cos(ang_p) * spd, math.sin(ang_p) * spd
    d = rng.uniform(40.0, MN.BURROW_WARN_DIST)
    ang = rng.uniform(0, math.tau)
    mx, my = px + math.cos(ang) * d, py + math.sin(ang) * d
    m = MON.Monster("burrower", mx, my, elite=False)
    st = m.nstate
    st.phase, st.t = "burrow", 0.0
    t = 0.0
    warn_t = None; leap_t = None; land_t = None; marker = None; leap_start = None
    for _ in range(4000):
        dist = math.hypot(m.x - px, m.y - py)
        nx, ny = (m.x - px) / max(dist, 1e-6), (m.y - py) / max(dist, 1e-6)
        ph = st.phase
        if ph == "burrow" and st.t <= 0.0 and dist <= MN.BURROW_WARN_DIST and warn_t is None:
            pass  # переход в warn внутри burrower_step
        m_before = (m.x, m.y)
        MN.burrower_step(m, DT, px, py, nx, ny, dist, pvx, pvy, ARENA_W, ARENA_H)
        if st.phase == "warn" and warn_t is None:
            warn_t = t; marker = (st.tx, st.ty)
        if st.phase == "leap" and leap_t is None:
            leap_t = t; leap_start = (st.sx, st.sy)
        if m.events and land_t is None:
            land_t = t
            m.events.clear()
            break
        t += DT
    if warn_t is None or leap_t is None or land_t is None:
        continue
    leap_dist = math.hypot(marker[0] - leap_start[0], marker[1] - leap_start[1])
    speed_out = leap_dist / MN.BURROW_LEAP_S
    window = land_t - warn_t            # от начала WARN до приземления (телеграф + прыжок)
    rows.append(dict(leap_dist=leap_dist, speed_out=speed_out, window=window, leap_s=land_t - leap_t,
                     warn_s=leap_t - warn_t, marker_off=math.hypot(marker[0] - px, marker[1] - py)))

# худший случай для героя: стоит на краю зоны взрыва (70 px от маркера), бежит прямо через маркер
need_travel = MN.BURROW_BLAST_R + MN.BURROW_BLAST_R + PR           # 70 до центра + 70 + радиус героя с другой стороны
t_escape_worst = need_travel / P.BASE_SPEED
t_escape_away = PR / P.BASE_SPEED                                  # просто выйти наружу от края зоны
so = [r["speed_out"] for r in rows]; lo = [r["leap_dist"] for r in rows]; wi = [r["window"] for r in rows]
mo = [r["marker_off"] for r in rows]
lines = [
    "# I (W3.2): выползание рыхлителя — замеры (реальный burrower_step, 200 сценариев, сид 7)",
    f"BURROW_LEAP_S = {MN.BURROW_LEAP_S} с (фаза выхода, дуга); BURROW_WARN_S = {MN.BURROW_WARN_S} с; BURROW_VULN_S = {MN.BURROW_VULN_S} с",
    f"сценариев с полным циклом: {len(rows)} / 200",
    f"маркер от игрока: min {min(mo):.1f}, max {max(mo):.1f} px (ожидание {MN.BURROW_MARKER_OFFSET})",
    f"расстояние старт→маркер (выход): min {min(lo):.0f}, медиана {statistics.median(lo):.0f}, max {max(lo):.0f} px",
    f"скорость выхода, px/с: min {min(so):.0f}, медиана {statistics.median(so):.0f}, max {max(so):.0f} (скорость героя {P.BASE_SPEED:.0f} px/с)",
    f"окно от начала WARN до приземления: min {min(wi):.2f}, медиана {statistics.median(wi):.2f}, max {max(wi):.2f} с",
    f"радиус героя (принят): {PR} px; радиус взрыва {MN.BURROW_BLAST_R} px",
    f"герой, стоит у края зоны и уходит наружу: {t_escape_away:.3f} с",
    f"герой, бежит через маркер (худший случай, путь {need_travel:.0f} px): {t_escape_worst:.3f} с при {P.BASE_SPEED:.0f} px/с",
    f"запас до приземления (худший случай): {min(wi) - t_escape_worst:.2f} с (мин. окно {min(wi):.2f} с)",
]
txt = "\n".join(lines) + "\n"
open(os.path.join(HERE, "emerge_measure.txt"), "w", encoding="utf-8").write(txt)
print(txt)
