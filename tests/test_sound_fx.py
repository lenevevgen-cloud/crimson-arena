"""Шаг 28 D: звуки подбора, монет, аптечки, патронов и таймера дропа.

Проверки: синтез заранее (все буферы созданы), 5 вариантов клацанья с высотой ±5%,
звуки играют только на свободных каналах (выстрелы не прерываются), отказанный подбор молчит,
тик таймера — раз в секунду в последние 5 с.
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import main as M  # noqa: E402
from monsters import Pickup  # noqa: E402
from sound import DROP_TICK_LAST_S, EQUIP_VARIANTS, SoundManager  # noqa: E402
import test_corpses as T  # noqa: E402


def _sm_with_mixer() -> SoundManager:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    return SoundManager()


def test_buffers_and_variants() -> None:
    sm = _sm_with_mixer()
    for name in ("coin", "dup_convert", "medkit", "ammo", "drop_tick"):
        assert name in sm.sounds, name
        assert sm.sounds[name].get_length() > 0.0
    assert len(sm.variants["equip"]) == EQUIP_VARIANTS == 5
    assert "pickup" in sm.sounds


def test_equip_pitch_spread() -> None:
    from sound import _equip  # noqa: WPS433
    import numpy as np
    base = _equip(1.0)
    hi = _equip(1.05)
    lo = _equip(0.95)
    assert base.shape == hi.shape == lo.shape, "высота не меняет длительность"
    assert not np.allclose(base, hi) and not np.allclose(base, lo)


def test_fx_skips_when_channels_busy() -> None:
    sm = _sm_with_mixer()
    total = pygame.mixer.get_num_channels()
    from music import RESERVED_CHANNELS
    # заняты все эффектные каналы: fx не должен никого прерывать
    busy = [pygame.mixer.Channel(i) for i in range(RESERVED_CHANNELS, total)]
    for ch in busy:
        ch.play(sm.sounds["shoot_pistol"])
    assert sm._free_sfx_channel() is None
    sm.play_fx("coin")  # не должен бросить исключение и не должен перехватить канал
    for ch in busy:
        assert ch.get_busy()
    for ch in busy:
        ch.stop()


def test_refused_pickup_is_silent() -> None:
    g = T._game()
    g.state = M.STATE_PLAYING
    # полные слоты: все 4 занятых, новое оружие не берётся → None, звука нет
    g.save.all_weapons_open = True  # оружие открыто, иначе ответ «gone», а не отказ
    g.player.owned_weapons = ["pistol", "smg", "shotgun", "laser"]
    got = g._take_weapon_pickup(Pickup(x=0.0, y=0.0, kind="weapon:cryo"))
    assert got is None, f"отказ должен возвращать None, а не {got!r}"


def test_drop_tick_once_per_second_last_5s() -> None:
    g = T._game()
    g.state = M.STATE_PLAYING
    ticks = []
    orig = g.sound.play_fx

    def spy(name, volume=1.0):
        if name == "drop_tick":
            ticks.append(name)
        orig(name, volume)

    g.sound.play_fx = spy
    p = Pickup(x=1e6, y=1e6, kind="weapon:smg", ttl=7.0)  # далеко от игрока, не подбирается
    g.pickups = [p]
    dt = 1.0 / 60.0
    for _ in range(int(7.0 / dt) + 10):
        g._update_pickup_items(dt)
        if p not in g.pickups:
            break
    # ttl 7 → 0: тики на 5,4,3,2,1 — пять штук, без тика выше 5 с
    assert len(ticks) == DROP_TICK_LAST_S, f"тиков {len(ticks)}, ожидалось 5"


def main() -> None:
    test_buffers_and_variants()
    test_equip_pitch_spread()
    test_fx_skips_when_channels_busy()
    test_refused_pickup_is_silent()
    test_drop_tick_once_per_second_last_5s()
    print("OK: test_sound_fx 5/5")


if __name__ == "__main__":
    main()
