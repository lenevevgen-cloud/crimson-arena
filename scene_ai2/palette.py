"""Порт reference/scene_ai2/palette.ts: индексная палитра сцены (31 тон), mix, LIT_CHAIN.

mix = Math.round(a + (b - a) * k), k зажат в [0,1]; Math.round -> jround (половины вверх).
Порядок записей совпадает с SCENE_PALETTE: индексы используются в LIT_CHAIN и в Surface.
"""
import math

from .jsmath import jround


def hex_to_rgb(h):
    n = int(h[1:], 16)
    return ((n >> 16) & 255, (n >> 8) & 255, n & 255)


def rgb_to_hex(c):
    return "#" + "".join(f"{max(0, min(255, v)):02x}" for v in c)


def mix(a, b, t):
    k = max(0.0, min(1.0, t))
    return (
        jround(a[0] + (b[0] - a[0]) * k),
        jround(a[1] + (b[1] - a[1]) * k),
        jround(a[2] + (b[2] - a[2]) * k),
    )


def mix_hex(a_hex, b_hex, t):
    return rgb_to_hex(mix(hex_to_rgb(a_hex), hex_to_rgb(b_hex), t))


CORE = {
    "FLOOR": "#141018",
    "INK": "#1c1f2e",
    "STEEL": "#4a5b8c",
    "STEEL_L": "#6b7fb0",
    "ORANGE": "#e2653f",
    "ORANGE_L": "#f2a25c",
    "CYAN": "#9fd8f0",
    "GOLD": "#d4a437",
}

# (ключ, "core"|"mix", ...). Для mix: (ключ, "mix", a, b, t), a и b — ключи ядра или hex.
_SPEC = [
    ("FLOOR", "core", "FLOOR"),
    ("FLOOR_D1", "mix", "FLOOR", "INK", 0.3),
    ("FLOOR_D2", "mix", "FLOOR", "INK", 0.55),
    ("FLOOR_D3", "mix", "FLOOR", "INK", 0.8),
    ("INK", "core", "INK"),
    ("PACKED", "mix", "STEEL", "FLOOR", 0.78),
    ("ASH", "mix", "STEEL", "FLOOR", 0.45),
    ("STEEL_D1", "mix", "INK", "STEEL", 0.28),
    ("STEEL_D2", "mix", "INK", "STEEL", 0.58),
    ("STEEL", "core", "STEEL"),
    ("STEEL_L", "core", "STEEL_L"),
    ("STEEL_W", "mix", "STEEL_L", "ORANGE_L", 0.3),
    ("STEEL_W2", "mix", "STEEL_L", "ORANGE_L", 0.62),
    ("SCREE", "mix", "STEEL", "INK", 0.45),
    ("RUST", "mix", "ORANGE", "INK", 0.8),
    ("DUST_W0", "mix", "ORANGE", "INK", 0.9),
    ("DUST_W1", "mix", "ORANGE", "INK", 0.72),
    ("DUST_W2", "mix", "ORANGE", "INK", 0.52),
    ("EMBER", "mix", "ORANGE", "INK", 0.4),
    ("EMBER_HOT", "mix", "ORANGE", "ORANGE_L", 0.55),
    ("ORANGE", "core", "ORANGE"),
    ("ORANGE_L", "core", "ORANGE_L"),
    ("FIRE_HOT", "mix", "ORANGE_L", "CYAN", 0.72),
    ("CYAN_DIM2", "mix", "CYAN", "FLOOR", 0.82),
    ("CYAN_DIM", "mix", "CYAN", "FLOOR", 0.55),
    ("CYAN", "core", "CYAN"),
    ("CYAN_WARM", "mix", "CYAN", "ORANGE_L", 0.4),
    ("LIT_F0", "mix", "FLOOR", "#302630", 0.42),
    ("LIT_F1", "mix", "FLOOR", "#4f3132", 0.32),
    ("LIT_F2", "mix", "FLOOR", "#7c4036", 0.45),
    ("GOLD", "core", "GOLD"),
]


