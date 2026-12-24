"""Шаг 30.3, W1.1: кадры меню, настроек, боя и паузы. Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/w1/w1_probe.py before <корень_кода>
  /tmp/venv_arena/bin/python reports/step30.3/w1/w1_probe.py after  <корень_кода>
Логический кадр 1280×720 → reports/step30.3/w1/frames_<mode>/<экран>_logical.png (не зависит от режима).
Для режима «after» дополнительно строится вывод на монитор с сохранением пропорций (вариант B, как Game._present):
<экран>_<W>x<H>.png для 1920×1080 и 2560×1440 — оба режима полного экрана.
Числа: reports/step30.3/w1/numbers_<mode>.txt (хеши логических кадров, раскладка).
"""
import hashlib
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MODE = sys.argv[1] if len(sys.argv) > 1 else "after"
CODE = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else OUT_REPO
if MODE not in ("before", "after"):
    raise SystemExit("аргумент: before|after")
sys.path.insert(0, CODE)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
TMP = tempfile.mkdtemp()
os.chdir(TMP)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import main as M  # noqa: E402
import monsters as MO  # noqa: E402
from save_manager import SaveManager  # noqa: E402

OUT = os.path.join(OUT_REPO, "reports", "step30.3", "w1", f"frames_{MODE}")
os.makedirs(OUT, exist_ok=True)
LINES = [f"код: {CODE}", f"режим: {MODE}"]


def make_game() -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, "progress.json"))
    g.save.unlocked_levels = 10
    g.player.max_hp = 100.0
    g.player.hp = 100.0
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    g.update(1.0 / 60.0)
    px, py = g.player.x, g.player.y
    boss = MO.Monster("boss", px + 260, py - 40, hp_scale=1.0, speed_scale=1.0,
                      boss_profile=MO.BOSS_PROFILES.get(1, MO.BOSS_PROFILES[5]))
    boss.wave_id = 0
    g.monsters.append(boss)
    return g


def digest(surf) -> str:
    return hashlib.sha256(pygame.image.tobytes(surf, "RGB")).hexdigest()[:16]


def compose(logical, win_w: int, win_h: int):
    """То же, что Game._present в полном экране: кадр 1280×720 с сохранением пропорций (smoothscale), поля чёрные."""
    import display as D
    tw, th, ox, oy = D.fit_layout(win_w, win_h)
    out = pygame.Surface((win_w, win_h))
    out.fill((0, 0, 0))
    frame = logical if (tw, th) == (1280, 720) else pygame.transform.smoothscale(logical, (tw, th))
    out.blit(frame, (ox, oy))
    return out, (tw, th, ox, oy)


def save(name: str, surf) -> None:
    pygame.image.save(surf, os.path.join(OUT, f"{name}_logical.png"))
    LINES.append(f"{name}: {digest(surf)}")


screens = {}
g = M.Game()
g.save = SaveManager(path=os.path.join(TMP, "menu.json"))
g.state = M.STATE_MENU
g.draw()
screens["menu"] = g.screen.copy()
g.state = M.STATE_SETTINGS
g.settings_row = 4
g.draw()
screens["settings"] = g.screen.copy()
g = make_game()
g.draw()
screens["battle"] = g.screen.copy()
g.state = M.STATE_PAUSED
g.draw()
screens["pause"] = g.screen.copy()

for name, surf in screens.items():
    save(name, surf)
    if MODE == "after":
        for W, H in ((1920, 1080), (2560, 1440)):
            out, lay = compose(surf, W, H)
            pygame.image.save(out, os.path.join(OUT, f"{name}_{W}x{H}.png"))
            LINES.append(f"  {W}x{H} tw={lay[0]} th={lay[1]} ox={lay[2]} oy={lay[3]}")

with open(os.path.join(HERE, f"numbers_{MODE}.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(LINES) + "\n")
print("\n".join(LINES))
