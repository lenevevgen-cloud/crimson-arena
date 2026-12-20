"""
Модуль music.py — процедурный динамический саундтрек Crimson Arena.

Вся музыка генерируется в рантайме через numpy (аудио-буферы, без файлов):
секвенсор в ля-миноре, 124 BPM, единый темп и лад для всех слоёв.

Слои (каждый — зацикленный буфер на своём канале микшера):
    menu    — эмбиент меню: дрон с дыханием, пэд Am<->F, колокольчики
              (24 такта ≈ 46 с, зацикленный без стыка, тише эффектов);
    combat  — драйвовый ритм: бочка на четвертях, хэт на 16-х,
              бас-линия 8 шагов, арпеджио в минорной гамме (2 такта);
    tension — напряжённый слой для волн с танками/боссом: дрон с тритоном,
              томы, райзер — играет ПОВЕРХ combat-слоя (2 такта);
    sting   — финальный аккорд при победе (одноразовый).

Кроссфейды: все лупы звучат постоянно с громкостью 0, set_state() задаёт
целевые громкости, update(dt) плавно ведёт к ним громкости каналов.

Музыка занимает ЗАРЕЗЕРВИРОВАННЫЕ каналы 0..3, поэтому SoundManager
(боевые звуки) получает только незарезервированные каналы и музыка
их не перекрывает; у музыки отдельный мастер-регулятор громкости.

Интеграция в main.py:
1) ДО pygame.init() вызвать music.pre_init();
2) после инициализации создать MusicManager();
3) в игровом цикле вызывать music.update(dt);
4) set_state("menu"/"combat"/"tension") по состоянию игры,
   play_victory() при победе.
"""

from __future__ import annotations

import math
import random
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pygame

try:  # sndarray доступен только при установленном numpy
    import pygame.sndarray as _sndarray
    _NUMPY_OK = True
except ImportError:  # pragma: no cover
    _sndarray = None
    _NUMPY_OK = False

# --- Единый темп и лад: ля-минор, 124 BPM ---
SAMPLE_RATE = 44100
BPM = 124.0
BEAT = 60.0 / BPM    # четверть ~0.4839 с
STEP = BEAT / 4.0    # 16-я доля
BAR = BEAT * 4.0     # такт ~1.9355 с
LOOP_BARS = 2        # лупы combat/tension — 2 такта
MENU_BARS = 24      # эмбиент-луп меню — 24 такта ≈ 46 с (30–60 с по ТЗ)
MENU_LEVEL = 0.20   # пиковая громкость слоя меню при синтезе: тише эффектов (RMS ≈ 40 % от SFX)

# Частоты нот (ля-минор; Ds3 — тритон для слоя напряжения, Cs* — пикардийская
# терция финального мажорного аккорда победы)
N: Dict[str, float] = {
    "A1": 55.00, "E2": 82.41, "F2": 87.31, "G2": 98.00, "A2": 110.00,
    "B2": 123.47, "C3": 130.81, "D3": 146.83, "Ds3": 155.56, "E3": 164.81,
    "F3": 174.61, "G3": 196.00, "A3": 220.00, "B3": 246.94, "C4": 261.63,
    "Cs4": 277.18, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00,
    "A4": 440.00, "C5": 523.25, "Cs5": 554.37, "E5": 659.25, "A5": 880.00,
}

# Бас-линия: 8 шагов (8-е доли) на такт — остов боевого лупа
BASS_LINE: List[str] = ["A2", "A2", "C3", "A2", "G2", "G2", "E2", "G2"]

# Арпеджио на 16-х: такт 1 — Am, такт 2 — F (iv ступень) для движения
ARP_BAR1: List[str] = ["A3", "C4", "E4", "G4"]
ARP_BAR2: List[str] = ["F3", "A3", "C4", "F4"]

# Меню: пэд Am в первой половине петли, F — во второй (плавный переход по всей петле)
MENU_CHORD_AM: List[str] = ["A3", "C4", "E4"]
MENU_CHORD_F: List[str] = ["F3", "A3", "C4"]

# Редкие колокольчики меню: (такт, нота) — неравномерно, чтобы не было ритма
MENU_ACCENTS: List[Tuple[float, str]] = [
    (1.5, "E5"), (4.25, "A4"), (7.0, "C5"), (9.5, "G4"), (12.75, "E5"),
    (15.0, "A4"), (17.5, "C5"), (20.25, "A5"), (22.0, "E5"),
]
# Глухие удары-акценты меню: такты, на которых звучит низкий том
MENU_TOM_BARS: List[int] = [0, 8, 16]

# Томы слоя напряжения: (такт 0/1, доля, частота)
TENSION_TOMS: List[Tuple[int, int, float]] = [
    (0, 10, 98.0), (0, 14, 73.42), (1, 6, 110.0), (1, 10, 82.41), (1, 14, 73.42),
]

# Дрон напряжения: A1 + E2 + тритон Ds3 (тревога, но в рамках 124 BPM)
TENSION_DRONE = ["A1", "E2", "Ds3"]

