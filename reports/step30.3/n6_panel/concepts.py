"""N6 (зам. 9): три концепта панели героя — ТОЛЬКО кадры, код игры не меняется.
Один кадр лагеря (ряд героев на месте, hero_dx=0 — сдвиг ряда отвергнут):
  (а) панель-колонка справа поверх сцены (ширина по свободной полосе справа от героев);
  (б) панель снизу во всю ширину, сцена видна сверху;
  (в) крупная карточка в центре с лёгким затемнением фона.
Считает пересечения панелей с боксами героев и кнопками (для решения автора).
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python reports/step30.3/n6_panel/concepts.py"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp())
import pygame
pygame.init()
import camp as CP
import hud_text as HT
import main as M
from player import CLASS_ORDER

HERE = os.path.dirname(os.path.abspath(__file__))
g = M.Game()
assets, scene, save = g.assets, g.camp_scene, g.save
CID = "rifleman"  # открыт всегда — панель с реальными полосками
rects = CP.hero_rects(CLASS_ORDER, 0)
buttons = {"skill": CP.BTN_SKILL, "level": CP.BTN_LEVEL, "back": CP.BTN_BACK}

def base() -> pygame.Surface:
    surf = pygame.Surface((1280, 720))
    CP.draw_camp(surf, scene, assets, save, CLASS_ORDER, CID, (0, 0), hero_dx=0)
    return surf

def overlaps(rect: pygame.Rect):
    hs = [c for c, r in rects.items() if r.colliderect(rect)]
    bs = [b for b, r in buttons.items() if r.colliderect(rect)]
    return hs, bs

report = []
# (а) колонка справа: без сдвига ряда; x=892 — минимум, где полоски влезают в кадр
rect_a = pygame.Rect(892, 70, 388, 560)  # минимум под текущую раскладку полосок (label_w 150 + 5×39 + поля)
s = base()
saved = CP.PANEL_RECT
CP.PANEL_RECT = rect_a
CP.draw_hero_panel(s, CID, assets, save)
CP.PANEL_RECT = saved
pygame.image.save(s, os.path.join(HERE, "concept_a_column.png"))
report.append(("а) колонка справа", rect_a, overlaps(rect_a)))

# (б) во всю ширину снизу; сцена видна сверху
rect_b = pygame.Rect(24, 436, 1232, 194)
s = base()
pygame.draw.rect(s, CP.PLATE, rect_b, border_radius=6)
pygame.draw.rect(s, CP.ACCENT, rect_b, 2, border_radius=6)
prof = CP.class_profile(CID)
sprite = pygame.transform.scale(assets["camp_heroes"][CID], (CP.HERO_BOX, CP.HERO_BOX))
s.blit(sprite, sprite.get_rect(center=(rect_b.x + 16 + 68, rect_b.centery)))
s.blit(HT.fit(prof["name"], "lg", HT.HEAD, 380), (rect_b.x + 180, rect_b.y + 14))
y = rect_b.y + 56
for line in HT.wrap_lines("Особенность: " + prof["rule"], "sm", 500, max_lines=3):
    s.blit(HT.render(line, "sm", HT.TEXT), (rect_b.x + 180, y)); y += HT.line_height("sm") + 2
x_stats = rect_b.x + 720
y = rect_b.y + 14
for stat, value in prof["stats"]:
    s.blit(HT.render(stat, "xs", HT.HEAD), (x_stats, y))
    for i in range(CP.PANEL_SEGMENTS):
        r = pygame.Rect(x_stats + 130 + i * 38, y, 34, 14)
        pygame.draw.rect(s, CP.ACCENT if i < value else CP.PLATE, r, border_radius=2)
        pygame.draw.rect(s, CP.EDGE, r, 1, border_radius=2)
    y += 26
x_feat = rect_b.x + 960
y = rect_b.y + 14
s.blit(HT.render("Параметры класса", "xs", HT.HEAD), (x_feat, y)); y += 22
for feat in prof["features"][:4]:
    s.blit(HT.fit("· " + feat, "sm", HT.TEXT, 250), (x_feat, y)); y += HT.line_height("sm") + 3
pygame.image.save(s, os.path.join(HERE, "concept_b_bottom.png"))
report.append(("б) снизу во всю ширину", rect_b, overlaps(rect_b)))

# (в) карточка в центре, фон затемнён
rect_c = pygame.Rect(340, 90, 600, 540)
s = base()
dim = pygame.Surface((1280, 720), pygame.SRCALPHA); dim.fill((0, 0, 0, 120))
s.blit(dim, (0, 0))
saved = CP.PANEL_RECT
CP.PANEL_RECT = rect_c
CP.draw_hero_panel(s, CID, assets, save)
CP.PANEL_RECT = saved
pygame.image.save(s, os.path.join(HERE, "concept_c_center.png"))
report.append(("в) карточка в центре", rect_c, overlaps(rect_c)))

lines = ["# N6 геометрия концептов (кадр лагеря, hero_dx=0)"]
for name, r, (hs, bs) in report:
    lines.append(f"{name}: rect={tuple(r)}; герои под панелью: {hs or 'нет'}; кнопки под панелью: {bs or 'нет'}")
txt = "\n".join(lines) + "\n"
open(os.path.join(HERE, "geometry.txt"), "w", encoding="utf-8").write(txt)
print(txt)