def _build():
    keys = []
    hexes = []
    for spec in _SPEC:
        keys.append(spec[0])
        if spec[1] == "core":
            hexes.append(CORE[spec[2]])
        else:
            _, _, a, b, t = spec
            a_hex = CORE[a] if a in CORE else a
            b_hex = CORE[b] if b in CORE else b
            hexes.append(mix_hex(a_hex, b_hex, t))
    return keys, hexes


KEYS, SCENE_HEX = _build()
P = {k: i for i, k in enumerate(KEYS)}

# Цепочка освещения: строка-в-строку с LIT_CHAIN из palette.ts.
_CHAIN = {
    "FLOOR": ["LIT_F0", "LIT_F1", "LIT_F2"],
    "FLOOR_D1": ["FLOOR", "LIT_F0", "LIT_F1"],
    "FLOOR_D2": ["FLOOR_D1", "FLOOR", "LIT_F0"],
    "FLOOR_D3": ["FLOOR_D2", "FLOOR_D1", "FLOOR"],
    "INK": ["FLOOR_D3", "FLOOR_D2", "FLOOR_D1"],
    "PACKED": ["FLOOR_D1", "LIT_F0", "LIT_F1"],
    "ASH": ["PACKED", "FLOOR", "LIT_F0"],
    "STEEL_D1": ["STEEL_D2", "STEEL", "STEEL_W"],
    "STEEL_D2": ["STEEL", "STEEL_L", "STEEL_W"],
    "STEEL": ["STEEL_L", "STEEL_W", "STEEL_W2"],
    "STEEL_L": ["STEEL_W", "STEEL_W2", "STEEL_W2"],
    "STEEL_W": ["STEEL_W2", "STEEL_W2", "STEEL_W2"],
    "STEEL_W2": ["STEEL_W2", "STEEL_W2", "STEEL_W2"],
    "SCREE": ["STEEL_D1", "STEEL_D2", "STEEL"],
    "RUST": ["DUST_W0", "DUST_W1", "DUST_W2"],
    "DUST_W0": ["DUST_W1", "DUST_W2", "EMBER"],
    "DUST_W1": ["DUST_W2", "EMBER", "EMBER_HOT"],
    "DUST_W2": ["EMBER", "EMBER_HOT", "ORANGE"],
    "EMBER": ["EMBER_HOT", "ORANGE", "ORANGE_L"],
    "EMBER_HOT": ["ORANGE", "ORANGE_L", "FIRE_HOT"],
    "ORANGE": ["ORANGE_L", "FIRE_HOT", "CYAN_WARM"],
    "ORANGE_L": ["FIRE_HOT", "CYAN_WARM", "CYAN_WARM"],
    "FIRE_HOT": ["CYAN_WARM", "CYAN_WARM", "CYAN_WARM"],
    "CYAN_DIM2": ["CYAN_DIM", "CYAN", "CYAN_WARM"],
    "CYAN_DIM": ["CYAN", "CYAN_WARM", "CYAN_WARM"],
    "CYAN": ["CYAN_WARM", "CYAN_WARM", "CYAN_WARM"],
    "CYAN_WARM": ["CYAN_WARM", "CYAN_WARM", "CYAN_WARM"],
    "LIT_F0": ["LIT_F1", "LIT_F2", "LIT_F2"],
    "LIT_F1": ["LIT_F2", "LIT_F2", "LIT_F2"],
    "LIT_F2": ["LIT_F2", "LIT_F2", "LIT_F2"],
}

# LIT_CHAIN[idx]: список индексов. Для GOLD в TS сработает default (индексы undefined):
# в applyFireLight это даёт «idx не меняется», поэтому здесь None -> без изменения.
LIT_CHAIN = [[P[x] for x in _CHAIN[k]] if k in _CHAIN else None for k in KEYS]

PREMIUM_ONLY = {P["GOLD"]}
