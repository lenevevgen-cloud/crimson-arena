"""Ход 25: ростер и кадры теней боссов через реальный путь отрисовки monsters.Monster.draw.

Без эффектов боя: розовая аура фазы II (235,45,70) и кольцо телеграфа не рисуются — фильтр только на этот цвет
в pygame.draw.circle на время рендера (кадр, тень и спрайт — движковые). Тень оценивается отдельно от эффекта.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h25_boss_shadow/render_h25.py <папка_вывода>
Выход: roster.png (5 боссов крупно: фаза I и II, кадр 0), <роль>.png (8 кадров вправо + 1 влево, ДО/ПОСЛЕ если есть).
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

ROLE_LEVEL = {"e3_bonebreaker": 6, "e3_broodmother": 7, "e3_demolisher": 8, "e3_colossus": 9, "e3_reaper": 10}
AURA = (235, 45, 70)
FLOOR = (60, 56, 66)
_orig_circle = pygame.draw.circle


def _no_aura(surf, color, center, radius, width=0, *a, **k):
    if tuple(color)[:3] == AURA:
        return None
    return _orig_circle(surf, color, center, radius, width, *a, **k)


pygame.draw.circle = _no_aura


def frame_surface(role, phase, timer, facing, sprites, canvas=200):
    prof = MO.BOSS_PROFILES[ROLE_LEVEL[role]]
    m = MO.Monster("boss", 0.0, 0.0, hp_scale=1.0, speed_scale=1.0, boss_profile=prof)
    m.phase = phase
    m.facing = facing
    m.anim_timer = float(timer)
    m.tg_left = 0.0
    surf = pygame.Surface((canvas, canvas))
    surf.fill(FLOOR)
    c = canvas // 2
    m.draw(surf, -c, -c, sprites)  # монстр в центре холста
    return surf


def main() -> int:
    out = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "reports/step30.3/ai3_author/h25_boss_shadow/tmp")
    os.makedirs(out, exist_ok=True)
    sprites = A.generate_all_assets()["monsters"]
    font = pygame.font.Font(None, 20)
    # ростер: фаза I и II, кадр 0, вправо; крупно (холст 200 → 240 px)
    roster = pygame.Surface((len(ROLE_LEVEL) * 248 + 8, 2 * 250 + 26))
    roster.fill((30, 28, 36))
    for i, role in enumerate(ROLE_LEVEL):
        for r, ph in enumerate((1, 2)):
            s = frame_surface(role, ph, 0, "right", sprites)
            big = pygame.transform.scale(s, (240, 240))  # весь холст 200 px — эллипсы не обрезаются
            x = 8 + i * 248
            y = 26 + r * 250
            roster.blit(big, (x, y))
            roster.blit(font.render(f"{role} · L{ROLE_LEVEL[role]} · фаза {'I' if ph == 1 else 'II'}", True, (235, 235, 235)), (x + 4, y - 14))
    pygame.image.save(roster, os.path.join(out, "roster.png"))
    # по роли: 4 кадра фазы I, 4 кадра фазы II (вправо), 1 кадр влево — каждый кадр виден
    cols = [(1, t, "right") for t in range(4)] + [(2, t, "right") for t in range(4)] + [(1, 0, "left")]
    for role in ROLE_LEVEL:
        cell = 200
        sheet = pygame.Surface((len(cols) * (cell + 4) + 4, cell + 30))
        sheet.fill((30, 28, 36))
        sheet.blit(font.render(f"{role} · L{ROLE_LEVEL[role]}", True, (235, 235, 235)), (6, 6))
        for c_i, (ph, t, fc) in enumerate(cols):
            x = 4 + c_i * (cell + 4)
            sheet.blit(frame_surface(role, ph, t, fc, sprites), (x, 26))
            tag = f"ф{ph} к{t} {'вл' if fc == 'left' else 'вп'}"
            sheet.blit(font.render(tag, True, (200, 200, 200)), (x + 4, 26 + cell - 14))
        pygame.image.save(sheet, os.path.join(out, f"{role}.png"))
    print("saved", os.path.relpath(out, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
