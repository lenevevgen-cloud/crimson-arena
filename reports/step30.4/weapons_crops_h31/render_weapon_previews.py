"""Ход 31, п.1: превью «до/после» — авторские кропы оружия в Кодексе, в слоте боя и строка списка (мок).

Запуск из корня репозитория:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step30.4/weapons_crops_h31/render_weapon_previews.py

ДО  — процедурные иконки (codex_icons.make_weapon_icon от спрайтов assets["weapons"]) и HUD без hud_icons.
ПОСЛЕ — текущая сборка: авторские кропы (wpn:/wpnsil:) в Кодексе, wpnhud: в слоте боя.
Сохранение игры — временное (tests/test_corpses._game), прогресс реальный не трогается.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import test_corpses as T  # noqa: E402
import codex_icons as CI  # noqa: E402
import weapon_sheet as W  # noqa: E402
from weapons import WEAPON_ORDER, WEAPONS  # noqa: E402

OUT = os.path.join(HERE, "previews")


def procedural_icons(g):
    """ДО: иконки оружия, какими они были до п.1 (процедурный спрайт → make_weapon_icon)."""
    ic = dict(g.assets["icons"])
    for wid, spr in g.assets["weapons"].items():
        if wid in WEAPON_ORDER:
            ic[f"wpn:{wid}"] = CI.make_weapon_icon(spr)
    return ic


def codex_canvas(g, icons, title):
    W_, H_ = 1240, 600
    canvas = pygame.Surface((W_, H_))
    canvas.fill((18, 16, 26))
    font = pygame.font.Font(None, 26)
    canvas.blit(font.render(title, True, (235, 235, 240)), (20, 12))
    g.hud._draw_codex_arsenal(canvas, g.save, pygame.Rect(20, 40, 1200, 550), 0, icons)
    return canvas


def hud_canvas(g, hud_icons, title, scale=2):
    g.player.owned_weapons = ["pistol", "shotgun", "cryo", "acid"]
    g.player.current_weapon = "cryo"
    g.player.ammo.update({"shotgun": 20, "cryo": 10, "acid": 9})
    surf = pygame.Surface((1280, 720))
    surf.fill((28, 30, 36))
    g.hud.draw_hud(surf, g.player, "Застава", 1, 3, g.assets["weapons"], None, hud_icons=hud_icons)
    band = surf.subsurface(pygame.Rect(0, 720 - 120, 1280, 120)).copy()
    big = pygame.transform.scale(band, (1280 * scale, 120 * scale))
    canvas = pygame.Surface((big.get_width(), big.get_height() + 30))
    canvas.fill((18, 16, 26))
    canvas.blit(pygame.font.Font(None, 26).render(title, True, (235, 235, 240)), (12, 6))
    canvas.blit(big, (0, 30))
    return canvas


def list_mock(g):
    """Строка списка — мок: в игре списка оружия нет; показываем кроп шага 2 px как он будет в строке."""
    art = W.load_weapon_art()
    font = pygame.font.Font(None, 24)
    row_h = 52
    canvas = pygame.Surface((760, 30 + row_h * len(WEAPON_ORDER) + 10))
    canvas.fill((18, 16, 26))
    canvas.blit(font.render("МОК — строка списка (в игре списка оружия нет; кроп шага 2 px, как в листе)", True,
                            (235, 235, 240)), (12, 8))
    for i, wid in enumerate(WEAPON_ORDER):
        y = 30 + i * row_h
        pygame.draw.rect(canvas, (28, 33, 46), (12, y, 736, row_h - 6), border_radius=8)
        spr = art[wid]["list"]
        canvas.blit(spr, (24, y + (row_h - 6 - spr.get_height()) // 2))
        name = font.render(WEAPONS[wid].name, True, (240, 240, 245))
        canvas.blit(name, (24 + 110, y + 8))
    return canvas


def main() -> int:
    pygame.init()
    pygame.display.set_mode((1280, 720))
    os.makedirs(OUT, exist_ok=True)
    g = T._game()
    before = codex_canvas(g, procedural_icons(g), "ДО: процедурные иконки (HEAD) — открыто: пистолет, дробовик, SMG; остальные — цветные")
    after = codex_canvas(g, g.assets["icons"], "ПОСЛЕ: авторские кропы — открыто цветные, закрыто силуэт (wpnsil:)")
    both = pygame.Surface((before.get_width(), before.get_height() * 2 + 10))
    both.fill((60, 60, 70))
    both.blit(before, (0, 0))
    both.blit(after, (0, before.get_height() + 10))
    pygame.image.save(both, os.path.join(OUT, "codex_before_after.png"))

    hb = hud_canvas(g, None, "ДО: слот боя — процедурный спрайт (HEAD)")
    ha = hud_canvas(g, g.assets["icons"], "ПОСЛЕ: слот боя — авторский HUD-кроп (шаг 1 px, ×2 для просмотра)")
    hboth = pygame.Surface((hb.get_width(), hb.get_height() + ha.get_height() + 10))
    hboth.fill((60, 60, 70))
    hboth.blit(hb, (0, 0))
    hboth.blit(ha, (0, hb.get_height() + 10))
    pygame.image.save(hboth, os.path.join(OUT, "hud_combat_before_after.png"))

    pygame.image.save(list_mock(g), os.path.join(OUT, "list_row_mock.png"))
    print("saved", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
