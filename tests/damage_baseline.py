"""
Эталон боя для рефакторинга урона (шаг 24, B): TTK всех монстров и боссов, урон по игроку
и урон от каждого источника (пули, взрыв, лужи, контакт, снаряды врагов, цепная молния, дрон,
орбитальный удар, вампиризм, кровь, берсерк). Всё детерминировано: фиксированные сиды на
каждый сценарий и шаг 1/60 с.

collect() возвращает словарь «сценарий → метрики». tests/test_damage_regression.py сравнивает
его с tests/golden/damage_baseline.json, который снят ДО правки единой точки урона.
Запуск как скрипт: python tests/damage_baseline.py > out.json  (печатает эталон).
"""
import dataclasses
import json
import math
import os
import random
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

import boss_schedule  # noqa: E402
import main as M  # noqa: E402
import juice as _juice  # noqa: E402
import levels as _levels  # noqa: E402
from monsters import BOSS_PROFILES, MONSTER_SPECS, Monster  # noqa: E402
from weapons import WEAPONS, make_bullet  # noqa: E402

DT = 1.0 / 60.0
PX, PY = 700.0, 500.0   # игрок стоит здесь во всех сценариях
SEED = 20260701
REGULAR = ("zombie", "sprinter", "tank", "spitter", "bomber", "shield", "toxic", "buffer")


def _game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0  # старт забега даёт 0.6 с неуязвимости: сбрасываем, дальше работают обычные i-frames
    g.level_rt.obstacles = []
    g.puddles = []
    g.monsters = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.player.x, g.player.y = PX, PY
    g.player.kvx = g.player.kvy = 0.0
    return g


def _step(g: "M.Game", n: int, keep=None) -> None:
    for _ in range(n):
        g.player.x, g.player.y = PX, PY
        g.player.kvx = g.player.kvy = 0.0
        if keep is not None:
            g.monsters = [m for m in keep if not m.dead]
        g.update(DT)


def _shoot(g: "M.Game", tx: float, ty: float, wid: str = "pistol") -> None:
    spec = WEAPONS[wid]
    ang = math.atan2(ty - PY, tx - PX)
    g.player_bullets.append(make_bullet(spec, PX + math.cos(ang) * 24, PY + math.sin(ang) * 24,
                                        ang, spec.damage, spec.bullet_speed))


def _ttk(mtype: str, profile=None) -> dict:
    random.seed(SEED)
    g = _game()
    m = Monster(mtype, PX + 320.0, PY, hp_scale=1.0, speed_scale=1.0, elite=False,
                boss_profile=profile)
    g.monsters = [m]
    shots = 0
    frames = 0
    for f in range(7200):
        if f % 6 == 0 and not m.dead:
            _shoot(g, m.x, m.y)
            shots += 1
        _step(g, 1, [m])
        frames = f + 1
        if m.dead:
            break
    return {"ttk_frames": frames, "shots": shots, "dead": bool(m.dead),
            "player_hp_lost": round(1e9 - g.player.hp, 6)}


def _ttk_scheduled(diff_idx: int, level_num: int) -> dict:
    """Ход 26: босс уровня на сложности по расписанию — путь игры (уровень с diff_idx, _apply_difficulty)."""
    random.seed(SEED)
    g = M.Game()
    g.start_new_run(level_idx=level_num - 1, diff_idx=diff_idx)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.puddles = []
    g.enemy_bullets = []
    g.player_bullets = []
    g.player.x, g.player.y = PX, PY
    g.player.kvx = g.player.kvy = 0.0
    m = Monster("boss", PX + 320.0, PY, hp_scale=1.0, speed_scale=1.0, elite=False,
                boss_profile=g.level_rt.boss_profile)
    g._apply_difficulty(m)
    g.monsters = [m]
    shots = 0
    frames = 0
    for f in range(7200):
        if f % 6 == 0 and not m.dead:
            _shoot(g, m.x, m.y)
            shots += 1
        _step(g, 1, [m])
        frames = f + 1
        if m.dead:
            break
    return {"ttk_frames": frames, "shots": shots, "dead": bool(m.dead),
            "player_hp_lost": round(1e9 - g.player.hp, 6), "max_hp": round(m.max_hp, 3)}


