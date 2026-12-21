"""Шаг 30.1, п.7: след рывка и взмах у ног.

Проверки:
- за один рывок (DASH_TIME) выходит 3–4 силуэта; одновременно живых — не больше DASH_GHOST_MAX;
- каждый силуэт живёт ~0,2 с и затем исчезает; после рывка новых нет;
- силуэт — ссылка на готовый кадр спрайта (без копии), альфа на время blit сбрасывается;
- альфа силуэта падает вместе с жизнью;
- призрак самого игрока в рывке тоже не оставляет альфу на общем кадре;
- частица следа рисуется до игрока (вместе с силуэтами), прочие частицы — в прежнем порядке;
- взмах («dash») — один раз на старт рывка, не на каждый кадр; играет через play_fx (не забирает канал);
- взмах тихий, с затуханием, и звуковой шум не трогает глобальный np.random.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import main as M  # noqa: E402
from particles import (  # noqa: E402
    DASH_GHOST_ALPHA,
    DASH_GHOST_LIFE_S,
    DASH_GHOST_MAX,
    DashGhost,
    Particle,
    ParticleSystem,
)
from player import DASH_TIME, Player  # noqa: E402
from sound import DASH_WHOOSH_S, SoundManager, _whoosh  # noqa: E402

DT = 1.0 / 60.0
EPS = 1e-6


def _init() -> None:
    pygame.init()
    pygame.display.set_mode((320, 240))


def _frame(size: int = 44) -> pygame.Surface:
    """Кадр как у спрайта игрока: прозрачные углы, непрозрачный центр."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    m = size // 7
    surf.fill((255, 255, 255, 255), pygame.Rect(m, m, size - 2 * m, size - 2 * m))
    return surf


def assert_frame_intact(frame: pygame.Surface, where: str) -> None:
    """После отрисовки кадр общий с игроком должен остаться с SRCALPHA и альфой 255.
    set_alpha(None) в pygame-ce 2.5.8 снимает SRCALPHA: прозрачные углы становятся чёрными (найдено скриншотом)."""
    assert frame.get_flags() & pygame.SRCALPHA, f"{where}: кадр потерял SRCALPHA"
    assert frame.get_alpha() == 255, f"{where}: альфа кадра {frame.get_alpha()}"
    bg = pygame.Surface(frame.get_size())
    bg.fill((50, 52, 60))
    bg.blit(frame, (0, 0))
    assert tuple(bg.get_at((0, 0)))[:3] == (50, 52, 60), f"{where}: угол кадра не прозрачен"


def _sprites(frame: pygame.Surface) -> dict:
    return {d: [frame] * 4 for d in ("down", "up", "left", "right")}


def _run_dash_trail(ps: ParticleSystem, frame: pygame.Surface, x: float = 100.0):
    """Рывок кадрами по 1/60 с: след пишется, пока рывок идёт; потом ждём, пока всё погаснет.
    Возвращает (все силуэты, id→t_рождения, id→t_исчезновения, максимум живых одновременно)."""
    born: dict = {}
    gone: dict = {}
    seen: list = []
    t = 0.0
    max_alive = 0
    dash_left = DASH_TIME
    while dash_left > 0.0 or ps.dash_ghosts:
        if dash_left > 0.0:
            ps.spawn_dash_trail(x, 0.0, frame)
        for g in ps.dash_ghosts:
            if id(g) not in born:
                born[id(g)] = t  # силуэты рождаются только внутри рывка (проверено ниже по времени)
                seen.append(g)
        max_alive = max(max_alive, len(ps.dash_ghosts))
        ps.update(DT)
        alive_ids = {id(g) for g in ps.dash_ghosts}
        for gid in born:
            if gid not in alive_ids and gid not in gone:
                gone[gid] = t + DT
        if dash_left > 0.0:
            dash_left -= DT
        t += DT
        assert t < 2.0, "след не гаснет"
    assert all(born[id(g)] < DASH_TIME for g in seen), "силуэт родился после рывка"
    return seen, born, gone, max_alive


def test_three_or_four_silhouettes_in_one_dash() -> None:
    _init()
    ps = ParticleSystem()
    seen, born, gone, max_alive = _run_dash_trail(ps, _frame())
    assert 3 <= len(seen) <= 4, f"силуэтов за рывок: {len(seen)}"
    assert max_alive <= DASH_GHOST_MAX, max_alive


