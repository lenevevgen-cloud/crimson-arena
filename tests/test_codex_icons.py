"""Шаг 30.1, п.4: иконки Кодекса (уникальность, покрытие), бейджи классов, спрайты стволов, строки карточек
(«После покупки…», «Ранг…») и граница клипа прокрутки.

Строки, которые не помещаются в карточку даже с переносом, тест НЕ усекает молча: они собираются списком
и выводятся в сообщении проверки (список — автору).
Запуск: python tests/test_codex_icons.py
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import codex as codex  # noqa: E402
import codex_icons as CI  # noqa: E402
import hud as H  # noqa: E402
import main as M  # noqa: E402
import rankfx  # noqa: E402
import upgrades  # noqa: E402
from evolutions import EVOLUTIONS  # noqa: E402
from player import CHARACTER_CLASSES  # noqa: E402
from weapons import WEAPONS  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import test_corpses as T  # noqa: E402


def _game() -> "M.Game":
    g = T._game()
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.save.all_weapons_open = True
    return g


def _wrap_lines(font, text: str, max_w: int) -> list:
    """Тот же алгоритм переноса, что hud._draw_wrapped_text, но без ограничения по строкам."""
    lines, line = [], ""
    for w in text.split(" "):
        test = (line + " " + w).strip()
        if font.size(test)[0] <= max_w:
            line = test
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def test_upgrade_icons_are_unique() -> None:
    """20 улучшений — 20 разных картинок (и разные пары категория+символ)."""
    g = _game()
    icons = g.assets["icons"]
    pool = upgrades.UPGRADE_POOL
    assert len(pool) == 20, len(pool)
    digests = {}
    for u in pool:
        key = pygame.image.tobytes(icons[u.uid], "RGBA")
        assert key not in digests, f"иконка {u.uid} повторяет {digests[key]}"
        digests[key] = u.uid
    specs = [CI.UPGRADE_ICON_SPEC[u.uid] for u in pool]
    assert len(set(specs)) == len(specs), "пары (категория, символ) повторяются"
    syms = [s for _, s in specs]
    assert len(set(syms)) == len(syms), f"символы повторяются: {sorted(syms)}"


def test_codex_tab_icons_unique_across_sections() -> None:
    """Шаг 30.1, п.4г: на вкладке «Улучшения» 20 улучшений + 21 узел дерева + 15 товаров — 56 разных иконок
    (по байтам и по паре категория+символ). Буквенных кружков нет: иконка берётся из assets по uid."""
    g = _game()
    icons = g.assets["icons"]
    uids = [e.uid for _, entries in codex.upgrade_tab_sections(g.save, (), ()) for e in entries]
    assert len(uids) == 56, len(uids)
    seen = {}
    for uid in uids:
        assert uid in icons, f"нет иконки {uid} (ошибка сборки)"
        key = pygame.image.tobytes(icons[uid], "RGBA")
        assert key not in seen, f"иконка {uid} повторяет {seen[key]}"
        seen[key] = uid
    specs = [CI.CODEX_ICON_SPEC[u] for u in uids]
    assert len(set(specs)) == len(specs), "пары (категория, символ) повторяются на вкладке"
    assert len({s for _, s in specs}) == len(specs), "символы повторяются на вкладке"


def test_skill_and_shop_specs_cover_pool() -> None:
    import shop as SH
    import skilltree as ST
    assert set(CI.SKILL_ICON_SPEC) == {n.uid for n in ST.SKILL_NODES}, set(CI.SKILL_ICON_SPEC) ^ {n.uid for n in ST.SKILL_NODES}
    assert set(CI.SHOP_ICON_SPEC) == {s.uid for s in SH.SHOP_POOL}, set(CI.SHOP_ICON_SPEC) ^ {s.uid for s in SH.SHOP_POOL}


def test_upgrade_spec_covers_pool_exactly() -> None:
    pool_uids = {u.uid for u in upgrades.UPGRADE_POOL}
    assert set(CI.UPGRADE_ICON_SPEC) == pool_uids, (set(CI.UPGRADE_ICON_SPEC) ^ pool_uids)


def test_every_card_has_icon() -> None:
    """У каждого элемента вкладки «Оружие и классы» и «Улучшения» (улучшения) — иконка; без букв."""
    icons = _game().assets["icons"]
    for wid in WEAPONS:
        assert f"wpn:{wid}" in icons, f"нет спрайта оружия {wid}"
    for cid in CHARACTER_CLASSES:
        assert f"cls:{cid}" in icons, f"нет бейджа класса {cid}"
    for e in EVOLUTIONS:
        assert f"evo:{e.uid}" in icons, f"нет иконки эволюции {e.uid}"
    for u in upgrades.UPGRADE_POOL:
        assert u.uid in icons, f"нет иконки улучшения {u.uid}"


def test_weapon_icons_fill_contain_box() -> None:
    icons = _game().assets["icons"]
    for wid in WEAPONS:
        img = icons[f"wpn:{wid}"]
        # ход 31, п.1: иконка — авторский кроп ×2 (нативный пиксель-арт), а не квадрат 40×40; помещается в карточку 56 px
        assert img.get_width() <= 56 - 4 and img.get_height() <= 56 - 4, (wid, img.get_size())
        assert any(img.get_at((x, y)).a > 0 for x in range(img.get_width()) for y in range(img.get_height())), f"{wid}: пустой спрайт"


CI_CLASS_IDS = ("rifleman", "saboteur", "drummer", "berserker")  # = assets.AI3_CLASS_IDS


def test_class_icons_are_class_sprites_not_drawn_badges() -> None:
    """Ход 30, п.2: значок класса — кадр класса из генератора (тот же, что в бою), не нарисованный шестиугольник.
    Проверка: значок = обрезка кадра покоя (индекс 8) без масштабирования; классы различаются; тело целиком в боксе."""
    g = _game()
    icons = g.assets["icons"]
    pc = g.assets["player_classes"]
    cids = list(CI_CLASS_IDS)
    datas = [pygame.image.tobytes(icons[f"cls:{c}"], "RGBA") for c in cids]
    assert len(set(datas)) == len(cids), "значки классов не различаются"
    for c in cids:
        img = icons[f"cls:{c}"]
        assert img.get_size() == (CI.CLASS_ICON_BOX, CI.CLASS_ICON_BOX), (c, img.get_size())
        frame = pc[c]["down"][8]
        r = frame.get_bounding_rect()
        expect = CI.make_class_icon(frame)
        assert pygame.image.tobytes(expect, "RGBA") == datas[cids.index(c)], f"{c}: значок не равен кадру класса"
        body = img.get_bounding_rect()
        assert body.w == r.w and body.h == r.h, f"{c}: масштаб не 1:1 ({body.size} против {r.size})"
        assert body.w <= CI.CLASS_ICON_BOX - 2 * CI.CLASS_ICON_PAD and body.h <= CI.CLASS_ICON_BOX - 2 * CI.CLASS_ICON_PAD, c


def test_upgrade_card_lines_fit_or_are_listed() -> None:
    """Строки карточки улучшения: «Ранг N → N+1 / max» в одну строку; «После покупки…» — не больше 3 строк.
    Всё, что не помещается, перечисляется (не усекается молча)."""
    g = _game()
    hud = g.hud
    font = hud.font_xs
    text_w = H.CODEX_CARD_W - 32  # ширина строки эффекта в карточке улучшения (как в _paint_upgrade_card)
    too_long, rank_bad = [], []
    for u in upgrades.UPGRADE_POOL:
        for lvl in range(0, u.max_level):
            if font.size(f"Ранг {lvl} → {lvl + 1} / {u.max_level}")[0] > text_w:
                rank_bad.append((u.uid, lvl))
            lines = _wrap_lines(font, rankfx.upgrade_next_rank(u.uid, lvl), text_w)
            if len(lines) > 3:
                too_long.append((u.uid, lvl, len(lines), rankfx.upgrade_next_rank(u.uid, lvl)))
    assert not rank_bad, f"строка «Ранг…» не помещается в одну строку: {rank_bad}"
    assert not too_long, "строки «После покупки…» не помещаются в 3 строки (список автору):\n" + "\n".join(
        f"  {uid} ур.{lvl}: {n} строк — {t}" for uid, lvl, n, t in too_long)


def test_codex_scroll_clip_edge_matches_last_card() -> None:
    """Шаг 30.1, п.4е: при полной прокрутке нижний край последней карточки совпадает с краем клипа (экран)."""
    g = _game()
    hud = g.hud
    g.screen.fill((0, 0, 0))
    hud.draw_codex(g.screen, g.save, 1, (), (), g.assets["icons"], 10 ** 6, g.assets["monsters"])
    assert hud.codex_last_bottom == hud.codex_area.bottom, (hud.codex_last_bottom, hud.codex_area.bottom)


def test_codex_card_lines_fit_or_are_listed() -> None:
    """M: раскладка карточки кодекса (все 56 записей, три раздела) — названия (sm) до 2 строк, описание (xs) до 3,
    эффект (xs) до 2; ни одно слово не шире колонки; ничего не усекается (нет «…» в строках). Реальная ширина
    колонки текста — H.CODEX_TEXT_W (раньше тест мерил 194 px при реальных 168 px)."""
    g = _game()
    font_sm, font_xs = g.hud.cx_font["sm"], g.hud.cx_font["xs"]
    too_long, wide, cut = [], [], []
    entries = [e for _, es in codex.upgrade_tab_sections(g.save, (), ()) for e in es]
    assert len(entries) == 56, len(entries)
    for e in entries:
        for label, text, font, width, limit in (
            ("название", e.name, font_sm, H.CODEX_TEXT_W, H.CODEX_NAME_MAX),
            ("описание", e.description, font_xs, H.CODEX_TEXT_W, H.CODEX_DESC_MAX),
            ("эффект", e.effect, font_xs, H.CODEX_CARD_W - 20, H.CODEX_EFF_MAX),
        ):
            for w in text.split(" "):
                if font.size(w)[0] > width:
                    wide.append((e.uid, label, w))
            n = len(_wrap_lines(font, text, width))
            if n > limit:
                too_long.append((e.uid, label, n, text))
            if "…" in text:
                cut.append((e.uid, label))
    assert not wide, "слово шире колонки: " + repr(wide)
    assert not too_long, "строки карточек кодекса не помещаются (список автору):\n" + "\n".join(
        f"  {uid} {label}: {n} строк — {text}" for uid, label, n, text in too_long)
    assert not cut, "усечение многоточием: " + repr(cut)
    assert H.CODEX_TEXT_W >= 178, "колонка текста уже самого длинного слова («Самонаводящиеся» 178 px)"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
