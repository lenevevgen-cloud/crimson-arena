"""Палитра v2 (порт reference2/palette.ts).

Ядро — точные hex из брифа. Производные тона — только смеси ядра (без белого и без чистого чёрного).
Округление к 8 бит совпадает с Uint8ClampedArray из TS (round-half-to-even), см. to_u8.
"""
from typing import Tuple

RGB = Tuple[float, float, float]


def hex_to_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(c) -> str:
    return "#" + "".join(f"{int(round(v)):02x}" for v in c)


def mix(a, b, t: float) -> RGB:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def to_u8(v: float) -> int:
    """Имитация Uint8ClampedArray: округление к ближайшему, при равенстве — к чётному."""
    if v <= 0:
        return 0
    if v >= 255:
        return 255
    return int(round(v))


CORE_HEX = {
    "darkest": "#1c1f2e",
    "steel": "#4a5b8c",
    "steelLight": "#6b7fb0",
    "orange": "#e2653f",
    "orangeLight": "#f2a25c",
    "cyan": "#9fd8f0",
    "gold": "#d4a437",   # только премиум
    "floor": "#141018",  # только фон
}
C = {k: hex_to_rgb(v) for k, v in CORE_HEX.items()}

TONE = {
    "steelDeep": mix(C["steel"], C["darkest"], 0.65),
    "steelShadow": mix(C["steel"], C["darkest"], 0.4),
    "steel": C["steel"],
    "steelLight": C["steelLight"],
    "steelHi": mix(C["steelLight"], C["cyan"], 0.4),
    "orangeShadow": mix(C["orange"], C["darkest"], 0.4),
    "orange": C["orange"],
    "orangeLight": C["orangeLight"],
    "clothShadow": mix(C["darkest"], C["steel"], 0.3),
    "clothBase": mix(C["darkest"], C["steel"], 0.55),
    "clothLight": C["steel"],
    "goldShadow": mix(C["gold"], C["darkest"], 0.4),
    "gold": C["gold"],
    "goldLight": mix(C["gold"], C["orangeLight"], 0.5),
    "glowMid": mix(C["cyan"], C["steel"], 0.5),
    "cyan": C["cyan"],
    "darkest": C["darkest"],
}


def tone_u8(name: str) -> Tuple[int, int, int]:
    t = TONE[name]
    return to_u8(t[0]), to_u8(t[1]), to_u8(t[2])