def test_each_silhouette_lives_about_0_2s_then_gone() -> None:
    _init()
    ps = ParticleSystem()
    seen, born, gone, _ = _run_dash_trail(ps, _frame())
    assert DASH_GHOST_LIFE_S == 0.20
    for g in seen:
        life = gone[id(g)] - born[id(g)]
        assert DASH_GHOST_LIFE_S - DT - EPS <= life <= DASH_GHOST_LIFE_S + DT + EPS, life
    assert ps.dash_ghosts == [], "силуэты остались после 0,2 с"


def test_no_new_silhouettes_after_dash_and_no_copies() -> None:
    _init()
    ps = ParticleSystem()
    frame = _frame()
    seen, _, _, _ = _run_dash_trail(ps, frame)
    assert all(g.frame is frame for g in seen), "силуэт должен ссылаться на готовый кадр, а не на копию"
    # после рывка без вызова след не пишется
    for _ in range(30):
        ps.update(DT)
    assert ps.dash_ghosts == []


def test_silhouette_alpha_fades_with_life() -> None:
    _init()
    ps = ParticleSystem()
    target = pygame.Surface((64, 64))
    frame = _frame(20)
    ps.dash_ghosts = [DashGhost(x=32.0, y=32.0, frame=frame, life=DASH_GHOST_LIFE_S)]
    target.fill((0, 0, 0))
    ps.draw_dash_silhouettes(target, 0.0, 0.0)
    fresh = target.get_at((32, 32))[0]
    assert abs(fresh - DASH_GHOST_ALPHA) <= 2, fresh
    assert_frame_intact(frame, "силуэт")

    ps.dash_ghosts = [DashGhost(x=32.0, y=32.0, frame=frame, life=DASH_GHOST_LIFE_S / 2)]
    target.fill((0, 0, 0))
    ps.draw_dash_silhouettes(target, 0.0, 0.0)
    half = target.get_at((32, 32))[0]
    assert abs(half - DASH_GHOST_ALPHA / 2) <= 2, half
    assert half < fresh, "силуэт не затухает"


def test_player_ghost_restores_shared_frame_alpha() -> None:
    _init()
    frame = _frame()
    p = Player(100.0, 100.0)
    p.start_dash(1.0, 0.0)
    target = pygame.Surface((320, 240))
    p.draw(target, 0, 0, _sprites(frame), {}, None)
    assert_frame_intact(frame, "призрак рывка")
    p.dash_timer = 0.0
    p.draw(target, 0, 0, _sprites(frame), {}, None)
    assert_frame_intact(frame, "обычный кадр")


class _Rec:
    """Подмена SoundManager: запоминает вызовы воспроизведения."""

    def __init__(self) -> None:
        self.calls: list = []

    def play(self, name: str, volume: float = 1.0) -> None:
        self.calls.append(("play", name, volume))

    def play_fx(self, name: str, volume: float = 1.0) -> None:
        self.calls.append(("play_fx", name, volume))


class _Stub:
    """Минимальный «игрок» для Game._update_dash_fx: только поля, которые метод читает."""

    def __init__(self, player: Player) -> None:
        self.player = player
        self.sound = _Rec()
        self._dash_fx_key = None


def _dash_once(stub: _Stub, p: Player) -> None:
    keys = pygame.key.get_pressed()
    t = 0.0
    while p.dash_timer > 0.0:
        p.update(DT, keys, (p.x, p.y), 4000, 4000, [])
        M.Game._update_dash_fx(stub)  # как в кадре игры: после player.update
        t += DT
    assert t > 0.0


def test_whoosh_is_one_shot_per_dash() -> None:
    _init()
    p = Player(400.0, 400.0)
    stub = _Stub(p)
    M.Game._update_dash_fx(stub)  # до рывка — тишина
    assert stub.sound.calls == []
    p.start_dash(1.0, 0.0)
    _dash_once(stub, p)
    assert stub.sound.calls == [("play_fx", "dash", 0.5)], stub.sound.calls
    # кадры после рывка звук не повторяют
    for _ in range(20):
        M.Game._update_dash_fx(stub)
    assert len(stub.sound.calls) == 1
    # второй рывок — второй и только один звук
    p.dash_timer = 0.0
    p.dash_charges = 2
    assert p.start_dash(0.0, 1.0)
    _dash_once(stub, p)
    assert len(stub.sound.calls) == 2
    assert all(c[0] == "play_fx" for c in stub.sound.calls), "взмах должен идти через play_fx (не забирает канал)"


def test_whoosh_not_bound_to_keypress_path() -> None:
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"),
               encoding="utf-8").read()
    assert 'sound.play("dash")' not in src, "звук рывка должен идти из _update_dash_fx, а не из клавиши"


