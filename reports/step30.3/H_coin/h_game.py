"""H + W3.4 — монеты в игре: кадры боя до/после, замер подбора, контраст на реальных полах 10 тем.

Запуск (каждый режим — свой корень с кодом):
  before: git archive HEAD → /tmp/coin_head;   python h_game.py before /tmp/coin_head <OUT>
  after : текущий корень;                       python h_game.py after  <REPO> <OUT>
Выход в <OUT>: <mode>_<theme>_<stage>.png (арена 1280×720 с HUD), trajectory_<mode>.txt,
contrast_<mode>.txt (после — по кадрам спрайта; до — только в режиме after), sheet_<mode>.png (увеличенные кропы монет на 10 полах).

Сценарий кадра боя: игрок в центре, монеты на 40/80/120/150 px и номинал 25 (босс) на 100 px; монстров нет.
Кадры: static (t=0), t=0.12 с, t=0.25 с после начала подбора одной монеты (d=150).
"""
import math
import os
import sys
import tempfile

MODE, REPO, OUT = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())
os.makedirs(OUT, exist_ok=True)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
pygame.font.init()

import assets as A  # noqa: E402
import main as M  # noqa: E402
from monsters import Pickup  # noqa: E402
from save_manager import SaveManager  # noqa: E402

DT = 1.0 / 60.0
TMP = tempfile.mkdtemp()
FONT = pygame.font.Font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)  # отчётная графика — DejaVu Sans


def make_game(level: int) -> "M.Game":
    g = M.Game()
    g.start_new_run(level_idx=level - 1, diff_idx=0)
    g.save = SaveManager(path=os.path.join(TMP, f"progress_{level}.json"))
    g.player.max_hp = 1e9
    g.player.hp = 1e9
    g.player.invuln_timer = 0.0
    g.level_rt.obstacles = []
    g.monsters = []
    g.corpses = []
    g.state = M.STATE_PLAYING
    return g


def place_scene(g: "M.Game") -> None:
    px, py = g.player.x, g.player.y
    specs = [(40.0, 0.0, 2), (80.0, 0.0, 1), (120.0, 0.0, 3), (150.0, 0.0, 2)]
    g.pickups = []
    for dx, dy, v in specs:
        g.pickups.append(Pickup(x=px + dx, y=py + dy, kind="coin", value=v, radius=10.0))
    g.pickups.append(Pickup(x=px - 10.0, y=py - 100.0, kind="coin", value=25, radius=14.0))


TMP_SHOTS = tempfile.mkdtemp()  # статические кадры всех 10 уровней — для листа, в репозиторий не пишутся


def snap(g: "M.Game", theme: str, stage: str, folder: str = None) -> str:
    g.monsters = []
    g.draw()
    path = os.path.join(folder or OUT, f"{MODE}_{theme}_{stage}.png")
    pygame.image.save(g.screen, path)
    return path


def battle_frames(level: int, theme: str) -> None:
    g = make_game(level)
    place_scene(g)
    print("сохранено:", os.path.basename(snap(g, theme, "static")))
    # подбор одной монеты с d=150: кадры в 0.12 и 0.25 с
    g = make_game(level)
    g.pickups = [Pickup(x=g.player.x + 150.0, y=g.player.y, kind="coin", value=2, radius=10.0)]
    t = 0.0
    for stage_t in (0.12, 0.25):
        while t + 1e-9 < stage_t:
            g.monsters = []
            g._update_pickup_items(DT)
            t += DT
        print("сохранено:", os.path.basename(snap(g, theme, f"t{int(round(stage_t * 100)):03d}")))


def trajectories() -> list:
    lines = [f"# trajectory {MODE}: монета без монстров, игрок неподвижен, шаг 1/60 с", "d0_px\tcollected_s\tmax_speed_px_s\tmax_lift_px"]
    for d0 in (40.0, 80.0, 120.0, 150.0):
        g = make_game(1)
        g.pickups = []
        px, py = g.player.x, g.player.y
        p = Pickup(x=px + d0, y=py, kind="coin", value=2, radius=10.0)
        g.pickups.append(p)
        prev = (p.x, p.y)
        t = 0.0
        max_speed = 0.0
        max_lift = 0.0
        collected = None
        while t < 3.0:
            g._update_pickup_items(DT)
            t += DT
            if p not in g.pickups:
                collected = t
                break
            step = math.hypot(p.x - prev[0], p.y - prev[1]) / DT
            max_speed = max(max_speed, step)
            max_lift = max(max_lift, abs(p.y - py))  # игрок неподвижен, старт на линии y=py: |y-py| — подъём дуги
            prev = (p.x, p.y)
        lines.append(f"{d0:.0f}\t{(collected or float('nan')):.3f}\t{max_speed:.0f}\t{max_lift:.1f}")
    return lines


