"""
Модуль sound.py — процедурная генерация боевых звуков (без внешних файлов).

Все эффекты синтезируются в numpy при старте игры и кладутся в pygame.mixer.Sound.
Каналы 0..3 зарезервированы за музыкой (music.py), поэтому SFX ищут свободный
канал сами — музыка никогда не перебивается выстрелами.
"""
from __future__ import annotations

import math
import random
from typing import Dict, Tuple

import numpy as np
import pygame

from music import RESERVED_CHANNELS, SAMPLE_RATE  # каналы 0..3 — музыка; эффекты их не трогают

# Частота дискретизации — та же, что у микшера (music.pre_init). Иначе звуки играются вдвое быстрее:
# на октаву выше и вдвое короче, чем задумано.
SR = SAMPLE_RATE
MIXER_CHANNELS_TOTAL = 20  # RESERVED_CHANNELS музыкальных (4 слоя + финал + 4 стема боя, шаг 29 E) + 12 эффектных

# Шаг 28 D: звуки подбора и таймера. Всё синтезируется заранее (в память), в кадре ничего не считается.
EQUIP_VARIANTS = 5          # вариантов клацанья подбора: высота разная, выбирается случайно
EQUIP_PITCH_SPREAD = 0.05   # «рандом высоты ±5%»: крайние варианты на ±5% от базовой частоты
DROP_TICK_LAST_S = 5.0      # тихий тик таймера дропа раз в секунду, только в последние 5 с


# ---------------------------------------------------------------------------
# Базовые осцилляторы и огибающие
# ---------------------------------------------------------------------------
def _time(n: int) -> np.ndarray:
    return np.arange(n, dtype=np.float64) / SR


def _env(n: int, attack: float, decay: float) -> np.ndarray:
    """Линейная атака + экспоненциальное затухание."""
    t = _time(n)
    a = max(1, int(attack * SR))
    e = np.ones(n, dtype=np.float64)
    e[:a] = np.linspace(0.0, 1.0, a, dtype=np.float64)
    e *= np.exp(-t / max(0.001, decay))
    return e


def _sine(freq, n: int, phase: float = 0.0) -> np.ndarray:
    t = _time(n)
    f = np.full(n, freq, dtype=np.float64) if isinstance(freq, (int, float)) else freq
    return np.sin(2.0 * math.pi * np.cumsum(f) / SR + phase)


def _saw(freq, n: int) -> np.ndarray:
    t = _time(n)
    f = np.full(n, freq, dtype=np.float64) if isinstance(freq, (int, float)) else freq
    ph = np.cumsum(f) / SR
    return 2.0 * (ph - np.floor(ph + 0.5))


def _noise(n: int) -> np.ndarray:
    return np.random.uniform(-1.0, 1.0, n)


def _lowpass(sig: np.ndarray, cutoff: float) -> np.ndarray:
    """Простой однополюсный фильтр — «сглаживает» шум в глухой удар."""
    rc = 1.0 / (2.0 * math.pi * max(20.0, cutoff))
    dt = 1.0 / SR
    alpha = dt / (rc + dt)
    out = np.empty_like(sig)
    acc = 0.0
    for i in range(sig.shape[0]):
        acc += alpha * (sig[i] - acc)
        out[i] = acc
    return out


DASH_WHOOSH_S = 0.22  # длина взмаха рывка, с


def _whoosh(n: int, f_from: float, f_to: float, seed: int) -> np.ndarray:
    """Шум через однополюсный low-pass, у которого срез плавно уходит от f_from к f_to (звук «пролёта»).
    Локальный генератор с сидом: глобальный np.random не трогается (детерминировано)."""
    noise = np.random.default_rng(seed).uniform(-1.0, 1.0, n)
    out = np.empty(n)
    y = 0.0
    dt = 1.0 / SR
    span = max(1, n - 1)
    for i in range(n):
        fc = f_from + (f_to - f_from) * (i / span)
        a = dt / (1.0 / (2.0 * math.pi * fc) + dt)
        y += a * (noise[i] - y)
        out[i] = y
    return out


def _to_sound(sig: np.ndarray, gain: float = 0.6) -> pygame.mixer.Sound:
    """Нормализация и упаковка в 16-битный стерео-буфер pygame (формат микшера)."""
    peak = float(np.max(np.abs(sig))) or 1.0
    mono = np.clip((sig / peak) * 32767.0 * gain, -32767, 32767).astype(np.int16)
    stereo = np.column_stack((mono, mono))  # (n, 2)
    return pygame.sndarray.make_sound(np.ascontiguousarray(stereo))


