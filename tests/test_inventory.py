"""
Инвентарь оружия (шаг 27, задача E): 4 слота, автозаполнение пустого, таймер дропа на полу,
удержание замены 0,4 с и замена цифрой; шаг 30.1 п.2: замена цифрой у дропа без удержания, подсказки, конвертация дубликата (70/30), переключение 1-4 и колесом.
Эталон боя 37/37 проверяется отдельно (tests/test_damage_regression.py).
"""
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import main as M  # noqa: E402
import player as P  # noqa: E402
from monsters import Pickup  # noqa: E402
from save_manager import SaveManager  # noqa: E402
from weapons import WEAPONS  # noqa: E402

DT = 1.0 / 60.0


class FakeKeys:
    """Имитация pygame.key.get_pressed(): зажата только одна клавиша."""

    def __init__(self, held=None):
        self.held = held

    def __getitem__(self, key):
        return key == self.held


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
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    for wid in WEAPONS:  # все стволы открыты в прогрессе: подбор не режется закрытием
        g.save.weapons_unlocked.add(wid)
    g.save.all_weapons_open = True
    return g


def _drop(g, wid, dx=0.0, dy=0.0) -> Pickup:
    p = Pickup(x=g.player.x + dx, y=g.player.y + dy, kind=f"weapon:{wid}", radius=16.0)
    g.pickups.append(p)
    return p


def _fill(g, wids) -> None:
    g.player.owned_weapons = list(wids)
    for wid in wids:
        g.player.ammo[wid] = max(5, g.player.ammo.get(wid, 0))
    g.player.current_weapon = wids[0]


def _send_digit(g, digit_key) -> None:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=digit_key, mod=0, unicode=str(digit_key - pygame.K_0)))
    g.handle_events()


def test_empty_slot_autofill_keeps_active_weapon() -> None:
    g = _game()
    _fill(g, ["pistol"])
    g.player.current_weapon = "pistol"
    d = _drop(g, "minigun")
    g.update(DT)
    assert "minigun" in g.player.owned_weapons, "пустой слот заполняется автоматически"
    assert g.player.current_weapon == "pistol", "активное оружие не меняется при подборе"
    assert all(q is not d for q in g.pickups), "взятый дроп исчезает"
    assert g.player.inventory_slots() == ["pistol", "minigun", None, None]
    assert g.telemetry.weapon_pickups == 1


def test_full_slots_keep_drop_on_floor_with_timer() -> None:
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    d = _drop(g, "minigun")
    g.update(DT)
    assert any(q is d for q in g.pickups), "при полных слотах дроп остаётся на полу"
    assert d.ttl == M.WEAPON_FLOOR_TTL, d.ttl  # таймер стартует при первом отказе ровно с 20 с
    assert "minigun" not in g.player.owned_weapons
    for _ in range(60):
        g.update(DT)
    assert any(q is d for q in g.pickups) and abs(d.ttl - (M.WEAPON_FLOOR_TTL - 60 * DT)) < 1e-6, d.ttl
    for _ in range(int((M.WEAPON_FLOOR_TTL - 1.0) / DT) + 120):
        g.update(DT)
    assert all(q is not d for q in g.pickups), "по нулю таймера дроп исчезает"


def test_digit_away_from_drop_switches_slot() -> None:
    """Цифра вдали от дропа — обычное переключение (шаг 27 E, сохранено)."""
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    g.player.current_weapon = "shotgun"
    _drop(g, "minigun", dx=300.0)
    g.update(DT)
    assert g._weapon_prompt is None, "вдали от дропа подсказки нет"
    _send_digit(g, pygame.K_3)
    assert g.player.current_weapon == "smg", "вдали от дропа цифра переключает"
    assert g.player.owned_weapons == ["pistol", "shotgun", "smg", "laser"]


def test_digit_at_drop_replaces_slot_without_hold() -> None:
    """Шаг 30.1, п.2: у дропа при полных слотах клавиша слота заменяет оружие без удержания F;
    старое оружие падает на пол пикапом с таймером и не подбирается обратно сразу."""
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    g.player.current_weapon = "shotgun"
    d = _drop(g, "minigun")
    g.update(DT)  # отказ → дроп на полу
    assert g._weapon_prompt is d, "рядом с дропом при полных слотах показана подсказка"
    _send_digit(g, pygame.K_2)  # без удержания F
    assert g.player.owned_weapons == ["pistol", "minigun", "smg", "laser"], g.player.owned_weapons
    assert g.player.current_weapon == "minigun", "заменён активный слот — в руках новое оружие"
    assert g.telemetry.weapon_replacements == 1
    assert all(q is not d for q in g.pickups), "заменяющий дроп подобран"
    fallen = [q for q in g.pickups if q.kind == "weapon:shotgun"]
    assert len(fallen) == 1 and fallen[0].ttl is not None, "старое оружие падает на пол с таймером"
    for _ in range(30):
        g.update(DT)
    assert any(q is fallen[0] for q in g.pickups), "выбитое оружие не подбирается обратно сразу"
    assert "shotgun" not in g.player.owned_weapons


