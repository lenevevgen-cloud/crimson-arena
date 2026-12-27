"""Ход 26, п. 11: инвентаризация кадров пяти e3-боссов.

Для каждой ячейки листа (состояние × колонка): непрозрачные пиксели в игровом листе (ai3_supply) и в авторской
поставке (ai3_author/supply_h18d); использование в игре (monsters/ai3_monsters); кадры для фазы I и II с
направлением вправо/влево. Пишет INVENTORY.md и PNG: источник (строка = состояние, колонка = кадр) и игровой набор.

Запуск из корня репозитория:
  /tmp/venv_arena/bin/python reports/step30.3/ai3_author/h25_frames/inventory_h25.py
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
pygame.display.set_mode((64, 64))
import ai3_monsters as E3  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
AUTHOR = os.path.join(ROOT, "reports", "step30.3", "ai3_author", "supply_h18d")
ROLES = ["e3_bonebreaker", "e3_broodmother", "e3_demolisher", "e3_colossus", "e3_reaper"]
STATES = ["idle", "telegraph", "attackA", "attackB"]
CELL = 128
USE = {
    "idle": "фаза I (walk): 2 кадра, цикл по _four → 4 кадра вправо, влево — зеркало",
    "telegraph": "НЕ ИСПОЛЬЗУЕТСЯ: телеграф рисует движок кольцом/стрелкой (monsters._draw_telegraph)",
    "attackA": "фаза II (p2): кадры attackA",
    "attackB": "фаза II (p2): кадры attackB (у reaper только ячейка #0 — 7 кадров листа, принято автором)",
}


def opaque(surf):
    w, h = surf.get_size()
    return sum(1 for y in range(h) for x in range(w) if surf.get_at((x, y)).a > 0)


def main() -> int:
    rows = []
    for role in ROLES:
        game = pygame.image.load(os.path.join(ROOT, "ai3_supply", f"{role}.png"))
        auth = pygame.image.load(os.path.join(AUTHOR, f"{role}.png"))
        spec = E3._rows_for(role)
        r_idx = 0
        for state, count in spec:
            for c in range(2):
                rect = pygame.Rect(c * CELL, r_idx * CELL, CELL, CELL)
                g = game.subsurface(rect)
                a = auth.subsurface(rect)
                used_in_game = (state in E3.BOSS_PHASE1_STATES or state in E3.BOSS_PHASE2_STATES) and c < count
                rows.append({
                    "role": role, "state": state, "cell": c, "row": r_idx,
                    "in_spec": c < count, "game_px": opaque(g), "author_px": opaque(a),
                    "used": used_in_game, "use": USE[state] if c < count else "пустая ячейка (не в спецификации строки)",
                })
            r_idx += 1
        # визуальный набор: строка = состояние, колонка = ячейка листа (игровой лист), вторая строка — зеркало
        canvas = pygame.Surface((2 * (CELL + 8) * len(STATES) + 8, 2 * (CELL + 8) + 40))
        canvas.fill((30, 28, 36))
        font = pygame.font.Font(None, 22)
        canvas.blit(font.render(f"{role} — источник (игровой лист ai3_supply), строка 1 — вправо, строка 2 — зеркало", True, (235, 235, 235)), (8, 8))
        for si, state in enumerate(STATES):
            for c in range(2):
                x = 8 + (si * 2 + c) * (CELL + 8)
                r = STATES.index(state)
                cell = game.subsurface(pygame.Rect(c * CELL, r * CELL, CELL, CELL))
                canvas.blit(cell, (x, 30))
                canvas.blit(pygame.transform.flip(cell, True, False), (x, 30 + CELL + 8))
                canvas.blit(font.render(f"{state} #{c}", True, (200, 200, 200)), (x + 4, 30 + 2 * CELL + 12))
        pygame.image.save(canvas, os.path.join(HERE, f"{role}_source.png"))
    # таблица
    lines = [
        "# Инвентаризация кадров боссов (ход 26, п. 11)",
        "",
        "Лист ИИ3: 256×512, ячейка 128 px, 2 колонки; строки = состояния (idle, telegraph, attackA, attackB).",
        "Игра: фаза I — `idle`; фаза II — `attackA` + `attackB` (`ai3_monsters.BOSS_PHASE1_STATES/PHASE2_STATES`);",
        "`telegraph` — не подключён (2 кадра на босса). Левая сторона — зеркало правой (`_dirs`).",
        "",
        "| Роль | состояние | ячейка | в спецификации | непрозр. px (игра) | непрозр. px (автор) | используется в игре | назначение |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['role']} | {r['state']} | {r['cell']} | {'да' if r['in_spec'] else 'нет'} | {r['game_px']} | {r['author_px']} | "
            f"{'да' if r['used'] else 'нет'} | {r['use']} |"
        )
    lines += [
        "",
        "## Сверка с авторской поставкой",
        "",
    ]
    diff = [r for r in rows if (r["game_px"] == 0) != (r["author_px"] == 0)]
    if diff:
        for r in diff:
            lines.append(f"- РАСХОЖДЕНИЕ: {r['role']} {r['state']} #{r['cell']}: игра {r['game_px']} px, автор {r['author_px']} px")
    else:
        lines.append("- Пустые/непустые ячейки совпадают с авторской поставкой у всех пяти ролей (потерянных кадров нет).")
    lines += [
        "",
        "## Итог по фазам (кадры, которые реально идут в игру)",
        "",
        "| Роль | фаза I (idle, уникальных) | фаза I после _four | фаза II (attackA+B, уникальных) | telegraph (не подключён) |",
        "|---|---|---|---|---|",
    ]
    for role in ROLES:
        spec = dict(E3._rows_for(role))
        p1 = spec.get("idle", 0)
        p2 = spec.get("attackA", 0) + spec.get("attackB", 0)
        tg = spec.get("telegraph", 0)
        lines.append(f"| {role} | {p1} | 4 (цикл из {p1}) | {p2} | {tg} — не используется |")
    with open(os.path.join(HERE, "INVENTORY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("saved", os.path.relpath(HERE, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