def _explosion() -> dict:
    random.seed(SEED + 1)
    g = _game()
    zs = [Monster("zombie", 900.0 + dx, 500.0 + dy, elite=False) for dx, dy in ((0, 0), (5, 5), (-5, -5), (40, 0))]
    g.monsters = list(zs)
    g._handle_explosion(900.0, 500.0, WEAPONS["grenade"].explosion_radius, WEAPONS["grenade"].damage, False, True)
    return {"hp": [round(z.hp, 6) for z in zs], "dead": [bool(z.dead) for z in zs]}


def _acid_puddle() -> dict:
    random.seed(SEED + 2)
    g = _game()
    tanks = [Monster("tank", 900.0, 500.0, elite=False), Monster("spitter", 930.0, 500.0, elite=False)]
    g._spawn_acid_puddle(900.0, 500.0, "acid")
    trace = []
    for f in range(300):
        _step(g, 1, tanks)
        if f % 60 == 59:
            trace.append([round(t.hp, 6) for t in tanks])
    return {"trace": trace}


def _contact(mtype: str) -> dict:
    random.seed(SEED + 3)
    g = _game()
    m = Monster(mtype, PX + 30.0, PY, elite=False)
    m.speed = 0.0
    g.monsters = [m]
    _step(g, 120, [m])
    return {"player_hp_lost": round(1e9 - g.player.hp, 6), "monster_hp": round(m.hp, 6)}


def _enemy_bullets(mtype: str, dist: float) -> dict:
    random.seed(SEED + 4)
    g = _game()
    m = Monster(mtype, PX + dist, PY, elite=False)
    m.speed = 0.0
    g.monsters = [m]
    _step(g, 900, [m])
    return {"player_hp_lost": round(1e9 - g.player.hp, 6)}


def _bomber_blast() -> dict:
    random.seed(SEED + 5)
    g = _game()
    b = Monster("bomber", PX + 20.0, PY, elite=False)
    b.fuse_armed = True
    b.fuse_timer = 0.05
    b.speed = 0.0
    g.monsters = [b]
    _step(g, 60, [b])
    return {"player_hp_lost": round(1e9 - g.player.hp, 6), "dead": bool(b.dead)}


def _chain_lightning() -> dict:
    random.seed(SEED + 6)
    g = _game()
    g.player.shop_ranks["chain_lightning"] = 2
    zs = [Monster("zombie", 900.0 + i * 25.0, 500.0, elite=False) for i in range(4)]
    for z in zs:
        z.speed = 0.0
    g.monsters = list(zs)
    _shoot(g, zs[0].x, zs[0].y)
    _step(g, 60, zs)
    return {"hp": [round(z.hp, 6) for z in zs]}


def _drone() -> dict:
    random.seed(SEED + 7)
    g = _game()
    g.player.shop_ranks["combat_drone"] = 2
    ms = [Monster("sprinter", PX + 200.0, PY + 60.0 * i, elite=False) for i in range(3)]
    for m in ms:
        m.speed = 0.0
    g.monsters = list(ms)
    _step(g, 600, ms)
    return {"hp": [round(m.hp, 6) for m in ms], "dead": [bool(m.dead) for m in ms]}


def _kill_row(mtype: str, n: int, prep=None) -> dict:
    random.seed(SEED + 8)
    g = _game()
    if prep is not None:
        prep(g)
    hp_trace = []
    for _ in range(n):
        m = Monster(mtype, PX + 120.0, PY, elite=False)
        m.speed = 0.0
        g.monsters = [m]
        for _f in range(600):
            if not m.dead and _f % 6 == 0:
                _shoot(g, m.x, m.y)
            _step(g, 1, [m])
            if m.dead:
                break
        hp_trace.append(round(g.player.hp, 6))
    return {"player_hp_trace": hp_trace, "kills": g.player.kills}


def _vampirism() -> dict:
    def prep(g):
        g.player.upgrades.levels["vampirism"] = 3
        g.player.hp = 60.0
    return _kill_row("zombie", 25, prep)


def _blood_harvest() -> dict:
    def prep(g):
        g.player.shop_ranks["blood_harvest"] = 2
        g.player.hp = 60.0
    return _kill_row("zombie", 10, prep)