def test_pistol_digit_at_drop_does_not_replace() -> None:
    """Клавиша 1 у дропа: слот пистолета не меняется (подсказка [2–4] честна только так)."""
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    _drop(g, "minigun")
    g.update(DT)
    _send_digit(g, pygame.K_1)
    assert g.player.owned_weapons == ["pistol", "shotgun", "smg", "laser"], "слот пистолета не меняется"
    assert g.telemetry.weapon_replacements == 0


def test_hold_replacement_still_works() -> None:
    """Старый путь (удержание F 0,4 с + цифра) работает и после шага 30.1."""
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    g.player.current_weapon = "shotgun"
    d = _drop(g, "minigun")
    g.update(DT)
    t = 0.0
    while t < M.REPLACE_HOLD_S - 1e-9:
        g._update_replace_hold(DT, FakeKeys(M.REPLACE_KEY))
        t += DT
        if t < M.REPLACE_HOLD_S - DT:
            assert g._replace_pick is None, "до 0,4 с замены нет"
    g._update_replace_hold(DT, FakeKeys(M.REPLACE_KEY))
    assert g._replace_pick is d, "после 0,4 с замена готова"
    _send_digit(g, pygame.K_2)
    assert g.player.owned_weapons == ["pistol", "minigun", "smg", "laser"], g.player.owned_weapons
    assert g.telemetry.weapon_replacements == 1


def test_blind_pickup_shows_slots_full_hint() -> None:
    """Шаг 30.1, п.2: слепой подбор при полных слотах (ход по дропу без выбора) — подсказка «Слоты заняты: жми [2–4], чтобы заменить»."""
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    d = _drop(g, "minigun")
    g.update(DT)
    texts = [t.text for t in g.particles.texts]
    assert M.SLOTS_FULL_TEXT in texts, texts
    assert M.SLOTS_FULL_TEXT == "Слоты заняты: жми [2–4], чтобы заменить"
    assert g.save.hint_count("replace") == 1
    assert d.hinted
    g.update(DT)
    assert [t.text for t in g.particles.texts].count(M.SLOTS_FULL_TEXT) == 1, "на один дроп — одна подсказка"


def test_prompt_text_on_screen_is_slot_prompt() -> None:
    assert M.SLOT_PROMPT_TEXT == "Занять слот [2–4]"


def test_replacing_active_slot_makes_new_weapon_active() -> None:
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    g.player.current_weapon = "shotgun"
    _drop(g, "minigun")
    g.update(DT)
    g._update_replace_hold(0.5, FakeKeys(M.REPLACE_KEY))
    _send_digit(g, pygame.K_2)  # заменяем активный слот своей цифрой
    assert g.player.current_weapon == "minigun", "заменён активный слот — в руках новое оружие"
    assert g.player.owned_weapons[1] == "minigun"


def test_pistol_slot_is_not_replaceable() -> None:
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    _drop(g, "minigun")
    g.update(DT)
    g._update_replace_hold(0.5, FakeKeys(M.REPLACE_KEY))
    _send_digit(g, pygame.K_1)
    assert g.player.owned_weapons == ["pistol", "shotgun", "smg", "laser"], "слот пистолета не меняется"


def test_duplicate_converts_on_empty_and_full_slots() -> None:
    # расчёт: шотган — коробка 14 патронов → 70% = round(9.8) = 10; цена 4 → 30% = round(1.2) = 1
    g = _game()
    _fill(g, ["pistol", "shotgun"])
    g.player.ammo["shotgun"] = 5
    coins0 = g.player.coins
    _drop(g, "shotgun")
    g.update(DT)
    assert g.player.ammo["shotgun"] == 15, g.player.ammo["shotgun"]
    assert g.player.coins - coins0 == 1
    assert g.player.owned_weapons == ["pistol", "shotgun"], "дубликат не занимает слот"
    assert g.telemetry.duplicates == 1 and g.telemetry.dup_ammo == 10 and g.telemetry.dup_coins == 1

    # при полных слотах дубликат конвертируется и не остаётся на полу
    g2 = _game()
    _fill(g2, ["pistol", "shotgun", "smg", "laser"])
    g2.player.ammo["shotgun"] = 0
    d = _drop(g2, "shotgun")
    g2.update(DT)
    assert all(q is not d for q in g2.pickups), "дубликат при полных слотах не остаётся на полу"
    assert g2.player.ammo["shotgun"] == 10


