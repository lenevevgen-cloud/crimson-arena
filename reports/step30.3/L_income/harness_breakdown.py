"""L (п.22): фактические монеты за уровень — реальный игровой цикл (Game.update), фиксированный сид.

Запуск: python harness_income.py <корень_дерева> <вывод.json> <diff_idx> <tree: empty|max> <уровни: 1 2 ...>
Бот (только для харнесса): огонь зажат при живых монстрах, прицел — на ближайшего; идёт к ближайшей монете
(в радиусе 350 px), иначе держит дистанцию 200–320 px до ближайшего монстра и не прижимается к краям арены; HP героя не ограничен (смерть не мешает измерению); выбор улучшения — первая карточка.
Уровень = отдельный забег (свежий герой, 0 монет): покупок в магазине нет, поэтому сумма по уровням — доход без трат.
Измеряется player.coins на момент засчитанного уровня (включая монеты с пола, подобранные при зачистке,
и конвертацию дубликатов оружия). Монеты: _coin_value = база × coin_mult дерева × reward_mult сложности × класс.
"""
import json, os, random, sys, tempfile
ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
DIFF, TREE = int(sys.argv[3]), sys.argv[4]
LEVELS_TO_RUN = [int(x) for x in sys.argv[5:]]
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, ROOT); os.chdir(tempfile.mkdtemp())
import pygame  # noqa: E402
pygame.init(); pygame.display.set_mode((1280, 720))
import main as M  # noqa: E402
import monsters as MON  # noqa: E402
SUMMONED = set()  # V3: id() призванных миньонов босса (отметка обёрткой; игра не меняется)
KEEP_SUMMONED = []  # удерживаем ссылки, чтобы id() не переиспользовался
_orig_spawn_minion = M.Game._spawn_minion
def _tagged_spawn_minion(self, mtype, x, y):
    before = len(self.monsters)
    _orig_spawn_minion(self, mtype, x, y)
    for mm in self.monsters[before:]:
        SUMMONED.add(id(mm))
        KEEP_SUMMONED.append(mm)
M.Game._spawn_minion = _tagged_spawn_minion
import display as D  # noqa: E402
import skilltree  # noqa: E402


class Keys:
    def __init__(self, on):
        self.on = on

    def __getitem__(self, k):
        return k in self.on


state = {"fire": False, "aim": (0, 0), "keys": set()}
pygame.mouse.get_pressed = lambda *a, **k: (state["fire"], False, False)
pygame.key.get_pressed = lambda: Keys(state["keys"])
D.mouse_pos = lambda: state["aim"]
MAX_FRAMES = 60 * 900          # потолок: 900 с игрового времени на уровень