def test_whoosh_is_quiet_and_decays() -> None:
    _init()
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    sm = SoundManager()
    snd = sm.sounds["dash"]
    arr = pygame.sndarray.array(snd).astype(np.float64)
    mono = arr.mean(axis=1)
    n = len(mono)
    assert abs(n / 44100.0 - DASH_WHOOSH_S) < 0.01, n
    peak = float(np.max(np.abs(mono)))
    assert 0.0 < peak <= 0.30 * 32767 * 1.01, peak
    q = n // 4
    first = float(np.sqrt(np.mean(mono[:q] ** 2)))
    last = float(np.sqrt(np.mean(mono[-q:] ** 2)))
    assert first > last * 2.0, (first, last)


def test_whoosh_does_not_touch_global_rng() -> None:
    np.random.seed(12345)
    state = np.random.get_state()
    out = _whoosh(2000, 1400.0, 280.0, 0x0DA5)
    after = np.random.get_state()
    assert out.shape == (2000,)
    assert state[0] == after[0] and np.array_equal(state[1], after[1]) and state[2] == after[2]


def _record_circles(fn) -> list:
    """Цвета всех pygame.draw.circle за вызов fn (в порядке вызова, без альфы кольца)."""
    calls: list = []
    orig = pygame.draw.circle

    def rec(surf, color, center, radius, *a, **k):
        calls.append(tuple(color)[:3])
        return orig(surf, color, center, radius, *a, **k)

    pygame.draw.circle = rec
    try:
        fn()
    finally:
        pygame.draw.circle = orig
    return calls


DASH_COLOR = (110, 210, 255)


def test_layer_order_only_dash_trail_moves_before_player() -> None:
    _init()
    ps = ParticleSystem()
    surf = pygame.Surface((320, 240))
    # прочие эффекты с уникальными цветами: порядок их отрисовки должен остаться прежним
    ps.particles.append(Particle(x=50.0, y=50.0, vx=0.0, vy=0.0, radius=6.0, color=(1, 2, 3), life=0.3,
                                 max_life=0.3, drag=0.0))
    ps.particles.append(Particle(x=60.0, y=60.0, vx=0.0, vy=0.0, radius=20.0, color=(4, 5, 6), life=0.3,
                                 max_life=0.3, drag=0.0, kind="ring"))
    ps.spawn_dash_trail(100.0, 100.0)
    ps.particles.append(Particle(x=70.0, y=70.0, vx=0.0, vy=0.0, radius=5.0, color=(7, 8, 9), life=0.3,
                                 max_life=0.3, drag=0.0))
    ps.spawn_dash_trail(110.0, 100.0, None)  # второй след без силуэта: тоже частица следа
    dash_cnt = sum(1 for p in ps.particles if p.kind == "dash")
    assert dash_cnt == 2

    later = _record_circles(lambda: ps.draw_particles(surf, 0.0, 0.0))
    assert DASH_COLOR not in later, "частица следа не должна рисоваться в общем проходе"
    assert later == [(1, 2, 3), (4, 5, 6), (7, 8, 9)], later

    early = _record_circles(lambda: ps.draw_dash_under_player(surf, 0.0, 0.0))
    assert early.count(DASH_COLOR) == 2, early
    assert set(early) == {DASH_COLOR}, "в проход до игрока попали чужие эффекты"


def test_main_draws_dash_pass_before_player() -> None:
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py"),
               encoding="utf-8").read()
    i_dash = src.index("self.particles.draw_dash_under_player(self.screen, cx, cy)")
    i_player = src.index("self.player.draw(self.screen, cx, cy")
    i_parts = src.index("self.particles.draw_particles(self.screen, cx, cy)")
    assert i_dash < i_player < i_parts, (i_dash, i_player, i_parts)


def main() -> None:
    test_three_or_four_silhouettes_in_one_dash()
    test_each_silhouette_lives_about_0_2s_then_gone()
    test_no_new_silhouettes_after_dash_and_no_copies()
    test_silhouette_alpha_fades_with_life()
    test_player_ghost_restores_shared_frame_alpha()
    test_whoosh_is_one_shot_per_dash()
    test_whoosh_not_bound_to_keypress_path()
    test_whoosh_is_quiet_and_decays()
    test_whoosh_does_not_touch_global_rng()
    test_layer_order_only_dash_trail_moves_before_player()
    test_main_draws_dash_pass_before_player()
    print("OK: test_dash_trail 11/11")


if __name__ == "__main__":
    main()
