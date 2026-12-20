"""
Новые монстры (шаг 20, B): Щитоносец, Отравитель, Раздуватель.

1. Щитоносец: урон по стороне удара (спереди ×0.3, в спину ×1.5, сбоку ×1.0);
   щит поворачивается к игроку не быстрее SHIELD_TURN_RATE.
2. Раздуватель: импульс даёт бафф не более чем BUFFER_MAX_TARGETS ближайшим союзникам в радиусе,
   боссу не даёт; повторный импульс обновляет таймер, не складывает; бафф гаснет через BUFFER_BUFF_S.
3. Отравитель: плевок летит до точки, где был игрок, и там ложится кислотная лужа;
   лужа у игрока бьёт по тику, вне лужи урона нет.
4. Волны: новых типов нет до уровня 3, состав и сумма монстров на каждой волне зафиксированы.

Запуск: python tests/test_new_monsters.py
"""
import math
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())  # сохранения и ассеты — во временную папку

import pygame  # noqa: E402

import levels as L  # noqa: E402
import main as M  # noqa: E402
from monsters import (  # noqa: E402
    BUFFER_BUFF_S,
    BUFFER_DMG_MULT,
    BUFFER_MAX_TARGETS,
    BUFFER_PULSE_S,
    BUFFER_SPEED_MULT,
    SHIELD_BACK_MULT,
    SHIELD_FRONT_MULT,
    SHIELD_TURN_RATE,
    TOXIC_PUDDLE_DAMAGE,
    TOXIC_PUDDLE_TICK,
    Monster,
    update_buffers,
)

DT = 1.0 / 60.0
NO_BULLETS: list = []


def _quiet(m: Monster) -> Monster:
    """Монстр без случайного элитного аффикса и без обхода препятствий (для точных замеров)."""
    m.elite = False
    m.affix = None
    return m


def test_shield_damage_by_side() -> None:
    sh = _quiet(Monster("shield", 0.0, 0.0, elite=False))
    sh.face = (1.0, 0.0)  # щит смотрит вправо
    base = 10.0
    for name, kx, ky, want in [
        ("спереди (снаряд летит влево, навстречу щиту)", -1.0, 0.0, SHIELD_FRONT_MULT),
        ("в спину (снаряд летит вправо)", 1.0, 0.0, SHIELD_BACK_MULT),
        ("сбоку (снаряд летит вниз)", 0.0, 1.0, 1.0),
    ]:
        sh.hp = sh.max_hp
        sh.take_damage(base, kx * 50.0, ky * 50.0)
        got = (sh.max_hp - sh.hp) / base
        assert abs(got - want) < 1e-6, f"{name}: множитель {got:.3f}, ожидалось {want}"
    # без направления удар обычный (ауры, контакт)
    sh.hp = sh.max_hp
    sh.take_damage(base)
    assert abs((sh.max_hp - sh.hp) - base) < 1e-6, "без направления урон должен быть обычным"


def test_shield_turn_rate_limited() -> None:
    sh = _quiet(Monster("shield", 600.0, 400.0, elite=False))  # в середине арены: без упора в край
    sh.face = (1.0, 0.0)
    px, py = 600.0, 700.0  # игрок под углом 90° к щиту (вниз)
    sh.update(0.1, px, py, 2000, 2000, [], NO_BULLETS)
    turned = math.atan2(sh.face[1], sh.face[0])
    assert turned <= SHIELD_TURN_RATE * 0.1 + 1e-6, f"поворот за кадр {turned:.3f} рад — больше лимита"
    assert turned > 0.0, "щит должен начать поворот к игроку"
    for _ in range(int(3.0 / DT)):
        sh.update(DT, px, py, 2000, 2000, [], NO_BULLETS)
    assert sh.face[1] > 0.99, "за 3 с щит должен смотреть на игрока"


