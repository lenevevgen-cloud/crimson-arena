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
