"""
Хотфикс наведения и времени жизни (шаг 26а).

Проверяется: время жизни пули уменьшается каждым субшагом и не сбрасывается доворотом
(steer_homing); пуля с наведением, которая не может попасть в цель, исчезает по таймеру,
а не кружит; срок миниганы с предметом не длиннее базового (1.8 с); предмет выдаётся через
магазин (shop_ranks["homing"]) и читает константу SHOP_HOMING_TURN.
"""
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import main as M  # noqa: E402
import player as P  # noqa: E402
import weapons as W  # noqa: E402
from monsters import Monster  # noqa: E402

DT = 1.0 / 60.0


class _Mon:
    """Монстр для steer_homing: только координаты и флаг смерти."""

    def __init__(self, x, y):
        self.x, self.y, self.dead = x, y, False


def _game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.player_bullets = []
    return g


def _bullet(life: float, homing: float) -> "W.Bullet":
    spec = W.WEAPONS["pistol"]
    b = W.make_bullet(spec, 100.0, 100.0, 0.0, 10.0, 600.0)
    b.life = life
    b.homing = homing
    return b


def test_life_decreases_by_exact_dt_with_homing() -> None:
    # Цель сбоку: доворот меняет направление, но срок идёт ровно по dt.
    b = _bullet(life=1.0, homing=W.SHOP_HOMING_TURN)
    mons = [_Mon(100.0, 400.0)]
    for _ in range(30):
        before = b.life
        W.steer_homing(b, mons, DT)
        assert b.life == before, "steer_homing не должен менять life"
        assert b.update(DT) is (b.life > 0.0)
        assert abs((before - b.life) - DT) < 1e-12, "life уменьшается ровно на dt"
    assert abs(b.life - (1.0 - 30 * DT)) < 1e-9


def test_homing_bullet_expires_by_timer_not_circling() -> None:
    # Цель в 300 px от пули, но пуля летит по касательной и дальше не долетит до неё:
    # steer_homing стремится доворачивать, таймер должен снять пулю за life секунд.
    life = 0.25
    b = _bullet(life=life, homing=W.SHOP_HOMING_TURN)
    b.vx, b.vy = 600.0, 0.0
    mons = [_Mon(100.0, 400.0)]
    frames = 0
    while True:
        W.steer_homing(b, mons, DT)
        frames += 1
        if not b.update(DT):
            break
        assert frames < 1000, "пуля не удалилась по таймеру (кружит)"
    elapsed = frames * DT
    assert elapsed <= life + DT + 1e-9, f"пуля жила {elapsed:.3f} с при life {life}"
    assert elapsed >= life - DT - 1e-9, f"пуля снята раньше срока: {elapsed:.3f} с"


def test_steer_turn_is_capped_by_homing_constant() -> None:
    # Доворот за один кадр не превышает homing * dt (константа — ограничение скорости поворота).
    b = _bullet(life=1.0, homing=W.SHOP_HOMING_TURN)
    b.vx, b.vy = 600.0, 0.0
    before = math.atan2(b.vy, b.vx)
    W.steer_homing(b, [_Mon(100.0, 400.0)], DT)
    turned = abs((math.atan2(b.vy, b.vx) - before + math.pi) % math.tau - math.pi)
    assert turned <= W.SHOP_HOMING_TURN * DT + 1e-9


def test_item_granted_through_shop_and_uses_constant() -> None:
    # Предмет магазина выдаётся через shop_ranks; доворот выставляет player.try_shoot из константы.
    assert W.SHOP_HOMING_TURN == 1.2, "значение согласовано: 1.2 (шаг 26а)"
    g = _game()
    if "pistol" not in g.player.owned_weapons:
        g.player.owned_weapons.append("pistol")
    g.player.current_weapon = "pistol"
    g.player.ammo["pistol"] = 999
    g.player.shop_ranks["homing"] = 1
    g.player.fire_timer = 0.0
    bullets, _, _ = g.player.try_shoot()
    assert bullets, "выстрел должен создать пулю"
    assert all(abs(b.homing - W.SHOP_HOMING_TURN) < 1e-12 for b in bullets)


def test_minigun_life_with_item_not_longer_than_base() -> None:
    # Миниган с предметом: срок пули не длиннее базового bullet_life (1.8 с).
    base_life = W.WEAPONS["minigun"].bullet_life
    g = _game()
    if "minigun" not in g.player.owned_weapons:
        g.player.owned_weapons.append("minigun")
    g.player.current_weapon = "minigun"
    g.player.ammo["minigun"] = 999
    g.player.shop_ranks["homing"] = 1
    g.player.fire_timer = 0.0
    bullets, _, _ = g.player.try_shoot()
    assert bullets and all(abs(b.life - base_life) < 1e-9 for b in bullets), "life выстрела = bullet_life"


def main() -> None:
    os.chdir(tempfile.mkdtemp())
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
    print(f"OK: {len(tests)} проверок наведения и времени жизни")


if __name__ == "__main__":
    main()