def test_buffer_targets_nearest_allies() -> None:
    buf = _quiet(Monster("buffer", 0.0, 0.0, elite=False))
    allies = [_quiet(Monster("zombie", d, 0.0, elite=False)) for d in (50.0, 80.0, 120.0, 150.0)]
    far = _quiet(Monster("zombie", 200.0, 0.0, elite=False))  # за радиусом
    boss = Monster("boss", 10.0, 0.0, elite=False)
    monsters = [buf, *allies, far, boss]
    buf.pulse_cd = 0.01
    update_buffers(monsters, 0.02)
    buffed = [a for a in allies if a.buff_t > 0.0]
    assert len(buffed) == BUFFER_MAX_TARGETS, f"под баффом {len(buffed)}, ожидалось {BUFFER_MAX_TARGETS}"
    assert allies[0].buff_t > 0.0 and allies[1].buff_t > 0.0 and allies[2].buff_t > 0.0
    assert allies[3].buff_t == 0.0, "четвёртый по близости не должен получать бафф"
    assert far.buff_t == 0.0, "за радиусом бафф не даётся"
    assert boss.buff_t == 0.0, "боссу бафф не даётся"
    assert buf.buff_t == 0.0, "сам Раздуватель себе не даёт"
    assert allies[0].buff_speed == BUFFER_SPEED_MULT and allies[0].dmg_mult() == BUFFER_DMG_MULT


def test_buff_refreshes_and_expires() -> None:
    buf = _quiet(Monster("buffer", 0.0, 0.0, elite=False))
    ally = _quiet(Monster("zombie", 60.0, 0.0, elite=False))
    monsters = [buf, ally]
    buf.pulse_cd = 0.01
    update_buffers(monsters, 0.02)
    assert ally.buff_t == BUFFER_BUFF_S
    # через 4 с второй импульс обновляет таймер, не складывает множители
    t = 0.0
    while t < 4.0:
        ally.update(DT, 1000.0, 1000.0, 3000, 3000, [], NO_BULLETS)
        t += DT
    ally.x, ally.y = 60.0, 0.0  # союзник «стоит» у Раздувателя (сам монстр здесь не двигаем)
    buf.pulse_cd = 0.01
    update_buffers(monsters, 0.02)
    assert abs(ally.buff_t - BUFFER_BUFF_S) < 0.05, "импульс должен обновить таймер"
    assert ally.buff_speed == BUFFER_SPEED_MULT and ally.dmg_mult() == BUFFER_DMG_MULT, "множители не складываются"
    # после BUFFER_BUFF_S с последнего импульса бафф гаснет
    t = 0.0
    while t < BUFFER_BUFF_S - 0.2:
        ally.update(DT, 1000.0, 1000.0, 3000, 3000, [], NO_BULLETS)
        t += DT
    assert ally.buff_speed == BUFFER_SPEED_MULT, "бафф пропал раньше срока"
    t = 0.0
    while t < 0.4:
        ally.update(DT, 1000.0, 1000.0, 3000, 3000, [], NO_BULLETS)
        t += DT
    assert ally.buff_speed == 1.0 and ally.dmg_mult() == 1.0, "бафф не сброшен после срока"


def test_toxic_spit_lands_where_player_was() -> None:
    tox = _quiet(Monster("toxic", 0.0, 0.0, elite=False))
    px, py = 300.0, 0.0
    bullets: list = []
    tox.attack_cd = 0.0
    tox.update(DT, px, py, 3000, 3000, [], bullets)
    assert len(bullets) == 1, "плевок не выпущен"
    b = bullets[0]
    assert b.acid_puddle, "плевок должен оставлять лужу"
    flight = b.life
    # летит до точки падения: за время жизни долетает до точки игрока
    steps = 0
    while b.update(DT):
        steps += 1
    end_dist = math.hypot(b.x - px, b.y - py)
    assert end_dist < 12.0, f"точка падения в {end_dist:.1f} px от игрока"
    assert abs(steps * DT - flight) < 2 * DT, "время полёта не совпадает с life"


