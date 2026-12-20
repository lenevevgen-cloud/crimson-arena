"""
Эволюции (шаг 24 C, лимит — шаг 26 C): условия рецепта, предложение, реролл, бан, skip, лимит, патроны и слот.

Рецепт = оружие в забеге + предмет на минимальном ранге. Предмет не расходуется.
Карточка эволюции появляется на экране повышения ровно тогда, когда условия выполнены.
"""
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import evolutions as E  # noqa: E402
import main as M  # noqa: E402
from monsters import Pickup  # noqa: E402

LAST_WORD = "last_word"
MEAT = "meat_grinder"
WILD = "wildfire"


def _game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.level_rt.obstacles = []
    g.monsters = []
    g.puddles = []
    g.enemy_bullets = []
    g.player_bullets = []
    return g


def _evo_uids(cards) -> list:
    return [c.uid for c in cards if E.is_evolution(c)]


def test_ready_recipes_conditions() -> None:
    # оружие и ранг 2 — да
    assert [e.uid for e in E.ready_recipes({"crit": 2}, ["pistol"], set(), {})] == [LAST_WORD]
    # ранг 1 у многорангового предмета — нет
    assert E.ready_recipes({"crit": 1}, ["pistol"], set(), {}) == []
    # оружия в забеге нет — нет
    assert E.ready_recipes({"berserk": 2}, ["pistol"], set(), {}) == []
    assert [e.uid for e in E.ready_recipes({"berserk": 2}, ["pistol", "shotgun"], set(), {})] == [MEAT]
    # исключённый рецепт — нет
    assert E.ready_recipes({"crit": 5}, ["pistol"], {LAST_WORD}, {}) == []
    # лимит за забег: одна эволюция — второй рецепт ещё можно, две — нет
    assert [e.uid for e in E.ready_recipes({"crit": 5, "berserk": 2}, ["pistol", "shotgun"], set(), {"minigun": "bastion"})] == [LAST_WORD, MEAT]
    two = {"minigun": "bastion", "grenade": "gravedigger"}
    assert E.ready_recipes({"crit": 5, "berserk": 2}, ["pistol", "shotgun"], set(), two) == []
    # уже активный рецепт на том же уровне не предлагается повторно
    assert [e.uid for e in E.ready_recipes({"crit": 5}, ["pistol"], set(), {"pistol": LAST_WORD})] == []
    # id стабильны и уникальны
    uids = [e.uid for e in E.EVOLUTIONS]
    assert len(set(uids)) == len(uids) == 10  # первая волна 3 + вторая 4 + третья 3


def test_offer_exactly_when_ready() -> None:
    random.seed(1)
    g = _game()
    g.player.upgrades.levels["crit"] = 1
    for _ in range(30):
        assert _evo_uids(g._build_choices()) == [], "при ранге 1 карточки эволюции быть не должно"
    g.player.upgrades.levels["crit"] = 2
    for _ in range(30):
        cards = g._build_choices()
        assert len(cards) == 3, len(cards)
        assert _evo_uids(cards) == [LAST_WORD], "при ранге 2 карточка эволюции — ровно одна"


def test_reroll_hides_until_next_level() -> None:
    random.seed(2)
    g = _game()
    g.player.upgrades.levels["crit"] = 2
    g.upgrade_choices = g._build_choices()
    assert _evo_uids(g.upgrade_choices) == [LAST_WORD]
    g._reroll_upgrades()
    assert g.rerolls_left == 0
    assert _evo_uids(g.upgrade_choices) == [], "реролл прячет карточку на этом экране"
    # следующий экран повышения — карточка снова на месте
    assert _evo_uids(g._build_choices()) == [LAST_WORD]


def test_ban_disables_recipe_for_run() -> None:
    random.seed(3)
    g = _game()
    g.player.upgrades.levels["crit"] = 2
    g.state = M.STATE_UPGRADE
    g.upgrade_choices = g._build_choices()
    idx = next(i for i, c in enumerate(g.upgrade_choices) if E.is_evolution(c))
    g.hud.upgrade_rects = [pygame.Rect(100 + 300 * i, 200, 250, 280) for i in range(3)]
    left0 = g.player.upgrades.banish_left
    r = g.hud.upgrade_rects[idx]
    g._banish_hovered((r.centerx, r.centery))
    assert g.player.upgrades.is_banished(LAST_WORD), "X отключает рецепт"
    assert g.player.upgrades.banish_left == left0, "токен исключения на рецепт не тратится"
    assert _evo_uids(g._build_choices()) == [], "отключённый рецепт больше не предлагается"
    g.state = M.STATE_PLAYING