# ---------------------------------------------------------------------------
# Конкретные эффекты
# ---------------------------------------------------------------------------
def _shot(gain: float, tone: float, noise_amt: float, decay: float, bright: float) -> np.ndarray:
    # Длина по затуханию: хвост доходит примерно до 1% пика. Раньше обрыв был фиксирован 0.28 с,
    # и у длинных выстрелов (ракета, граната) звук обрывался на 20% амплитуды — слышный щелчок.
    # Потолок 0.7 с: при 0.5 с ракета (decay 0.19) обрывалась на 7.8% пика.
    n = int(SR * min(0.7, max(0.18, decay * 5.0)))
    body = _sine(tone, n) * 0.7
    body += _sine(tone * 2.02, n) * 0.25
    nz = _lowpass(_noise(n), bright) * noise_amt
    sig = (body + nz) * _env(n, 0.001, decay)
    fade = int(SR * 0.015)  # 15 мс линейного спада в конце — без щелчка на обрыве
    sig[-fade:] *= np.linspace(1.0, 0.0, fade)
    return sig


def _explosion(deep: bool = False) -> np.ndarray:
    n = int(SR * (1.1 if deep else 0.7))
    t = _time(n)
    sweep = np.linspace(160.0 if deep else 240.0, 38.0, n)
    body = _sine(sweep, n) * 1.0
    rumble = _lowpass(_noise(n), 700.0) * (1.4 if deep else 0.9)
    return (body + rumble) * _env(n, 0.002, 0.32 if deep else 0.2)


def _highpass(sig: np.ndarray, cutoff: float) -> np.ndarray:
    """Высокие частоты: исходный сигнал минус низкочастотная часть (для сухих клацов)."""
    return sig - _lowpass(sig, cutoff)


def _bell(freq: float, dur: float, decay: float) -> np.ndarray:
    """Короткий колокольчик: основной тон и негармоническая верхняя (2.76×) — звон монеты."""
    n = int(SR * dur)
    return (_sine(freq, n) + 0.4 * _sine(freq * 2.76, n)) * _env(n, 0.001, decay)


def _fade_end(sig: np.ndarray, ms: float) -> np.ndarray:
    """Линейный спад последних ms миллисекунд: обрыв на ненулевой амплитуде слышится щелчком."""
    k = min(sig.shape[0], int(SR * ms / 1000.0))
    if k > 0:
        sig[-k:] *= np.linspace(1.0, 0.0, k)
    return sig


def _place(out: np.ndarray, sig: np.ndarray, t0: float) -> None:
    """Добавляет сигнал в буфер со смещением t0 (с); хвост, не влезающий в буфер, обрезается."""
    start = int(t0 * SR)
    end = min(out.shape[0], start + sig.shape[0])
    if end > start:
        out[start:end] += sig[:end - start]


def _equip(pitch: float) -> np.ndarray:
    """Подбор оружия в пустой слот: скрип ствола (пила 300→230 Гц) и два клацка (щелчок и глухой отзвук).
    pitch — множитель высоты (±5%), длительность не меняется."""
    total = int(SR * 0.34)
    out = np.zeros(total, dtype=np.float64)
    n = int(SR * 0.16)
    f = np.linspace(300.0, 230.0, n) * pitch
    creak = (_sine(f, n) * 0.5 + _saw(f, n) * 0.12) * _env(n, 0.03, 0.09)
    _place(out, creak, 0.0)
    n_click = int(SR * 0.03)
    click = (_highpass(_noise(n_click), 1800.0) * 0.9 + _sine(1400.0 * pitch, n_click) * 0.5) * _env(n_click, 0.0005, 0.008)
    _place(out, click, 0.15)
    n_clack = int(SR * 0.10)
    clack = (_sine(900.0 * pitch, n_clack) * 0.6 + _lowpass(_noise(n_clack), 2400.0) * 0.4) * _env(n_clack, 0.0005, 0.02)
    _place(out, clack, 0.23)
    return out


def _dup_convert() -> np.ndarray:
    """Конвертация дубликата в патроны и монеты: звон монеты и мягкий щелчок после него."""
    out = np.zeros(int(SR * 0.22), dtype=np.float64)
    _place(out, _bell(1760.0, 0.20, 0.06), 0.0)
    _place(out, _bell(2637.0, 0.15, 0.04) * 0.6, 0.02)
    n = int(SR * 0.025)
    _place(out, (_sine(700.0, n) * 0.7 + _lowpass(_noise(n), 900.0) * 0.3) * _env(n, 0.0005, 0.008), 0.14)
    return out