# Финальный аккорд победы: A-мажор (пикардийская терция)
VICTORY_ARP = ["A3", "Cs4", "E4", "A4"]
VICTORY_CHORD = ["A2", "A3", "Cs4", "E4", "A4"]

# --- Финалы (шаг 28 E): одноразовые темы на существующих условиях завершения ---
# victory — победа (последний уровень), death — смерть (GAME_OVER), level_clear — конец уровня (LEVEL_CLEAR).
# Новых условий нет. Длительность 10–20 с по ТЗ; «один проход», без зацикливания.
FINALE_DUR = {"victory": 14.0, "death": 13.0, "level_clear": 11.0}
# Пик темы финала до мастер-громкости музыки. 0.25 (боевой слой — 0.85): эффективный RMS темы
# (×0.55 мастер музыки) ≈ 40–48 % от RMS пистолетного выстрела (≈0.074), как у меню (~40 % от SFX).
# Замер: s25/finale_measure_28e.py; проверка в tests/test_finale_music.py. Подбирать по RMS, не на глаз.
FINALE_LEVEL = 0.25
# Спад в конце темы: плавный, без обрыва на ненулевой амплитуде
FINALE_TAIL_S = 2.5

# --- Каналы микшера: музыка 0..3, боевые звуки — все остальные ---
# Канал CH_STING (3) — финалы; старый одноразовый стинг победы заменён темой victory.
CH_MENU, CH_COMBAT, CH_TENSION, CH_STING = 0, 1, 2, 3
# Шаг 29 E: 4 стема адаптивной музыки боя на каналах 4..7 (зарезервированы, см. CH_STEM0)
RESERVED_CHANNELS = 8

_rng = np.random.default_rng(1234)


# ----------------------------------------------------------------------
# Низкоуровневый DSP: осцилляторы, огибающие, ударные
# ----------------------------------------------------------------------
def _sr(dur: float) -> int:
    """Длительность в секундах -> число сэмплов."""
    return max(1, int(dur * SAMPLE_RATE))


def _env(n: int, attack: float, release: float) -> np.ndarray:
    """Огибающая attack/sustain/release."""
    env = np.ones(n, dtype=np.float32)
    a = min(n, max(1, int(attack * SAMPLE_RATE)))
    r = min(n, max(1, int(release * SAMPLE_RATE)))
    env[:a] = np.linspace(0.0, 1.0, a, dtype=np.float32)
    env[-r:] *= np.linspace(1.0, 0.0, r, dtype=np.float32)
    return env


def _osc(freq: float, dur: float, wave: str = "sine", vol: float = 1.0,
         detune: float = 0.0) -> np.ndarray:
    """Осциллятор: sine / tri / saw / sq / noise."""
    n = _sr(dur)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    f = freq * (1.0 + detune)
    ph = 2.0 * math.pi * f * t
    if wave == "sine":
        w = np.sin(ph)
    elif wave == "tri":
        w = (2.0 / math.pi) * np.arcsin(np.sin(ph))
    elif wave == "saw":
        w = 2.0 * ((f * t) % 1.0) - 1.0
    elif wave == "sq":
        w = np.sign(np.sin(ph)) * 0.6
    else:  # noise
        w = _rng.uniform(-1.0, 1.0, n).astype(np.float32)
    return (w * vol).astype(np.float32)


def _lowpass(x: np.ndarray, fc: float = 700.0) -> np.ndarray:
    """Грубый lowpass скользящим средним (хватает для баса/дрона)."""
    k = max(2, int(SAMPLE_RATE / fc))
    kernel = np.ones(k, dtype=np.float32) / k
    return np.convolve(x, kernel, mode="same").astype(np.float32)


def _mix(buf: np.ndarray, offset_s: float, sample: np.ndarray, vol: float = 1.0) -> None:
    """Подмешивает sample в buf начиная с offset_s (с обрезкой по краю)."""
    i0 = int(offset_s * SAMPLE_RATE)
    if i0 < 0 or i0 >= len(buf):
        return
    i1 = min(len(buf), i0 + len(sample))
    buf[i0:i1] += sample[: i1 - i0] * vol


def _kick() -> np.ndarray:
    """Бочка: синус с падающей частотой 160->42 Гц."""
    n = _sr(0.16)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    freq = 160.0 * np.exp(-t * 22.0) + 42.0
    ph = 2.0 * math.pi * np.cumsum(freq) / SAMPLE_RATE
    return (np.sin(ph) * np.exp(-t * 16.0)).astype(np.float32)


def _hat(open_hat: bool = False) -> np.ndarray:
    """Хэт: дифференцированный шум (highpass) с быстрым спадом."""
    dur = 0.09 if open_hat else 0.035
    n = _sr(dur)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    noise = _rng.uniform(-1.0, 1.0, n).astype(np.float32)
    hp = np.diff(noise, prepend=0.0)
    decay = 10.0 if open_hat else 30.0
    return (hp * np.exp(-t * decay) * 0.5).astype(np.float32)


def _snare() -> np.ndarray:
    """Малый барабан: шум + тональная сердцевина 190 Гц."""
    n = _sr(0.14)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    noise = _rng.uniform(-1.0, 1.0, n).astype(np.float32) * np.exp(-t * 20.0) * 0.7
    tone = np.sin(2.0 * math.pi * 190.0 * t) * np.exp(-t * 26.0) * 0.5
    return (noise + tone).astype(np.float32)