def test_duplicate_ammo_respects_cap_and_formula_table() -> None:
    g = _game()
    _fill(g, ["pistol", "shotgun"])
    g.player.ammo["shotgun"] = WEAPONS["shotgun"].max_ammo - 3
    gained, coins = g.player.convert_duplicate("shotgun")
    assert gained == 3 and g.player.ammo["shotgun"] == WEAPONS["shotgun"].max_ammo, "потолок патронов"
    for wid in ("smg", "laser", "grenade", "minigun", "plasma", "missile", "cryo", "acid"):
        spec = WEAPONS[wid]
        assert P.DUP_AMMO_SHARE * spec.ammo_pickup >= 0 and P.WEAPON_DROP_PRICE[wid] > 0
    assert abs(P.DUP_AMMO_SHARE + P.DUP_COIN_SHARE - 1.0) < 1e-9, "доли 70/30"


def test_berserker_still_converts_weapon_pickup_to_coins() -> None:
    g = _game()
    g.player.char_class = "berserker"
    _fill(g, ["pistol"])
    coins0 = g.player.coins
    _drop(g, "minigun")
    g.update(DT)
    assert g.player.coins - coins0 == M.BERSERK_WEAPON_COIN_MULT * P.WEAPON_DROP_PRICE["minigun"]
    assert g.player.owned_weapons == ["pistol"], "у Берсерка оружие в слот не берётся"


def test_slots_1_to_4_and_wheel_cycle_over_inventory() -> None:
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg"])
    _send_digit(g, pygame.K_2)
    assert g.player.current_weapon == "shotgun"
    _send_digit(g, pygame.K_4)  # пустой слот: ничего не делает
    assert g.player.current_weapon == "shotgun"
    _send_digit(g, pygame.K_5)  # клавиши 5-0 больше не переключают оружие
    assert g.player.current_weapon == "shotgun"
    g.player.cycle_weapon(+1)
    assert g.player.current_weapon == "smg"
    g.player.cycle_weapon(+1)
    assert g.player.current_weapon == "pistol", "колесо идёт по порядку слотов инвентаря"
    g.player.cycle_weapon(-1)
    assert g.player.current_weapon == "smg"


def test_telemetry_carry_time_follows_active_weapon() -> None:
    g = _game()
    _fill(g, ["pistol", "shotgun"])
    g.player.current_weapon = "shotgun"
    for _ in range(30):
        g.update(DT)
    d = g.telemetry.to_dict()
    assert d["carry_time"].get("shotgun", 0.0) > 0.4
    assert d["fire_time"].get("shotgun", 0.0) == 0.0, "без кнопки огня время стрельбы не растёт"


def test_monster_weapon_drop_timer_starts_at_drop_not_at_approach() -> None:
    """W3.6: таймер исчезновения выпавшего оружия стартует с момента выпадения, а не с подхода игрока.
    Игрок далеко (слоты полные, подхода нет): таймер уже идёт и уменьшается каждый кадр."""
    import monsters as mon
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    far_x, far_y = g.player.x + 500.0, g.player.y
    real_roll = M.roll_drops
    M.roll_drops = lambda *a, **k: [Pickup(x=far_x, y=far_y, kind="weapon:minigun", radius=16.0)]
    try:
        g._on_monster_killed(mon.Monster("zombie", far_x, far_y, elite=False))
    finally:
        M.roll_drops = real_roll
    d = next(p for p in g.pickups if p.kind == "weapon:minigun")
    assert d.ttl == M.WEAPON_FLOOR_TTL, f"таймер задан при выпадении: {d.ttl}"
    for _ in range(M.HITSTOP_KILL_FRAMES):  # хит-стоп при убийстве замораживает мир на 3 кадра; таймер на них не идёт
        g.update(DT)
    before = d.ttl
    for _ in range(60):
        g.update(DT)
    assert any(q is d for q in g.pickups), "дроп ещё на полу"
    assert abs((before - d.ttl) - 60 * DT) < 1e-6, f"таймер идёт без подхода игрока: {d.ttl}"
    assert d.ttl < M.WEAPON_FLOOR_TTL, "таймер стартовал при выпадении"


def test_boss_weapon_drop_has_floor_timer() -> None:
    """V4 (п.19, W3.6): дроп оружия босса (monsters.roll_drops без ttl) получает таймер при выпадении.
    Настоящий roll_drops, без подмены; полные слоты — оружие остаётся на полу."""
    import monsters as mon
    g = _game()
    _fill(g, ["pistol", "shotgun", "smg", "laser"])
    x, y = g.player.x + 500.0, g.player.y
    g._on_monster_killed(mon.Monster("boss", x, y, elite=False))
    weap = [p for p in g.pickups if p.kind.startswith("weapon:")]
    assert weap, "босс должен уронить оружие"
    assert all(p.ttl == M.WEAPON_FLOOR_TTL for p in weap), f"таймер у дропа босса: {[p.ttl for p in weap]}"


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок инвентаря")


if __name__ == "__main__":
    main()
