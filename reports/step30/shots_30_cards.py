"""Шаг 30, часть 3: скриншот карточек бестиария новых видов (вкладка «Бестиарий» Кодекса).

Сохранение в памяти: все новые виды и несколько боссов «встречены», у части есть убийства и смерти от вида,
чтобы показать стадии знания («цифры» открываются после 25 убийств). Прокрутка — к концу раздела монстров.
Запуск: python reports/step30/shots_30_cards.py  (из корня репозитория).
"""
import os
import sys
import tempfile

ROOT = "/home/user/crimson-arena"
sys.path.insert(0, ROOT)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
import pygame  # noqa: E402

import main as M  # noqa: E402
import bestiary as B  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30")
TAB_BESTIARY = 2


def main() -> int:
    g = M.Game()
    sm = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    met = set(B.NEW_TYPES) | {"zombie", "boss:6"}
    sm.codex_monsters = set(met)
    sm.codex_seen = set(B.NEW_TYPES)  # новые виды «встречены» в бою (codex_seen), см. bestiary.entries
    sm.kill_counts = {"burrower": 30, "resonator": 12, "wasp": 3, "collector": 7}
    sm.death_by = {"burrower": 2, "wasp": 1}
    g.save = sm
    g.state = M.STATE_CODEX
    g.codex_tab = TAB_BESTIARY
    g.codex_scroll = 0
    g.screen.fill((0, 0, 0))
    g.hud.draw_codex(g.screen, sm, TAB_BESTIARY, (), (), g.assets["icons"], 0, g.assets["monsters"])
    # новые виды — строки 4–5 раздела монстров (индексы 8–11): прокрутка к их первой строке
    import hud as H  # noqa: E402
    g.codex_scroll = H.CODEX_HEAD_H + 4 * (H.BEST_CARD_H + H.CODEX_GAP)
    g.screen.fill((0, 0, 0))
    g.hud.draw_codex(g.screen, sm, TAB_BESTIARY, (), (), g.assets["icons"], g.codex_scroll, g.assets["monsters"])
    path = os.path.join(OUT, "bestiary_cards_30.png")
    pygame.image.save(g.screen, path)
    print("saved:", path, "scroll", g.codex_scroll)
    return 0


if __name__ == "__main__":
    sys.exit(main())
