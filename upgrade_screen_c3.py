"""W2.9, часть 2 — экран выбора улучшений по концепту 3 (cards_concept3, «кристалл») с заимствованиями из концепта 1.

Заимствования из концепта 1 (решение автора):
  • гекс-медальон с крупной иконкой (128 px, база пака ИИ3, без масштаба);
  • строка «было → стало» в рамочной панели с заклёпками;
  • клавиши 1/2/3 — прямоугольные, не ромбы;
  • звёздный фон приглушён на 1–2 тона от фона сцены.

Состав карточки не меняется: иконка, ранг, имя, описание, синергия, что даёт следующий ранг (здесь — «было → стало»).
Данные — реальные: rankfx.UPGRADE_EFFECTS (тот же источник, что и rankfx.upgrade_next_rank), upgrades.SYNERGIES_BY_UPGRADE,
категории — codex_icons.UPGRADE_ICON_SPEC. Все тексты — шрифт ui2 (hud_text), тона — только из ядра ui2.
Эволюции — тот же корпус карточки, золотой контур (UI-золото), иконка 40 px как есть (решение автора, W2.9 часть 1).
"""
from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

import pygame

import codex_icons
import hud_text as HT
import rankfx
from evolutions import EvolutionDef, is_evolution
from upgrades import SYNERGIES_BY_UPGRADE

CARD_W = 300
CARD_H = 440
GAP = 28
Y0 = 186            # верх карточек в кадре 1280×720
LIFT = 10           # приподнятость выделенной карточки
CHAMFER = 26        # срез углов «кристалла» (N9: крупные срезы, как в концепте)
TILE = 96           # плитка иконки, N9: ~90–100 px, гранёная рамка, двойная обводка категории
TILE_Y = 18         # верх плитки в карточке
TILE_ICON = 64      # иконка пака ИИ3 в плитке: 64 px nearest (база 128; допустимый целый масштаб)
PAD = 20            # внутренний отступ текста

# рамка категории — тона ядра ui2 (P08 — атака/тёплый, P09 — защита/инфо, M07 — утилита; золото только как UI)
CATEGORY_TONE = {"attack": "P08", "defense": "P09", "utility": "M07"}
EVOLUTION_TONE = "M07"


def _rgb(code: str) -> Tuple[int, int, int]:
    """Код тона ui2 (P08) или hex (#e2653f) → RGB."""
    h = HT.PALETTE.get(code, code).lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


# ---------------------------------------------------------------------------
# фон: звёзды, приглушённые на 1–2 тона от фона сцены (P00 → P02/P03)
# ---------------------------------------------------------------------------
_STARS: Optional[List[Tuple[int, int, int]]] = None


def _stars(w: int, h: int) -> List[Tuple[int, int, int]]:
    global _STARS
    if _STARS is None:
        rnd = random.Random(30)  # фиксированный сид: кадр детерминирован
        _STARS = [(rnd.randrange(w), rnd.randrange(h), rnd.choice((0, 0, 1))) for _ in range(70)]
    return _STARS


def draw_background(surf: pygame.Surface, w: int, h: int) -> None:
    shade = pygame.Surface((w, h), pygame.SRCALPHA)
    shade.fill((*_rgb("P00"), 214))
    surf.blit(shade, (0, 0))
    for x, y, tone in _stars(w, h):
        surf.fill(_rgb("P02" if tone == 0 else "P03"), pygame.Rect(x, y, 2, 2))


# ---------------------------------------------------------------------------
# примитивы
# ---------------------------------------------------------------------------
def _shield_points(w: int, h: int, c: int) -> List[Tuple[int, int]]:
    return [(c, 0), (w - c, 0), (w, c), (w, h - c), (w - c, h), (c, h), (0, h - c), (0, c)]


def _hex_points(cx: int, cy: int, r: int) -> List[Tuple[float, float]]:
    return [(cx + r * math.cos(math.radians(-90 + 60 * k)), cy + r * math.sin(math.radians(-90 + 60 * k))) for k in range(6)]


