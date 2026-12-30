"""Шаг 30.1, п.3а/в/г: единый бокс иконок бестиария (contain), иконки эволюций по рецепту, меню без «РЕКОРДЫ».

Запуск: python tests/test_bestiary_icons.py
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

import assets as A  # noqa: E402
import bestiary as B  # noqa: E402
import hud as H  # noqa: E402
import main as M  # noqa: E402
import menu_fx  # noqa: E402
from evolutions import EVOLUTIONS  # noqa: E402
from save_manager import SaveManager  # noqa: E402
import test_corpses as T  # noqa: E402


def _game_all_met() -> "M.Game":
    g = T._game()
    sm = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    met = set(B.NEW_TYPES) | {"zombie", "boss:6"}
    sm.codex_monsters = set(met)
    sm.codex_seen = set(B.NEW_TYPES)
    sm.kill_counts = {"burrower": 30, "resonator": 12, "wasp": 3, "collector": 7}
    g.save = sm
    return g


def test_one_contain_box_for_all_bestiary_icons() -> None:
    """Все виды (старые спрайты и новые силуэты) — contain в один квадрат BEST_ICON_BOX."""
    g = _game_all_met()
    es = B.entries(g.save)
    assert es, "записи бестиария есть"
    box = H.BEST_ICON_BOX
    for e in es:
        if e.mtype in B.NEW_TYPES:
            img = g.hud._new_icon(e.mtype, True)
        else:
            img = g.hud._bestiary_sprite(e, g.assets["monsters"])
        w, h = img.get_size()
        assert max(w, h) <= box, (e.key, w, h, box)
        assert max(w, h) >= box - 1, f"{e.key}: иконка не заполняет бокс по большей стороне ({w}×{h}, бокс {box})"


def test_every_bestiary_monster_has_its_own_authored_icon() -> None:
    """Ход 35 (пересборка по карте автора): у каждого обычного вида и каждого босса — свой файл значка."""
    for mtype in B.BESTIARY_MONSTERS:
        assert B.override_path(mtype) is not None, f"нет значка вида {mtype}"
    for n in range(6, 11):
        assert B.override_path(f"boss:{n}") is not None, f"нет значка босса уровня {n}"


def test_authored_icons_are_distinct_pictures() -> None:
    """Ход 35 (пересборка): один и тот же рисунок не стоит в двух карточках (отравитель и раздуватель перепутались)."""
    import hashlib
    keys = list(B.BESTIARY_MONSTERS) + [f"boss:{n}" for n in range(6, 11)]
    digests = {}
    for key in keys:
        with open(B.override_path(key), "rb") as f:
            digests.setdefault(hashlib.sha256(f.read()).hexdigest(), []).append(key)
    dup = [v for v in digests.values() if len(v) > 1]
    assert not dup, f"одинаковые значки у разных видов: {dup}"


def test_evolution_icons_by_recipe_same_box_as_upgrades() -> None:
    g = T._game()
    icons = g.assets["icons"]
    for evo in EVOLUTIONS:
        key = f"evo:{evo.uid}"
        assert key in icons, f"нет иконки эволюции {evo.uid}"
        img = icons[key]
        # W2.9 (часть 1): пак ИИ3 (улучшения, узлы, товары) — 64 px; эволюции вне пака — 52 px.
        # Шаг 30.1 п. 3в: было 40 px. решение автора: читаемость иконки важнее прежнего инварианта (ход 10, решение 2).
        assert img.get_size() == (52, 52), (evo.uid, img.get_size())
        assert icons[evo.item].get_size() == (64, 64), (evo.item, icons[evo.item].get_size())
        assert any(img.get_at((x, y)).a > 0 for x in range(0, 52, 4) for y in range(0, 52, 4)), f"{evo.uid}: иконка пустая"


def test_evolution_icon_is_base_item_with_gold_ring_no_weapon_composite() -> None:
    """Ход 35, п.3: иконка эволюции — базовая иконка предмета в тёмном круге с золотым кольцом; без бейджа оружия."""
    icons = T._game().assets["icons"]
    for evo in EVOLUTIONS:
        img = icons[f"evo:{evo.uid}"]
        assert img.get_size() == (52, 52), (evo.uid, img.get_size())
        ring = img.get_at((26, 1))  # верх кольца
        assert ring.a > 0 and ring.r > 200 and ring.g > 180 and ring.b < 150, (evo.uid, tuple(ring))


def test_missing_recipe_part_is_build_error_not_fallback() -> None:
    """Нет иконки предмета рецепта — ошибка сборки (KeyError), а не буква и не пустой квадрат."""
    try:
        A._generate_evolution_icons({})
    except KeyError:
        pass
    else:
        raise AssertionError("без иконок предметов сборка должна падать")


def test_menu_has_no_records_button_or_best_line() -> None:
    assert "records" not in menu_fx.MENU_ORDER, menu_fx.MENU_ORDER
    g = T._game()
    assert not hasattr(g.hud, "menu_records_rect"), "кнопки «РЕКОРДЫ» нет"
    g.save.best = 1234  # строка «Рекорд: N» раньше рисовалась при best > 0
    g.best = 1234
    texts = []

    class FontSpy:
        def __init__(self, f):
            self._f = f

        def render(self, text, *a, **k):
            texts.append(str(text))
            return self._f.render(text, *a, **k)

        def __getattr__(self, name):
            return getattr(self._f, name)

    g.hud.font_sm = FontSpy(g.hud.font_sm)
    g.state = M.STATE_MENU
    g.draw()
    assert not any(t.startswith("Рекорд") for t in texts), texts
    assert not any("РЕКОРДЫ" in t for t in texts), texts
    assert "skills" not in menu_fx.MENU_ORDER, "«ДЕРЕВО УМЕНИЙ» переехало из меню в лагерь (решение автора)"


def test_authored_bestiary_icon_override_replaces_card_art() -> None:
    """Ход 30, п.4: механизм подмены. Файл bestiary_icons/<вид>.png меняет карточку (старая и новая); без файла — прежняя отрисовка.
    Значки самих монстров не меняются. Проверяем пиксели: с подменой ≠ без подмены; для вида без файла — равно."""
    old_dir = B.BESTIARY_ICON_DIR
    tmp = tempfile.mkdtemp(prefix="best_ov_")
    try:
        art = pygame.Surface((40, 40), pygame.SRCALPHA)
        art.fill((255, 0, 255, 255))
        pygame.image.save(art, os.path.join(tmp, "zombie.png"))
        pygame.image.save(art, os.path.join(tmp, "burrower.png"))
        B.BESTIARY_ICON_DIR = os.path.join(tmp, "none_here")  # без подмены
        g0 = _game_all_met()
        es = {e.mtype: e for e in B.entries(g0.save)}
        base_old = pygame.image.tobytes(g0.hud._bestiary_sprite(es["zombie"], g0.assets["monsters"]), "RGBA")
        base_new = pygame.image.tobytes(g0.hud._new_icon("burrower", True), "RGBA")
        base_other = pygame.image.tobytes(g0.hud._bestiary_sprite(es["sprinter"], g0.assets["monsters"]), "RGBA")
        B.BESTIARY_ICON_DIR = tmp  # с подменой
        g1 = _game_all_met()
        es1 = {e.mtype: e for e in B.entries(g1.save)}
        ov_old = pygame.image.tobytes(g1.hud._bestiary_sprite(es1["zombie"], g1.assets["monsters"]), "RGBA")
        ov_new = pygame.image.tobytes(g1.hud._new_icon("burrower", True), "RGBA")
        ov_other = pygame.image.tobytes(g1.hud._bestiary_sprite(es1["sprinter"], g1.assets["monsters"]), "RGBA")
        assert ov_old != base_old, "подмена не применилась к старой карточке"
        assert ov_new != base_new, "подмена не применилась к новой карточке"
        assert ov_other == base_other, "вид без файла изменился"
        ov = B.load_override("zombie")
        assert ov is not None and ov.get_size() == (40, 40)
        assert B.override_path("boss:6") is None  # нет файла — None, без исключения
    finally:
        B.BESTIARY_ICON_DIR = old_dir


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
