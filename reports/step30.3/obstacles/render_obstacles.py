"""Шаг 30.3, препятствия ИИ1 (порт в ядро ИИ2): эскизы, игровой размер, контраст, аудит цветов.

Запуск: PYTHONUTF8=1 /tmp/venv_arena/bin/python reports/step30.3/obstacles/render_obstacles.py
Выход (в этой папке): sketch_<kind>_<theme>_x1.png, sheet_x1.png, sheet_x4.png, contrast_table.txt,
obstacles_colors.txt. Игра не меняется: это только проверка порта до ок автора.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import obstacles_ai1_port as P  # noqa: E402

REPO = P.REPO
sys.path.insert(0, REPO)

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1, 1))


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def rel_lum(rgb):
    r, g, b = (lin(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(c1, c2):
    a, b = sorted((rel_lum(c1), rel_lum(c2)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def neutral_allowed():
    """Только смеси нейтральных тонов ядра ИИ2 (darkest, steel, steelLight), t = n/100."""
    names = ["darkest", "steel", "steelLight"]
    out = set()
    for a in range(3):
        for b in range(a, 3):
            for n in range(101):
                out.add(P.hex_of(P.mix_rgb(P.CORE[names[a]], P.CORE[names[b]], n / 100)))
    return out


def load_floor(theme_id):
    import assets
    return assets._ai1_floor_variants(theme_id)[0]


def main():
    themes = P.parse_themes()
    allowed_all = P.allowed_colors()
    allowed_neutral = neutral_allowed()
    lines = []
    out = lambda s="": (lines.append(s), print(s))  # noqa: E731

    out("# Препятствия ИИ1 — порт в Python (шаг 30.3). Эскизы и проверки, без применения в игре.")
    out(f"# темы: {len(themes)}; ящик {P.BOX_W}×{P.BOX_H}, колонна {P.COL_W}×{P.COL_H}")
    out("")

    # 1) палитры и геометрия
    out("## 1. Палитра препятствий по темам (порт themePalette, только ядро ИИ2 и смеси)")
    out("тема | уровень | база (floorMix) | L_base | obstacle | obstacleLight | obstacleShadow | obstacleDetail | light==steelLight")
    palettes = {}
    for t in themes:
        p = P.obstacle_palette(t)
        palettes[t["id"]] = p
        light_is_steel = P.hex_of(p["obstacleLight"]) == P.hex_of(P.CORE["steelLight"])
        out(f"{t['id']} | {t['level']} | {t['a']}+{t['b']} {t['t']:.2f} → {P.hex_of(p['base'])} | "
            f"{P.luminance(p['base'])} | {P.hex_of(p['obstacle'])} | {P.hex_of(p['obstacleLight'])} | "
            f"{P.hex_of(p['obstacleShadow'])} | {P.hex_of(p['obstacleDetail'])} | {'да' if light_is_steel else 'нет'}")
    out("")

    # 2) растры
    crates, columns = {}, {}
    for t in themes:
        tid = t["id"]
        crates[tid] = P.draw_crate(tid, palettes[tid])
        columns[tid] = P.draw_column(tid, palettes[tid])

    # 3) аудит цветов
    out("## 2. Аудит цветов (все пиксели alpha 255)")
    all_imgs = list(crates.values()) + list(columns.values())
    counts, off_all, black, bad = P.audit(all_imgs, allowed_all)
    _, off_neutral, _, _ = P.audit(all_imgs, allowed_neutral)
    out(f"уникальных hex: {len(counts)}")
    out(f"вне ядра ИИ2 и смесей пар: {len(off_all)}")
    out(f"вне смесей нейтральных тонов (darkest/steel/steelLight): {len(off_neutral)}")
    out(f"#000000: {black}")
    out(f"orange/orangeLight/cyan/gold (точные ядровые значения): {len(bad)}")
    out("")

    with open(os.path.join(HERE, "obstacles_colors.txt"), "w", encoding="utf-8") as f:
        f.write("# Цвета препятствий ИИ1 (порт), по темам и видам. Только ядро ИИ2 и смеси нейтральных тонов.\n")
        for t in themes:
            tid = t["id"]
            for kind, img in (("crate", crates[tid]), ("column", columns[tid])):
                c, _, _, _ = P.audit([img], allowed_all)
                parts = ", ".join(f"{h}×{n}" for h, n in sorted(c.items(), key=lambda kv: -kv[1]))
                f.write(f"{tid} {kind} {img.width}x{img.height}: {parts}\n")
        f.write(f"# уникальных hex всего: {len(counts)}; вне ядра+смесей: {len(off_all)}; "
                f"вне нейтральных смесей: {len(off_neutral)}; #000000: {black}\n")

    # 4) эскизы ×1 и ×4 (по одному PNG на вид и тему) и лист
    for t in themes:
        tid = t["id"]
        pygame.image.save(P.to_pygame_surface(crates[tid]), os.path.join(HERE, f"sketch_crate_{tid}_x1.png"))
        pygame.image.save(P.to_pygame_surface(columns[tid]), os.path.join(HERE, f"sketch_column_{tid}_x1.png"))

    # 5) игровой размер: полоса 160×72 на полу ИИ1 (вариант a), ящик слева, колонна справа
    cell_w, cell_h = 160, 72
    sheet = pygame.Surface((cell_w, cell_h * len(themes)))
    for row, t in enumerate(themes):
        tid = t["id"]
        floor = load_floor(tid)
        band = pygame.Surface((cell_w, cell_h))
        for x in range(0, cell_w, 64):
            for y in range(0, cell_h, 64):
                band.blit(floor, (x, y))
        crate = P.to_pygame_surface(crates[tid])
        column = P.to_pygame_surface(columns[tid])
        band.blit(crate, (6, 12))
        band.blit(column, (90, 4))
        sheet.blit(band, (0, row * cell_h))
    pygame.image.save(sheet, os.path.join(HERE, "sheet_x1.png"))
    big = pygame.transform.scale(sheet, (cell_w * 4, cell_h * len(themes) * 4))
    pygame.image.save(big, os.path.join(HERE, "sheet_x4.png"))
    out("## 3. Файлы эскизов")
    out("sketch_crate_<тема>_x1.png (48×48), sketch_column_<тема>_x1.png (64×64) — 20 файлов; "
        "sheet_x1.png (160×720, 10 полос, порядок тем: уровни 1–10) и sheet_x4.png (×4).")
    out("")

    # 6) контраст препятствие / пол по 10 базам
    out("## 4. Контраст препятствие / пол (WCAG, как contrast_3e.py), база = floorMix")
    out("тема | база | obstacle | light | shadow | detail | max(body,light,shadow,detail)/base | min")
    for t in themes:
        p = palettes[t["id"]]
        base = p["base"]
        cs = {k: contrast(p[k], base) for k in ("obstacle", "obstacleLight", "obstacleShadow", "obstacleDetail")}
        out(f"{t['id']} | {P.hex_of(base)} | {cs['obstacle']:.2f} | {cs['obstacleLight']:.2f} | "
            f"{cs['obstacleShadow']:.2f} | {cs['obstacleDetail']:.2f} | {max(cs.values()):.2f} | {min(cs.values()):.2f}")
    out("")
    out("Примечание: контраст ≥ 3:1 для препятствия относительно пола — не требование пакета; "
        "значения даны для решения автора по кромке и подсветке.")

    with open(os.path.join(HERE, "contrast_table.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
