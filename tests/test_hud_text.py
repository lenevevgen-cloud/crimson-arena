"""Шаг 30.3, интеграция шрифта ui2 в игровой HUD (hud_text.py).

Проверяется:
  - все строки, которые рисует HUD, имеют маски в пакете ui2 (после normalize);
  - цвета текста — только тона из ui2/data/palette.json (render() бросает ValueError на чужой тон);
  - масштаб целый (×2/×3/×4/×6), без сглаживания: альфа 0 или 255, блоки пикселя ровные;
  - строки не шире заданной ширины (fit обрезает «...», число в строке волны не теряется);
  - в оверлеях HUD нет прямых вызовов pygame-шрифта и smoothscale (AST-проверка hud.py).

Запуск: python tests/test_hud_text.py (код выхода 0 — всё прошло).
"""
import ast
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import hud as H  # noqa: E402
import hud_text as HT  # noqa: E402

OVERLAY_FUNCS = {
    "_draw_combo", "_fit_line", "right_panel_rows", "draw_hud", "_draw_consumables",
    "draw_floor_timer", "draw_replace_hold", "draw_monster_banner", "draw_synergy_banner",
}


def _recording(log):
    real = HT.render

    def wrapped(text, role, color, shadow=False):
        log.append((text, role, color))
        return real(text, role, color, shadow)

    return wrapped


def _draw_all_states() -> list:
    """Прогон всех оверлеев HUD с разными состояниями; возвращает список (текст, роль, тон)."""
    import main as M
    from save_manager import SaveManager

    log = []
    real = HT.render
    HT.render = _recording(log)
    try:
        pygame.display.set_mode((1280, 720))
        g = M.Game()
        g.start_new_run(level_idx=0, diff_idx=0)
        g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
        g.state = M.STATE_PLAYING
        p = g.player
        hud = g.hud
        screen = pygame.Surface((1280, 720))

        class Boss:
            display_name = "Владыка"
            hp = 1450.0
            max_hp = 2600.0
            phase = 2
            dead = False

        for mode in ("evo", "empty", "full"):
            p.max_hp = 200.0
            p.hp = 77.0 if mode != "full" else 200.0
            p.level = 9
            p.xp = 44
            p.xp_to_next = 999
            p.score = 12345678
            p.coins = 99999
            p.medkits = 3 if mode == "full" else 0
            p.shield_charges = 0
            p.shop_ranks["orbital_strike"] = 1 if mode != "empty" else 0
            p.orbital_cd = 3.3 if mode == "evo" else 0.0
            p.orbital_cd_total = 10.0
            p.shop_ranks["time_dilation"] = 1
            p.shop_ranks["time_dilation"] = 0 if mode == "empty" else 1
            p.slowmo_timer = 2.5 if mode == "full" else 0.0
            p.slowmo_cd = 4.0 if mode == "evo" else 0.0
            p.slowmo_cd_total = 12.0
            p.dash_charges = 0 if mode != "full" else 2
            p.max_dash_charges = 2
            p.dash_cd_timer = 0.7
            p.current_weapon = "minigun" if mode == "evo" else "pistol"
            p.spinup = 0.4 if mode == "evo" else 1.0
            for lvl in (0, 9):
                hud.draw_hud(screen, p, "Уровень 10: Тронный зал Владыки" if lvl else "Уровень 1: Застава",
                             lvl + 1, 13, g.assets["weapons"], Boss(), next_wave_in=(None if lvl else 35.0),
                             combo_mult=4.0, combo_count=8, combo_decay=0.3, combo_flash=0.8 if lvl else 0.0,
                             weapon_open=None)
        hud.draw_floor_timer(screen, 600, 400, 7.3, 0)
        hud.draw_floor_timer(screen, 600, 400, 3.2, 0)
        hud.draw_replace_hold(screen, 600, 500, 0.5)
        hud.draw_replace_hold(screen, 600, 500, 1.0)
        hud.draw_monster_banner(screen, "КИСЛОТНЫЙ ПЛЕВАТЕЛЬ", "Опасен на дальней дистанции", 0.8)
        hud.draw_synergy_banner(screen, "ОГОНЬ И ЛЕД", "Замедление от заморозки усиливает ожог", 1.0)
    finally:
        HT.render = real
    return log


def test_every_drawn_string_has_glyphs() -> None:
    log = _draw_all_states()
    assert log, "HUD не выводит текст через hud_text"
    bad = {}
    for text, _role, _col in log:
        miss = HT.missing_glyphs(text)
        if miss:
            bad[text] = miss
    assert not bad, f"строки без масок в пакете: {bad}"


def test_drawn_colors_are_palette_tones() -> None:
    log = _draw_all_states()
    palette = set(HT.PALETTE.values())
    used = {col for _t, _r, col in log}
    assert used <= palette, f"тона вне палитры: {used - palette}"


