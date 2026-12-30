"""Ход 36: превью дерева умений (вид ИИ2 + заимствования ИИ1/ИИ3).

Запуск из корня репозитория: python reports/step36/tree_preview.py
Пишет в reports/step36/preview/:
  full_<сценарий>.png     — весь экран 1280×720 для каждого из пяти состояний узла;
  node_1..5_<...>.png     — крупно (×4, ближайший сосед) только узел;
  sheet_nodes.png         — пять узлов подряд с подписями;
  anim_1..3.png           — весь экран, три момента бегущего пунктира (фаза по времени).
Состояния собираются через skilltree.try_buy (покупка не меняется); вид — тот же код, что в игре.
"""
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402
import hud  # noqa: E402
import hud_text as HT  # noqa: E402
import codex_icons  # noqa: E402
import skilltree  # noqa: E402
import skilltree_view as V  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(os.path.abspath(os.path.dirname(__file__)), "preview")
NAMES = ["full_1_dostupen", "full_2_nedostupen", "full_3_kuplen", "full_4_sleduyushchiy_dostupen",
         "full_5_sleduyushchiy_zablokirovan"]
NODE_SCALE = 4


ICONS = {}


def _set_time(ms: int) -> None:
    pygame.time.get_ticks = lambda: ms


def _frame(h, save, uid, ms, surf):
    """Один кадр экрана: как в main.py — draw_skill_tree + footer. Курсор вне узлов."""
    _set_time(ms)
    pygame.mouse.get_pos = lambda: (5, 5)
    pygame.mouse.get_pressed = lambda num_buttons=3: (False, False, False)
    h._skill_selected = uid
    h.draw_skill_tree(surf, save, None, icons=ICONS)
    h.draw_skill_tree_footer(surf, save)


def _node_crop(surf, h, uid):
    rect = h.skill_node_rects[uid].inflate(16, 16)
    crop = surf.subsurface(rect).copy()
    return pygame.transform.scale(crop, (crop.get_width() * NODE_SCALE, crop.get_height() * NODE_SCALE))


def main():
    pygame.init()
    pygame.display.set_mode((1280, 720))  # иконки конвертируются под режим экрана, как в игре
    ICONS.update(codex_icons.build_upgrade_icons([n.uid for n in skilltree.SKILL_NODES]))
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="skill_preview_")
    crops = []
    labels = []
    for i, (sc, name) in enumerate(zip(V.SCENARIOS, NAMES), start=1):
        save = SaveManager(path=os.path.join(tmp, f"progress_{i}.json"))
        V.scenario_save(sc, save)
        h = hud.HUD(1280, 720)
        surf = pygame.Surface((1280, 720))
        _frame(h, save, sc["uid"], 0, surf)
        _frame(h, save, sc["uid"], 16, surf)  # второй кадр: состояние кнопки запомнено
        pygame.image.save(surf, os.path.join(OUT, name + ".png"))
        crop = _node_crop(surf, h, sc["uid"])
        pygame.image.save(crop, os.path.join(OUT, f"node_{i}_{name.split('_', 2)[2]}.png"))
        crops.append(crop)
        labels.append(f"{i}. {sc['title']} — {skilltree.get_node(sc['uid']).name}: {skilltree.status_text(save, sc['uid'])}")
        print("ok", name, sc["expect"], skilltree.node_status(save, sc["uid"]).name)

    # лист: пять узлов крупно с подписями
    cw = max(c.get_width() for c in crops) + 24
    row_h = max(c.get_height() for c in crops) + 40
    sheet = pygame.Surface((cw * 5 + 16 * 4, row_h + 60))
    sheet.fill((16, 19, 27))
    for k, (crop, label) in enumerate(zip(crops, labels)):
        x = k * (cw + 16)
        sheet.blit(HT.render(label.split(":")[0].split(" — ")[0], "sm", HT.HEAD), (x + 4, 8))
        sheet.blit(HT.render(label.split(" — ")[-1], "tiny", HT.DIM), (x + 4, 26))
        sheet.blit(crop, (x + 12, 60))
    pygame.image.save(sheet, os.path.join(OUT, "sheet_nodes.png"))

    # анимация пунктира: состояние «Доступен» (ядро куплено), три момента времени
    save = SaveManager(path=os.path.join(tmp, "progress_anim.json"))
    V.scenario_save(V.SCENARIOS[0], save)
    h = hud.HUD(1280, 720)
    surf = pygame.Surface((1280, 720))
    for k, ms in enumerate((1000, 1000 + 100, 1000 + 200), start=1):  # шаг 100 мс = 6 px при 60 px/с
        _frame(h, save, V.SCENARIOS[0]["uid"], ms, surf)
        pygame.image.save(surf, os.path.join(OUT, f"anim_{k}.png"))
    print("saved", OUT)


if __name__ == "__main__":
    main()