def _tom(freq: float) -> np.ndarray:
    """Том: как бочка, но ниже и длиннее."""
    n = _sr(0.30)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    f = freq * 1.8 * np.exp(-t * 9.0) + freq
    ph = 2.0 * math.pi * np.cumsum(f) / SAMPLE_RATE
    return (np.sin(ph) * np.exp(-t * 8.0) * 0.9).astype(np.float32)


def _bass_note(freq: float, dur: float) -> np.ndarray:
    """Бас: пила через lowpass + суб-синус октавой ниже."""
    saw = _osc(freq, dur, "saw", 0.85) + _osc(freq * 0.5, dur, "sine", 0.5)
    lp = _lowpass(saw, 620.0)
    return (lp * _env(len(lp), 0.004, min(0.07, dur * 0.4))).astype(np.float32)


def _arp_note(freq: float, dur: float) -> np.ndarray:
    """Арпеджио: щипок — треугольник + лёгкая пила, быстрый спад."""
    w = _osc(freq, dur, "tri", 0.7) + _osc(freq, dur, "saw", 0.18, detune=0.004)
    t = np.arange(len(w), dtype=np.float32) / SAMPLE_RATE
    return (w * np.exp(-t * 10.0) * _env(len(w), 0.002, 0.02)).astype(np.float32)


def _bell(freq: float, dur: float = 1.5) -> np.ndarray:
    """Колокольчик: синус + негармонический обертон."""
    w = _osc(freq, dur, "sine", 0.6) + _osc(freq * 2.01, dur, "sine", 0.2)
    t = np.arange(len(w), dtype=np.float32) / SAMPLE_RATE
    return (w * np.exp(-t * 2.4)).astype(np.float32)


def _pad(freqs: List[float], dur: float, vol: float = 0.5) -> np.ndarray:
    """Эмбиент-пэд: расстроенные пары синусов с медленной атакой и тремоло."""
    n = _sr(dur)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    out = np.zeros(n, dtype=np.float32)
    for f in freqs:
        out += _osc(f, dur, "sine", 0.5)
        out += _osc(f, dur, "tri", 0.22, detune=0.003)
    tremolo = 1.0 + 0.12 * np.sin(2.0 * math.pi * 0.45 * t)
    return (out * vol * tremolo * _env(n, 1.1, 1.4)).astype(np.float32)


def _drone(freqs: List[float], dur: float) -> np.ndarray:
    """Тревожный дрон: низкие пилы через lowpass, медленная атака."""
    n = _sr(dur)
    out = np.zeros(n, dtype=np.float32)
    for i, f in enumerate(freqs):
        vol = 0.4 if i < 2 else 0.22  # тритон тише — только привкус тревоги
        out += _osc(f, dur, "saw", vol, detune=0.006)
        out += _osc(f, dur, "saw", vol * 0.8, detune=-0.006)
    lp = _lowpass(out, 320.0)
    return (lp * _env(n, 0.9, 1.0) * 0.8).astype(np.float32)


def _riser(dur: float) -> np.ndarray:
    """Нарастающий шумовой райзер (напряжение перед кульминацией лупа)."""
    n = _sr(dur)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    noise = _rng.uniform(-1.0, 1.0, n).astype(np.float32)
    hp = np.diff(noise, prepend=0.0)
    ramp = np.linspace(0.0, 1.0, n, dtype=np.float32) ** 2.0
    return (hp * ramp * 0.14).astype(np.float32)


_SOUND_CACHE: Dict[str, "pygame.mixer.Sound"] = {}  # синтез один раз на процесс (шаг 29б)


def _cached_sound(key: str, build: Callable[[], np.ndarray], level: Optional[float] = None) -> "pygame.mixer.Sound":
    """Синтез и конвертация в Sound один раз на процесс: Sound не меняется после создания (громкость — у каналов).

    В игре MusicManager создаётся один раз; в тестах Game() создаётся сотни раз, а синтез стоит ~1.9 с."""
    snd = _SOUND_CACHE.get(key)
    if snd is None:
        mono = build()
        snd = _to_sound(mono) if level is None else _to_sound(mono, level)
        _SOUND_CACHE[key] = snd
    return snd


def _to_sound(mono: np.ndarray, level: float = 0.85) -> "pygame.mixer.Sound":
    """Нормализует моно-буфер до пика level и превращает в стерео-Sound (int16)."""
    peak = float(np.max(np.abs(mono))) if len(mono) else 1.0
    mono = mono / max(1e-6, peak) * level
    pcm = (mono * 32767.0).astype(np.int16)
    stereo = np.column_stack((pcm, pcm))
    return _sndarray.make_sound(np.ascontiguousarray(stereo))


# ----------------------------------------------------------------------
# Сборка лупов секвенсора (ля-минор, 124 BPM — единые для всех слоёв)
# ----------------------------------------------------------------------
def _periodic_freq(freq: float, loop_s: float) -> float:
    """Частота, кратная 1/длине петли: синус ровно укладывается в петлю без щелчка на стыке."""
    return round(freq * loop_s) / loop_s


