"""Лист сравнения для решения автора (ход 15): ai3 (после протокола Б, 52/128) vs текущие спрайты ai2.

Источники (только чтение):
  - текущие спрайты игры: assets._generate_monster_sprites() (тот же словарь, что видит бой);
  - serpentine: ai_art2 generate_serpentine_walker (в игре НЕ подключён — резерв W1.2-R1; помечено на листе);
  - ai3: reports/step30.3/ai3_protocol_B/supply_B/e3_<роль>.png (первая строка, первый кадр — idle);
  - полы: acceptance.floor_tiles_by_theme() (10 тем), тайл повторяется по ячейке;
  - тень: assets._draw_shadow — одна функция игры для всех строк (у ai3 тень уже запечена в тело — возможна двойная тень).
Варианты кромки ai3: v1 — без кромки; v2 — 1 px P07 #f2f6ff (STD-CONTOUR); v3 — 1 px самым светлым тоном ядра роли
(самый светлый цвет арт-палитры, встречающийся в теле роли ≥ 10 px; тон записан в variants.json).
Масштаб: 1× (как в игре). Файлы PNG — для просмотра автором; внедрения нет.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "ai_art3"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np
import pygame

pygame.init()
pygame.display.set_mode((1, 1))
import assets as A
import acceptance as AC
import spec as SP
from ai2_monsters import OUTLINE  # P07 — тот же тон, что у среза ai2

SUPPLY = os.path.join(ROOT, "reports", "step30.3", "ai3_protocol_B", "supply_B")
CELL_W = 150
FEET_Y = 130
ROW_LABELS = ["ai2 (игра)", "ai3 v1 без кромки", "ai3 v2 P07 1px", "ai3 v3 светлый тон ядра 1px"]

GROUPS = [
    ("A", ["zombie", "shield", "spitter"]),
    ("B", ["toxic", "tank", "buffer"]),
    ("C", ["bomber", "sprinter", "burrower"]),
    ("D", ["collector", "wasp", "resonator"]),
    ("E", ["serpentine", "bonebreaker", "broodmother"]),
    ("F", ["demolisher", "colossus", "reaper"]),
]
# пары ai2 ↔ ai3 по именам уровней (ai2_bosses.BOSS_ROLE_BY_LEVEL); reaper и demolisher — оба на guillotine (предположение)
SIZE = {"zombie": 48, "shield": 56, "spitter": 48, "toxic": 48, "tank": 64, "buffer": 48, "bomber": 48,
        "sprinter": 48, "burrower": 48, "collector": 48, "wasp": 48, "resonator": 48, "serpentine": 48,
        "bonebreaker": 112, "broodmother": 112, "demolisher": 112, "colossus": 112, "reaper": 112}


def ai2_frames(res):
    g = {
        "zombie": res["zombie"]["down"][0], "shield": res["shield"]["down"][0], "spitter": res["spitter"]["down"][0],
        "toxic": res["toxic"]["down"][0], "tank": res["tank"]["down"][0], "buffer": res["buffer"]["down"][0],
        "bomber": res["bomber"]["down"][0], "sprinter": res["sprinter"]["down"][0],
        "burrower": res["burrower_leap"][0], "collector": res["collector_run"][0], "wasp": res["wasp_flight"][0],
        "resonator": res["resonator_idle"][0],
        "bonebreaker": res["boss_striker"]["down"][0], "broodmother": res["boss_swarm"]["down"][0],
        "demolisher": res["boss_guillotine"]["down"][0], "colossus": res["boss_bulwark"]["down"][0],
        "reaper": res["boss_guillotine"]["down"][0],
    }
    return g


def ai3_frame(role):
    s = pygame.image.load(os.path.join(SUPPLY, f"e3_{role}.png"))
    cell = SP.cell_for(f"e3_{role}")
    surf = pygame.Surface((cell, cell), pygame.SRCALPHA)
    surf.blit(s, (0, 0), pygame.Rect(0, 0, cell, cell))
    return surf


def outline(surf, tone):
    w, h = surf.get_size()
    src = pygame.surfarray.pixels_alpha(surf).T.copy()
    out = surf.copy()
    occ = src > 0
    pad = np.zeros((h + 2, w + 2), bool)
    pad[1:-1, 1:-1] = occ
    near = np.zeros((h, w), bool)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        near |= pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
    ring = near & ~occ
    for y, x in zip(*np.nonzero(ring)):
        out.set_at((int(x), int(y)), (*tone, 255))
    return out


def lightest_core_tone(surf):
    """Самый светлый цвет арт-палитры, встречающийся в теле роли ≥ 10 px (по яркости)."""
    arr = pygame.surfarray.array3d(surf).transpose(1, 0, 2).astype(int)
    a = pygame.surfarray.pixels_alpha(surf).T
    cols, counts = np.unique(arr[a > 0].reshape(-1, 3), axis=0, return_counts=True)
    best = None
    for c, n in zip(cols, counts):
        if n < 10:
            continue
        lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        if best is None or lum > best[0]:
            best = (lum, tuple(int(v) for v in c))
    return best[1] if best else (255, 255, 255)


def draw_shadow_under(surf, cx, feet_y, size):
    A._draw_shadow(surf, cx, feet_y - 4, int(size * 0.95), int(size * 0.32))


def tile_floor(theme_tiles, w, h, offset):
    tile = theme_tiles[0]
    out = pygame.Surface((w, h))
    tw, th = tile.get_size()
    for y in range(0, h, th):
        for x in range(0, w, tw):
            out.blit(tile, (x, y))
    return out


def place(canvas_bg, sprite, role, cell_w=CELL_W):
    """Тень игры + спрайт по центру, ноги на FEET_Y."""
    cell = canvas_bg.copy()
    sw, sh = sprite.get_size()
    draw_shadow_under(cell, cell_w // 2, FEET_Y, SIZE[role])
    cell.blit(sprite, (cell_w // 2 - sw // 2, FEET_Y - sh + 4))
    return cell


def main():
    res = A._generate_monster_sprites()
    ai2 = ai2_frames(res)
    try:
        from ai_art2 import ai_sprites as AS
        serp = AS.generate_serpentine_walker(seed=1)["crawl"][0]
    except Exception as e:  # pragma: no cover
        raise SystemExit(f"serpentine ai2: {e}")
    ai2["serpentine"] = serp
    floors = AC.floor_tiles_by_theme()
    themes = list(floors.keys())[:10]
    variants = {}
    os.makedirs(HERE, exist_ok=True)

    def role_rows(role):
        ai3 = ai3_frame(role)
        tone = lightest_core_tone(ai3)
        v2 = outline(ai3, OUTLINE)
        v3 = outline(ai3, tone)
        variants[role] = {"tone_v3": "#%02x%02x%02x" % tone, "tone_v2": "#%02x%02x%02x" % OUTLINE}
        return [ai2[role], ai3, v2, v3]

    for gid, roles in GROUPS:
        cols = len(themes)
        label_w = 170
        head_h = 22
        block_h = len(ROW_LABELS) * CELL_W + 10
        W = label_w + cols * CELL_W
        H = head_h + len(roles) * block_h
        sheet = pygame.Surface((W, H))
        sheet.fill((24, 24, 30))
        font = pygame.font.Font(None, 20)
        for ci, th in enumerate(themes):
            t = font.render(th, True, (220, 220, 220))
            sheet.blit(t, (label_w + ci * CELL_W + 4, 4))
        for bi, role in enumerate(roles):
            rows = role_rows(role)
            for ri, rowsurf in enumerate(rows):
                y0 = head_h + bi * block_h + ri * CELL_W
                lab = font.render(f"{role if ri == 0 else ''}", True, (255, 230, 150))
                sheet.blit(lab, (4, y0 + 4))
                sub = font.render(ROW_LABELS[ri], True, (170, 170, 180))
                sheet.blit(sub, (4, y0 + 20))
                for ci, th in enumerate(themes):
                    bg = tile_floor(floors[th], CELL_W, CELL_W, ci)
                    cell = place(bg, rowsurf, role)
                    sheet.blit(cell, (label_w + ci * CELL_W, y0))
        out = os.path.join(HERE, f"compare_{gid}_{'_'.join(roles)}.png")
        pygame.image.save(sheet, out)
        print("saved", os.path.relpath(out, ROOT), sheet.get_size())

    # бой: Спринтер vs Змея (N11) — 3 пола, две колонки: игра сейчас | ai3 v1
    floors_b = ["ash_yard", "lab", "crypt"]
    PW, PH = 360, 170
    bw = 2 * PW + 20
    sheet = pygame.Surface((bw + 150, len(floors_b) * (PH + 24) + 40))  # ширина: 150 (метки) + 2 панели
    sheet.fill((24, 24, 30))
    font = pygame.font.Font(None, 22)
    for ci, (t1, t2) in enumerate([("СЕЙЧАС В ИГРЕ", "sprinter — процедурный; serpentine — ai_art2, в игре НЕТ"),
                                   ("AI3 v1 (ПОСЛЕ ПРОТОКОЛА Б)", "sprinter и serpentine из поставки, без кромки")]):
        x = 150 + ci * (PW + 20)
        sheet.blit(font.render(t1, True, (255, 230, 150)), (x, 4))
        sheet.blit(pygame.font.Font(None, 18).render(t2, True, (200, 200, 210)), (x, 17))
    for ri, th in enumerate(floors_b):
        y = 34 + ri * (PH + 24)
        sheet.blit(font.render(th, True, (200, 200, 210)), (4, y + PH // 2))
        for ci, (sp_role, serp_src) in enumerate([("sprinter_now", "now"), ("sprinter_ai3", "ai3")]):
            x = 150 + ci * (PW + 20)
            bg = tile_floor(floors[th], PW, PH, ri)
            if serp_src == "now":
                sp = res["sprinter"]["down"][0]
                se = serp
                sp_role_key, se_role_key = "sprinter", "serpentine"
            else:
                sp = ai3_frame("sprinter")
                se = ai3_frame("serpentine")
                sp_role_key, se_role_key = "sprinter", "serpentine"
            for k, (spr, role_key, dx) in enumerate([(sp, sp_role_key, PW // 3), (se, se_role_key, 2 * PW // 3)]):
                draw_shadow_under(bg, dx, PH - 40, SIZE[role_key])
                bg.blit(spr, (dx - spr.get_width() // 2, PH - 40 - spr.get_height() + 4))
            sheet.blit(bg, (x, y))
    out = os.path.join(HERE, "battle_sprinter_vs_serpentine.png")
    pygame.image.save(sheet, out)
    print("saved", os.path.relpath(out, ROOT), sheet.get_size())
    with open(os.path.join(HERE, "variants.json"), "w", encoding="utf-8") as fh:
        json.dump(variants, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
