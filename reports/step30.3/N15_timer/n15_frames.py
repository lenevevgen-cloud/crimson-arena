"""N15 (ход 10): таймер оружия на полу — кадры двух вариантов (a/b) на нескольких полах и у препятствий разной высоты.

Запуск (из корня репо):
  PYTHONUTF8=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python reports/step30.3/N15_timer/n15_frames.py <префикс>

Выход в reports/step30.3/N15_timer/:
  <префикс>_<a|b>_L<уровень>.png      — полный кадр 1280×720 (уровни 1, 3, 6, 10 — разные полы)
  <префикс>_<a|b>_L<уровень>_x2.png   — фрагмент у дропов ×2 (nearest)
  <префикс>_contrast.txt               — контраст цифр к плашке и дуги/дорожки к полу (WCAG)
Дропы: D1 — 19.4 с у ящика сверху (48 px), D2 — 8.0 с у колонны сверху (64 px), D3 — 3.2 с у ящика снизу (мигающая фаза — ON).
Время мигания фиксировано (get_ticks = 0 → фаза «включено»).
"""
import math
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))

import hud as H  # noqa: E402
import main as M  # noqa: E402
from monsters import Pickup  # noqa: E402
from save_manager import SaveManager  # noqa: E402
from hud_text import PALETTE  # noqa: E402

PREFIX = sys.argv[1] if len(sys.argv) > 1 else "frame"
pygame.time.get_ticks = lambda: 0  # фиксированная фаза мигания
TMP = tempfile.mkdtemp()


def make_game(level: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"progress_{level}.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    return g


def scene(level: int, variant: str) -> M.Game:
    H_mod = sys.modules["hud"]
    H_mod.FLOOR_TIMER_VARIANT = variant
    g = make_game(level)
    px, py = g.player.x, g.player.y
    # препятствия: ящик 48 px сверху над D1, колонна 64 px сверху над D2, ящик 48 px снизу под D3
    g.level_rt.obstacles = [
        (pygame.Rect(int(px + 100 - 24), int(py - 40 - 24), 48, 48), "crate"),
        (pygame.Rect(int(px + 300 - 32), int(py - 48 - 32), 64, 64), "pillar"),
        (pygame.Rect(int(px - 200 - 24), int(py + 44 - 24), 48, 48), "crate"),
    ]
    drops = [(px + 100, py, 19.4), (px + 300, py, 8.0), (px - 200, py, 3.2)]
    g.pickups = []
    for i, (x, y, ttl) in enumerate(drops):
        p = Pickup(x=x, y=y, kind="weapon:shotgun", value=0, radius=16.0, ttl=ttl)
        g.pickups.append(p)
    return g


def frame(level: int, variant: str) -> pygame.Surface:
    g = scene(level, variant)
    g.draw()
    return g.screen.copy()


def contrast(a, b) -> float:
    def lum(c):
        def ch(v):
            v = v / 255.0
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        r, gg, bb = c[0], c[1], c[2]
        return 0.2126 * ch(r) + 0.7152 * ch(gg) + 0.0722 * ch(bb)
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def hexrgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


if __name__ == "__main__":
    lines = ["# N15 контраст (WCAG): цифры таймера к плашке P00; дуга варианта b к дорожке P00; плашка к полу рядом",
             f"# палитра: P00={PALETTE['P00']} P11={PALETTE['P11']} M07={PALETTE['M07']}"]
    frame(1, "a")  # прогрев: первый кадр процесса перекрыт экраном загрузки ассетов — отбрасывается
    for variant in ("a", "b"):
        for level in (1, 3, 6, 10):
            surf = frame(level, variant)
            name = f"{PREFIX}_{variant}_L{level}"
            pygame.image.save(surf, os.path.join(HERE, name + ".png"))
            crop = surf.subsurface(pygame.Rect(360, 200, 620, 240)).copy()
            pygame.image.save(pygame.transform.scale(crop, (crop.get_width() * 2, crop.get_height() * 2)),
                              os.path.join(HERE, name + "_x2.png"))
            print("saved", name)
    pal = PALETTE
    lines.append(f"цифры M07 на P00 (норма): {contrast(hexrgb(pal['M07']), hexrgb(pal['P00'])):.2f}:1")
    lines.append(f"цифры P11 на P00 (срочно): {contrast(hexrgb(pal['P11']), hexrgb(pal['P00'])):.2f}:1")
    lines.append(f"дуга M07 на дорожке P00 (вариант b): {contrast(hexrgb(pal['M07']), hexrgb(pal['P00'])):.2f}:1")
    lines.append(f"дуга P11 на дорожке P00 (вариант b, срочно): {contrast(hexrgb(pal['P11']), hexrgb(pal['P00'])):.2f}:1")
    with open(os.path.join(HERE, f"{PREFIX}_contrast.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("DONE", PREFIX)
