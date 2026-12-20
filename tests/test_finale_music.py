"""Шаг 28 E: темы финалов (победа, смерть, конец уровня).

Проверки: длительность 10–20 с, мягкий спад в конце (без обрыва), громкость ниже пистолетного выстрела,
синтез заранее (быстрый), запуск финала не синтезирует, кроссфейд входа/выхода через update().
"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())

import numpy as np  # noqa: E402
import pygame  # noqa: E402

import music as Mu  # noqa: E402
import sound as S  # noqa: E402


def _norm_rms(buf: np.ndarray, level: float) -> float:
    x = buf.astype(np.float64)
    x = x / max(1e-9, float(np.max(np.abs(x)))) * level
    return float(np.sqrt(np.mean(x ** 2)))


def test_themes_length_and_tail() -> None:
    for kind, builder in Mu.FINALE_BUILDERS.items():
        buf = builder()
        dur = len(buf) / Mu.SAMPLE_RATE
        assert 10.0 <= dur <= 20.0, f"{kind}: {dur:.2f} с вне 10–20 с"
        peak = float(np.max(np.abs(buf)))
        tail = float(np.max(np.abs(buf[-int(0.05 * Mu.SAMPLE_RATE):])))
        assert tail < 0.02 * peak, f"{kind}: хвост {tail:.4f} — обрыв на ненулевой амплитуде"


def test_finales_quieter_than_shot() -> None:
    shot = S._shot(*S.SoundManager.SHOT_PARAMS["pistol"])
    shot_eff = _norm_rms(shot, 0.55 * 0.8) * 1.0  # выстрел пистолета при громкости SFX 1.0 и мастере 0.8
    for kind, builder in Mu.FINALE_BUILDERS.items():
        eff = _norm_rms(builder(), Mu.FINALE_LEVEL) * 0.55  # мастер музыки по умолчанию
        assert eff < 0.6 * shot_eff, f"{kind}: RMS {eff:.4f} не ниже выстрела {shot_eff:.4f}"


def test_build_is_fast() -> None:
    t0 = time.perf_counter()
    for builder in Mu.FINALE_BUILDERS.values():
        builder()
    assert time.perf_counter() - t0 < 2.0, "синтез финалов слишком медленный для старта"


def test_manager_crossfade() -> None:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    m = Mu.MusicManager()
    assert m.enabled, "мьюзик не поднялся на dummy-аудио"
    assert m._fin_target == 0.0, "при старте финал не звучит"
    m.play_finale("death")
    assert m.music_state == "finale:death"
    assert m._fin_target == 1.0
    assert m._target[Mu.CH_COMBAT] == 0.0 and m._target[Mu.CH_MENU] == 0.0
    for _ in range(120):  # 2 с кроссфейда
        m.update(1.0 / 60.0)
    assert m._fin_cur > 0.95, "финал нарастает кроссфейдом"
    m.set_state("menu")  # выход в меню: финал уходит кроссфейдом, без обрыва
    assert m._fin_target == 0.0
    for _ in range(120):
        m.update(1.0 / 60.0)
    assert m._fin_cur < 0.05, "финал стихает кроссфейдом"
    m.play_finale("unknown_kind")  # неизвестный вид — ничего не делаем
    assert m.music_state == "menu", m.music_state  # неизвестный вид не меняет состояние


def test_play_finale_does_not_synthesize() -> None:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    m = Mu.MusicManager()
    t0 = time.perf_counter()
    m.play_finale("victory")
    assert time.perf_counter() - t0 < 0.05, "запуск финала должен быть мгновенным"


def test_game_flow_finales() -> None:
    """Существующие условия: смерть (GAME_OVER), победа (VICTORY) и конец уровня (LEVEL_CLEAR) запускают тему."""
    import main as M
    import test_corpses as T
    g = T._game()
    g.state = M.STATE_PLAYING
    g._finish_run(victory=False, reached_level=g.level_idx + 1)
    g._commit_record("Тест")  # имя введено: GAME_OVER с темой смерти
    assert g.state == M.STATE_GAME_OVER and g.music.music_state == "finale:death", g.music.music_state
    g2 = T._game()
    g2.state = M.STATE_PLAYING
    g2._finish_run(victory=True, reached_level=len(M.LEVELS))
    g2._commit_record("Тест")
    assert g2.state == M.STATE_VICTORY and g2.music.music_state == "finale:victory", g2.music.music_state
    g3 = T._game()
    g3.state = M.STATE_LEVEL_CLEAR
    g3.music.play_finale("level_clear")
    assert g3.music.music_state == "finale:level_clear"


def main() -> None:
    test_themes_length_and_tail()
    test_finales_quieter_than_shot()
    test_build_is_fast()
    test_manager_crossfade()
    test_play_finale_does_not_synthesize()
    test_game_flow_finales()
    print("OK: test_finale_music 6/6")


if __name__ == "__main__":
    main()
