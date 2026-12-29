"""W1.3 — герой боя: Vanguard из menu_v2 (база, без плаща).

Кадры собираются из частей базового спрайта menu_v2/sprite64 (тот же рисунок, без правок пикселей
базы) со сдвигами частей для ходьбы, стойки и стрельбы. Ствол винтовки в бою не рисуется: оружие
отрисовывает Player.draw по углу прицела (как раньше), поэтому родная винтовка спрайта убрана.

Кадры на направление (8 штук, порядок важен для pick_frame):
  0..3  ходьба (фаза шага, корпус чуть опускается на шаге)
  4..5  стойка (дыхание 1 px, по часам)
  6..7  стрельба (отдача руки и корпуса назад на 1–2 px, затем возврат)

Направления: вправо — база, влево — зеркало, вверх/вниз — тот же боковой кадр (у Vanguard нет
фронтального вида; правило A среза 1, решение «на ок автора»).

Холст 68×68: спрайт сдвинут на OFF, чтобы контур 1 px P07 лёг внутрь холста и тело центрировалось
на точке хитбокса. Обводка P07 #f2f6ff α=255 — стандарт ai_art2 (как у монстров).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import pygame

from menu_v2 import palette as P
from menu_v2 import sprite64 as S

CANVAS = 68
OFF = (4, 1)                        # сдвиг спрайта на холсте: тело по центру холста 68 (центр 34), контур внутри
OUTLINE = (0xF2, 0xF6, 0xFF)        # P07 — стандарт контура ai_art2
EXCLUDED = ("rifle", "rifleP")      # ствол в бою рисует Player.draw по углу прицела
PREMIUM_ONLY = ("helmetP", "armP", "rifleP")
LEG_PARTS = ("farLeg", "nearLeg")
STEEL_MAP = {"d": "dark", "s": "shade", "k": "shade", "b": "suit", "l": "light", "h": "hi"}
BELT_CHARS = set("oOLtTu")          # оранжевые тона пояса (часть sash)

# Осветление тонов героя (доля до белого, 0..1). Полы боя почти все тёмные (яркость 39–89), тело средней
# яркости сливается с L06 (≈1.27). Подбор минимального осветления по метрике ≥2:1 — reports/step30.3/w1_3/search_lighten.py.
LIGHTEN: Dict[str, float] = {"rifleman": 0.45, "saboteur": 0.0, "drummer": 0.27, "berserker": 0.17}


def _mix_white(c: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    return tuple(int(round(v + (255 - v) * t)) for v in c)  # half-to-even через round


def _base_skin() -> Dict[str, Tuple[int, int, int]]:
    """Тона базового скина из menu_v2 (те же значения, что color_for для базы)."""
    T = P.TONE
    def u8(name):
        t = T[name]
        return (P.to_u8(t[0]), P.to_u8(t[1]), P.to_u8(t[2]))
    return {"suit": u8("steel"), "light": u8("steelLight"), "hi": u8("steelHi"),
            "dark": u8("steelDeep"), "shade": u8("steelShadow")}


def skin_for(cid: str, class_skin: Optional[Dict[str, Tuple[int, int, int]]]) -> Dict[str, Tuple[int, int, int]]:
    """Итоговый скин класса: тона (базовые или класса) с осветлением LIGHTEN[cid]."""
    base = dict(_base_skin()) if class_skin is None else dict(class_skin)
    base.setdefault("light", base.get("hi"))
    t = LIGHTEN.get(cid, 0.0)
    return {k: (_mix_white(v, t) if k != "belt" else v) for k, v in base.items()} if t else base

WALK_SPECS = [
    {"nearLeg": (0, 0), "farLeg": (0, 0), "*": (0, 0)},
    {"nearLeg": (2, -1), "farLeg": (-2, 0), "*": (0, -1)},
    {"nearLeg": (0, 0), "farLeg": (0, 0), "*": (0, 0)},
    {"nearLeg": (-2, 0), "farLeg": (2, -1), "*": (0, -1)},
]
IDLE_SPECS = [
    {"*": (0, 0)},
    {"*": (0, 1)},
]
SHOOT_SPECS = [
    {"arm": (-2, 0), "torso": (-1, 0), "backpack": (-1, 0), "helmet": (-1, 0), "*": (0, 0)},
    {"arm": (-1, 0), "*": (0, 0)},
]
STATE_SPECS = WALK_SPECS + IDLE_SPECS + SHOOT_SPECS   # индексы 0..3, 4..5, 6..7
IDLE_SLOT = 4
SHOOT_SLOT = 6

_BASE_PARTS = [p for p in S.PARTS if p["skin"] in ("base", "both") and p["name"] not in EXCLUDED]


def _offset(spec: Dict[str, Tuple[int, int]], name: str) -> Tuple[int, int]:
    if name in spec:
        return spec[name]
    if name in LEG_PARTS:
        return (0, 0)
    return spec.get("*", (0, 0))


def _cell_rgb(ch: str, part: str, skin: Optional[Dict[str, Tuple[int, int, int]]]) -> Tuple[int, int, int]:
    if skin is not None:
        if part == "sash" and ch in BELT_CHARS and "belt" in skin:
            return skin["belt"]
        if ch in STEEL_MAP:
            return skin[STEEL_MAP[ch]]
    c = S.color_for(ch, "base")
    return (P.to_u8(c[0]), P.to_u8(c[1]), P.to_u8(c[2]))


def _outline(canvas: pygame.Surface) -> pygame.Surface:
    """Контур 1 px: прозрачный пиксель с непрозрачным 4-соседом становится P07 (α=255). Силуэт не меняется."""
    w, h = canvas.get_size()
    src = canvas.copy()
    out = canvas.copy()
    for y in range(h):
        for x in range(w):
            if src.get_at((x, y)).a != 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a != 0:
                    out.set_at((x, y), (OUTLINE[0], OUTLINE[1], OUTLINE[2], 255))
                    break
    return out


def _state_surface(spec: Dict[str, Tuple[int, int]], skin: Optional[Dict[str, Tuple[int, int, int]]]) -> pygame.Surface:
    surf = pygame.Surface((CANVAS, CANVAS), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for p in _BASE_PARTS:
        dx, dy = _offset(spec, p["name"])
        for y, x, s in p["runs"]:
            for i, ch in enumerate(s):
                if ch == ".":
                    continue
                xx, yy = x + i + OFF[0] + dx, y + OFF[1] + dy
                if not (0 <= xx < CANVAS and 0 <= yy < CANVAS):
                    raise ValueError(f"часть {p['name']} вышла за холст {CANVAS}: ({xx},{yy})")
                r, g, b = _cell_rgb(ch, p["name"], skin)
                surf.set_at((xx, yy), (r, g, b, 255))
    return _outline(surf)


def _check_margin(surf: pygame.Surface) -> None:
    """Контур не касается края холста: крайний ряд и столбец пусты."""
    w, h = surf.get_size()
    for x in range(w):
        if surf.get_at((x, 0)).a or surf.get_at((x, h - 1)).a:
            raise ValueError("контур касается края холста по горизонтали")
    for y in range(h):
        if surf.get_at((0, y)).a or surf.get_at((w - 1, y)).a:
            raise ValueError("контур касается края холста по вертикали")


def frames_right(skin: Optional[Dict[str, Tuple[int, int, int]]] = None) -> List[pygame.Surface]:
    """8 кадров для направления «вправо» (база — винтовка не нужна, ствол рисует бой)."""
    out = [_state_surface(spec, skin) for spec in STATE_SPECS]
    for s in out:
        _check_margin(s)
    return out


def frames_for(skin: Optional[Dict[str, Tuple[int, int, int]]] = None) -> Dict[str, List[pygame.Surface]]:
    """{направление: 8 кадров}. Влево — зеркало; вверх/вниз — боковой кадр (фронта у Vanguard нет)."""
    right = frames_right(skin)
    left = [pygame.transform.flip(s, True, False) for s in right]
    return {"right": right, "left": left, "up": right, "down": right}


def pick_frame(frames: List[pygame.Surface], anim_t: float, moving: bool, shooting: bool,
               recoil: float = 0.0) -> pygame.Surface:
    """Кадр по состоянию. Раскладка: [кадры ходьбы…, покой ×2, выстрел ×2]; ходьба — walk_n = len − 4
    (базовый набор 4, класс ИИ3 — 8 полушагов; ход 30, задача 4). Фаза anim_t — по пути (player.walk_dist)."""
    if len(frames) < 8:
        return frames[int(anim_t) % len(frames)]
    walk_n = len(frames) - 4
    idle_slot = walk_n
    shoot_slot = walk_n + 2
    if shooting:
        return frames[shoot_slot if recoil > 0.5 else shoot_slot + 1]
    if moving:
        return frames[int(anim_t) % walk_n]
    ticks = pygame.time.get_ticks() if pygame.get_init() else 0
    return frames[idle_slot + (ticks // 500) % 2]