def _wrap_mix(buf: np.ndarray, offset_s: float, sample: np.ndarray, vol: float = 1.0) -> None:
    """Подмешивает sample в циклический буфер: хвост события переходит в начало петли."""
    size = len(buf)
    i0 = int(round(offset_s * SAMPLE_RATE)) % size
    idx = (i0 + np.arange(len(sample))) % size
    buf[idx] += sample * vol


def _build_menu_mono() -> np.ndarray:
    """
    Эмбиент меню, MENU_BARS тактов (≈46 с), зацикленный без стыка:
      - дрон A1 + E2 + A2 с медленным «дыханием» (3 периода на петлю);
      - пэд Am <-> F: плавный переход по всей петле, мягкое тремоло;
      - тихий «воздух» — шум, сглаженный в FFT (циклически);
      - редкие колокольчики и глухие удары-акценты.
    Все синусы кратны длине петли, огибающие периодичны, события подмешиваются
    циклически — поэтому конец петли стыкуется с её началом.
    """
    size = _sr(MENU_BARS * BAR)
    loop_s = size / SAMPLE_RATE
    t = np.arange(size, dtype=np.float64) / SAMPLE_RATE
    cyc = 2.0 * math.pi / loop_s  # угловая скорость одного цикла петли

    def sine(freq: float, vol: float) -> np.ndarray:
        return vol * np.sin(2.0 * math.pi * _periodic_freq(freq, loop_s) * t)

    buf = np.zeros(size, dtype=np.float64)

    # 1) дрон с дыханием: 3 периода огибающей за петлю
    breath = 0.72 + 0.28 * np.sin(3.0 * cyc * t)
    drone = sine(N["A1"], 0.30) + sine(N["E2"], 0.15) + sine(N["A2"], 0.07)
    buf += drone * breath

    # 2) пэд Am <-> F: g_am = 1 в начале петли, 0 в середине, снова 1 в конце
    g_am = 0.5 + 0.5 * np.cos(cyc * t)
    g_f = 1.0 - g_am
    shimmer = 0.88 + 0.12 * np.sin(5.0 * cyc * t)
    pad_am = sum(sine(N[n], 0.05) for n in MENU_CHORD_AM)
    pad_f = sum(sine(N[n], 0.05) for n in MENU_CHORD_F)
    buf += (pad_am * g_am + pad_f * g_f) * shimmer

    # 3) «воздух»: шум с низкочастотным фильтром в спектре (стык цикличен по построению)
    rng = np.random.default_rng(777)  # свой генератор: слои боя и напряжения не меняются
    spec = np.fft.rfft(rng.uniform(-1.0, 1.0, size))
    freqs = np.fft.rfftfreq(size, d=1.0 / SAMPLE_RATE)
    spec *= 1.0 / (1.0 + (freqs / 320.0) ** 4)
    air = np.fft.irfft(spec, n=size)
    air /= max(1e-9, float(np.max(np.abs(air))))
    buf += air * (0.5 + 0.5 * np.sin(2.0 * cyc * t)) * 0.10

    # 4) редкие акценты: колокольчики и глухие удары
    for bar, note in MENU_ACCENTS:
        _wrap_mix(buf, bar * BAR, _bell(N[note], 2.2), 0.16)
    for bar in MENU_TOM_BARS:
        _wrap_mix(buf, bar * BAR, _tom(55.0), 0.12)
    return buf.astype(np.float32)


def _build_combat_mono() -> np.ndarray:
    """Боевой луп 2 такта: бочка-четверти, хэт на 16-х, бас 8 шагов, арпеджио."""
    dur = LOOP_BARS * BAR
    buf = np.zeros(_sr(dur), dtype=np.float32)
    for bar in range(LOOP_BARS):
        base = bar * BAR
        for beat in range(4):  # бочка на каждую четверть
            _mix(buf, base + beat * BEAT, _kick(), 1.0)
        for s in (4, 12):  # снейр на 2-ю и 4-ю доли
            _mix(buf, base + s * STEP, _snare(), 0.8)
        for s in range(16):  # хэт на всех 16-х, акцент на четвертях
            acc = 0.55 if s % 4 == 0 else 0.28
            _mix(buf, base + s * STEP, _hat(open_hat=(s == 14)), acc)
        for e in range(8):  # бас-линия 8 шагов (8-е доли)
            _mix(buf, base + e * BEAT * 0.5, _bass_note(N[BASS_LINE[e]], BEAT * 0.46), 0.95)
        arp = ARP_BAR1 if bar == 0 else ARP_BAR2
        for s in range(16):  # арпеджио 16-ми по минорной гамме
            _mix(buf, base + s * STEP, _arp_note(N[arp[s % 4]], STEP * 0.95), 0.5)
    return buf


