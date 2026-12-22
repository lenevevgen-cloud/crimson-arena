"""Шаг 30.3, UI-пакет: маски глифов ASHEN-5×9 (порт reference/ui_ai2/src/font/glyphs.ts).

Данные — ui2/data/glyphs.json, выгружены из TS скриптом
reports/step30.3/ui2_port/oracle/dump_glyphs.ts (151 маска, 3 алиаса, группы).
Бокс 5×9, шаг ADVANCE = 6. Никакой случайности, никакого сглаживания.
"""

from __future__ import annotations

import json
import os
from typing import Dict, List, Optional

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "data", "glyphs.json"), encoding="utf-8") as _f:
    _D = json.load(_f)

CELL_W: int = _D["CELL_W"]
CELL_H: int = _D["CELL_H"]
ADVANCE: int = _D["ADVANCE"]
BASELINE_ROW: int = _D["BASELINE_ROW"]
DESCENDER_ROW: int = _D["DESCENDER_ROW"]
DIACRITIC_ROW: int = _D["DIACRITIC_ROW"]

MISSING_MASK: List[str] = list(_D["MISSING_MASK"])
_GLYPHS: Dict[str, List[str]] = _D["glyphs"]
GLYPH_ALIASES: Dict[str, str] = dict(_D["alias"])
GROUPS: List[dict] = _D["groups"]


class GlyphInfo:
    __slots__ = ("ch", "mask", "alias_of")

    def __init__(self, ch: str, mask: List[str], alias_of: Optional[str]):
        self.ch = ch
        self.mask = mask
        self.alias_of = alias_of


_CACHE: Dict[str, GlyphInfo] = {}


def get_glyph(ch: str) -> GlyphInfo:
    """Маска символа. Синонимы (–, ”, ’) ссылаются на ту же маску; нет глифа — «заплатка»."""
    hit = _CACHE.get(ch)
    if hit is not None:
        return hit
    alias = GLYPH_ALIASES.get(ch)
    key = alias if alias is not None else ch
    raw = _GLYPHS.get(key)
    mask = list(raw) if raw is not None else list(MISSING_MASK)
    info = GlyphInfo(ch, mask, key if alias is not None else None)
    _CACHE[ch] = info
    return info


def has_glyph(ch: str) -> bool:
    return ch in _GLYPHS or ch in GLYPH_ALIASES


REQUIRED_CYR_UPPER = "АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯЁ"
REQUIRED_CYR_LOWER = "абвгдежзийклмнопрстуфхцчшщъыьэюяё"
REQUIRED_LAT_UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
REQUIRED_LAT_LOWER = "abcdefghijklmnopqrstuvwxyz"
REQUIRED_DIGITS = "0123456789"
REQUIRED_SIGNS = ".,:;!?%+-×/«»←→↑↓"