def test_skip_keeps_card_for_next_level() -> None:
    random.seed(4)
    g = _game()
    g.player.upgrades.levels["crit"] = 2
    g.player.pending_level_ups = 1
    g.upgrade_choices = g._build_choices()
    g.state = M.STATE_UPGRADE
    g._skip_upgrades()
    assert g.player.evolved == {}, "skip не выдаёт эволюцию"
    assert g.state == M.STATE_PLAYING
    assert not g.player.upgrades.is_banished(LAST_WORD), "skip не отключает рецепт"
    assert _evo_uids(g._build_choices()) == [LAST_WORD], "после skip рецепт остаётся доступен"


def test_select_evolution_limit_and_codex() -> None:
    random.seed(5)
    g = _game()
    g.player.upgrades.levels["crit"] = 2
    g.player.upgrades.levels["berserk"] = 2
    g.player.owned_weapons.append("shotgun")
    calls = []
    g.save.record_upgrade_taken = lambda uid: calls.append(uid)  # Кодекс: эволюции не пишутся
    g.player.pending_level_ups = 1
    g.state = M.STATE_UPGRADE
    g.upgrade_choices = [E.EVOLUTION_MAP[LAST_WORD], *g.player.upgrades.get_choices(2)]
    g._select_upgrade(0)
    assert g.player.evolved == {"pistol": LAST_WORD}, g.player.evolved
    assert LAST_WORD not in calls
    # лимит 2 за забег: одна активна — уже взятый рецепт не предлагается повторно
    ready = E.ready_recipes(g.player.upgrades.levels, g.player.owned_weapons, g.player.upgrades.banished,
                            g.player.evolved)
    assert LAST_WORD not in [e.uid for e in ready], "активный рецепт не повторяется"


def test_ammo_and_slot_kept_on_evolution() -> None:
    random.seed(6)
    g = _game()
    g.player.owned_weapons.append("smg")
    g.player.ammo["smg"] = 37
    g.player.current_weapon = "smg"
    g.player.upgrades.levels["move_speed"] = 2
    g.player.evolve(WILD)
    assert g.player.evolved == {"smg": WILD}
    assert g.player.ammo["smg"] == 37, "патроны сохраняются"
    assert g.player.current_weapon == "smg", "слот в руках сохраняется"
    assert "smg" in g.player.owned_weapons
    # повторный подбор того же оружия пополняет патроны эволюционировавшей версии
    before = g.player.ammo["smg"]
    g._take_weapon_pickup(Pickup(x=0.0, y=0.0, kind="weapon:smg"))  # дубликат: патроны + монеты (шаг 27 E)
    assert g.player.ammo["smg"] > before, "дубликат пополняет патроны"
    assert g.player.evolved == {"smg": WILD}, "подбор не сбрасывает эволюцию"


def test_evo_limit_two_activations() -> None:
    """Шаг 26 C: две активации за забег; после второй третья карточка не выпадает, активные остаются."""
    random.seed(9)
    g = _game()
    g.player.upgrades.levels["crit"] = 2
    g.player.upgrades.levels["berserk"] = 2
    for w in ("pistol", "shotgun"):
        if w not in g.player.owned_weapons:
            g.player.owned_weapons.append(w)
    g.player.evolve(LAST_WORD)
    g.player.pending_level_ups = 1
    seen = [_evo_uids(g._build_choices()) for _ in range(30)]
    assert any(c == [MEAT] for c in seen), "после первой активации вторая карточка выпадает"
    g.player.evolve(MEAT)
    assert g.player.evolved == {"pistol": LAST_WORD, "shotgun": MEAT}, "обе активны"
    assert E.EVO_LIMIT == 2
    for _ in range(30):
        assert _evo_uids(g._build_choices()) == [], "третья карточка не выпадает"
    assert E.ready_recipes(g.player.upgrades.levels, g.player.owned_weapons, set(), g.player.evolved) == []
    assert g.player.evolved == {"pistol": LAST_WORD, "shotgun": MEAT}, "активные сохраняются"


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    test_ready_recipes_conditions()
    test_offer_exactly_when_ready()
    test_reroll_hides_until_next_level()
    test_ban_disables_recipe_for_run()
    test_skip_keeps_card_for_next_level()
    test_select_evolution_limit_and_codex()
    test_ammo_and_slot_kept_on_evolution()
    test_evo_limit_two_activations()
    print("OK: условия, предложение, реролл, бан, skip, лимит 2, патроны и слот")


if __name__ == "__main__":
    main()