def test_scales_are_integer_roles() -> None:
    assert set(HT.ROLE_SCALE.values()) <= {2, 3, 4, 6}, HT.ROLE_SCALE


def test_render_is_pixel_exact_without_smoothing() -> None:
    surf = HT.render("ОГОНЬ 12 x2", "md", HT.ACCENT)
    w, h = surf.get_size()
    assert h == HT.line_height("md")
    assert w == HT.measure("ОГОНЬ 12 x2", "md")
    alphas = set()
    for y in range(h):
        for x in range(w):
            alphas.add(surf.get_at((x, y)).a)
    assert alphas <= {0, 255}, f"полупрозрачные пиксели (сглаживание): {alphas}"


def test_fit_never_exceeds_width() -> None:
    rng = random.Random(30)
    alphabet = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя0123456789 :.-[]()/"
    for _ in range(400):
        text = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 60)))
        max_w = rng.randint(40, 300)
        surf = HT.fit(text, "sm", HT.TEXT, max_w)
        assert surf.get_width() <= max_w, (text, max_w, surf.get_width())


def test_normalize_covers_missing_masks() -> None:
    for src in ("−25%", "вперёд…", "Волна 2 • 13с", "Пистолет − 1 • …"):
        assert HT.missing_glyphs(src) == [], src


