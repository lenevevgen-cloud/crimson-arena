"""Артефакты для арены (ход «лист иконок и скрин карточек»). Код игры не меняется.

1) Лист иконок — реальный рендер assets["icons"] (тот же путь, что в игре): группы улучшения (upgrades.UPGRADE_POOL),
   дерево умений (skilltree.SKILL_NODES), магазин (shop.SHOP_POOL). Под каждой иконкой — имя из кода и uid.
2) Экран выбора улучшений (hud.draw_upgrade_screen) из реального забега: обычный кадр и кадр с наведением на вторую карточку.
Запуск: из любой папки: python arena_brief_render.py  -> файлы в этой папке.
"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import random  # noqa: E402
import assets as A  # noqa: E402
import main as M  # noqa: E402
import upgrades as U  # noqa: E402
import shop as S  # noqa: E402
import skilltree as ST  # noqa: E402
import hud as H  # noqa: E402
import hud_text as HT  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SCALE = 3          # эскиз-лист ×3 (нативный рендер — 40×40 px, см. отчёт)


def icon_sheet(title: str, items, icons, out_name: str, cols: int = 8) -> dict:
    """items: [(uid, name)]; иконка ×SCALE, под ней имя из кода и uid (DejaVu Sans — отчётная графика)."""
    cell_w, cell_h = 40 * SCALE + 24, 40 * SCALE + 46
    rows = (len(items) + cols - 1) // cols
    sheet = pygame.Surface((cols * cell_w + 24, rows * cell_h + 60))
    sheet.fill((18, 20, 28))
    f_title = pygame.font.Font(FONT, 18)
    f_name = pygame.font.Font(FONT, 12)
    f_uid = pygame.font.Font(FONT, 10)
    sheet.blit(f_title.render(title, True, (235, 240, 250)), (12, 12))
    sizes = set()
    for i, (uid, name) in enumerate(items):
        ic = icons[uid]
        sizes.add(ic.get_size())
        x = 12 + (i % cols) * cell_w
        y = 44 + (i // cols) * cell_h
        pygame.draw.rect(sheet, (28, 33, 46), pygame.Rect(x, y, cell_w - 12, cell_h - 12), border_radius=6)
        big = pygame.transform.scale(ic, (40 * SCALE, 40 * SCALE))
        sheet.blit(big, (x + 12, y + 8))
        sheet.blit(f_name.render(name, True, (220, 226, 238)), (x + 6, y + 8 + 40 * SCALE + 6))
        sheet.blit(f_uid.render(uid, True, (140, 150, 170)), (x + 6, y + 8 + 40 * SCALE + 22))
    out = os.path.join(HERE, out_name)
    pygame.image.save(sheet, out)
    return {"file": out_name, "items": len(items), "icon_sizes": sorted(sizes)}


def render_icons(arts) -> list:
    icons = arts["icons"]
    groups = [
        ("Улучшения (upgrades.UPGRADE_POOL)", [(u.uid, u.name) for u in U.UPGRADE_POOL], "icons_current_upgrades.png"),
        ("Дерево умений (skilltree.SKILL_NODES)", [(n.uid, n.name) for n in ST.SKILL_NODES], "icons_current_skilltree.png"),
        ("Магазин (shop.SHOP_POOL)", [(s.uid, s.name) for s in S.SHOP_POOL], "icons_current_shop.png"),
    ]
    out = []
    for title, items, fname in groups:
        missing = [uid for uid, _ in items if uid not in icons]
        if missing:
            raise SystemExit(f"нет иконки для {missing}")
        out.append(icon_sheet(title, items, icons, fname))
    return out


def render_cards() -> None:
    random.seed(7)  # фиксированный выбор карточек для воспроизводимости кадра
    g = M.Game()
    g.start_new_run(0)
    g.upgrade_choices = g._build_choices()
    surf = pygame.Surface((1280, 720))
    mouse = (0, 0)
    args = dict(rerolls_left=g.rerolls_left, reroll_enabled=g._can_reroll(), banish_left=g.player.upgrades.banish_left)
    g.hud.draw_upgrade_screen(surf, g.upgrade_choices, g.player, g.assets["icons"], mouse, **args)
    pygame.image.save(surf, os.path.join(HERE, "cards_current.png"))
    rects = list(g.hud.upgrade_rects)
    if len(rects) >= 2:
        mouse = rects[1].center
        surf2 = pygame.Surface((1280, 720))
        g.hud.draw_upgrade_screen(surf2, g.upgrade_choices, g.player, g.assets["icons"], mouse, **args)
        pygame.image.save(surf2, os.path.join(HERE, "cards_current_hover.png"))
        print("hover on card 2 at", mouse, "rects", len(rects))
    names = [getattr(c, "name", str(c)) for c in g.upgrade_choices]
    print("cards:", names)


if __name__ == "__main__":
    arts = A.generate_all_assets()
    for r in render_icons(arts):
        print(r)
    render_cards()
