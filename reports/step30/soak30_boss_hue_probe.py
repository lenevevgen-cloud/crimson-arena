"""Soak (шаг 27, после инвентаря на 4 слота): уровень 6, эволюции «Судный день» (ракетница) и «Коронный разряд» (плазма) — две активации, лимит 2.

Харнесс: инвентарь — пистолет, ракетница (слот 2), плазма (слот 3); патроны; эволюции; после конца забега — итоги с телеметрией.
рывки по расписанию (раз в 1.5 с, к ближайшему врагу), ввод — случайные клавиши и прицел.
Цель: 0 ошибок, кадры в бюджете, эволюция держится весь прогон, хрупкость и разрушения происходят.
Usage: python soak25.py [секунды]
"""
import os
import random
import statistics
import gc
import sys
import tempfile
import time
import traceback

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, "/home/user/crimson-arena")
sys.path.insert(0, "/home/user/crimson-arena/tests")
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
from weapons import WEAPONS  # noqa: E402

random.seed(25)
SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0
DT = 1.0 / 60.0
LEVEL_IDX = 5  # уровень 6 (индекс с нуля)


class Keys:
    def __init__(self):
        self.s = set()

    def __getitem__(self, k):
        return k in self.s


state = {"keys": Keys(), "aim": (640, 360), "next_aim": 0.0, "track": True}
pygame.key.get_pressed = lambda: state["keys"]
pygame.mouse.get_pressed = lambda *a: (True, False, False)
pygame.mouse.get_pos = lambda *a: state["aim"]

g = M.Game()
g.save = M.SaveManager(path=os.path.join(os.getcwd(), "soak.json"))
g.save.register_clear(2, 0, 1)
g.start_new_run(level_idx=LEVEL_IDX, diff_idx=0)


WEAPONS_SOAK = ("missile", "plasma")
EVOS = {"missile": "doom", "plasma": "corona"}


def prepare() -> None:
    """Ракетница и плазма с эволюциями (две активации — лимит), Фугас и Бронебойность на ранге 2."""
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.owned_weapons = ["pistol"] + list(WEAPONS_SOAK)  # шаг 27 E: 4 слота, ракетница — 2, плазма — 3
    g.player.upgrades.levels["explosion"] = 2
    g.player.upgrades.levels["pierce"] = 2
    for w in WEAPONS_SOAK:
        g.player.evolve(EVOS[w])
        g.player.ammo[w] = 500
    g.player.switch_weapon_slot(2)


prepare()
frames = int(SECONDS / DT)
upd, drw, errors = [], [], []
import monsters as _MON
_HS_ORIG = _MON._hue_shifted
HS_STATS = {"calls": 0, "miss": 0, "miss_frames": [], "ms": 0.0}
def _hs_wrap(frame, hue_deg):
    HS_STATS["calls"] += 1
    key = (id(frame), float(hue_deg))
    hit = _MON._HUE_CACHE.get(key)
    if hit is not None and hit[0] is frame:
        return hit[1]
    HS_STATS["miss"] += 1
    if len(HS_STATS["miss_frames"]) < 40:
        HS_STATS["miss_frames"].append(CUR[0])
    t0 = time.perf_counter()
    out = _HS_ORIG(frame, hue_deg)
    HS_STATS["ms"] += (time.perf_counter() - t0) * 1000
    return out
_MON._hue_shifted = _hs_wrap
import cProfile, pstats
PROF = cProfile.Profile()
PROF_FR = set()
GC_LOG = []          # (номер кадра, поколение, мс) — сборки мусора дольше 0.5 мс
_gc_t = [0.0]
RUN_STARTS = []      # номера кадров, где начинался новый забег
SPIKES = []          # кадры дольше 6 мс
CUR = [0]
def _gc_cb(phase, info):
    if phase == "start":
        _gc_t[0] = time.perf_counter()
    else:
        ms = (time.perf_counter() - _gc_t[0]) * 1000
        if ms > 0.5:
            GC_LOG.append((CUR[0], info.get("generation"), round(ms, 2)))