def _rivets(surf: pygame.Surface, rect: pygame.Rect, code: str) -> None:
    for x, y in ((rect.x + 4, rect.y + 4), (rect.right - 7, rect.y + 4), (rect.x + 4, rect.bottom - 7), (rect.right - 7, rect.bottom - 7)):
        surf.fill(_rgb(code), pygame.Rect(x, y, 3, 3))


def _text_c(surf: pygame.Surface, text: str, role: str, color: str, cx: int, y: int, max_w: int) -> int:
    """Строка по центру кадра карточки (fit — с «...» при нехватке ширины). Возвращает высоту строки."""
    s = HT.fit(text, role, color, max_w)
    surf.blit(s, (cx - s.get_width() // 2, y))
    return HT.line_height(role)


# ---------------------------------------------------------------------------
# карточка
# ---------------------------------------------------------------------------
def _effect_pair(uid: str, level: int) -> Optional[Tuple[str, str, str, int]]:
    """Первый эффект, который меняется на следующем ранге: (подпись, было, стало, направление). None — ранг полностью открыт."""
    if level >= rankfx.UPGRADE_MAP[uid].max_level:
        return None
    for label, fn in rankfx.UPGRADE_EFFECTS[uid]:
        raw_b, raw_a = fn(level), fn(level + 1)
        before, after = str(raw_b), str(raw_a)
        if before != after:
            # N7: направление по числам — +1 прирост (акцент категории), -1 падение (приглушённо)
            try:
                direction = 1 if float(raw_a) > float(raw_b) else -1
            except (TypeError, ValueError):
                direction = 1  # нечисловой эффект: изменение считаем приростом
            return label, before, after, direction
    return None


def _paint_delta(surf: pygame.Surface, before: str, after: str, after_col: str, cx: int, y: int, max_w: int) -> None:
    """N7: «было → стало»: было и стрелка приглушённо, «стало» — цветом категории (прирост) или приглушённо (падение).
    Если три части не помещаются в max_w — одна строка «было → стало» в цвете «стало» (fit)."""
    parts = [(before, HT.DIM), (" → ", HT.DIM), (after, after_col)]
    rendered = [HT.render(t, "sm", c) for t, c in parts]
    total = sum(r.get_width() for r in rendered)
    if total <= max_w:
        x = cx - total // 2
        for r in rendered:
            surf.blit(r, (x, y)); x += r.get_width()
    else:
        val = HT.fit(f"{before} → {after}", "sm", after_col, max_w)
        surf.blit(val, (cx - val.get_width() // 2, y))


def _facet_tile(surf: pygame.Surface, rect: pygame.Rect, tone_rgb, icon, evo: bool) -> None:
    """N9: плитка иконки — гранёная рамка (верх/лево — тон категории, низ/право — тёмный тон), двойная обводка
    категории (внешняя 1 px у края и внутренняя 1 px через зазор 2 px), тень под плиткой, иконка nearest по центру."""
    x, y, w, h = rect
    c = 8  # срез углов плитки
    outer = [(x + c, y), (x + w - c, y), (x + w, y + c), (x + w, y + h - c), (x + w - c, y + h), (x + c, y + h), (x, y + h - c), (x, y + c)]
    # тень под плиткой (тон P00 — темнее панели P02)
    pygame.draw.ellipse(surf, _rgb("P00"), (x + 4, y + h + 2, w - 8, 10))
    # фасеты: верх и лево — тон категории, низ и право — тёмный (P04)
    pygame.draw.polygon(surf, tone_rgb, outer)
    dark = _rgb("P04")
    pygame.draw.polygon(surf, dark, [(x + w, y + c), (x + w, y + h - c), (x + w - c, y + h), (x + c, y + h), (x + w - 6, y + h - 6), (x + w - 6, y + c + 2)])
    # внутренняя панель плитки (P01), срез меньше внешнего
    ins = 6
    inner = [(x + ins + 3, y + ins), (x + w - ins - 3, y + ins), (x + w - ins, y + ins + 3), (x + w - ins, y + h - ins - 3),
             (x + w - ins - 3, y + h - ins), (x + ins + 3, y + h - ins), (x + ins, y + h - ins - 3), (x + ins, y + ins + 3)]
    pygame.draw.polygon(surf, _rgb("P01"), inner)
    # двойная обводка категории: внутренняя линия у внутреннего края фасеты
    pygame.draw.polygon(surf, tone_rgb, inner, 1)
    if icon is not None:
        surf.blit(icon, icon.get_rect(center=(x + w // 2, y + h // 2)))


def paint_card(surf: pygame.Surface, x: int, y: int, upg, cur_lvl: int, hovered: bool, icon, syn_active: bool,
               banished: bool, key_label: str = "") -> pygame.Rect:
    """Карточка улучшения в точке (x, y) с приподнятостью при наведении. Возвращает прямоугольник карточки.
    N9: плитка иконки 96 px сверху; тело со срезами 26 px, внутренняя светлая окантовка, светлая вертикальная
    подложка; категорийный акцент — в плитке и обводке, не заливкой карточки."""
    evo = is_evolution(upg)
    lift = LIFT if hovered else 0
    r = pygame.Rect(x, y - lift, CARD_W, CARD_H)
    cat = "evolution" if evo else codex_icons.UPGRADE_ICON_SPEC.get(upg.uid, ("utility", ""))[0]
    tone = EVOLUTION_TONE if evo else CATEGORY_TONE.get(cat, "P09")
    fill = "P02" if not banished else "P01"

    shield = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
    pts = _shield_points(CARD_W, CARD_H, CHAMFER)
    pygame.draw.polygon(shield, _rgb(fill), pts)
    # лёгкая вертикальная подложка по центру карточки: тон P01 (темнее панели P02) — текст на ней контрастнее
    if not banished:
        pygame.draw.rect(shield, _rgb("P01"), pygame.Rect(CARD_W // 2 - 62, 0, 124, CARD_H))
    # внутренняя светлая окантовка по контуру (отступ 7 px, срез меньше внешнего)
    if not banished:
        ic = CHAMFER - 7
        inset = [(7 + ic, 7), (CARD_W - 7 - ic, 7), (CARD_W - 7, 7 + ic), (CARD_W - 7, CARD_H - 7 - ic),
                 (CARD_W - 7 - ic, CARD_H - 7), (7 + ic, CARD_H - 7), (7, CARD_H - 7 - ic), (7, 7 + ic)]
        pygame.draw.polygon(shield, _rgb("M09"), inset, 1)
    edge = _rgb(tone) if hovered and not banished else _rgb("P04")
    pygame.draw.polygon(shield, edge, pts, 3 if hovered else 2)
    if banished:  # N10: исключённая — красная рамка 2 px (M03: P11 на P01 даёт 3.22:1, M03 — 7.20:1)
        pygame.draw.polygon(shield, _rgb("M03"), pts, 2)
    cx = CARD_W // 2

    # плитка иконки 96 px: гранёная рамка, двойная обводка категории, тень, иконка 64 nearest
    tile = pygame.Rect(cx - TILE // 2, TILE_Y + (2 if evo else 0), TILE, TILE)  # эволюция: +2 px под метку «ЭВОЛЮЦИЯ» (мелкий фикс)
    _facet_tile(shield, tile, _rgb(tone if not banished else "P04"), icon, evo)

    if evo:  # метка «ЭВОЛЮЦИЯ» над плиткой
        _text_c(shield, "ЭВОЛЮЦИЯ", "xs", HT.PALETTE[EVOLUTION_TONE], cx, 2, CARD_W - 2 * PAD)

    # имя — до двух строк (md), под плиткой и тенью
    y_name = 140
    for line in HT.wrap_lines(upg.name, "md", CARD_W - 2 * PAD, max_lines=2):
        _text_c(shield, line, "md", HT.HEAD, cx, y_name, CARD_W - 2 * PAD)
        y_name += HT.line_height("md")
    # ранг — sm (N9: не мельче названия эффекта), строка под именем
    rank_y = y_name + 2
    if not evo:
        _text_c(shield, f"Ранг {cur_lvl}/{upg.max_level}", "sm", HT.DIM, cx, rank_y, CARD_W - 2 * PAD)
    desc_y = rank_y + HT.line_height("sm") + 6

    # описание (sm, до трёх строк) или для эволюции — рецепт и эффект
    if not evo:
        for line in HT.wrap_lines(upg.description, "sm", CARD_W - 2 * PAD, max_lines=3):
            _text_c(shield, line, "sm", HT.TEXT, cx, desc_y, CARD_W - 2 * PAD)
            desc_y += HT.line_height("sm") + 4
        # синергия (xs): перенос на две строки вместо многоточия (N9, без обрезок)
        syn_list = SYNERGIES_BY_UPGRADE.get(upg.uid, [])[:1]
        if syn_list:
            col = HT.PALETTE["P09"] if syn_active else HT.PALETTE["M05"]
            syn_y = max(desc_y + 4, 300)
            for line in HT.wrap_lines(f"Синергия: {syn_list[0].name}", "xs", CARD_W - 2 * PAD, max_lines=2):
                _text_c(shield, line, "xs", col, cx, syn_y, CARD_W - 2 * PAD)
                syn_y += HT.line_height("xs") + 2
    else:
        formula = "Рецепт: " + upg.formula
        for line in HT.wrap_lines(formula, "sm", CARD_W - 2 * PAD, max_lines=3):
            _text_c(shield, line, "sm", HT.TEXT, cx, desc_y, CARD_W - 2 * PAD)
            desc_y += HT.line_height("sm") + 4
        for line in HT.wrap_lines(upg.effect, "xs", CARD_W - 2 * PAD, max_lines=5):  # 5 строк: «гарантированный крит» без «...» (мелкий фикс)
            _text_c(shield, line, "xs", HT.DIM, cx, desc_y + 6, CARD_W - 2 * PAD)
            desc_y += HT.line_height("xs") + 2

    # панель «было → стало» (рамка, заклёпки) — геометрия и подсветка дельты (N7) НЕ меняются
    # N10: у исключённой карточки панель дельты не рисуется
    if not evo and not banished:
        panel = pygame.Rect(16, 346, CARD_W - 32, 52)  # мелкий фикс «на ок»: рамка +4 px по высоте, низ на месте (y=398)
        pygame.draw.rect(shield, _rgb("P01"), panel)
        pygame.draw.rect(shield, _rgb("P04"), panel, 2)
        _rivets(shield, panel, "M10")
        pair = _effect_pair(upg.uid, cur_lvl)
        if pair is None:
            _text_c(shield, "Ранг полностью открыт", "xs", HT.DIM, cx, panel.y + 17, panel.w - 8)
        else:
            label, before, after, direction = pair
            # подпись: ширина до внутренних заклёпок (panel.w - 8), перенос не нужен: «скорость передвижения» 250 px
            _text_c(shield, label, "xs", HT.DIM, cx, panel.y + 4, panel.w - 8)
            # N7: прирост — цветом категории (атака P08 4.8:1, защита P09, утилити M07), падение — приглушённо P05 5.5:1
            after_col = HT.PALETTE[tone] if direction > 0 else HT.DIM
            _paint_delta(shield, before, after, after_col, cx, panel.y + 26, panel.w - 24)  # центр панели: 346 + 26 = 372

    # прямоугольная клавиша под номером (1/2/3), у нижнего края — механика не менялась; у исключённой не рисуется
    if not banished:
        key = pygame.Rect(cx - 17, CARD_H - 40, 34, 30)
        pygame.draw.rect(shield, _rgb("P01"), key)
        pygame.draw.rect(shield, _rgb(tone), key, 2)
        if key_label:
            ks = HT.render(key_label, "sm", HT.PALETTE[tone])
            shield.blit(ks, ks.get_rect(center=key.center))

    if banished:
        # N10: диагонали нет. Всё содержимое — приглушённым тоном (затемнение P01), лента «ИСКЛЮЧЕНО»
        # на собственной полосе между плиткой и именем (не поверх текста), текст P07 на P11: 4.69:1
        shade = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        shade.fill((*_rgb("P01"), 200))
        shield.blit(shade, (0, 0))
        band = pygame.Rect(14, 116, CARD_W - 28, 22)
        pygame.draw.rect(shield, _rgb("P11"), band)
        pygame.draw.rect(shield, _rgb("M03"), band, 1)
        bt = HT.render("ИСКЛЮЧЕНО", "xs", HT.PALETTE["P07"])
        shield.blit(bt, bt.get_rect(center=band.center))
        pygame.draw.polygon(shield, _rgb("M03"), pts, 2)  # рамка поверх затемнения

    surf.blit(shield, r.topleft)
    return r


def draw_key_box(surf: pygame.Surface, rect: pygame.Rect, label: str, color: str, fill: str = "P01") -> None:
    pygame.draw.rect(surf, _rgb(fill), rect)
    pygame.draw.rect(surf, _rgb(color), rect, 2)
    s = HT.render(label, "sm", HT.PALETTE.get(color, color))
    surf.blit(s, s.get_rect(center=rect.center))


# ---------------------------------------------------------------------------
# экран
# ---------------------------------------------------------------------------
def draw_screen(surf: pygame.Surface, w: int, h: int, level: int, choices: Sequence, player, icons: Dict[str, pygame.Surface],
                mouse_pos: Tuple[int, int], rerolls_left: int, reroll_enabled: bool, banish_left: int) -> List[pygame.Rect]:
    """Экран выбора из трёх карточек. Возвращает прямоугольники карточек (для клика и тестов)."""
    draw_background(surf, w, h)

    title = HT.render(f"УРОВЕНЬ {level}!", "lg", HT.PALETTE["M07"])
    surf.blit(title, (w // 2 - title.get_width() // 2, 44))
    sub = HT.fit("Выберите одно улучшение (клик или клавиши 1, 2, 3)", "sm", HT.TEXT, w - 40)
    surf.blit(sub, (w // 2 - sub.get_width() // 2, 112))

    total = len(choices) * CARD_W + max(0, len(choices) - 1) * GAP
    x0 = (w - total) // 2
    rects: List[pygame.Rect] = []
    for idx, upg in enumerate(choices):
        x = x0 + idx * (CARD_W + GAP)
        banished = player.upgrades.is_banished(upg.uid)
        hovered = pygame.Rect(x, Y0, CARD_W, CARD_H).collidepoint(mouse_pos) and not banished
        cur_lvl = player.upgrades.get_level(upg.uid)
        syn_active = any(player.upgrades.has_synergy(s.uid) for s in SYNERGIES_BY_UPGRADE.get(upg.uid, []))
        icon = icons.get(f"evo:{upg.uid}") if is_evolution(upg) else _big_icon(upg.uid)
        paint_card(surf, x, Y0, upg, cur_lvl, hovered, icon, syn_active, banished, key_label=str(idx + 1))
        rects.append(pygame.Rect(x, Y0, CARD_W, CARD_H))  # зона клика — без приподнятия

    # подсказки клавиш: R — переброс, X — исключить, Tab — пропустить (прямоугольные клавиши)
    y = Y0 + CARD_H + 26
    segs = [
        ("R", f"Переброс (осталось: {max(0, rerolls_left)})", "P09" if reroll_enabled else "P05"),
        ("X", f"Исключить (осталось: {max(0, banish_left)})", "P08" if banish_left > 0 else "P05"),
        ("Tab", "Пропустить", "P07"),
    ]
    widths = []
    for key_s, text, col in segs:
        kw = max(28, HT.measure(key_s, "sm") + 12)
        widths.append((kw, HT.measure(text, "sm")))
    gap = 48
    total_w = sum(kw + 8 + tw for kw, tw in widths) + gap * (len(segs) - 1)
    x = w // 2 - total_w // 2
    for (key_s, text, col), (kw, tw) in zip(segs, widths):
        box = pygame.Rect(x, y - 4, kw, 28)
        draw_key_box(surf, box, key_s, HT.PALETTE[col])
        t = HT.render(text, "sm", HT.PALETTE[col])
        surf.blit(t, (box.right + 8, y))
        x += kw + 8 + tw + gap
    return rects


def _big_icon(uid: str) -> Optional[pygame.Surface]:
    """Иконка пака ИИ3 в плитке 96 px: 64 px nearest (N9). Нет файла — None (карточка рисуется без иконки, ошибка видна в тестах)."""
    try:
        return codex_icons.ai3_icon(uid, TILE_ICON)
    except FileNotFoundError:
        return None


