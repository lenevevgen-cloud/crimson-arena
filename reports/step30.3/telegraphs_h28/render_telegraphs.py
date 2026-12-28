"""Ход 28, задача 2: кадры телеграфов боссов на фоне полей (реальный код игры: Monster._draw_telegraph).
Запуск: /tmp/venv_arena/bin/python reports/step30.3/telegraphs_h28/render_telegraphs.py <папка_вывода> <метка> [px_all] [px_nova]
px_all / px_nova — толщина обводки на сторону для превью (по умолчанию — значения из monsters.py).
Метрика (решение M1): эффективный контраст = max(ключевой цвет:пол, обводка:пол); маркер «!» исключён.
Фон: поле без монстров (fields.field_surface), кроп центра 640×480. Метрики — контраст ключевого цвета
и контраст тёмного штриха (INK) к полу по пикселям телеграфа (WCAG 2.x)."""
import os
import sys
import types

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import fields  # noqa: E402
import monsters as MO  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "reports", "step30.3", "telegraphs_h28", "previews")
LABEL = sys.argv[2] if len(sys.argv) > 2 else "before"
if len(sys.argv) > 3:
    MO.TELEGRAPH_EDGE_PX = int(sys.argv[3])
if len(sys.argv) > 4:
    MO.TELEGRAPH_EDGE_NOVA_PX = int(sys.argv[4])
TILE_W, TILE_H = 640, 480
CX, CY = 320, 240
R = 46  # радиус тела Жнеца (профиль 8)
SPEED = 78.0  # скорость Жнеца (профиль 8), фаза I, множитель уровня 1.0
MARK_BOX = (CX - 16, CY - R - 46, 32, 40)  # область маркера «!» — исключается из метрик
FIELDS = [("hogg_02", 2508, "светлое"), ("grave_01", 1536, "тёмное"), ("swamp_01", 1536, "тёмное")]
KINDS = {"nova": (216, 129, 143), "charge": (221, 126, 121), "summon": (190, 120, 255)}
INK = (25, 20, 30)
CASES = [("nova", 0.5), ("charge", 0.9), ("summon", 0.5), ("all", 0.9)]


def bg_crop(fid: str, need: int) -> pygame.Surface:
    surf, _cov = fields.field_surface(fid, need, need)
    return surf.subsurface(pygame.Rect(need // 2 - CX, need // 2 - CY, TILE_W, TILE_H)).copy()


def draw_case(bg: pygame.Surface, kind: str, progress: float) -> pygame.Surface:
    surf = bg.copy()
    left = MO.BOSS_TELEGRAPH_S * (1.0 - progress)
    if kind == "all":
        tg = {"nova": left, "charge": left, "summon": left}
    else:
        tg = {kind: left}
    stub = types.SimpleNamespace(radius=R, tg_left=tg, tg_dir=(0.7071, -0.7071), speed=SPEED)
    MO.Monster._draw_telegraph(stub, surf, CX, CY)
    return surf


def lum(rgb) -> float:
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(float(v)) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag(a, b) -> float:
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def contrast_stats(bg: pygame.Surface, drawn: pygame.Surface, color) -> tuple:
    """(ключевой цвет:пол, обводка:пол, эффективный = max, изменённых пикселей) — маркер «!» исключён."""
    b = pygame.surfarray.array3d(bg).astype(int)
    d = pygame.surfarray.array3d(drawn).astype(int)
    changed = np.any(b != d, axis=2)
    mx, my, mw, mh = MARK_BOX
    outside = np.ones(changed.shape, dtype=bool)
    outside[mx:mx + mw, my:my + mh] = False
    key = np.all(d == np.array(color), axis=2) & outside
    ink = np.all(d == np.array(INK), axis=2) & outside
    c_key = wcag(color, b[key].mean(axis=0)) if key.sum() else None
    c_ink = wcag(INK, b[ink].mean(axis=0)) if ink.sum() else None
    eff = max(v for v in (c_key, c_ink) if v is not None)
    r2 = lambda v: round(v, 2) if v is not None else None
    return r2(c_key), r2(c_ink), r2(eff), int(changed.sum())


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    report = []
    for fid, need, tone in FIELDS:
        bg = bg_crop(fid, need)
        sheet = pygame.Surface((TILE_W * 2 + 10, TILE_H * 2 + 10))
        sheet.fill((10, 10, 14))
        for i, (kind, prog) in enumerate(CASES):
            tile = draw_case(bg, kind, prog)
            sheet.blit(tile, ((i % 2) * (TILE_W + 10), (i // 2) * (TILE_H + 10)))
            if kind != "all":
                ck, ci, ce, n = contrast_stats(bg, tile, KINDS[kind])
                report.append((fid, tone, kind, prog, ck, ci, ce, n))
        path = os.path.join(OUT, f"tele_{fid}_{LABEL}.png")
        pygame.image.save(sheet, path)
        print("saved", os.path.relpath(path, ROOT))
    print("field | tone | kind | progress | key:floor | outline:floor | effective(max) | changed px")
    for row in report:
        print(" | ".join(str(x) for x in row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
