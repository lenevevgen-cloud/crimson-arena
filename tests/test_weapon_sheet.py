"""Ход 31, задача 1: авторский лист оружия — кропы по сетке, без пересэмплирования, в Кодексе и HUD.

Проверяем: (1) копия листа в weapon_art/ байтово совпадает с авторской; (2) 10 строк в порядке WEAPON_ORDER;
(3) каждая версия — ровные блоки своего шага (6/2/1/6), выровненные по bbox; (4) размеры версий одного ствола
согласованы (один рисунок в четырёх масштабах); (5) иконки собраны в assets; (6) закрытое оружие в Кодексе —
силуэт; (7) в слоте боя — авторский HUD-кроп; (8) без файла — пусто (фолбэк).

Запуск: python tests/test_weapon_sheet.py
"""
import filecmp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import weapon_sheet as W  # noqa: E402
from weapons import WEAPON_ORDER  # noqa: E402
import test_corpses as T  # noqa: E402


def _art():
    return W.load_weapon_art()


def test_copy_matches_author_sheet() -> None:
    a = os.path.join(ROOT, "weapon_art", "weapons_sheet.png")
    b = os.path.join(ROOT, "reports", "step30.4", "weapons_sheet.png")
    assert filecmp.cmp(a, b, shallow=False), "weapon_art/weapons_sheet.png должен совпадать с авторским листом"


def test_ten_rows_in_weapon_order() -> None:
    sheet = pygame.image.load(W.sheet_path())
    assert sheet.get_size() == (528, 1924), sheet.get_size()
    assert len(W._row_bands(sheet)) == len(WEAPON_ORDER) == 10
    assert list(_art().keys()) == WEAPON_ORDER


def test_blocks_are_uniform_and_aligned() -> None:
    """Каждая версия: bbox кратен шагу, каждый b×b блок одного цвета (пиксель-арт, без интерполяции)."""
    sheet = pygame.image.load(W.sheet_path())
    bands = W._row_bands(sheet)
    for band in bands:
        for name, (x0, x1, b) in W.COLUMNS.items():
            bb = W._cell_bbox(sheet, band, (x0, x1, b))
            assert bb is not None, (name, band)
            bx0, by0, bx1, by1 = bb
            w, h = bx1 - bx0 + 1, by1 - by0 + 1
            assert w % b == 0 and h % b == 0, (name, band, w, h, b)
            for j in range(0, h, b):
                for i in range(0, w, b):
                    ref = sheet.get_at((bx0 + i, by0 + j))
                    for dy in range(b):
                        for dx in range(b):
                            c = sheet.get_at((bx0 + i + dx, by0 + j + dy))
                            assert (c.r, c.g, c.b) == (ref.r, ref.g, ref.b), (name, band, i, j)


def test_sizes_match_across_versions() -> None:
    """Один рисунок в четырёх масштабах: нативный размер совпадает у кодекса, силуэта и HUD; список — ×2."""
    for wid, v in _art().items():
        codex, sil, hud, lst = v["codex"], v["silhouette"], v["hud"], v["list"]
        assert codex.get_size() == sil.get_size() == hud.get_size(), (wid, codex.get_size(), hud.get_size())
        assert lst.get_size() == (2 * hud.get_size()[0], 2 * hud.get_size()[1]), (wid, lst.get_size())


def test_native_pixels_are_exact_colors() -> None:
    """Нативный пиксель = цвет центра блока листа (без смешивания); альфа 0 только у фона."""
    sheet = pygame.image.load(W.sheet_path())
    band = W._row_bands(sheet)[0]
    hud = W._as_list_or_hud(sheet, band, "hud")
    bb = W._cell_bbox(sheet, band, W.COLUMNS["hud"])
    for y in range(hud.get_height()):
        for x in range(hud.get_width()):
            s = sheet.get_at((bb[0] + x, bb[1] + y))
            p = hud.get_at((x, y))
            if W._is_fg(s):
                assert (p.r, p.g, p.b, p.a) == (s.r, s.g, s.b, 255)
            else:
                assert p.a == 0


def test_assets_build_icons_from_sheet() -> None:
    g = T._game()
    ic = g.assets["icons"]
    for wid in WEAPON_ORDER:
        nat = _art()[wid]["codex"].get_size()
        k = W.CODEX_SCALE
        assert ic[f"wpn:{wid}"].get_size() == (nat[0] * k, nat[1] * k)  # карточка: нативный ×2, без пересэмплирования
        assert ic[f"wpnsil:{wid}"].get_size() == (nat[0] * k, nat[1] * k)
        assert ic[f"wpn:{wid}"].get_height() <= 56 - 4, "иконка помещается в карточку Кодекса 56 px"
        assert ic[f"wpnhud:{wid}"].get_size() == _art()[wid]["hud"].get_size()
        assert ic[f"wpnlist:{wid}"].get_size() == _art()[wid]["list"].get_size()


def test_closed_weapon_card_uses_silhouette() -> None:
    """В Кодексе закрытый ствол получает силуэт (wpnsil:), открытый — карточку (wpn:)."""
    g = T._game()
    icons = g.assets["icons"]
    seen = {}

    def spy(self, surf, rect, entry, icon=None):
        if entry.kind == "weapon":  # классы и эволюции в этом тесте не сравниваем
            seen[entry.uid] = (entry.status, icon)

    orig = type(g.hud)._paint_arsenal_card
    type(g.hud)._paint_arsenal_card = spy
    try:
        g.hud._draw_codex_arsenal(pygame.Surface((1280, 720)), g.save, pygame.Rect(40, 150, 1200, 560), 0, icons)
    finally:
        type(g.hud)._paint_arsenal_card = orig
    assert seen["pistol"][0] == "open" and seen["pistol"][1] is icons["wpn:pistol"]
    assert len(seen) == 10, sorted(seen)
    closed = [u for u, (st, _) in seen.items() if st == "closed"]
    assert closed, "в сохранении должны быть закрытые стволы"
    for u in closed:
        assert seen[u][1] is icons[f"wpnsil:{u}"], u


def test_hud_slot_uses_authored_hud_crop() -> None:
    """Слот оружия в бою берёт авторский HUD-кроп (hud_icons), а не процедурный спрайт."""
    g = T._game()
    marker = pygame.Surface((23, 17), pygame.SRCALPHA)
    marker.fill((255, 0, 255, 255))
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    hud_icons = dict(g.assets["icons"])
    hud_icons["wpnhud:pistol"] = marker
    g.hud.draw_hud(surf, g.player, "t", 1, 3, g.assets["weapons"], None, hud_icons=hud_icons)
    found = any(surf.get_at((x, y))[:3] == (255, 0, 255) for x in range(0, 1280) for y in range(560, 720))
    assert found, "маркер HUD-кропа должен появиться в нижней панели слотов"


def test_missing_sheet_gives_empty_art() -> None:
    assert W.load_weapon_art(path=os.path.join(ROOT, "weapon_art", "no_such_file.png")) == {}


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
