"""Ход 36 (финал): превью дерева умений — итоговый вид, без вариантов.

Запуск из корня репозитория: python reports/step36/tree_preview.py
Пишет в reports/step36/preview/:
  full_1_dostupen_zoom1.png — весь экран, состояние 1 («Доступен»), зум ×1
  full_1_dostupen_zoom2.png — весь экран, состояние 1, зум ×2 к узлу
  sheet_nodes.png           — доступный (Калибр, состояние 1) и купленный (Калибр, состояние 3) крупно, ×3
Состояния собираются через skilltree.try_buy; вид — тот же код, что в игре.
"""
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import codex_icons  # noqa: E402
import hud  # noqa: E402
import hud_text as HT  # noqa: E402
import skilltree  # noqa: E402
import skilltree_view as V  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(os.path.abspath(os.path.dirname(__file__)), "preview")
ICONS = {}
SCREEN = pygame.Rect(0, 0, 1280, 720)
CROP_SCALE = 3


def _set_time(ms: int) -> None:
    pygame.time.get_ticks = lambda: ms


def _frame(h, save, uid, ms, surf):
    """Кадр экрана как в main.py: draw_skill_tree + footer. Курсор вне узлов, выбран uid."""
    _set_time(ms)
    pygame.mouse.get_pos = lambda: (5, 5)
    pygame.mouse.get_pressed = lambda num_buttons=3: (False, False, False)
    h._skill_selected = uid
    h.draw_skill_tree(surf, save, None, icons=ICONS)
    h.draw_skill_tree_footer(surf, save)


def _state(index, tag):
    """Сохранение и экран для состояния index (1..5) из V.SCENARIOS."""
    path = os.path.join(tempfile.mkdtemp(prefix=f"skill_preview_{tag}_"), "progress.json")
    save = SaveManager(path=path)
    scenario = V.SCENARIOS[index - 1]
    V.scenario_save(scenario, save)
    return save, hud.HUD(1280, 720), scenario["uid"]


def _crop(surf, h, uid):
    """Узел с запасом (видны связи) крупно ×3; ближайший сосед — пиксели без сглаживания."""
    rect = h.skill_node_rects[uid].inflate(250, 110).clip(SCREEN)
    part = surf.subsurface(rect).copy()
    return pygame.transform.scale(part, (part.get_width() * CROP_SCALE, part.get_height() * CROP_SCALE))


def main():
    pygame.init()
    pygame.display.set_mode((1280, 720))  # фон карты и значки конвертируются под режим экрана, как в игре
    ICONS.update(codex_icons.build_upgrade_icons([n.uid for n in skilltree.SKILL_NODES]))
    os.makedirs(OUT, exist_ok=True)

    # состояние 1: весь экран при ×1 и ×2; лист — доступный узел
    save, h, uid = _state(1, "s1z1")
    surf = pygame.Surface((1280, 720))
    _frame(h, save, uid, 0, surf)
    _frame(h, save, uid, 16, surf)
    pygame.image.save(surf, os.path.join(OUT, "full_1_dostupen_zoom1.png"))
    crop_available = _crop(surf, h, uid)

    save, h, uid = _state(1, "s1z2")
    surf = pygame.Surface((1280, 720))
    _frame(h, save, uid, 0, surf)
    h.skill_zoom_at(h._skill_center(skilltree.get_node(uid)), 1)
    _frame(h, save, uid, 16, surf)
    pygame.image.save(surf, os.path.join(OUT, "full_1_dostupen_zoom2.png"))
    print("zoom ×2:", h._skill_zoom, skilltree.node_status(save, uid).name)

    # состояние 3: купленный узел
    save, h, uid = _state(3, "s3")
    surf = pygame.Surface((1280, 720))
    _frame(h, save, uid, 0, surf)
    _frame(h, save, uid, 16, surf)
    crop_owned = _crop(surf, h, uid)

    # лист: два крупных узла рядом, с подписями
    labels = [("доступен", crop_available), ("куплен", crop_owned)]
    cw = max(c.get_width() for _, c in labels) + 16
    ch = max(c.get_height() for _, c in labels) + 40
    sheet = pygame.Surface((cw * 2, ch))
    sheet.fill((16, 19, 27))
    for k, (label, crop) in enumerate(labels):
        x = k * cw
        sheet.blit(HT.render(label, "sm", HT.HEAD), (x + 8, 6))
        sheet.blit(crop, (x + 8, 32))
    pygame.image.save(sheet, os.path.join(OUT, "sheet_nodes.png"))
    print("saved", OUT)


if __name__ == "__main__":
    main()