def _coin() -> np.ndarray:
    """Монета: короткий двойной звон (два колокольчика с разницей в квинту)."""
    out = np.zeros(int(SR * 0.30), dtype=np.float64)
    _place(out, _bell(1568.0, 0.28, 0.09), 0.0)
    _place(out, _bell(2093.0, 0.22, 0.08) * 0.8, 0.06)
    return out


def _medkit() -> np.ndarray:
    """Аптечка: мягкий восстанавливающий аккорд (до-ми-соль), ноты чуть разнесены, затухают плавно."""
    out = np.zeros(int(SR * 1.0), dtype=np.float64)
    for i, freq in enumerate((523.25, 659.25, 783.99)):
        n = int(SR * 0.9)  # длиннее затухания (decay 0.25 с) — ноты не обрываются на ненулевой амплитуде
        note = (_sine(freq, n) + 0.25 * _sine(freq * 2.0, n)) * _env(n, 0.04, 0.25)
        _place(out, _fade_end(note, 40.0), 0.06 * i)
    return out


def _ammo() -> np.ndarray:
    """Патроны: сухой клац — короткий высокочастотный щелчок без тона."""
    n = int(SR * 0.03)
    return _fade_end((_highpass(_noise(n), 2200.0) * 0.8 + _sine(2200.0, n) * 0.2) * _env(n, 0.0002, 0.004), 4.0)


def _drop_tick() -> np.ndarray:
    """Тик таймера дропа: очень короткий тихий щелчок (вызывается раз в секунду)."""
    n = int(SR * 0.03)
    return _fade_end(_sine(1800.0, n) * _env(n, 0.0005, 0.008), 8.0)


def _blip(freqs: Tuple[float, ...], step: float = 0.055, decay: float = 0.09) -> np.ndarray:
    n = int(SR * (step * len(freqs) + 0.12))
    out = np.zeros(n, dtype=np.float64)
    for i, f in enumerate(freqs):
        start = int(i * step * SR)
        m = min(n - start, int(SR * 0.16))
        seg = (_sine(f, m) + 0.35 * _sine(f * 2.0, m)) * _env(m, 0.002, decay)
        out[start:start + m] += seg
    return out


# ---------------------------------------------------------------------------
# Менеджер звуков
# ---------------------------------------------------------------------------
# Кеш сырых буферов SFX: (формат микшера, {имя: bytes}, {имя: [bytes]}) — см. SoundManager._load_or_generate
_SFX_CACHE = None


