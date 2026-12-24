"""Варианты кромки препятствий ИИ1 (порт): A — формула пакета; B — кромка steelLight #6b7fb0 во всех темах.

Выход: formula/ и steel_edge/ (эскизы ×1 по видам и темам, sheet_x1/x4, contrast_table.txt, obstacles_colors.txt),
compare_x4.png — варианты рядом (слева A, справа B) по темам 1–10.
Игра не меняется. Запуск: PYTHONUTF8=1 /tmp/venv_arena/bin/python reports/step30.3/obstacles/render_variants.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import obstacles_ai1_port as P
import pygame
pygame.init(); pygame.display.set_mode((1, 1))
from render_obstacles import contrast, neutral_allowed, load_floor  # noqa: E402

CELL_W, CELL_H = 160, 72

def variant_palette(p, name):
    q = dict(p)
    if name == "steel_edge":
        q["obstacleLight"] = P.CORE["steelLight"]
    return q

def render_variant(themes, name, allowed_all, allowed_neutral):
    d = os.path.join(HERE, name)
    os.makedirs(d, exist_ok=True)
    lines = [f"# Вариант {name}: кромка obstacleLight = " + ("формула ИИ1" if name == "formula" else "steelLight #6b7fb0"),
             "тема | база | obstacle | light | shadow | detail | контраст body/base | light/base | shadow/base | detail/base"]
    crates, cols = {}, {}
    for t in themes:
        p = variant_palette(P.obstacle_palette(t), name)
        crates[t["id"]] = P.draw_crate(t["id"], p)
        cols[t["id"]] = P.draw_column(t["id"], p)
        base = p["base"]
        c = {k: contrast(p[k], base) for k in ("obstacle", "obstacleLight", "obstacleShadow", "obstacleDetail")}
        lines.append(f"{t['id']} | {P.hex_of(base)} | {P.hex_of(p['obstacle'])} | {P.hex_of(p['obstacleLight'])} | "
                     f"{P.hex_of(p['obstacleShadow'])} | {P.hex_of(p['obstacleDetail'])} | {c['obstacle']:.2f} | "
                     f"{c['obstacleLight']:.2f} | {c['obstacleShadow']:.2f} | {c['obstacleDetail']:.2f}")
        pygame.image.save(P.to_pygame_surface(crates[t["id"]]), os.path.join(d, f"sketch_crate_{t['id']}_x1.png"))
        pygame.image.save(P.to_pygame_surface(cols[t["id"]]), os.path.join(d, f"sketch_column_{t['id']}_x1.png"))
    imgs = list(crates.values()) + list(cols.values())
    counts, off_all, black, bad = P.audit(imgs, allowed_all)
    _, off_neu, _, _ = P.audit(imgs, allowed_neutral)
    lines.append("")
    lines.append(f"аудит: уникальных hex {len(counts)}; вне ядра+смесей {len(off_all)}; "
                 f"вне нейтральных смесей {len(off_neu)}; #000000 {black}; orange/cyan/gold {len(bad)}")
    with open(os.path.join(d, "contrast_table.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(d, "obstacles_colors.txt"), "w", encoding="utf-8") as f:
        for t in themes:
            for kind, img in (("crate", crates[t["id"]]), ("column", cols[t["id"]])):
                cc, _, _, _ = P.audit([img], allowed_all)
                parts = ", ".join(f"{h}×{n}" for h, n in sorted(cc.items(), key=lambda kv: -kv[1]))
                f.write(f"{t['id']} {kind} {img.width}x{img.height}: {parts}\n")
    return crates, cols, lines, (len(counts), len(off_all), len(off_neu), black, len(bad))

def strip(themes, crates, cols, tid, floor_cache):
    band = pygame.Surface((CELL_W, CELL_H))
    fl = floor_cache.setdefault(tid, load_floor(tid))
    for x in range(0, CELL_W, 64):
        for y in range(0, CELL_H, 64):
            band.blit(fl, (x, y))
    band.blit(P.to_pygame_surface(crates[tid]), (6, 12))
    band.blit(P.to_pygame_surface(cols[tid]), (90, 4))
    return band

def main():
    themes = P.parse_themes()
    allowed_all = P.allowed_colors()
    allowed_neu = neutral_allowed()
    res = {}
    for name in ("formula", "steel_edge"):
        res[name] = render_variant(themes, name, allowed_all, allowed_neu)
    floors = {}
    for name in ("formula", "steel_edge"):
        crates, cols, _, _ = res[name][0], res[name][1], None, None
        sheet = pygame.Surface((CELL_W, CELL_H * len(themes)))
        for row, t in enumerate(themes):
            sheet.blit(strip(themes, crates, cols, t["id"], floors), (0, row * CELL_H))
        pygame.image.save(sheet, os.path.join(HERE, name, "sheet_x1.png"))
        pygame.image.save(pygame.transform.scale(sheet, (CELL_W * 4, CELL_H * len(themes) * 4)),
                          os.path.join(HERE, name, "sheet_x4.png"))
    # сравнение: два варианта рядом
    gap = 16
    comp = pygame.Surface((CELL_W * 2 + gap, CELL_H * len(themes)))
    comp.fill((255, 255, 255))
    for row, t in enumerate(themes):
        comp.blit(strip(themes, res["formula"][0], res["formula"][1], t["id"], floors), (0, row * CELL_H))
        comp.blit(strip(themes, res["steel_edge"][0], res["steel_edge"][1], t["id"], floors), (CELL_W + gap, row * CELL_H))
    pygame.image.save(pygame.transform.scale(comp, (comp.get_width() * 4, comp.get_height() * 4)),
                      os.path.join(HERE, "compare_x4.png"))
    for name in res:
        print(name, res[name][3])
        print("\n".join(res[name][2][-1:]))

if __name__ == "__main__":
    main()
