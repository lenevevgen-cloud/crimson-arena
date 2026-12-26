"""
Экономика: очки прокачки, цены дерева, магазин и расходники.

1. Очки: проход 10 уровней на Рядовом даёт 60 очков; полное дерево стоит 90;
   доля за кампанию 60–75 % (полное закрытие — несколько кампаний или сложные уровни).
2. Цена ранга дерева нелинейна: ранг 3 заметно дороже ранга 2.
3. Магазин: у каждого улучшения с рангами больше 1 каждый ранг даёт эффект (нет «без изменений»).
4. Расходники (переброс, аптечка, щит) доступны всегда и работают: аптечка лечит 40 %,
   щит поглощает один удар, цена растёт, покупки не ограничены.

Запуск: python tests/test_economy.py
"""
import math
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import rankfx  # noqa: E402
import save_manager as SM  # noqa: E402
import shop as S  # noqa: E402
import skilltree as T  # noqa: E402
from player import MEDKIT_HEAL_FRAC, Player  # noqa: E402


def _tree_total() -> int:
    return sum(sum(T.RANK_COSTS[k] for k in range(n.max_rank)) for n in T.SKILL_NODES)


def test_points_campaign_share() -> None:
    per_campaign = 10 * SM.POINTS_PER_CLEAR
    total = _tree_total()
    share = per_campaign / total
    assert per_campaign == 60, f"очков за кампанию на Рядовом: {per_campaign}, ожидалось 60"
    assert total == 90, f"полное дерево: {total}, ожидалось 90"
    assert 0.60 <= share <= 0.75, f"доля дерева за кампанию {share:.2%} вне 60–75 %"


def test_rank_cost_nonlinear() -> None:
    c1, c2, c3 = T.RANK_COSTS
    assert c3 > c2 * 1.5 > c2 > c1, f"цены рангов {T.RANK_COSTS} не нелинейны"


def test_every_upgrade_rank_has_effect() -> None:
    bad = []
    for it in S.SHOP_POOL:
        if it.consumable:
            continue
        for r in range(1, it.max_rank):
            text = rankfx.shop_next_rank(it.uid, r, it.max_rank)
            if "без изменений" in text:
                bad.append((it.uid, r))
    assert not bad, f"ранги без эффекта: {bad}"


def test_consumables_always_buyable() -> None:
    pl = Player(0, 0)
    pl.coins = 10_000
    for it in S.SHOP_POOL:  # все улучшения уже на максимуме, расходники куплены много раз
        pl.shop_ranks[it.uid] = 40 if it.consumable else it.max_rank
    st = S.ShopState()
    st.open_for(pl, pl.coins)
    choices = st.get_choices()
    for uid in ("reroll_pack", "medkit_pack", "shield_pack"):
        assert uid in choices, f"расходник {uid} недоступен при полном дереве улучшений"
    p0 = st.price_of("medkit_pack")
    assert st.buy("medkit_pack") is not None, "покупка аптечки не прошла"
    assert st.price_of("medkit_pack") > p0, "цена расходника не растёт"


def test_medkit_heals_fraction() -> None:
    pl = Player(0, 0)
    pl.hp = pl.max_hp * 0.5
    pl.medkits = 1
    before = pl.hp
    assert pl.use_medkit()
    assert abs(pl.hp - min(pl.max_hp, before + pl.max_hp * MEDKIT_HEAL_FRAC)) < 1e-6
    assert pl.medkits == 0
    assert not pl.use_medkit(), "аптечка без запаса не должна срабатывать"


def test_shield_absorbs_one_hit() -> None:
    pl = Player(0, 0)
    pl.shield_charges = 1
    hp = pl.hp
    assert pl.take_damage(30.0) is False, "щит должен поглотить удар"
    assert pl.hp == hp and pl.shield_charges == 0
    pl.invuln_timer = 0.0
    assert pl.take_damage(30.0) is True, "без щита урон проходит"
    assert pl.hp < hp


def test_coin_sprite_palette_only() -> None:
    """Шаг 30.3 H: монета — 8 кадров, только тона ui2 (P07/M07/M06), есть контур и прозрачный фон."""
    import coin_art as CA

    assert CA.FRAMES == 8 and CA.CANVAS == 16
    for k in range(CA.FRAMES):
        px = CA.frame_pixels(k)
        assert px, f"кадр {k} пуст"
        assert set(px.values()) <= CA.PALETTE_RGB, f"кадр {k}: цвет вне палитры ui2"
        assert CA.C_OUTLINE in px.values(), f"кадр {k}: нет контура"
        assert (0, 0) not in px and (15, 15) not in px, f"кадр {k}: угол не прозрачен"
    assert any(CA.C_GLINT in CA.frame_pixels(k).values() for k in range(4)), "блеск должен быть на фронтальных кадрах"