class SoundManager:
    """Хранит готовые буферы и играет их на свободном (не музыкальном) канале."""

    # Параметры выстрелов: громкость, тон, шум, затухание, яркость шума
    SHOT_PARAMS: Dict[str, Tuple[float, float, float, float, float]] = {
        "pistol": (0.55, 320.0, 0.55, 0.075, 2600.0),
        "shotgun": (0.85, 150.0, 1.10, 0.130, 1500.0),
        "smg": (0.42, 420.0, 0.45, 0.055, 3400.0),
        "laser": (0.50, 900.0, 0.18, 0.110, 5200.0),
        "grenade": (0.90, 110.0, 0.85, 0.170, 1100.0),
        "minigun": (0.38, 380.0, 0.62, 0.045, 3000.0),
        "plasma": (0.62, 620.0, 0.30, 0.150, 2200.0),
        "missile": (0.78, 190.0, 0.75, 0.190, 1800.0),
        "cryo": (0.50, 760.0, 0.35, 0.120, 4200.0),
        # кислотный: низкий тон, сильное шипение, короткий хвост
        "acid": (0.52, 130.0, 0.95, 0.16, 2600.0),
    }

    def __init__(self, master_volume: float = 0.8) -> None:
        self.master_volume = master_volume
        self._sfx_rr = 0  # круговой выбор канала, когда все эффектные каналы заняты
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        # Варианты звука (шаг 28 D): name -> несколько буферов; выбор случайный локальным RNG,
        # не боевым (боевой RNG по кадру влияет на эталон).
        self.variants: Dict[str, list] = {}
        self._rng = random.Random(0x5EED)
        # Без аудиоустройства микшер не поднят: эффекты не создаём, play() тихо ничего не делает
        if pygame.mixer.get_init() is None:
            return
        # По умолчанию 8 каналов: 4 музыкальных и 4 эффектных. При частой стрельбе эффекты
        # обрывали друг друга (при стрельбе миниганом и SMG 53–78% эффектов ставились на занятый канал).
        # 16 каналов: музыкальные 0..3 без изменений, эффектных 12.
        pygame.mixer.set_num_channels(max(pygame.mixer.get_num_channels(), MIXER_CHANNELS_TOTAL))
        try:
            self._load_or_generate()
        except pygame.error:
            self.sounds.clear()  # звук не критичен: игра работает и без аудиоустройства

    # --- генерация ---
    def _load_or_generate(self) -> None:
        """Синтез SFX один раз на процесс и на формат микшера (шаг 29б): буферы кешируются, а объекты Sound
        создаются заново для каждого менеджера (громкость у Sound меняется при игре, поэтому их не делим)."""
        global _SFX_CACHE
        fmt = pygame.mixer.get_init()
        if _SFX_CACHE is None or _SFX_CACHE[0] != fmt:
            self._generate_all()
            _SFX_CACHE = (fmt,
                          {k: v.get_raw() for k, v in self.sounds.items()},
                          {k: [x.get_raw() for x in v] for k, v in self.variants.items()})
            return
        _, raw, raw_variants = _SFX_CACHE
        self.sounds = {k: pygame.mixer.Sound(buffer=b) for k, b in raw.items()}
        self.variants = {k: [pygame.mixer.Sound(buffer=b) for b in bufs] for k, bufs in raw_variants.items()}

    def _generate_all(self) -> None:
        for wid, (gain, tone, noise_amt, decay, bright) in self.SHOT_PARAMS.items():
            self.sounds[f"shoot_{wid}"] = _to_sound(_shot(gain, tone, noise_amt, decay, bright), 0.55)

        self.sounds["hit"] = _to_sound(
            (_sine(180.0, int(SR * 0.06)) * _env(int(SR * 0.06), 0.001, 0.018)
             + _lowpass(_noise(int(SR * 0.06)), 3000.0) * 0.5), 0.35
        )
        self.sounds["explosion"] = _to_sound(_explosion(deep=False), 0.75)
        self.sounds["boss_roar"] = _to_sound(
            (_saw(np.linspace(90.0, 52.0, int(SR * 1.3)), int(SR * 1.3)) * 0.8
             + _lowpass(_noise(int(SR * 1.3)), 420.0) * 0.9)
            * _env(int(SR * 1.3), 0.03, 0.55), 0.7
        )
        self.sounds["monster_die"] = _to_sound(
            (_sine(np.linspace(300.0, 70.0, int(SR * 0.35)), int(SR * 0.35))
             + _lowpass(_noise(int(SR * 0.35)), 1800.0) * 0.6)
            * _env(int(SR * 0.35), 0.002, 0.12), 0.5
        )
        self.sounds["player_hurt"] = _to_sound(
            (_sine(np.linspace(420.0, 160.0, int(SR * 0.22)), int(SR * 0.22))
             + _lowpass(_noise(int(SR * 0.22)), 900.0) * 0.5)
            * _env(int(SR * 0.22), 0.001, 0.08), 0.55
        )
        self.sounds["pickup"] = _to_sound(_blip((660.0, 990.0)), 0.42)
        self.sounds["coin"] = _to_sound(_coin(), 0.34)  # шаг 28 D: короткий звон монеты
        self.sounds["dup_convert"] = _to_sound(_dup_convert(), 0.40)
        self.sounds["medkit"] = _to_sound(_medkit(), 0.40)
        self.sounds["ammo"] = _to_sound(_ammo(), 0.42)
        self.sounds["drop_tick"] = _to_sound(_drop_tick(), 0.16)
        # Шипение кислоты (шаг 29 B): короткий высокочастотный шум с затуханием, для выстрела кислотой в меню
        n_hiss = int(SR * 0.45)
        # Локальный генератор с фиксированным сидом: глобальный np.random не трогается (эталон шага 29 B).
        hiss_noise = np.random.default_rng(0x5EED).uniform(-1.0, 1.0, n_hiss)
        self.sounds["hiss"] = _to_sound(_highpass(hiss_noise, 2800.0) * _env(n_hiss, 0.02, 0.18), 0.32)
        # Звон щита (шаг 29 A): два металлических тона с быстрым спадом; без RNG (детерминировано)
        n_ping = int(SR * 0.22)
        tt = np.arange(n_ping) / SR
        ping = 0.6 * np.sin(2 * math.pi * 1700.0 * tt) + 0.4 * np.sin(2 * math.pi * 2450.0 * tt)
        self.sounds["shield_block"] = _to_sound(ping * np.exp(-tt * 26.0), 0.28)
        spread = EQUIP_PITCH_SPREAD
        factors = [1.0 - spread + 2.0 * spread * i / (EQUIP_VARIANTS - 1) for i in range(EQUIP_VARIANTS)]
        self.variants["equip"] = [_to_sound(_equip(k), 0.42) for k in factors]
        self.sounds["level_up"] = _to_sound(_blip((523.0, 659.0, 784.0, 1046.0), 0.07, 0.16), 0.5)
        # Взмах у ног при старте рывка (шаг 30.1, п.7): шум со срезом, уходящим вниз, и спадом.
        # Тихо (gain 0.30 и громкость play_fx 0.5), играет только на свободном канале — выстрелы не теряются.
        n_whoosh = int(SR * DASH_WHOOSH_S)
        self.sounds["dash"] = _to_sound(
            _whoosh(n_whoosh, 1400.0, 280.0, 0x0DA5) * _env(n_whoosh, 0.012, 0.10), 0.30
        )
        self.sounds["elite_die"] = _to_sound(_blip((440.0, 587.0, 740.0, 880.0, 1174.0), 0.06, 0.14), 0.55)
        # Стингеры: короткие, играют только на эффектных каналах (play → _sfx_channel)
        self.sounds["wave_start"] = _to_sound(_blip((392.0, 523.0), 0.06, 0.12), 0.3)
        self.sounds["combo_milestone"] = _to_sound(_blip((880.0, 1320.0), 0.05, 0.12), 0.4)
        # Визг веспы в начале телеграфа (шаг 30 M3): короткий восходящий свип
        self.sounds["wasp_squeal"] = _to_sound(_blip((1500.0, 2100.0, 2600.0), 0.035, 0.09), 0.3)

    # --- воспроизведение ---
    def _sfx_channel(self) -> "pygame.mixer.Channel | None":
        """Канал для эффекта — только из незарезервированных (0..RESERVED_CHANNELS-1 занимает музыка).

        pygame.mixer.find_channel(True) при занятых каналах забирает самый старый играющий канал,
        а это как раз музыкальный слой: боевая петля молча заменялась выстрелом и больше не звучала.
        Здесь свободный канал ищем сами; если все заняты — берём эффектные каналы по кругу.
        """
        total = pygame.mixer.get_num_channels()
        n = total - RESERVED_CHANNELS
        if n <= 0:
            return None
        for i in range(RESERVED_CHANNELS, total):
            ch = pygame.mixer.Channel(i)
            if not ch.get_busy():
                return ch
        idx = RESERVED_CHANNELS + self._sfx_rr % n
        self._sfx_rr += 1
        return pygame.mixer.Channel(idx)

    def play(self, name: str, volume: float = 1.0) -> None:
        """Играет эффект на эффектном канале; музыкальные каналы 0..3 не трогает."""
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            snd.set_volume(max(0.0, min(1.0, volume * self.master_volume)))
            channel = self._sfx_channel()
            if channel is not None:
                channel.play(snd)
        except pygame.error:
            pass  # звук не критичен: игра работает и без аудиоустройства

    def _free_sfx_channel(self) -> "pygame.mixer.Channel | None":
        """Только свободный эффектный канал; занятые не трогаем. None — все заняты."""
        total = pygame.mixer.get_num_channels()
        for i in range(RESERVED_CHANNELS, total):
            ch = pygame.mixer.Channel(i)
            if not ch.get_busy():
                return ch
        return None

    def play_fx(self, name: str, volume: float = 1.0) -> None:
        """Звуки подбора и таймера (шаг 28 D). Играют только на свободном канале и никогда не забирают
        занятый: выстрелы и взрывы (play) не прерываются. Если все каналы заняты — звук пропускается.
        Для имён с вариантами (equip) берётся случайный вариант высоты."""
        pool = self.variants.get(name)
        snd = self._rng.choice(pool) if pool else self.sounds.get(name)
        if snd is None:
            return
        try:
            channel = self._free_sfx_channel()
            if channel is None:
                return
            snd.set_volume(max(0.0, min(1.0, volume * self.master_volume)))
            channel.play(snd)
        except pygame.error:
            pass  # звук не критичен

    def set_master_volume(self, value: float) -> None:
        self.master_volume = max(0.0, min(1.0, value))