def lum(c):
    def ch(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def wcag(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def sprite_contrast(floor: pygame.Surface, frame_px, ox: int, oy: int):
    """Та же метрика, что в h_sheet.py и w1_2/STANDARD_masks.md: среднее маски к среднему кольца 6 px."""
    xs = [x for x, _ in frame_px]
    ys = [y for _, y in frame_px]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    fw, fh = floor.get_width(), floor.get_height()
    ring = []
    for y in range(oy + y0 - 6, oy + y1 + 7):
        for x in range(ox + x0 - 6, ox + x1 + 7):
            if oy + y0 <= y <= oy + y1 and ox + x0 <= x <= ox + x1:
                continue
            c = floor.get_at((x % fw, y % fh))
            ring.append((c.r, c.g, c.b))
    cols = list(frame_px.values())
    spr = tuple(sum(c[i] for c in cols) / len(cols) for i in range(3))
    bg = tuple(sum(c[i] for c in ring) / len(ring) for i in range(3))
    return wcag(spr, bg)


def contrast_report() -> list:
    import coin_art as CA

    lines = [f"# contrast {MODE}: спрайт монеты к полу, метрика STANDARD_masks (кольцо 6 px, WCAG), порог ≥ 2:1",
             "уровень\tтема\tпол (реальный floor_surf) худший кадр\tвсе варианты пола (floor_0..7) худший\tвариант-худший"]
    worst_all = 99.0
    for level in range(1, 11):
        theme = A.theme_for_level(level)
        g = make_game(level)
        ox, oy = int(g.player.x) - CA.HALF, int(g.player.y) - CA.HALF  # верхний левый угол спрайта в координатах пола
        real = min(sprite_contrast(g.floor_surf, CA.frame_pixels(k), ox, oy) for k in range(CA.FRAMES))
        tiles = A._ai1_theme_set(theme)
        worst_var, worst_name = 99.0, ""
        for i in range(A.FLOOR_VARIANTS):
            fl = tiles[f"floor_{i}"]
            for k in range(CA.FRAMES):
                c = sprite_contrast(fl, CA.frame_pixels(k), 0, 0)
                if c < worst_var:
                    worst_var, worst_name = c, f"floor_{i} k{k}"
        worst_all = min(worst_all, real, worst_var)
        lines.append(f"{level}\t{theme}\t{real:.2f}:1\t{worst_var:.2f}:1\t{worst_name}")
        print(f"L{level} {theme}: реальный пол {real:.2f}:1, варианты {worst_var:.2f}:1 ({worst_name})")
    lines.append(f"ИТОГ: минимум по всем полам и кадрам {worst_all:.2f}:1 — {'PASS' if worst_all >= 2.0 else 'FAIL'} (порог 2:1)")
    return lines


def sheet() -> None:
    """Лист: кропы 240×150 вокруг игрока, ×2, по 10 темам (из временных кадров)."""
    crops = []
    for level in range(1, 11):
        g = make_game(level)
        place_scene(g)
        img = pygame.image.load(os.path.join(TMP_SHOTS, f"{MODE}_{A.theme_for_level(level)}_static.png"))
        # игрок в центре экрана (камера): кроп по экранным координатам, монеты — ±150 px по X, -100 px по Y
        rect = pygame.Rect(640 - 170, 360 - 110, 340, 200)
        part = img.subsurface(rect).copy()
        crops.append((level, A.theme_for_level(level), pygame.transform.scale(part, (part.get_width() * 2, part.get_height() * 2))))
    w = crops[0][2].get_width()
    h = crops[0][2].get_height() + 22
    out = pygame.Surface((w * 2 + 10, (h + 10) * 5))
    out.fill((20, 22, 30))
    for i, (level, theme, img) in enumerate(crops):
        x = (i % 2) * (w + 10)
        y = (i // 2) * (h + 10)
        out.blit(FONT.render(f"ур. {level}: {theme}", True, (230, 230, 230)), (x + 4, y + 2))
        out.blit(img, (x, y + 22))
    pygame.image.save(out, os.path.join(OUT, f"sheet_{MODE}.png"))
    print("сохранено: sheet", MODE)


if __name__ == "__main__":
    for level in (1, 6, 8):
        battle_frames(level, A.theme_for_level(level))
    with open(os.path.join(OUT, f"trajectory_{MODE}.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(trajectories()) + "\n")
    print("\n".join(trajectories()))
    for level in range(1, 11):
        g = make_game(level)
        place_scene(g)
        snap(g, A.theme_for_level(level), "static", folder=TMP_SHOTS)
    sheet()
    if MODE == "after":
        lines = contrast_report()
        with open(os.path.join(OUT, f"contrast_{MODE}.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        print("\n".join(lines[-1:]))
    print("DONE", MODE)
