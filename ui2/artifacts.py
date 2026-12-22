"""Шаг 30.3, UI-пакет: реестр артефактов приёмки (порт reference/ui_ai2/src/artifacts.ts).

Порядок и размеры — как в TS. Чексум артефакта — FNV-1a по RGBA буфера (engine.fnv1a).
Общий чексум пакета — FNV-1a от строки чексумов артефактов через '|' (как в tools/harness.ts).
"""

from __future__ import annotations

from typing import Callable, List, NamedTuple, Optional

from . import engine as E
from . import draws as D
from . import ui as U
from . import glyphs as G
from .engine import BASE, PALETTE_BY_CODE as P, Buffer, fill_rect, set_pixel
from .ui import C, draw9slice

CONTROL_STRINGS = ["ПЕПЕЛЬНАЯ АРЕНА", "ЁЖ В Ъ", "ЦЕПЬ ЩИТА", "сыр съел"]

LIGHT_SKIN = {
    "edge": C.steel3,
    "face": C.hi,
    "hi": C.text_hi,
    "lo": C.plate,
}


def _draw_control_on(buf: Buffer, steel: bool) -> None:
    if steel:
        fill_rect(buf, 0, 0, buf.width, buf.height, C.steel1)
        draw9slice(buf, 6, 6, buf.width - 12, buf.height - 12, LIGHT_SKIN)
        rx = 16
        while rx < buf.width - 16:
            set_pixel(buf, rx, 12, C.text_hi)
            set_pixel(buf, rx, buf.height - 14, C.plate)
            rx += 22
    else:
        fill_rect(buf, 0, 0, buf.width, buf.height, BASE["ASHFLOOR"])
        for y in range(0, buf.height, 5):
            for x in range(0, buf.width, 5):
                if (x * 7 + y * 13) % 31 == 0:
                    set_pixel(buf, x, y, C.lo)
    color = C.steel0 if steel else C.text_hi
    for i, s in enumerate(CONTROL_STRINGS):
        D.T(buf, s, 18, 10 + i * 40, 3, color)


def draw_control_dark(buf: Buffer) -> None:
    _draw_control_on(buf, False)


def draw_control_steel(buf: Buffer) -> None:
    _draw_control_on(buf, True)


def draw_ambiguity(buf: Buffer) -> None:
    """Различимость + скобки, крупный план, обе подложки: слева тёмный пол, справа стальная плашка (раунд 2)."""
    half = buf.width // 2

    fill_rect(buf, 0, 0, half, buf.height, BASE["ASHFLOOR"])
    for y in range(0, buf.height, 5):
        for x in range(0, half, 5):
            if (x * 7 + y * 13) % 31 == 0:
                set_pixel(buf, x, y, C.lo)
    fill_rect(buf, half, 0, buf.width - half, buf.height, C.steel1)
    draw9slice(buf, half + 5, 5, buf.width - half - 10, buf.height - 10, LIGHT_SKIN)

    rows = [
        ("Я R N", 5, 12),
        ("б6 о0 с5 з3", 3, 68),
        ("Ц Щ Ъ Ы Э Ю Я", 3, 102),
        ("[1] ПИСТОЛЕТ · [2]", 3, 136),
    ]
    for panel, on_dark in ((0, True), (half, False)):
        for text, scale, y in rows:
            D.T(buf, text, panel + 16, y, scale, C.text_hi if on_dark else C.steel0)


