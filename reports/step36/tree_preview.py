"""Ход 36 (докрутка): превью дерева умений — два варианта соединителей.

Запуск из корня репозитория: python reports/step36/tree_preview.py
Пишет в reports/step36/preview/:
  var_A_strelki/        — вариант А: стрелки-треугольники в открытых путях (hud.SKILL_ARROWS = True)
  var_B_bez_strelok/    — вариант Б: без стрелок (hud.SKILL_ARROWS = False, по умолчанию в коде)
  в каждой папке:
    full_1_dostupen_zoom1.png, full_1_dostupen_zoom2.png   — весь экран, состояние 1, зум ×1 и ×2
    full_3_kuplen_zoom1.png,   full_3_kuplen_zoom2.png     — весь экран, состояние 3, зум ×1 и ×2
    node_dostupen_x3.png, node_kuplen_x3.png               — доступный и купленный узел крупно (×3)
    anim_1..3.png                                          — пунктир через 100 мс (сдвиг 6 px), состояние 1
  preview/sheet_strelki.png — четыре крупных кадра: доступен и куплен, со стрелкой и без.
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
VARIANTS = (("var_A_strelki", True), ("var_B_bez_strelok", False))
STATES = ((1, "dostupen"), (3, "kuplen"))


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


def _new_save(tag):
    path = os.path.join(tempfile.mkdtemp(prefix=f"skill_preview_{tag}_"), "progress.json")
    return SaveManager(path=path)


def _state(index, tag):
    """Сохранение и экран для состояния index (1..5) из V.SCENARIOS."""
    save = _new_save(f"{tag}_{index}")
    scenario = V.SCENARIOS[index - 1]
    V.scenario_save(scenario, save)
    h = hud.HUD(1280, 720)
    return save, h, scenario["uid"]


def _crop(surf, h, uid):
    """Узел с запасом (чтобы были видны связи) крупно ×3; ближайший сосед — пиксели без сглаживания."""
    rect = h.skill_node_rects[uid].inflate(250, 110).clip(SCREEN)
    part = surf.subsurface(rect).copy()
    return pygame.transform.scale(part, (part.get_width() * CROP_SCALE, part.get_height() * CROP_SCALE))


def main():
    pygame.init()
    pygame.display.set_mode((1280, 720))  # фон карты и значки конвертируются под режим экрана, как в игре
    ICONS.update(codex_icons.build_upgrade_icons([n.uid for n in skilltree.SKILL_NODES]))
    os.makedirs(OUT, exist_ok=True)
    crops = {}
    for var_dir, arrows in VARIANTS:
        hud.SKILL_ARROWS = arrows
        folder = os.path.join(OUT, var_dir)
        os.makedirs(folder, exist_ok=True)
        for index, tag in STATES:
            # зум ×1
            save, h, uid = _state(index, var_dir)
            surf = pygame.Surface((1280, 720))
            _frame(h, save, uid, 0, surf)
            _frame(h, save, uid, 16, surf)
            pygame.image.save(surf, os.path.join(folder, f"full_{index}_{tag}_zoom1.png"))
            crops[(var_dir, tag)] = _crop(surf, h, uid)
            pygame.image.save(crops[(var_dir, tag)], os.path.join(folder, f"node_{tag}_x{CROP_SCALE}.png"))
            # зум ×2 к узлу
            save, h, uid = _state(index, var_dir + "_z2")
            surf = pygame.Surface((1280, 720))
            _frame(h, save, uid, 0, surf)
            h.skill_zoom_at(h._skill_center(skilltree.get_node(uid)), 1)
            _frame(h, save, uid, 16, surf)
            pygame.image.save(surf, os.path.join(folder, f"full_{index}_{tag}_zoom2.png"))
            print("ok", var_dir, tag, skilltree.node_status(save, uid).name, "zoom", h._skill_zoom)
        # анимация: состояние 1, три момента с шагом 100 мс (6 px при 60 px/с)
        save, h, uid = _state(1, var_dir + "_anim")
        surf = pygame.Surface((1280, 720))
        for k, ms in enumerate((1000, 1100, 1200), start=1):
            _frame(h, save, uid, ms, surf)
            pygame.image.save(surf, os.path.join(folder, f"anim_{k}.png"))

    # лист: доступен и куплен, со стрелкой и без (крупно)
    cells = [
        ("доступен, без стрелки", crops[("var_B_bez_strelok", "dostupen")]),
        ("доступен, стрелка", crops[("var_A_strelki", "dostupen")]),
        ("куплен, без стрелки", crops[("var_B_bez_strelok", "kuplen")]),
        ("куплен, стрелка", crops[("var_A_strelki", "kuplen")]),
    ]
    cw = max(c.get_width() for _, c in cells) + 16
    ch = max(c.get_height() for _, c in cells) + 40
    sheet = pygame.Surface((cw * 2, ch * 2))
    sheet.fill((16, 19, 27))
    for k, (label, crop) in enumerate(cells):
        x, y = (k % 2) * cw, (k // 2) * ch
        sheet.blit(HT.render(label, "sm", HT.HEAD), (x + 8, y + 6))
        sheet.blit(crop, (x + 8, y + 32))
    pygame.image.save(sheet, os.path.join(OUT, "sheet_strelki.png"))
    print("saved", OUT)


if __name__ == "__main__":
    main()
