"""Шаг 30.3, интеграция шрифта ui2 в HUD: снимки «до» / «после».

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/hud_font/hud_shot.py before
  /tmp/venv_arena/bin/python reports/step30.3/hud_font/hud_shot.py after

Два кадра, оба детерминированы (фиксированное состояние, без случайности и без времени):
  hud_<tag>_game.png     — полный кадр штатного game.draw() (реальный HUD + арена);
  hud_<tag>_overlays_berserk.png — то же с классом Берсерк (строка правила под «КЛАСС»);
  hud_<tag>_overlays.png — все оверлеи HUD на плоском фоне #141018: панели, полосы, счёт,
                           комбо, босс, слоты, расходники, таймер на полу, удержание замены,
                           баннеры вида и синергии. Позиции одинаковы до и после замены шрифта.
Геометрия и логика не меняются; снимки сравниваются глазами и попиксельно (diff в REPORT).
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))  # корень того же дерева (для worktree «до»)
OUT = os.path.join(REPO, "reports", "step30.3", "hud_font")
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import bestiary  # noqa: E402
import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402


class BossStub:
    """Минимальный босс для полосы: поля, которые читает HUD."""
    display_name = "Владыка"
    hp = 1450.0
    max_hp = 2600.0
    phase = 2
    dead = False


def make_game() -> "M.Game":
    pygame.display.set_mode((1280, 720))
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(tempfile.mkdtemp(), "progress.json"))
    g.state = M.STATE_PLAYING
    g.contours_on = False
    return g


def set_state(p) -> None:
    p.max_hp = 200.0
    p.hp = 124.0
    p.level = 3
    p.xp = 22
    p.xp_to_next = 60
    p.score = 98765
    p.coins = 1234
    p.medkits = 2
    p.shield_charges = 1
    p.shop_ranks["orbital_strike"] = 1
    p.orbital_cd = 4.2
    p.orbital_cd_total = 10.0
    p.shop_ranks["time_dilation"] = 1
    p.slowmo_timer = 2.5
    p.slowmo_cd = 0.0
    p.slowmo_cd_total = 12.0
    p.dash_charges = 0
    p.max_dash_charges = 1
    p.dash_cd_timer = 1.2


def overlays(screen: pygame.Surface, g: "M.Game", cid: str = "rifleman") -> None:
    hud = g.hud
    p = g.player
    p.char_class = cid  # Берсерк: строка правила в y=146 — проверка зазора до строки «КОМБО»
    screen.fill((20, 18, 24))
    hud.draw_hud(
        screen, p, "Уровень 10: Тронный зал Владыки", 2, 4, g.assets["weapons"],
        BossStub(), next_wave_in=12.4, combo_mult=2.5, combo_count=12,
        combo_decay=0.6, combo_flash=0.5, weapon_open=None,
    )
    hud.draw_floor_timer(screen, 420, 430, 7.3, 0)
    hud.draw_floor_timer(screen, 640, 430, 3.2, 0)
    hud.draw_replace_hold(screen, 420, 500, 0.6)
    hud.draw_replace_hold(screen, 640, 500, 1.0)
    hud.draw_monster_banner(screen, "СПИТТЕР", bestiary.DANGER_TEXT.get("spitter", ""), 1.0)
    hud.draw_synergy_banner(screen, "ОГОНЬ И ЛЕД", "Замедление от заморозки усиливает ожог", 1.0)


def main() -> None:
    tag = sys.argv[1] if len(sys.argv) > 1 else "before"
    os.makedirs(OUT, exist_ok=True)
    g = make_game()
    set_state(g.player)
    g.player.current_weapon = "pistol"
    g.player.max_hp = 1e9  # кадр без смерти/оверлеев состояний; HP-полоса берётся из set_state выше
    g.player.max_hp = 200.0

    screen = pygame.Surface((1280, 720))
    overlays(screen, g)
    pygame.image.save(screen, os.path.join(OUT, f"hud_{tag}_overlays.png"))
    overlays(screen, g, cid="berserker")
    pygame.image.save(screen, os.path.join(OUT, f"hud_{tag}_overlays_berserk.png"))

    # полный кадр: штатный game.draw() с тем же состоянием игрока, без врагов.
    # Класс сбрасывается явно: оверлей Берсерка выше меняет g.player.char_class, кадр должен быть Рядовым в обоих тегах.
    g.player.char_class = "rifleman"
    g.draw()  # как в ritual/shot_battle_30_3.py: без подмены screen; первый кадр может быть экраном загрузки
    g.draw()
    pygame.image.save(g.screen, os.path.join(OUT, f"hud_{tag}_game.png"))
    print("сохранено:", os.path.join(OUT, f"hud_{tag}_overlays.png"), os.path.join(OUT, f"hud_{tag}_game.png"))


if __name__ == "__main__":
    main()