def _seam_fade(buf: np.ndarray, fade_s: float = 0.03) -> np.ndarray:
    """Короткий спад к нулю на обоих концах петли: стык без щелчка даже у слоя с нарастанием."""
    f = min(len(buf) // 2, _sr(fade_s))
    buf[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    buf[:f] *= np.linspace(0.0, 1.0, f, dtype=np.float32)
    return buf


def _build_tension_mono() -> np.ndarray:
    """Слой напряжения: дрон с тритоном, томы, райзер. Играет поверх combat."""
    dur = LOOP_BARS * BAR
    buf = np.zeros(_sr(dur), dtype=np.float32)
    _mix(buf, 0.0, _drone([N[n] for n in TENSION_DRONE], dur), 0.6)
    for bar, step, freq in TENSION_TOMS:
        _mix(buf, bar * BAR + step * STEP, _tom(freq), 0.75)
    for s in range(0, LOOP_BARS * 16, 4):  # нервные открытые хэты между четвертями
        _mix(buf, (s + 2) * STEP, _hat(open_hat=True), 0.3)
    _mix(buf, 0.0, _riser(dur), 1.0)
    # райзер заканчивается на пике, а в начале тишина: без спада на стыке был бы щелчок (замер: 0.46 шага)
    return _seam_fade(buf)


def _fade_tail(buf: np.ndarray, secs: float) -> np.ndarray:
    """Линейный спад последних secs секунд: тема заканчивается мягко, а не обрывом."""
    f = min(len(buf), _sr(secs))
    buf[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return buf


def _build_finale_victory_mono() -> np.ndarray:
    """Победа, 14 с: удар и восходящий мажорный ход (старый мотив), пэды A–F–A, колокольчики, мягкий хвост."""
    buf = np.zeros(_sr(FINALE_DUR["victory"]), dtype=np.float32)
    _mix(buf, 0.0, _tom(55.0), 1.0)                       # удар «в грудь»
    for i, note in enumerate(VICTORY_ARP):                # восходящий ход
        _mix(buf, 0.06 + i * 0.16, _bell(N[note], 1.2), 0.55)
    _mix(buf, 0.70, _pad([N[n] for n in VICTORY_CHORD], 3.2, 0.6), 1.0)   # A
    _mix(buf, 3.90, _pad([N[n] for n in ("F3", "A3", "C4", "F4")], 3.2, 0.55), 1.0)  # F (iv)
    _mix(buf, 7.10, _tom(73.42), 0.7)
    _mix(buf, 7.10, _pad([N[n] for n in VICTORY_CHORD], 4.2, 0.6), 1.0)   # A, финальный
    _mix(buf, 7.40, _bell(N["E5"], 1.6), 0.3)
    _mix(buf, 8.10, _bell(N["Cs5"], 1.6), 0.24)
    _mix(buf, 8.90, _bell(N["A5"], 2.0), 0.2)
    return _fade_tail(buf, FINALE_TAIL_S)


def _build_finale_death_mono() -> np.ndarray:
    """Смерть, 13 с: низкий дрон, минорные пэды Am → Dm, нисходящие колокольчики, тихий спад."""
    buf = np.zeros(_sr(FINALE_DUR["death"]), dtype=np.float32)
    _mix(buf, 0.0, _drone([N["A1"], N["E2"]], FINALE_DUR["death"]), 0.5)
    _mix(buf, 0.0, _pad([N[n] for n in MENU_CHORD_AM], 6.5, 0.5), 1.0)   # Am
    _mix(buf, 6.5, _pad([N[n] for n in ("D3", "F3", "A3")], 6.5, 0.5), 1.0)  # Dm
    for t, note, vol in ((0.5, "E4", 0.4), (2.6, "C4", 0.36), (4.6, "A3", 0.32), (7.2, "E3", 0.3)):
        _mix(buf, t, _bell(N[note], 2.2), vol)
    return _fade_tail(buf, FINALE_TAIL_S)


def _build_finale_level_clear_mono() -> np.ndarray:
    """Конец уровня, 11 с: светлый до-мажор (C → G → C), восходящие колокольчики, мягкий спад."""
    buf = np.zeros(_sr(FINALE_DUR["level_clear"]), dtype=np.float32)
    _mix(buf, 0.0, _pad([N[n] for n in ("C3", "G3", "C4", "E4")], 4.6, 0.5), 1.0)   # C
    _mix(buf, 4.6, _pad([N[n] for n in ("G3", "B3", "D4", "G4")], 3.4, 0.5), 1.0)   # G
    _mix(buf, 8.0, _pad([N[n] for n in ("C3", "G3", "C4", "E4")], 3.2, 0.5), 1.0)   # C
    for i, note in enumerate(("C4", "E4", "G4", "C5")):
        _mix(buf, 0.1 + i * 0.2, _bell(N[note], 1.0), 0.42)
    return _fade_tail(buf, FINALE_TAIL_S)


FINALE_BUILDERS = {
    "victory": _build_finale_victory_mono,
    "death": _build_finale_death_mono,
    "level_clear": _build_finale_level_clear_mono,
}


# ----------------------------------------------------------------------
# Менеджер музыки: кроссфейды слоёв по состоянию игры
# ----------------------------------------------------------------------
STATE_TARGETS: Dict[str, Dict[int, float]] = {
    "menu": {CH_MENU: 1.00, CH_COMBAT: 0.00, CH_TENSION: 0.00},
    "combat": {CH_MENU: 0.00, CH_COMBAT: 1.00, CH_TENSION: 0.00},
    "tension": {CH_MENU: 0.00, CH_COMBAT: 0.80, CH_TENSION: 1.00},
    "silence": {CH_MENU: 0.00, CH_COMBAT: 0.00, CH_TENSION: 0.00},
}

_FADE_SPEED = 2.2  # скорость кроссфейда: ~0.45 с до цели

# ----------------------------------------------------------------------
# Адаптивная музыка боя (шаг 29 E): 4 стема одинаковой длины, синтез на старте уровня
# ----------------------------------------------------------------------
STEM_BARS = 4            # длина стема: 4 такта ≈ 7.7 с (петля; фразы по 2 такта). Короче — дешевле синтез на старте
STEM_PEAK = 0.7          # сумма стемов нормируется к пику 0.7 (до мастер-громкости); RMS проверяется в tests/test_adaptive_music.py
STEM_NAMES = ("pad", "drums", "bass", "lead")   # пэд+саб, барабаны, бас, лид
CH_STEM0 = 4             # каналы стемов: 4..7 (CH_STING = 3)
STEM_STEP = 0.08         # громкость канала меняется не больше чем на 0.08 за тик (без щелчков)
STEM_TICK_S = 0.10       # тик громкостей стемов: раз в 100 мс
# Порог интенсивности включения стема (pad, drums, bass, lead). Порядок: pad → bass → drums → lead.
STEM_ON_AT = (0.0, 0.12, 0.30, 0.55)
STEM_HYST = 0.06         # гистерезис: стем выключается при интенсивности ниже порога на 0.06
INTENS_ATTACK = 6.0      # скорость роста интенсивности, 1/с: быстрее спада, чтобы бой ощущался сразу
INTENS_DECAY = 1.2       # скорость спада, 1/с: медленно, чтобы музыка не дёргалась между волнами
ENEMY_FULL = 14          # живых врагов для полной шкалы «толпы»
DMG_WINDOW_S = 5.0       # окно урона игрока, с (ТЗ: урон за 5 с)
DMG_FULL_FRAC = 0.5      # урон за окно = 50% max HP → полная шкала «давления»
LOW_HP_FRAC = 0.35       # HP ниже 35% — вклад «опасности» (ТЗ)
W_ENEMY, W_DMG, W_BOSS, W_LOWHP = 0.30, 0.25, 0.25, 0.20   # веса факторов, сумма 1.0
# Лид: пентатоника ля-минор (A C D E G), 4 ноты цепью Маркова по сиду уровня
LEAD_POOL = ["A4", "C5", "D4", "E4", "G4", "A5"]
# Пэд и бас по тактам: Am — F — C — G (аккорды и корни из таблицы N)
PAD_CHORDS = [["A2", "C3", "E3"], ["F2", "A2", "C3"], ["C3", "E3", "G3"], ["G2", "B2", "D3"]]
BASS_ROOTS = ["A2", "F2", "C3", "G2"]


def intensity_raw(enemies: int, dmg_frac: float, boss: bool, hp_frac: float) -> float:
    """Сырая интенсивность 0..1 из четырёх факторов: толпа, урон за 5 с, босс, HP < 35%."""
    raw = (W_ENEMY * min(1.0, enemies / ENEMY_FULL)
           + W_DMG * min(1.0, dmg_frac / DMG_FULL_FRAC)
           + W_BOSS * (1.0 if boss else 0.0)
           + W_LOWHP * (1.0 if hp_frac < LOW_HP_FRAC else 0.0))
    return max(0.0, min(1.0, raw))


def _lead_sequence(seed: int) -> List[str]:
    """4 ноты лида: цепь Маркова по пентатонике; веса переходов и старт — из локального RNG по сиду."""
    rng = random.Random(f"lead-{seed}")
    n = len(LEAD_POOL)
    rows = [[0.0 if i == j else rng.uniform(0.4, 1.6) for j in range(n)] for i in range(n)]
    seq = [0]
    for _ in range(STEM_BARS - 1):
        row = rows[seq[-1]]
        r = rng.random() * sum(row)
        acc = 0.0
        nxt = n - 1
        for j, w in enumerate(row):
            acc += w
            if r < acc:
                nxt = j
                break
        seq.append(nxt)
    return [LEAD_POOL[i] for i in seq]


def _build_stems_mono(seed: int) -> Dict[str, np.ndarray]:
    """Четыре стема одинаковой длины (STEM_BARS тактов). Сумма нормируется к пику STEM_PEAK."""
    n = _sr(STEM_BARS * BAR)
    out = {k: np.zeros(n, dtype=np.float32) for k in STEM_NAMES}
    lead = _lead_sequence(seed)
    for bar in range(STEM_BARS):
        base = bar * BAR
        chord = PAD_CHORDS[bar % len(PAD_CHORDS)]
        _mix(out["pad"], base, _pad([N[c] for c in chord], BAR * 1.02, 0.5), 1.0)
        for beat in range(4):
            _mix(out["drums"], base + beat * BEAT, _kick(), 0.9)
        for beat in (1, 3):
            _mix(out["drums"], base + beat * BEAT, _snare(), 0.6)
        for e in range(8):
            _mix(out["drums"], base + e * BEAT * 0.5, _hat(), 0.25)
        root = N[BASS_ROOTS[bar % len(BASS_ROOTS)]]
        for e in range(8):
            _mix(out["bass"], base + e * BEAT * 0.5, _bass_note(root, BEAT * 0.46), 0.8)
        _mix(out["lead"], base, _bell(N[lead[bar]], BAR * 0.9), 0.5)
    for k in STEM_NAMES:
        _seam_fade(out[k])  # стык петли без щелчка
    # нормировка общим коэффициентом: относительные уровни стемов сохраняются, сумма — пик STEM_PEAK
    total = sum(out[k] for k in STEM_NAMES)
    scale = STEM_PEAK / max(1e-6, float(np.max(np.abs(total))))
    return {k: (out[k] * scale).astype(np.float32) for k in STEM_NAMES}


_STEM_CACHE: Dict[int, Dict[str, "pygame.mixer.Sound"]] = {}


def _stem_sounds(seed: int) -> Dict[str, "pygame.mixer.Sound"]:
    """Стемы уровня как Sound (стерео int16) с кэшем по сиду; синтез — один раз на уровень."""
    cached = _STEM_CACHE.get(seed)
    if cached is not None:
        return cached
    sounds: Dict[str, "pygame.mixer.Sound"] = {}
    for name, mono in _build_stems_mono(seed).items():
        pcm = np.clip(mono * 32767.0, -32767, 32767).astype(np.int16)  # уже нормированы, без пересчёта пика
        sounds[name] = _sndarray.make_sound(np.ascontiguousarray(np.column_stack((pcm, pcm))))
    _STEM_CACHE[seed] = sounds
    return sounds


class MusicManager:
    """Динамический саундтрек: 3 зацикленных слоя + финальный аккорд."""

    def __init__(self, volume: float = 0.55) -> None:
        self.master = volume
        self.duck = 1.0
        self.enabled = False
        self.music_state = "menu"
        self._cur: Dict[int, float] = {CH_MENU: 0.0, CH_COMBAT: 0.0, CH_TENSION: 0.0}
        self._target: Dict[int, float] = dict(STATE_TARGETS["menu"])
        self._channels: Dict[int, "pygame.mixer.Channel"] = {}
        self._fin_ch: "pygame.mixer.Channel | None" = None   # канал финалов (CH_STING)
        self._fin_sounds: Dict[str, "pygame.mixer.Sound"] = {}
        self._fin_cur = 0.0      # текущая громкость финала (кроссфейд)
        self._fin_target = 0.0   # цель: 1 — финал звучит, 0 — глушим
        # адаптивные стемы боя (шаг 29 E): каналы, громкости, гейты и интенсивность
        self._stem_ch: List["pygame.mixer.Channel"] = []
        self._stem_cur: List[float] = [0.0] * len(STEM_NAMES)
        self._stem_gate: List[bool] = [False] * len(STEM_NAMES)
        self._stem_on = False    # стемы звучат только в состояниях combat/tension
        self._stem_clock = 0.0   # тик громкостей: раз в STEM_TICK_S
        self._I_raw = 0.0        # сырая интенсивность от игры
        self._I = 0.0            # сглаженная интенсивность (атака быстрее спада)
        mixer_ok = pygame.mixer.get_init() is not None
        if not mixer_ok or not _NUMPY_OK or _sndarray is None:
            return  # без звука/numpy игра работает тихо
        try:
            pygame.mixer.set_reserved(RESERVED_CHANNELS)
            sounds = {
                CH_MENU: _cached_sound("menu", _build_menu_mono, MENU_LEVEL),
                CH_COMBAT: _cached_sound("combat", _build_combat_mono),
                CH_TENSION: _cached_sound("tension", _build_tension_mono),
            }
            for ch, snd in sounds.items():
                channel = pygame.mixer.Channel(ch)
                channel.set_volume(0.0)
                channel.play(snd, loops=-1)
                self._channels[ch] = channel
            # Финалы синтезируются заранее, при старте (не во время перехода на экран результата)
            self._fin_ch = pygame.mixer.Channel(CH_STING)
            self._fin_ch.set_volume(0.0)
            self._stem_ch = [pygame.mixer.Channel(CH_STEM0 + i) for i in range(len(STEM_NAMES))]
            for ch in self._stem_ch:
                ch.set_volume(0.0)
            self._fin_sounds = {k: _cached_sound("fin_" + k, b, FINALE_LEVEL) for k, b in FINALE_BUILDERS.items()}
            self.enabled = True
            self.set_state("menu")
        except pygame.error:
            self.enabled = False

    def set_state(self, name: str) -> None:
        """Переключает целевые громкости слоёв (menu/combat/tension/silence).
        Любое обычное состояние глушит финал кроссфейдом (≈0.45 с), как и слои."""
        self.music_state = name
        targets = STATE_TARGETS.get(name, STATE_TARGETS["menu"])
        for ch in (CH_MENU, CH_COMBAT, CH_TENSION):
            self._target[ch] = targets.get(ch, 0.0)
        self._stem_on = name in ("combat", "tension") and bool(self._stem_ch)
        if self._stem_on:
            # в бою музыку ведут стемы: старые слои боя молчат
            self._target[CH_COMBAT] = 0.0
            self._target[CH_TENSION] = 0.0
        self._fin_target = 0.0

    def start_level(self, level_idx: int) -> None:
        """Старт уровня: синтез стемов (кэш по уровню) и запуск петель на каналах 4..7.
        Синтез — здесь, до входа в бой; в кадре боя ничего не синтезируется."""
        if not self.enabled or not self._stem_ch:
            return
        sounds = _stem_sounds(level_idx + 1)
        for i, name in enumerate(STEM_NAMES):
            ch = self._stem_ch[i]
            ch.set_volume(0.0)
            ch.play(sounds[name], loops=-1)
            self._stem_cur[i] = 0.0
            self._stem_gate[i] = False
        self._I = 0.0
        self._I_raw = 0.0
        self._stem_clock = 0.0

    def set_intensity_inputs(self, enemies: int, dmg_frac: float, boss: bool, hp_frac: float) -> None:
        """Вход интенсивности из боя: живые враги, урон за 5 с (доля max HP), босс, HP."""
        self._I_raw = intensity_raw(enemies, dmg_frac, boss, hp_frac)

    def stem_snapshot(self) -> Tuple[float, List[float]]:
        """Для лога soak: сглаженная интенсивность и громкости стемов (до мастер-громкости)."""
        return self._I, list(self._stem_cur)

    def play_finale(self, kind: str) -> None:
        """Одноразовая тема финала (victory/death/level_clear): слои глохнут кроссфейдом, тема нарастает.
        Не в середине перехода: только запуск канала и цели громкости, без синтеза."""
        if not self.enabled or self._fin_ch is None or kind not in self._fin_sounds:
            return
        self.music_state = "finale:" + kind
        for ch in (CH_MENU, CH_COMBAT, CH_TENSION):
            self._target[ch] = 0.0
        self._fin_target = 1.0
        self._stem_on = False  # финал глушит стемы кроссфейдом через цели громкости
        self._fin_ch.play(self._fin_sounds[kind])

    def play_victory(self) -> None:
        """Совместимость: победа — тема victory (шаг 28 E)."""
        self.play_finale("victory")

    def set_ducked(self, ducked: bool) -> None:
        """Приглушение музыки на паузе (боевые звуки не трогаем)."""
        self.duck = 0.35 if ducked else 1.0

    def set_volume(self, volume: float) -> None:
        """Мастер-громкость музыки (отдельно от SFX)."""
        self.master = max(0.0, min(1.0, volume))

    def update(self, dt: float) -> None:
        """Плавный кроссфейд: ведём громкости каналов к целям."""
        if not self.enabled:
            return
        k = min(1.0, dt * _FADE_SPEED)
        # интенсивность: быстрый рост, медленный спад (экспоненциальное сглаживание)
        rate = INTENS_ATTACK if self._I_raw > self._I else INTENS_DECAY
        self._I += (self._I_raw - self._I) * (1.0 - math.exp(-dt * rate))
        self._stem_clock += dt
        if self._stem_clock >= STEM_TICK_S:
            self._stem_clock = 0.0
            self._tick_stems()
        for ch, channel in self._channels.items():
            goal = self._target[ch] * self.master * self.duck
            self._cur[ch] += (goal - self._cur[ch]) * k
            channel.set_volume(max(0.0, min(1.0, self._cur[ch])))
        if self._fin_ch is not None:
            self._fin_cur += (self._fin_target - self._fin_cur) * k
            self._fin_ch.set_volume(max(0.0, min(1.0, self._fin_cur * self.master * self.duck)))

    def _tick_stems(self) -> None:
        """Раз в STEM_TICK_S: гейты стемов с гистерезисом и шаг громкости каналов не больше STEM_STEP."""
        for i, ch in enumerate(self._stem_ch):
            if self._stem_on:
                gate = self._stem_gate[i]
                if not gate and self._I >= STEM_ON_AT[i]:
                    gate = True
                elif gate and self._I < STEM_ON_AT[i] - STEM_HYST:
                    gate = False
                self._stem_gate[i] = gate
                goal = 1.0 if gate else 0.0
            else:
                goal = 0.0
            cur = self._stem_cur[i]
            cur += max(-STEM_STEP, min(STEM_STEP, goal - cur))
            self._stem_cur[i] = cur
            ch.set_volume(max(0.0, min(1.0, cur * self.master * self.duck)))

    def stop_all(self) -> None:
        """Останавливает все слои (выход из игры)."""
        if not self.enabled:
            return
        for channel in self._channels.values():
            channel.stop()
        for ch in self._stem_ch:
            ch.stop()
        if self._fin_ch is not None:
            self._fin_ch.stop()


def pre_init() -> None:
    """Вызывать ДО pygame.init(): частота дискретизации под саундтрек."""
    try:
        pygame.mixer.pre_init(SAMPLE_RATE, -16, 2, 512)
    except pygame.error:
        pass
