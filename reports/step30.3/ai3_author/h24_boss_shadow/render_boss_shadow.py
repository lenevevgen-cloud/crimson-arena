"""Ход 22: тени 8 боссов через реальный путь отрисовки (monsters.Monster.draw) — ДО и ПОСЛЕ.

ДО  = прежняя геометрия (monsters._boss_shadow_geometry отключена → _engine_shadow_offset + ширина 0.95·size; ход 24: это геометрия обычных ролей, а не хода 22).
ПОСЛЕ = таблица ai3_monsters.BOSS_SHADOW (покадровый офсет, ширина на роль).
Запуск из корня репозитория: /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h24_boss_shadow/render_boss_shadow.py
Выход: <роль>.png — две строки (ДО / ПОСЛЕ), колонки: фаза I кадры 0,1 (вправо); фаза II кадры 0,1 (вправо); фаза I кадр 0 (влево).
        roster_after.png, roster_before.png — 8 боссов крупно, фаза I кадр 0 (вправо).
Линия «пол» — оранжево-серая, тень рисуется движком поверх пола; подпись — роль и уровень.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402

OUT = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "h24_boss_shadow")
ROLE_LEVEL = {"e3_bonebreaker": 6, "e3_broodmother": 7, "e3_demolisher": 8, "e3_colossus": 9, "e3_reaper": 10}  # ход 24: уровни боссов
CELL = 200
FLOOR = (60, 56, 66)
LABEL_H = 18


def render(role: str, before: bool, phase: int, timer: int, facing: str, sprites) -> pygame.Surface:
    prof = MO.BOSS_PROFILES[ROLE_LEVEL[role]]
    m = MO.Monster("boss", 0.0, 0.0, hp_scale=1.0, speed_scale=1.0, boss_profile=prof)
    m.phase = phase
    m.facing = facing
    m.anim_timer = float(timer)
    surf = pygame.Surface((CELL, CELL))
    surf.fill(FLOOR)
    orig = MO._boss_shadow_geometry
    if before:
        MO._boss_shadow_geometry = lambda *a, **k: None
    try:
        m.draw(surf, -CELL // 2, -CELL // 2, sprites)  # монстр в центре холста
    finally:
        MO._boss_shadow_geometry = orig
    return surf


def main() -> int:
    sprites = A.generate_all_assets()["monsters"]
    os.makedirs(OUT, exist_ok=True)
    font = pygame.font.Font(None, 20)
    cols = [(1, 0, "right"), (1, 1, "right"), (2, 0, "right"), (2, 1, "right"), (1, 0, "left")]
    for role in ROLE_LEVEL:
        width = 110 + len(cols) * (CELL + 6)
        canvas = pygame.Surface((width, 2 * (CELL + 6) + 6 + LABEL_H))
        canvas.fill((30, 28, 36))
        canvas.blit(font.render(f"{role}  (уровень {ROLE_LEVEL[role]})", True, (235, 235, 235)), (6, 4))
        for row, before in enumerate((True, False)):
            y = LABEL_H + 6 + row * (CELL + 6)
            canvas.blit(font.render("ДО" if before else "ПОСЛЕ", True, (255, 200, 120) if before else (160, 230, 160)), (6, y + 6))
            for c, (ph, t, fc) in enumerate(cols):
                x = 110 + c * (CELL + 6)
                canvas.blit(render(role, before, ph, t, fc, sprites), (x, y))
                tag = f"фаза {'I' if ph == 1 else 'II'}, кадр {t}, {'влево' if fc == 'left' else 'вправо'}"
                canvas.blit(font.render(tag, True, (200, 200, 200)), (x + 4, y + CELL - 16))
        pygame.image.save(canvas, os.path.join(OUT, f"{role}.png"))
    # ростер: 8 боссов, фаза I кадр 0, вправо; до и после
    for before, name in ((True, "roster_before.png"), (False, "roster_after.png")):
        cell = 180
        cols_n, rows_n = 4, 2
        canvas = pygame.Surface((cols_n * (cell + 8) + 8, rows_n * (cell + LABEL_H + 8) + 8))
        canvas.fill((30, 28, 36))
        for i, role in enumerate(ROLE_LEVEL):
            cx = 8 + (i % cols_n) * (cell + 8)
            cy = 8 + (i // cols_n) * (cell + LABEL_H + 8)
            canvas.blit(font.render(f"{role} · L{ROLE_LEVEL[role]}", True, (235, 235, 235)), (cx + 4, cy + 2))
            frame = render(role, before, 1, 0, "right", sprites)
            canvas.blit(pygame.transform.smoothscale(frame, (cell, cell)), (cx, cy + LABEL_H))
        pygame.image.save(canvas, os.path.join(OUT, name))
    print("saved to", os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