def draw_alphabet(buf: Buffer) -> None:
    fill_rect(buf, 0, 0, buf.width, buf.height, C.steel0)
    fill_rect(buf, 0, 0, buf.width, 18, C.sunk)
    D.T(buf, "ASHEN-5×9 · 150 ГЛИФОВ · МАСКА 5×9 · ШАГ 6", 10, 5, 1, C.ash)

    chars = [ch for g in G.GROUPS for ch in g["chars"]]
    per_row = 25
    cell_w = 34
    cell_h = 30
    for i, ch in enumerate(chars):
        cx = 10 + (i % per_row) * cell_w
        cy = 28 + (i // per_row) * cell_h
        mask = G.get_glyph(ch).mask
        for r in range(9):
            row = mask[r]
            for c in range(5):
                if row[c] != "#":
                    continue
                for sy in range(2):
                    for sx in range(2):
                        set_pixel(buf, cx + c * 2 + sx, cy + r * 2 + sy, C.text)
        if i % per_row != 0:
            for k in range(cell_h - 6):
                set_pixel(buf, cx - 5, cy + k, C.sunk)


class ArtifactDef(NamedTuple):
    id: str
    group: str
    code: str
    title: str
    note: str
    width: int
    height: int
    draw: Optional[Callable[[Buffer], None]]
    bg: Optional[str] = None


def _optional(modname: str, fn: str):
    """Функция группы 02/03 из отдельного модуля порта; до порта модуля — None (сверка пропускает)."""
    try:
        mod = __import__(f"ui2.{modname}", fromlist=[fn])
    except ImportError:
        return None
    return getattr(mod, fn, None)


def _registry() -> List[ArtifactDef]:

    return [
        ArtifactDef("font.hero", "font", "01.1", "ПЕПЕЛЬНАЯ АРЕНА · крупный план",
                    "модуль ×10 · пиксельная тень 1 ступень", 900, 100, D.draw_hero_title),
        ArtifactDef("font.control-dark", "font", "01.2", "Контрольные строки · тёмный пол",
                    "ПЕПЕЛЬНАЯ АРЕНА / ЁЖ В Ъ / ЦЕПЬ ЩИТА / сыр съел", 560, 180, draw_control_dark, "#141018"),
        ArtifactDef("font.control-steel", "font", "01.3", "Контрольные строки · стальная плашка",
                    "те же строки тёмным текстом на светлой стали", 560, 180, draw_control_steel, "#262b3c"),
        ArtifactDef("font.ambiguity", "font", "01.4", "Я против R/N · различимость · скобки",
                    "крупный план на обеих подложках: тёмный пол и стальная плашка", 900, 180, draw_ambiguity, "#262b3c"),
        ArtifactDef("font.sizes", "font", "01.5", "Лестница размеров ×2 ×3 ×4 ×6",
                    "большой = ровно 3× базового", 790, 204, D.draw_size_ladder),
        ArtifactDef("font.alphabet", "font", "01.6", "Полный набор глифов",
                    "153 маски · кириллица, латиница, цифры, знаки и скобки", 860, 212, draw_alphabet, "#1c1f2e"),
        ArtifactDef("font.dither-plain", "font", "01.7", "Ступени тона без дизеринга",
                    "4 ступени · видна лестница", 480, 72, D.draw_steps_plain),
        ArtifactDef("font.dither-bayer", "font", "01.8", "Ступени + дизеринг Байера 4×4",
                    "переход разложен матрицей порогов", 480, 72, D.draw_steps_bayer),
        ArtifactDef("font.sample-dark", "font", "01.9", "Роли цвета · тёмный пол",
                    "каждая строка — документированный тон", 480, 164, D.draw_floor_sample, "#141018"),
        ArtifactDef("font.sample-steel", "font", "01.10", "Роли цвета · стальная плашка",
                    "тёмный текст на светлом, золото заменено на M06", 480, 164, D.draw_steel_sample, "#262b3c"),
        ArtifactDef("plates.9slice", "plates", "02.1", "9-slice · явные размеры граней",
                    "углы 8×8, грань 8, кромка 1, срез 3", 900, 400, _optional("plates", "draw_nine_slice_spec"), "#141018"),
        ArtifactDef("plates.kit", "plates", "02.2", "Витрина компонентов",
                    "плашка заголовка, панель, слот, кнопка, полоса, монеты", 960, 560, _optional("plates", "draw_plate_kit"), "#141018"),
        ArtifactDef("screen.tree", "screens", "03.1", "Дерево улучшений",
                    "960×640 · 3 состояния узлов, связи, панель описания", 960, 640, _optional("screens", "draw_tree_screen"), "#141018"),
        ArtifactDef("screen.levels", "screens", "03.2", "Меню выбора уровня",
                    "960×640 · пройден / доступен / закрыт", 960, 640, _optional("screens", "draw_levels_screen"), "#141018"),
        ArtifactDef("screen.shop", "screens", "03.3", "Улучшения за монеты",
                    "960×640 · куплено / купить / не хватает", 960, 640, _optional("screens", "draw_shop_screen"), "#141018"),
    ]


def registry() -> List[ArtifactDef]:
    return _registry()


def render_artifact(a: ArtifactDef) -> Buffer:
    buf = E.create_buffer(a.width, a.height)
    if a.draw is None:
        raise NotImplementedError(a.id)
    a.draw(buf)
    return buf