def test_wave_status_keeps_seconds() -> None:
    for wave in (1, 9, 10, 12, 13):
        for secs in (0.0, 9.5, 19.7, 35.0, 99.0):
            text, _col = H.wave_status(wave, 13, secs)
            assert HT.measure(text, "sm") <= H.PANEL_INNER_W, text
            assert "..." not in text, text
            assert str(int(-(-secs // 1))) in text, text  # число секунд на месте


def test_consumable_rows_are_not_trimmed() -> None:
    """Расходники: подписи и значения целиком, без «...» (шаг 30.3, вариант (а) решения автора)."""
    log = _draw_all_states()
    cons = [t for t, _r, _c in log if t.startswith(("[H]", "[Q]", "[E]", "щит"))]
    assert cons, "строки расходников не нарисованы"
    assert not [t for t in cons if "..." in t], f"обрезка в расходниках: {cons}"
    for t in cons:
        assert HT.measure(t, "xs") <= H.PANEL_INNER_W, t


def test_consumable_label_plus_value_fit_row() -> None:
    """Подпись + значение + зазор 6 px помещаются в строку панели расходников (pw-20 = 226 px при ×2)."""
    pairs = [("[Q] орбит.", "4.2с"), ("[Q] орбит.", "ГОТОВ"), ("[Q] орбит.", "нет"),
             ("[E] замедл.", "2.5с"), ("[E] замедл.", "ГОТОВ"), ("[E] замедл.", "нет"),
             ("[H] аптечка", "x2"), ("щит (авто)", "x1")]
    for label, value in pairs:
        total = HT.measure(label, "xs") + 6 + HT.measure(value, "xs")
        assert total <= 226, (label, value, total)


def test_banner_data_uses_full_variant() -> None:
    """Баннеры: на данных игры полный заголовок и полная подстрока влезают в BANNER_MAX_W (без «...»)."""
    import monsters
    import bestiary
    import upgrades
    for syn in upgrades.SYNERGY_POOL:
        assert HT.measure("СИНЕРГИЯ: " + syn.name, "md") <= H.BANNER_MAX_W, syn.name
        assert HT.measure(syn.effect, "xs") <= H.BANNER_MAX_W, syn.effect
    for spec in monsters.MONSTER_SPECS.values():
        assert HT.measure("НОВЫЙ ВИД: " + spec.name.upper(), "md") <= H.BANNER_MAX_W, spec.name
    for mtype, text in bestiary.DANGER_TEXT.items():
        assert HT.measure(text, "xs") <= H.BANNER_MAX_W, (mtype, text)


def test_banners_do_not_overlap() -> None:
    """Баннер синергии (y=92) по высоте не заходит на баннер вида (y=150); высота — по содержимому."""
    worst_title = HT.line_height("md")
    worst_sub = HT.line_height("xs")
    synergy_bottom = 92 + worst_title + worst_sub + H.BANNER_PAD
    assert synergy_bottom <= 150, synergy_bottom


def _ink_rows(surf) -> tuple:
    """Верх и низ видимых пикселей поверхности (альфа > 0), относительно её верха."""
    w, h = surf.get_size()
    rows = [y for y in range(h) if any(surf.get_at((x, y)).a for x in range(w))]
    return (rows[0], rows[-1]) if rows else (0, -1)


def test_combo_clears_class_lines_and_bar() -> None:
    """Комбо ниже «КЛАСС» (и правила Берсерка) на зазор не меньше высоты строки; полоса под текстом комбо,
    над консумаблами (панель расходников: верх 572). Координаты — из фактических ink-границ."""
    import player as PL
    rule = PL.CHARACTER_CLASSES["berserker"].rule
    cases = [
        ("rifleman", [(128, HT.render("КЛАСС: Рядовой", "xs", HT.GOLD))], H.COMBO_TEXT_Y),
        ("berserker", [(128, HT.render("КЛАСС: Берсерк", "xs", HT.GOLD)),
                       (146, HT.render(rule, "xs", HT.ACCENT_LT))], H.COMBO_TEXT_Y_BERSERK),
    ]
    combo = HT.render("КОМБО x2.50", "md", HT.ACCENT)
    cmb_top_rel, cmb_bot_rel = _ink_rows(combo)
    consumables_top = 720 - 14 - (30 + 4 * 24 + 8)  # panel_h расходников: см. hud._draw_consumables
    for name, lines, text_y in cases:
        lowest = max(y + _ink_rows(surf)[1] for y, surf in lines)
        cmb_top = text_y + cmb_top_rel
        assert cmb_top - lowest >= HT.line_height("xs"), (name, cmb_top, lowest)
        bar_y = text_y + H.COMBO_BAR_DY
        assert bar_y > text_y + cmb_bot_rel, (name, bar_y)  # полоса ниже ink комбо
        assert bar_y + 8 < consumables_top, (name, bar_y)


def test_berserk_rule_hidden_while_banner() -> None:
    """Раздел 4д, решение автора (вариант (в)): строка правила Берсерка не рисуется, пока на экране баннер;
    без баннера рисуется как раньше. Координаты и копирайт не меняются."""
    import player as PL
    import main as M
    from save_manager import SaveManager

    rule = PL.CHARACTER_CLASSES["berserker"].rule
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.state = M.STATE_PLAYING
    g.player.char_class = "berserker"
    screen = pygame.Surface((1280, 720))

    def drawn_with(banner_on: bool) -> list:
        log = []
        real = HT.render
        HT.render = _recording(log)
        try:
            g.hud.draw_hud(screen, g.player, "Уровень 1: Застава", 1, 4, g.assets["weapons"],
                           banner_on=banner_on)
        finally:
            HT.render = real
        return [t for t, _r, _c in log]

    assert rule in drawn_with(False), "без баннера правило должно рисоваться"
    assert rule not in drawn_with(True), "при баннере правило не рисуется"
    g.player.char_class = "rifleman"
    assert rule not in drawn_with(False), "у других классов правила нет"


def test_no_pygame_font_or_smoothscale_in_overlays() -> None:
    src = open(os.path.join(ROOT, "hud.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    offenders = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name in OVERLAY_FUNCS:
            seg = ast.get_source_segment(src, node) or ""
            for bad in ("font_xs.render", "font_sm.render", "font_md.render", "font_tiny.render",
                        "font_lg.render", "font_xl.render", "font_hint.render", "smoothscale"):
                if bad in seg:
                    offenders.append((node.name, bad))
    assert not offenders, f"прямой шрифт/сглаживание в оверлеях HUD: {offenders}"


def test_floor_timer_both_variants_draw() -> None:
    """N15 (ход 10): оба варианта таймера оружия на полу рисуют пиксели у дропа (вариант b — кольцо + цифры);
    фаза мигания для срочных секунд не падает. Порядок относительно препятствий — в main.py (после препятствий)."""
    saved = H.FLOOR_TIMER_VARIANT
    try:
        for variant in ("a", "b"):
            H.FLOOR_TIMER_VARIANT = variant
            hud = H.HUD(1280, 720)
            for ttl, now in ((19.4, 0), (3.2, 0)):
                surf = pygame.Surface((200, 200))
                surf.fill((10, 10, 10))
                hud.draw_floor_timer(surf, 100, 100, ttl, now, total=20.0)
                changed = sum(1 for x in range(200) for y in range(200) if surf.get_at((x, y))[:3] != (10, 10, 10))
                assert changed > 0, (variant, ttl)
            hud.draw_floor_timer(pygame.Surface((200, 200)), 100, 100, 3.2, 150, total=20.0)  # фаза мигания
    finally:
        H.FLOOR_TIMER_VARIANT = saved


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            failed += 1
            print("FAIL", t.__name__, e)
    print(f"{'OK' if not failed else 'FAIL'}: test_hud_text {len(tests) - failed}/{len(tests)}")
    return 1 if failed else 0


if __name__ == "__main__":
    pygame.init()
    pygame.display.set_mode((1280, 720))
    os.chdir(tempfile.mkdtemp())
    sys.exit(main())
