"""
Баланс эволюций (шаг 24 D): TTK базового билда и билда с эволюцией в одинаковых сценариях.

Билд: оружие + предмет на ранге 2 (базовый) и тот же билд + эволюция. Сценарии детерминированы:
монстры стоят на месте (кроме явно «на ходу»), волны и выбор улучшений отключены, игрок стреляет
по ближайшему врагу. Среднее по нескольким сидам (крит — случайный).

Запуск: python tests/evo_balance.py [out.json]   (печатает таблицу; JSON — для отчёта)
Цели (стартовые числа): группа +25–70% DPS в «своём» сценарии; одиночная +0–30%;
босс: TTK не быстрее чем на 30% против базового билда.
"""
import json
import math
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import main as M  # noqa: E402
from monsters import BOSS_PROFILES, Monster  # noqa: E402

DT = 1.0 / 60.0
PX, PY = 700.0, 500.0
SEEDS = (101, 102, 103, 104, 105, 106, 107, 108)
MAX_T = 90.0
PRESSED: set = set()


class _Keys:
    def __getitem__(self, k):
        return k in PRESSED


pygame.key.get_pressed = lambda: _Keys()  # Game.update читает клавиши здесь


def _game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.player.x, g.player.y = PX, PY
    return g


def _pinned(m: Monster) -> Monster:
    m.speed = 0.0
    m.home = (m.x, m.y)
    return m


def _ring(n: int, r0: float, r1: float, spread: float, mtype: str = "zombie"):
    out = []
    for i in range(n):
        a = -spread + 2.0 * spread * (i / max(1, n - 1))
        d = r0 + (r1 - r0) * ((i * 37) % n) / max(1, n - 1)
        out.append(_pinned(Monster(mtype, PX + d * math.cos(a), PY + d * math.sin(a), elite=False)))
    return out


def _close_ring(n: int, r: float, mtype: str = "zombie"):
    """Кольцо у игрока. Угол случайный (по сиду): спицы импульса не должны совпадать с врагами по сетке."""
    out = []
    turn = random.uniform(0.0, 2.0 * math.pi)
    for i in range(n):
        a = turn + 2.0 * math.pi * i / n
        out.append(_pinned(Monster(mtype, PX + r * math.cos(a), PY + r * math.sin(a), elite=False)))
    return out


def _blob(cx_dist: float, step: float = 30.0, mtype: str = "zombie"):
    """Плотная группа 3×3 с шагом step: убитый враг оставляет соседей в радиусе осколков."""
    out = []
    for i in range(3):
        for j in range(3):
            out.append(_pinned(Monster(mtype, PX + cx_dist + (i - 1) * step, PY + (j - 1) * step, elite=False)))
    return out


def _single(dist: float, mtype: str = "tank"):
    return [_pinned(Monster(mtype, PX + dist, PY, elite=False))]


def _boss(dist: float):
    return [_pinned(Monster("boss", PX + dist, PY, boss_profile=BOSS_PROFILES[1]))]


# Сценарии: имя -> (фабрика монстров, двигается ли игрок, рывки по расписанию)
# Рывок (шаг 25): раз в 1.5 с, к ближайшему врагу — так же, как в soak; позиция игрока не сбрасывается.
SCENARIOS = {
    "group_static": (lambda: _ring(6, 200.0, 280.0, 0.45), False, False),
    "group_dash": (lambda: _ring(6, 200.0, 280.0, 0.45, mtype="tank"), False, True),
    "blob": (lambda: _blob(110.0), False, False),
    "ring_close": (lambda: _close_ring(6, 95.0), False, False),
    # длинный бой у периметра (шаг 25): танки 185 HP вместо зомби — импульсы успевают сработать несколько раз
    "ring_tank": (lambda: _close_ring(6, 95.0, mtype="tank"), False, False),
    # босс у периметра: по общему правилу боссам 50% урона импульса
    "boss_close": (lambda: _boss(95.0), False, False),
    "group_moving": (lambda: _ring(6, 250.0, 330.0, 0.45), True, False),
    "single": (lambda: _single(250.0), False, False),
    "single_moving": (lambda: _single(250.0), True, False),
    "boss": (lambda: _boss(250.0), False, False),
    "boss_moving": (lambda: _boss(250.0), True, False),
}

DASH_PERIOD = 1.5  # с между рывками (как в soak)

# Билды: оружие, предмет и ранг, эволюция (или None)
BUILDS = {
    "pistol": ("pistol", "crit", 2, "last_word"),
    "shotgun": ("shotgun", "berserk", 2, "meat_grinder"),
    "smg": ("smg", "move_speed", 2, "wildfire"),
    "minigun": ("minigun", "armor", 2, "bastion"),
    "grenade": ("grenade", "magnet", 2, "gravedigger"),
    "laser": ("laser", "accuracy", 2, "guillotine"),
    "cryo": ("cryo", "luck", 2, "absolute_zero"),
    # третья волна (шаг 26 B)
    "missile": ("missile", "explosion", 2, "doom"),
    "plasma": ("plasma", "pierce", 2, "corona"),
    "acid": ("acid", "fire_rate", 2, "black_mold"),
}