gc.callbacks.append(_gc_cb)
clears = ups = 0
next_dash = 0
dash_ok = dash_refused = 0
shatters = frosts = 0
doom_seen = arcs_seen = jumps_seen = 0
last_shatter_count = 0
evo_lost = 0
reopen = reselect = 0
last_report = 0
run_snaps = []

for f in range(frames):
    CUR[0] = f
    t_sim = f * DT
    if t_sim >= state["next_aim"]:
        state["next_aim"] = t_sim + 0.6
        keys = random.sample([pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d], random.randint(0, 2))
        state["keys"].s = set(keys)
        state["aim"] = (random.randint(0, 1279), random.randint(0, 719))
        state["track"] = random.random() < 0.8  # 80% интервалов игрок ведёт прицел за ближайшим врагом
    if state["track"]:
        live = [m for m in g.monsters if not m.dead]
        if live:
            near = min(live, key=lambda m: (m.x - g.player.x) ** 2 + (m.y - g.player.y) ** 2)
            state["aim"] = (int(near.x - g.cam_x), int(near.y - g.cam_y))
    try:
        if g.state == M.STATE_UPGRADE:
            ups += 1
            g._select_upgrade(0)
        if g.state in (M.STATE_LEVEL_CLEAR, M.STATE_VICTORY, M.STATE_GAME_OVER):
            clears += 1
            run_snaps.append(dict(g.telemetry.to_dict(), _score=g.player.score, _kills=g.player.kills, _level=g.player.level))  # телеметрия + счёт завершённого забега
            RUN_STARTS.append(f)
            g.start_new_run(level_idx=LEVEL_IDX, diff_idx=0)
            prepare()
        for w in WEAPONS_SOAK:
            if w not in g.player.owned_weapons:
                g.player.owned_weapons.append(w)  # на подборе — слот; здесь только харнесс
                reopen += 1
            if g.player.evolved.get(w) != EVOS[w]:
                evo_lost += 1
                g.player.evolve(EVOS[w])
        if f % 60 == 0:
            for w in WEAPONS_SOAK:
                g.player.ammo[w] = max(g.player.ammo.get(w, 0), 200)
        if f % 180 == 0:  # смена оружия каждые 3 с — обе эволюции в бою
            g.player.switch_weapon_slot(2 if (f // 180) % 2 == 0 else 3)  # слоты инвентаря 1–4
        if f >= next_dash:  # рывок по расписанию: 1.5 с
            next_dash = f + 90
            k = state["keys"].s
            dx = (1 if pygame.K_d in k else 0) - (1 if pygame.K_a in k else 0)
            dy = (1 if pygame.K_s in k else 0) - (1 if pygame.K_w in k else 0)
            g.player.dash_charges = max(1, g.player.dash_charges)
            if g.player.start_dash(float(dx), float(dy)):
                dash_ok += 1
            else:
                dash_refused += 1
        t0 = time.perf_counter()
        before_shell = len(g.puddles)
        before_frost = len(g.evo_arcs)
        g.update(DT)
        t1 = time.perf_counter()
        after_shell = len(g.puddles)
        after_frost = len(g.evo_arcs)
        doom_seen = max(doom_seen, sum(1 for p in g.puddles if p["owner"] in ("doom", "doom_jump")))
        arcs_seen += max(0, after_frost - before_frost)
        jumps_seen += sum(1 for p in g.puddles if p["owner"] == "doom_jump") if after_shell else 0
        _pe = f in PROF_FR
        if _pe:
            PROF.enable()
        g.draw()
        if _pe:
            PROF.disable()
        t2 = time.perf_counter()
        upd.append((t1 - t0) * 1000)
        if (t2 - t0) * 1000 > 6.0:
            SPIKES.append((f, round((t2 - t0) * 1000, 2), round((t1 - t0) * 1000, 2), round((t2 - t1) * 1000, 2), len(g.monsters), g.level_idx, g.state, len(g.puddles)))
        drw.append((t2 - t1) * 1000)
    except Exception as e:  # noqa: BLE001
        errors.append((f, repr(e), traceback.format_exc().splitlines()[-3:]))
        if len(errors) > 20:
            break
    if f - last_report >= 300 and f:
        last_report = f
        n = len(upd[-3000:])
        print(
            f"t={f * DT:.0f}s upd={sum(upd[-3000:]) / n:.2f} drw={sum(drw[-3000:]) / n:.2f} "
            f"mons={len(g.monsters)} beams={len(g.evo_beams)} mines={len(g.evo_mines)} "
            f"evo={g.player.evolved} state={g.state}",
            flush=True,
        )

tot = [a + b for a, b in zip(upd, drw)]

print("HUE", HS_STATS, "cache size", len(_MON._HUE_CACHE))
print("SPIKES(f,total,upd,drw,mons,level,state,puddles):", SPIKES[:60])
print("GC>0.5ms (кадр,поколение,мс):", GC_LOG[:60])
print("RUN_STARTS:", RUN_STARTS)
print(f"кадров {len(upd)}; средний кадр {statistics.mean(tot):.2f} мс; p99 {sorted(tot)[int(len(tot) * 0.99)]:.2f} мс; max {max(tot):.2f} мс")
print(f"ошибок {len(errors)}; клики-сбросы {clears}; выборов улучшений {ups}")
print(f"рывков принято {dash_ok}, отказано {dash_refused}")
print(f"горящих участков одновременно max {doom_seen}; дуги разряда (новые) {arcs_seen}; прыжковые участки на кадрах {jumps_seen}")
print(f"эволюция потеряна {evo_lost} раз, оружие переоткрыто {reopen}, переключено обратно {reselect}")
for e in errors[:5]:
    print("ERR", e)

# --- итоги забега из этого прогона (шаг 27 C): реальная телеметрия -> results_run -> экран итогов ---
import leaderboard  # noqa: E402
g._last_hit = ("zombie", "contact")
real_qualifies = leaderboard.qualifies
leaderboard.qualifies = lambda *a, **k: False
g._commit_record = lambda name: None
try:
    g._finish_run(False, LEVEL_IDX + 1)
finally:
    leaderboard.qualifies = real_qualifies
run = dict(g.results_run, _score=g.player.score, _kills=g.player.kills, _level=g.player.level)
allr = run_snaps + [run]
tot_dmg = {k: round(sum(r["damage"].get(k, 0.0) for r in allr), 1) for k in ("weapon", "evolution", "consumable", "other")}
tot_kills = sum(sum(r["kills"].values()) for r in allr)
print("ПРОГОН: забегов", len(allr), "суммарно убийств", tot_kills, "урон по группам", tot_dmg)
print("ПРОГОН: время ношения", {w: round(sum(r["carry_time"].get(w, 0.0) for r in allr), 1) for w in WEAPONS_SOAK},
      "стрельбы", {w: round(sum(r["fire_time"].get(w, 0.0) for r in allr), 1) for w in WEAPONS_SOAK})
print("ИТОГИ run_time", run["run_time"], "kills", sum(run["kills"].values()), "dmg", run["damage"])
print("носил", run["carry_time"], "стрелял", run["fire_time"], "death", run["death"])
print("dup", run["duplicates"], run["dup_ammo"], run["dup_coins"], "replace", run["weapon_replacements"], "pick", run["weapon_pickups"])
# снимок — самый длинный забег прогона; прогон закрыт харнессом, поэтому «смерть» условная (зомби, контакт)
longest = max(allr, key=lambda r: r["run_time"])
snap = dict(longest, death={"killer": "zombie", "source": "контакт", "weapon": run["death"]["weapon"],
                            "level": LEVEL_IDX + 1, "time": longest["run_time"]})
print("СНИМОК: самый длинный забег", longest["run_time"], "с, убийств", sum(longest["kills"].values()))
g.player.score = longest["_score"]
g.player.kills = longest["_kills"]
g.player.level = longest["_level"]
g.screen.fill((0, 0, 0))
g.hud.draw_game_over(g.screen, g.player, LEVEL_IDX + 1, False, (0, 0), getattr(g, "entries", None), snap)
pygame.image.save(g.screen, "/home/user/s25/results_soak27.png")
print("снимок итогов: /home/user/s25/results_soak27.png")