def test_toxic_puddle_hurts_only_inside() -> None:
    g = M.Game()
    g.start_new_run(level_idx=3, diff_idx=0)  # уровень 4: отравители уже есть
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.monsters = []
    g.enemy_bullets = []
    g.puddles = []
    px, py = g.player.x, g.player.y
    g._spawn_toxic_puddle(px, py)  # игрок в центре лужи
    hp0 = g.player.hp
    for _ in range(int(1.0 / DT)):
        g.player.invuln_timer = 0.0  # стартовая неуязвимость забега не должна глушить тест
        g._update_puddles(DT)
    taken = hp0 - g.player.hp
    assert taken > 0.0, "в луже урона нет"
    ticks = taken / TOXIC_PUDDLE_DAMAGE
    assert ticks <= 2.0 + 1e-6 and ticks >= 1.0 - 1e-6, f"тиков за 1 с: {ticks:.2f}"
    # вне лужи урона нет
    g.puddles = []
    g._spawn_toxic_puddle(px + 500.0, py)
    hp1 = g.player.hp
    for _ in range(int(1.0 / DT)):
        g.player.invuln_timer = 0.0
        g._update_puddles(DT)
    assert g.player.hp == hp1, "игрок вне лужи получил урон"


def test_new_types_by_level() -> None:
    """Новых типов нет на уровнях 1–2; состав и сумма на каждой волне — как зафиксировано.

    Обновлено в шаге 30 K: суммы включают презентационные волны (одна фигура, V(M1)) и регулярные волны
    рыхлителя (M1), резонатора (M2), веспы (M3) и сборщика (M4). Первое появление каждого нового вида — по ТЗ.
    """
    expected_totals = {1: [10, 16, 22], 2: [21, 29, 35], 3: [32, 40, 1, 35], 4: [46, 55, 47],
                       5: [46, 39, 1, 20], 6: [9, 13, 19, 16], 7: [14, 15, 19, 1, 16],
                       8: [17, 18, 24, 17], 9: [17, 16, 21, 1, 20, 12], 10: [23, 23, 28, 20]}
    new_types = {"shield", "toxic", "buffer", "burrower", "resonator", "wasp", "collector"}
    first_level = {}
    for d in L.LEVELS:
        totals = [sum(w.counts.values()) for w in d.waves]
        assert totals == expected_totals[d.level_num], f"уровень {d.level_num}: суммы {totals}"
        used = {k for w in d.waves for k in w.counts} & new_types
        if d.level_num <= 2:
            assert not used, f"уровень {d.level_num}: новые типы раньше уровня 3: {used}"
        for k in used:
            first_level.setdefault(k, d.level_num)
        for w in d.waves:
            for k in w.counts:
                assert k in ("zombie", "sprinter", "tank", "spitter", "bomber", "boss") or k in new_types, k
    # первое появление новых видов (ТЗ M1–M4 и презентации V(M1)): рыхлитель L3, сборщик L5, резонатор L7, веспа L9
    assert first_level["burrower"] == 3 and first_level["collector"] == 5, first_level
    assert first_level["resonator"] == 7 and first_level["wasp"] == 9, first_level


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("shield_damage_by_side", test_shield_damage_by_side),
        ("shield_turn_rate_limited", test_shield_turn_rate_limited),
        ("buffer_targets_nearest_allies", test_buffer_targets_nearest_allies),
        ("buff_refreshes_and_expires", test_buff_refreshes_and_expires),
        ("toxic_spit_lands_where_player_was", test_toxic_spit_lands_where_player_was),
        ("toxic_puddle_hurts_only_inside", test_toxic_puddle_hurts_only_inside),
        ("new_types_by_level", test_new_types_by_level),
    ]:
        try:
            fn()
            print("PASS", name)
        except AssertionError as e:
            failed += 1
            print("FAIL", name, "-", e)
    print("OK" if failed == 0 else f"FAIL: {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
