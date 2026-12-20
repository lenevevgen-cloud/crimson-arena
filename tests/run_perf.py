# run_perf — долгий soak (по умолчанию 300 с, уровень 6), вынесенный из общего прогона (шаг 29б).
# Не входит в tests/run_all.py (тот берёт только test_*.py). Запускать в финалах шагов:
#     python tests/run_perf.py [секунды]        # по умолчанию 300
# Код выхода: 1, если в кадрах были исключения; время кадра печатается для сверки с базой.
# Снимок итогов пишется в CRIMSON_PERF_OUT (по умолчанию — временная папка), в репозиторий ничего не кладётся.
# Исходный харнесс: шаг 27 (soak27.py в s25), перенесён в репозиторий без изменения логики.
"""Soak (шаг 27, после инвентаря на 4 слота): уровень 6, эволюции «Судный день» (ракетница) и «Коронный разряд» (плазма) — две активации, лимит 2.

Харнесс: инвентарь — пистолет, ракетница (слот 2), плазма (слот 3); патроны; эволюции; после конца забега — итоги с телеметрией.
рывки по расписанию (раз в 1.5 с, к ближайшему врагу), ввод — случайные клавиши и прицел.
Цель: 0 ошибок, кадры в бюджете, эволюция держится весь прогон, хрупкость и разрушения происходят.
Usage: python soak25.py [секунды]
"""
import os
import random
import statistics
import sys
import tempfile
import time
import traceback

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
from weapons import WEAPONS  # noqa: E402
import monsters as MON  # noqa: E402 — промахи кэша оттенка в кадрах боя (шаг 30, часть 3)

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
# режим экрана soak (шаг 29б): 0 окно, 1 без рамки, 2 полный экран; по умолчанию — окно, как до шага 29б
PERF_MODE = int(os.environ.get("CRIMSON_PERF_MODE", "0"))
if hasattr(g, "_apply_display_mode"):
    g._apply_display_mode(PERF_MODE)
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
upd, drw, errors, prs = [], [], [], []  # prs — время pygame.display.flip внутри кадра (масштаб SCALED); уже входит в drw
_flip_acc = [0.0]
_flip_orig = pygame.display.flip


def _flip_timed() -> None:
    t = time.perf_counter()
    _flip_orig()
    _flip_acc[0] += (time.perf_counter() - t) * 1000


pygame.display.flip = _flip_timed  # draw() заканчивается _present() → flip; считаем отдельно, без второго вызова
hue_miss = 0  # промахи кэша оттенка в кадрах боя (шаг 30, часть 3)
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
        hue_m0 = MON.HUE_STATS["miss"]
        _flip_acc[0] = 0.0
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
        g.draw()  # заканчивается _present() → flip (как в основном цикле игры)
        t2 = time.perf_counter()
        upd.append((t1 - t0) * 1000)
        drw.append((t2 - t1) * 1000)
        prs.append(_flip_acc[0])
        hue_miss += MON.HUE_STATS["miss"] - hue_m0  # промах кэша в кадре боя (прогрев при загрузке уровня не считается)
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
print(f"режим экрана {PERF_MODE}; кадров {len(upd)}; средний кадр {statistics.mean(tot):.2f} мс; p99 {sorted(tot)[int(len(tot) * 0.99)]:.2f} мс; max {max(tot):.2f} мс")
print(f"в т.ч. flip (вывод кадра, входит в drw): средний {statistics.mean(prs):.2f} мс; p99 {sorted(prs)[int(len(prs) * 0.99)]:.2f} мс; max {max(prs):.2f} мс")
print(f"ошибок {len(errors)}; клики-сбросы {clears}; выборов улучшений {ups}")
print(f"промахов _hue_shifted в кадрах боя: {hue_miss}" + (" — ОК" if hue_miss == 0 else " — ОШИБКА"))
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
SNAP = os.path.join(os.environ.get("CRIMSON_PERF_OUT") or tempfile.gettempdir(), "perf_results_soak.png")
pygame.image.save(g.screen, SNAP)
print("снимок итогов:", SNAP)
# Ворота run_perf: ошибок в кадрах быть не должно. Бюджет кадра (база p99 3,64 мс, допуск +0,3 мс) сверяется в отчёте,
# а не воротами: время зависит от машины.
sys.exit(1 if (errors or hue_miss) else 0)  # промахи кэша оттенка в бою — тоже ошибка (шаг 30, часть 3)