def test_coin_spin_cycle() -> None:
    """Вращение: полный оборот 0.64 с (8 кадров по 0.08 с), кадры по времени детерминированы."""
    import coin_art as CA

    assert abs(CA.FRAMES * CA.SPIN_FRAME_S - 0.64) < 1e-9
    assert CA.frame_index(0.0) == 0
    assert CA.frame_index(0.08) == 1
    assert CA.frame_index(0.64) == 0
    assert CA.frame(3) is CA.frame(3), "кадр кэшируется"


def test_coin_pull_arc() -> None:
    """Дуга подбора: старт — точка монеты, конец — точка игрока; по времени дистанция не растёт;
    дуга поднимается вверх на lift (экранный y вниз); длительность не больше 0.45 с."""
    import coin_art as CA

    for d0 in (40.0, 80.0, 120.0, 150.0):
        total = CA.pull_duration(d0)
        lift = CA.pull_lift(d0)
        assert 0.11 <= total <= 0.45, f"d0={d0}: длительность {total}"
        assert 10.0 <= lift <= 22.0, f"d0={d0}: подъём {lift}"
        start, target = (d0, 0.0), (0.0, 0.0)
        p0 = CA.pull_point(start, target, 0.0, total, lift)
        p1 = CA.pull_point(start, target, total, total, lift)
        assert abs(p0[0] - start[0]) < 1e-9 and abs(p0[1] - start[1]) < 1e-9, "старт в точке монеты"
        assert abs(p1[0] - target[0]) < 1e-9 and abs(p1[1] - target[1]) < 1e-9, "конец в точке игрока"
        dists = [math.hypot(*CA.pull_point(start, target, total * i / 60, total, lift)) for i in range(61)]
        assert all(dists[i + 1] <= dists[i] + 1e-9 for i in range(60)), f"d0={d0}: дистанция растёт"
        mid = CA.pull_point(start, target, total / 2, total, lift)
        assert abs(mid[1] + lift) < 1e-9, "в середине дуги монета поднята на lift (y вверх — меньше)"
    assert CA.pull_point((5.0, 5.0), (0.0, 0.0), 0.0, 0.0, 0.0) == (0.0, 0.0), "нулевая длительность — сразу у игрока"


def test_coin_near_collect_time() -> None:
    """Решение автора (ход 8): монета ≤ 50 px собирается у игрока не дольше ~0.08 с.
    Сбор — когда монета в радиусе 15 (игрок) + 10 (монета) + 4 = 29 px."""
    import coin_art as CA

    for d0 in (20.0, 30.0, 40.0, 50.0):
        total = CA.pull_duration(d0)
        lift = CA.pull_lift(d0)
        t_hit = None
        t = 0.0
        while t <= total + 1e-9:
            x, y = CA.pull_point((d0, 0.0), (0.0, 0.0), t, total, lift)
            if math.hypot(x, y) <= 29.0:
                t_hit = t
                break
            t += 1.0 / 600.0
        assert t_hit is not None and t_hit <= 0.08 + 1e-9, f"d0={d0}: сбор за {t_hit} с, нужно ≤ 0.08"


def test_coin_far_duration_unchanged() -> None:
    """Дальние монеты (≥ 100 px) — прежняя формула 0.20 + d/900 (не больше 0.45 с)."""
    import coin_art as CA

    for d0 in (100.0, 120.0, 150.0):
        assert abs(CA.pull_duration(d0) - min(0.45, 0.20 + d0 / 900.0)) < 1e-9, f"d0={d0}"


def test_coin_pull_commits_and_collects() -> None:
    """Монета, попавшая в радиус магнита, доводит дугу до игрока: старт фиксируется один раз."""
    import coin_art as CA
    from monsters import Pickup

    p = Pickup(x=100.0, y=0.0, kind="coin", value=3, radius=10.0)
    assert p.pull_from is None, "до касания радиуса подбора нет"
    CA.start_pull(p, 100.0)
    assert p.pull_from == (100.0, 0.0) and p.pull_t == 0.0 and p.pull_total == CA.pull_duration(100.0)
    p.pull_t = p.pull_total
    x, y = CA.pull_point(p.pull_from, (0.0, 0.0), p.pull_t, p.pull_total, p.pull_lift)
    assert abs(x) < 1e-9 and abs(y) < 1e-9, "в конце дуги монета в точке игрока"


def main() -> int:
    pygame.init()
    failed = 0
    for name, fn in [
        ("points_campaign_share", test_points_campaign_share),
        ("rank_cost_nonlinear", test_rank_cost_nonlinear),
        ("every_upgrade_rank_has_effect", test_every_upgrade_rank_has_effect),
        ("consumables_always_buyable", test_consumables_always_buyable),
        ("medkit_heals_fraction", test_medkit_heals_fraction),
        ("shield_absorbs_one_hit", test_shield_absorbs_one_hit),
        ("coin_sprite_palette_only", test_coin_sprite_palette_only),
        ("coin_spin_cycle", test_coin_spin_cycle),
        ("coin_pull_arc", test_coin_pull_arc),
        ("coin_near_collect_time", test_coin_near_collect_time),
        ("coin_far_duration_unchanged", test_coin_far_duration_unchanged),
        ("coin_pull_commits_and_collects", test_coin_pull_commits_and_collects),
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
