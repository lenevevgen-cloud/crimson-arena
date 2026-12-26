"""J (W3.3) замеры сборщика: держание дистанции D, кража и выход из углов, отложенный спавн.
Запуск из корня репозитория (или копии HEAD): PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python <этот файл> [label]
Печатает метрики в stdout; вывод сохраняется в reports/step30.3/J_collector/measure_<label>.txt.
"""
import math, os, random, sys
ROOT = os.getcwd()
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import monsters_new as MN  # noqa
from monsters import Monster, Pickup  # noqa
from levels import LevelRuntime, LEVELS  # noqa

DT = 1.0 / 60.0
AW, AH = 1600, 1200
LABEL = sys.argv[1] if len(sys.argv) > 1 else "run"
D_CFG = getattr(MN, "COLLECTOR_HOLD_D", 40.0)  # в HEAD (до J) останавливался у игрока на 40 px
BAND_CFG = getattr(MN, "COLLECTOR_HOLD_BAND", 0.0)


def step(m, pickups, px, py, t_collected=None):
    MN.update_collectors([m], pickups, DT)
    m.update(dt=DT, px=px, py=py, arena_w=AW, arena_h=AH, obstacles=[], enemy_bullets=[])


def scen_hold(seconds=20.0):
    """Метрика: с момента первого входа в полосу D+25 (до этого сборщик подлетает) + 1 с."""
    px, py = 800.0, 600.0
    m = Monster("collector", px + 600.0, py, elite=False)
    ds = []
    for i in range(int(seconds / DT)):
        step(m, [], px, py)
        ds.append(math.hypot(m.x - px, m.y - py))
    lim = D_CFG + BAND_CFG
    first = next(i for i, d in enumerate(ds) if d <= lim)
    tail = ds[first + int(1 / DT):]
    inside = sum(1 for d in tail if D_CFG - BAND_CFG <= d <= lim) / len(tail)
    return min(tail), max(tail), sum(tail) / len(tail), first * DT, inside


def scen_steal(seconds=22.0):
    px, py = 800.0, 600.0
    w = Pickup(x=1100.0, y=250.0, kind="weapon:smg", radius=16.0)  # вне линии игрок–сборщик (путь не блокируется)
    pickups = [w]
    m = Monster("collector", 400.0, 600.0, elite=False)
    t_steal = None
    ds = []
    for i in range(int(seconds / DT)):
        step(m, pickups, px, py)
        if t_steal is None and m.nstate.carry is not None:
            t_steal = i * DT
        if t_steal is not None:
            ds.append(math.hypot(m.x - px, m.y - py))
    if not ds:
        return None, None, None
    # после подбора: первые 2 с — сближение, далее держание
    lim = D_CFG + BAND_CFG
    first = next((i for i, d in enumerate(ds) if d <= lim), None)
    if first is None:
        return t_steal, None, None
    tail = ds[first + int(1 / DT):]
    return t_steal, min(tail), max(tail)


def scen_corner(seconds=10.0, cx=30.0, cy=30.0, px=170.0, py=170.0):
    m = Monster("collector", cx, cy, elite=False)
    corner_frames = 0
    total = 0
    mind = 1e9
    for i in range(int(seconds / DT)):
        step(m, [], px, py)
        if i * DT >= 2.0:
            total += 1
            if math.hypot(m.x - cx, m.y - cy) < 90.0:
                corner_frames += 1
            mind = min(mind, math.hypot(m.x - px, m.y - py))
    return corner_frames / max(1, total), mind


def scen_player_corner(seconds=10.0, px=60.0, py=60.0):
    """Игрок в углу: сборщик должен занять точку на кольце D внутри арены (отступ ≥90 px от краёв)."""
    m = Monster("collector", 800.0, 600.0, elite=False)
    for i in range(int(seconds / DT)):
        step(m, [], px, py)
    d = math.hypot(m.x - px, m.y - py)
    edge = min(m.x, m.y, AW - m.x, AH - m.y)
    return m.x, m.y, d, edge


def scen_gate(seeds=(1, 2, 3, 4, 5)):
    """Отложенный спавн: при появлении сборщика — сколько других врагов и сколько до таймерной волны."""
    rows = []
    for li in range(len(LEVELS)):
        for sd in seeds:
            random.seed(sd * 100 + li)
            rt = LevelRuntime(li)
            # записываем, были ли в очередях невыпущенные не-сборщики в момент появления сборщика
            mons = []
            t = 0.0
            px, py = AW / 2, AH / 2
            while t < 900.0:
                n0 = len(mons)
                others_before = sum(1 for m in mons if not m.dead and m.mtype != "collector")
                cleared, _ = rt.update(DT, mons, 0, 0, 1280, 720, px, py, wave_dt=DT)
                for nm in mons[n0:]:
                    if nm.mtype == "collector":
                        others = sum(1 for m in mons if not m.dead and m.mtype != "collector")
                        other_q = sum(1 for q in rt.wave_queues for t in q if t != "collector")
                        rows.append((li + 1, sd, others, rt.next_wave_in, other_q))
                # случайная смерть монстров (поле «опустошается»)
                for m in mons:
                    if not m.dead and random.random() < DT * 0.45:
                        m.dead = True
                mons[:] = [m for m in mons if not m.dead]
                t += DT
                if cleared:
                    break
    return rows


def gate_report(rows):
    if not rows:
        return "сборщики не появились ни на одном уровне/сиде"
    n = len(rows)
    empty = sum(1 for r in rows if r[2] == 0)
    crowd = sum(1 for r in rows if r[2] > 3)
    ok_time = sum(1 for r in rows if r[3] is not None and r[3] <= 8.0)
    mids = sorted(r[2] for r in rows)
    bad_empty = sum(1 for r in rows if r[2] == 0 and r[4] > 0)
    bad_crowd = sum(1 for r in rows if r[2] > 3 and r[3] is not None and r[3] > 8.0)
    print(f"  нарушений: на пустом поле при очереди других видов={bad_empty}; >3 других и таймер >8 с={bad_crowd}")
    return (f"появлений сборщика: {n}; при 0 других врагах: {empty}; при >3 других: {crowd}; "
            f"при 1–3 других: {n - empty - crowd}; из них при таймере ≤8 с: {ok_time}; "
            f"медиана других врагов при появлении: {mids[len(mids)//2]}")


if __name__ == "__main__":
    print(f"=== J collector measure, label={LABEL}, D={D_CFG}, band={BAND_CFG}")
    mn, mx, mean, t_in, inside = scen_hold()
    print(f"hold: вход в полосу D+25 за {t_in:.2f} с; далее min={mn:.1f} max={mx:.1f} mean={mean:.1f} px; доля времени в полосе D±25={inside:.3f}")
    ts, smin, smax = scen_steal()
    print(f"steal: кража в t={ts if ts is None else round(ts,2)} с; с украденным (после входа в полосу +1 с) dist min={smin if smin is None else round(smin,1)} max={smax if smax is None else round(smax,1)} px")
    frac, cmin = scen_corner()
    print(f"corner: share of time within 90 px of corner after 2s={frac:.3f}; min dist to player={cmin:.1f} px")
    x, y, d, edge = scen_player_corner()
    print(f"player_corner: сборщик в ({x:.0f},{y:.0f}); дистанция до игрока {d:.1f} px; ближайший край {edge:.0f} px")
    rows = scen_gate()
    print("gate: " + gate_report(rows))
    for r in rows[:12]:
        print(f"  L{r[0]} seed{r[1]} others={r[2]} next_wave_in={None if r[3] is None else round(r[3],2)} other_queued={r[4]}")