def _berserker() -> dict:
    def prep(g):
        g.player.char_class = "berserker"
        g.player.hp = 60.0
    return _kill_row("zombie", 10, prep)


def _orbital() -> dict:
    random.seed(SEED + 9)
    g = _game()
    g.player.shop_ranks["orbital_strike"] = 1
    g.cam_x = g.cam_y = 0.0
    zs = [Monster("tank", 900.0, 500.0, elite=False), Monster("zombie", 905.0, 470.0, elite=False),
          Monster("sprinter", 1000.0, 500.0, elite=False)]
    for z in zs:
        z.speed = 0.0
    g.monsters = list(zs)
    orig_pos = pygame.mouse.get_pos
    pygame.mouse.get_pos = lambda: (900, 500)
    try:
        g._cast_orbital()
    finally:
        pygame.mouse.get_pos = orig_pos
    return {"hp": [round(z.hp, 6) for z in zs], "dead": [bool(z.dead) for z in zs]}


LAB_SCENE_SEED_BASELINE = 35  # ход 35: сид случайной сцены уровня 6 в эталоне


def collect() -> dict:
    """Эталон сценариев. Visual juice выключен на время сбора (hitstop off, time_scale = 1.0 в харнессе и эталоне,
    шаг 29 A) и возвращается после него: раньше флаг ставился при импорте и утекал в другие тесты процесса."""
    old = _juice.VISUAL_JUICE
    _juice.VISUAL_JUICE = False
    _levels.LAB_SCENE_SEED = LAB_SCENE_SEED_BASELINE  # ход 35: сцена лаборатории фиксирована для эталона
    saved_l1 = _levels.LEVELS[0]
    # ход 38: эталон снят на прежней геометрии L1 (арена 1400×1000, ящики, без маски). Кладбище перенесено на
    # арену 1280×720 с маской — эталон боя измеряет урон, а не карту, поэтому геометрия закреплена здесь.
    _levels.LEVELS[0] = dataclasses.replace(
        saved_l1, arena_w=1400, arena_h=1000, arena_pack="", spawn_inside_mask=False,
        obstacles=[_levels.ObstacleDef(360, 280, "crate"), _levels.ObstacleDef(990, 280, "crate"),
                   _levels.ObstacleDef(360, 680, "crate"), _levels.ObstacleDef(990, 680, "crate")],
    )
    try:
        return _collect_scenarios()
    finally:
        _juice.VISUAL_JUICE = old
        _levels.LEVELS[0] = saved_l1


def _collect_scenarios() -> dict:
    out = {}
    for mtype in REGULAR:
        out[f"ttk.{mtype}"] = _ttk(mtype)
    for lvl in (1, 6, 7, 8, 9, 10):  # ход 26: L2–L5 — роли расписания, ключи ttk.boss2…5 сняты; L1 — резерв
        out[f"ttk.boss{lvl}"] = _ttk("boss", BOSS_PROFILES[lvl])
    for d in (0, 1, 2):  # ход 26: боссы по расписанию сложности (21 сценарий)
        for n in boss_schedule.boss_levels(d):
            out[f"ttk.d{d}.boss{n}"] = _ttk_scheduled(d, n)
    out["explosion"] = _explosion()
    out["acid_puddle"] = _acid_puddle()
    for mtype in REGULAR:
        out[f"contact.{mtype}"] = _contact(mtype)
    out["enemy_bullets.spitter"] = _enemy_bullets("spitter", 300.0)
    out["enemy_bullets.toxic"] = _enemy_bullets("toxic", 340.0)
    out["bomber_blast"] = _bomber_blast()
    out["chain_lightning"] = _chain_lightning()
    out["drone"] = _drone()
    out["vampirism"] = _vampirism()
    out["blood_harvest"] = _blood_harvest()
    out["berserker"] = _berserker()
    out["orbital"] = _orbital()
    return out


if __name__ == "__main__":
    os.chdir(tempfile.mkdtemp())
    pygame.init()
    data = json.dumps(collect(), ensure_ascii=False, indent=1, sort_keys=True)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as fh:
            fh.write(data + "\n")
    else:
        print(data)