# Какой сценарий «свой» для эволюции (по спецификации), остальные — для контроля
OWN = {
    "pistol": "group_static", "shotgun": "blob", "smg": "group_moving",
    "minigun": "ring_close", "grenade": "group_static", "laser": "blob", "cryo": "group_dash",
    "missile": "group_static", "plasma": "group_static", "acid": "blob",
}
# Сценарии, которые прогоняются для каждого билда (свой + контроль)
RUN_SCENARIOS = {
    "pistol": ("group_static", "single", "boss"),
    "shotgun": ("blob", "single", "boss", "ring_close"),
    "smg": ("group_moving", "single_moving", "boss_moving"),
    "minigun": ("ring_close", "ring_tank", "single", "boss", "boss_close"),
    "grenade": ("group_static", "single", "boss"),
    "laser": ("blob", "single", "boss"),
    "cryo": ("group_dash", "group_static", "single", "boss"),
    "missile": ("group_static", "single", "boss"),
    "plasma": ("group_static", "single", "boss"),
    "acid": ("blob", "group_static", "single", "boss"),
}


def simulate(build: str, scenario: str, evo: bool, seed: int) -> float:
    """Время (с) до гибели всех монстров сценария. MAX_T — не погибли."""
    wid, item, rank, evo_uid = BUILDS[build]
    factory, moving, dashing = SCENARIOS[scenario]
    random.seed(seed)
    g = _game()
    if wid not in g.player.owned_weapons:
        g.player.owned_weapons.append(wid)
    g.player.upgrades.levels[item] = rank
    g.player.ammo[wid] = 99999
    g.player.current_weapon = wid
    if evo:
        g.player.evolve(evo_uid)
    mons = factory()
    t = 0.0
    k = 0
    next_dash = 0.0
    while t < MAX_T:
        # генератор по кадру: расхождение одной ветки (эффект добавляет вызовы random) не сдвигает весь прогон
        random.seed(seed * 100003 + k)
        k += 1
        alive = [m for m in mons if not m.dead]
        if not alive:
            break
        # игрок: стоит или ходит туда-сюда (каждые 0.5 с) — для «на ходу»
        PRESSED.clear()
        if moving:
            PRESSED.add(pygame.K_d if int(t / 0.5) % 2 == 0 else pygame.K_a)
            g.player.x, g.player.y = g.player.x, g.player.y
        elif dashing:
            if t >= next_dash and alive:
                nearest = min(alive, key=lambda m: math.hypot(m.x - g.player.x, m.y - g.player.y))
                g.player.dash_charges = max(1, g.player.dash_charges)
                g.player.start_dash(nearest.x - g.player.x, nearest.y - g.player.y)
                next_dash = t + DASH_PERIOD
        else:
            g.player.x, g.player.y = PX, PY
            g.player.kvx = g.player.kvy = 0.0
        for m in mons:
            m.x, m.y = m.home
            m.kvx = m.kvy = 0.0
        g.monsters = alive
        near = min(alive, key=lambda m: math.hypot(m.x - g.player.x, m.y - g.player.y))
        g.player.aim_angle = math.atan2(near.y - g.player.y, near.x - g.player.x)
        bullets, _, _ = g.player.try_shoot()
        g.player_bullets.extend(bullets)
        g.state = M.STATE_PLAYING
        g.hitstop_frames = 0
        g.player.pending_level_ups = 0
        g.update(DT)
        g.upgrade_choices = []
        t += DT
    return t if not [m for m in mons if not m.dead] else MAX_T


def run() -> dict:
    res = {}
    for build, own in OWN.items():
        for scen in RUN_SCENARIOS[build]:
            base = [simulate(build, scen, False, s) for s in SEEDS]
            evo = [simulate(build, scen, True, s) for s in SEEDS]
            tb = sum(base) / len(base)
            te = sum(evo) / len(evo)
            res[f"{build}/{scen}"] = {
                "ttk_base": round(tb, 3),
                "ttk_evo": round(te, 3),
                "dps_gain_pct": round((tb / te - 1.0) * 100.0, 1),
                "ttk_faster_pct": round((1.0 - te / tb) * 100.0, 1),
            }
    return res


if __name__ == "__main__":
    os.chdir(tempfile.mkdtemp())
    pygame.init()
    data = run()
    print(f"{'сценарий':24s}{'TTK база':>10s}{'TTK эвол.':>11s}{'прирост DPS':>13s}{'быстрее на':>12s}")
    for k, v in data.items():  # строки: билд/сценарий
        print(f"{k:24s}{v['ttk_base']:>10.2f}{v['ttk_evo']:>11.2f}{v['dps_gain_pct']:>12.1f}%{v['ttk_faster_pct']:>11.1f}%")
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1, sort_keys=True)