results = []
BY_TYPE = {}
SUMMONED_CNT = [0]
for lvl in LEVELS_TO_RUN:
    random.seed(int(os.environ.get("SEED_BASE", "1000")) + lvl)     # фиксированный сид уровня (SEED_BASE — для повторов)
    g = M.Game()
    g.start_new_run(level_idx=lvl - 1, diff_idx=DIFF)
    if TREE == "max":
        for n in skilltree.SKILL_NODES:
            g.save.skill_tree[n.uid] = n.max_rank
        g.tree_bonuses = skilltree.compute_bonuses(g.save)
    p = g.player
    seen_ids, keep, elites, monsters_total, frames, cleared = set(), [], 0, 0, 0, False
    last_alive, last_change = -1, 0
    while frames < MAX_FRAMES:
        p.hp = 1e9
        p.max_hp = 1e9
        if g.state == M.STATE_UPGRADE:
            g._select_upgrade(0)
            continue
        if g.state in (M.STATE_LEVEL_CLEAR, M.STATE_NAME_ENTRY):   # NAME_ENTRY — победа на последнем уровне
            cleared = True
            break
        if g.state != M.STATE_PLAYING:
            print("неожиданное состояние", g.state, file=sys.stderr)
            break
        for m in g.monsters:
            if id(m) not in seen_ids:
                seen_ids.add(id(m))
                keep.append(m)         # держим ссылку: id() не переиспользуется после удаления
                monsters_total += 1
                elites += 1 if m.elite else 0
                BY_TYPE[m.spec.mtype] = BY_TYPE.get(m.spec.mtype, 0) + 1
                if id(m) in SUMMONED:
                    SUMMONED_CNT[0] += 1
        alive = [m for m in g.monsters if not m.dead]
        state["fire"] = bool(alive)
        if alive:
            t = min(alive, key=lambda m: (m.x - p.x) ** 2 + (m.y - p.y) ** 2)
            state["aim"] = (int(t.x - g.cam_x), int(t.y - g.cam_y))
        keys = set()
        aw, ah = g.level_rt.level_def.arena_w, g.level_rt.level_def.arena_h
        vx = vy = 0.0
        coins = [pk for pk in g.pickups if pk.kind == "coin"]
        cnear = min(coins, key=lambda pk: (pk.x - p.x) ** 2 + (pk.y - p.y) ** 2) if coins else None
        if cnear is not None and (cnear.x - p.x) ** 2 + (cnear.y - p.y) ** 2 <= 350.0 ** 2:
            vx, vy = cnear.x - p.x, cnear.y - p.y          # монета важнее: идём подбирать
        elif alive:
            dx, dy = p.x - t.x, p.y - t.y
            d = (dx * dx + dy * dy) ** 0.5 or 1.0
            if len(alive) != last_alive:
                last_alive, last_change = len(alive), frames
            if frames - last_change > 300:                 # застой 5 с: цель за укрытием — подойти и обойти сбоку
                side = 1.0 if (frames // 120) % 2 == 0 else -1.0
                vx, vy = 100.0 * (-dx / d + side * (-dy / d) * 0.6), 100.0 * (-dy / d + side * (dx / d) * 0.6)
                if d < 150.0:
                    last_change = frames                   # подошли — дальше по обычным правилам
            elif d < 200.0:                                # слишком близко — отойти
                vx, vy = 100.0 * dx / d, 100.0 * dy / d
            elif d > 320.0:                                # далеко — подойти
                vx, vy = -100.0 * dx / d, -100.0 * dy / d
        # не прижиматься к краям арены (пули за границей гаснут)
        if p.x < 160: vx += 300.0   # краевой вклад — выше порога движения
        if p.x > aw - 160: vx -= 300.0
        if p.y < 160: vy += 300.0
        if p.y > ah - 160: vy -= 300.0
        if vx > 6: keys.add(pygame.K_d)
        if vx < -6: keys.add(pygame.K_a)
        if vy > 6: keys.add(pygame.K_s)
        if vy < -6: keys.add(pygame.K_w)
        state["keys"] = keys
        if os.environ.get("L_DEBUG") and frames % 600 == 0:
            print("dbg t=%.0f alive=%d pos=(%.0f,%.0f) wave=%d/%d coins=%d keys=%s mons=%s" % (
                frames / 60.0, len(alive), p.x, p.y, g.level_rt.wave_idx + 1, g.level_rt.total_waves, p.coins, sorted(keys),
                [(m.spec.mtype, round(m.x), round(m.y), round(m.hp)) for m in alive[:4]]), file=sys.stderr)
        g.update(1.0 / 60.0)
        frames += 1
    rec = {"level": lvl, "diff": DIFF, "tree": TREE, "seed": int(os.environ.get("SEED_BASE", "1000")) + lvl, "cleared": cleared, "coins": int(p.coins),
           "dup_coins": int(g.telemetry.dup_coins), "seconds": round(frames / 60.0, 1),
           "monsters": monsters_total, "elites": elites, "reward_mult": g._diff().reward_mult,
           "coin_mult_tree": round(g.tree_bonuses["coin_mult"], 3), "by_type": dict(sorted(BY_TYPE.items())), "summoned": SUMMONED_CNT[0]}
    results.append(rec)
    print(json.dumps(rec, ensure_ascii=False), flush=True)
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=1)
print("saved", OUT)
