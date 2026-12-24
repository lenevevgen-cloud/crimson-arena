"""Этап C, пункт 3 (карточки улучшений): воспроизведение дефектов до правки.

Запуск из корня:  python reports/step30.3/stage_c/cards_repro.py <метка>   (before|after)
Рисуется каждое улучшение из UPGRADE_POOL на уровне 0 и на max−1 реальным HUD._paint_upgrade_card
(карточка 250×280, как в draw_upgrade_screen). Выход:
  cards_<метка>_sheet.png     — лист всех карточек (ранг 0), для глаз;
  cards_<метка>_measure.txt   — ширины строк против внутренней ширины карточки и переносы.
Внутренняя ширина текста: rect.w − 2·16 = 218 px (как в _paint_upgrade_card и _draw_wrapped_text).
"""
import os
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, REPO)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.chdir(tempfile.mkdtemp())

import pygame  # noqa: E402

import hud as H  # noqa: E402
import typography as TY  # noqa: E402
import main as M  # noqa: E402
import rankfx  # noqa: E402
from upgrades import UPGRADE_POOL  # noqa: E402

# Замер на метрике Arial: FACE = "arial", на машине без Arial pygame берёт дефолтный шрифт (ширины другие).
# Arimo-Bold — метрически совместимый с Arial Bold шрифт из репозитория (tests/fixtures/fonts).
ARIMO = os.path.join(REPO, "tests", "fixtures", "fonts", "Arimo-Bold.ttf")


def _make_font_arimo(role: str) -> pygame.font.Font:
    return pygame.font.Font(ARIMO, TY.ROLE_SIZES[role])


H.make_font = _make_font_arimo

OUT = os.path.join(REPO, "reports", "step30.3", "stage_c")
CARD_W, CARD_H = 250, 280
INNER = CARD_W - 32  # 218


def wrap_words(font, text, max_w):
    """Тот же алгоритм, что HUD._draw_wrapped_text: перенос по пробелам."""
    lines, line = [], ""
    for w in text.split(" "):
        test = (line + " " + w).strip()
        if font.size(test)[0] <= max_w:
            line = test
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def main() -> int:
    label = sys.argv[1] if len(sys.argv) > 1 else "before"
    g = M.Game()
    g._handoff = None
    hud = g.hud
    icons = g.assets["icons"]
    player = g.player
    rows = []
    sheet_cards = []
    for upg in UPGRADE_POOL:
        mx = upg.max_level
        for lvl in sorted({0, max(0, mx - 1)}):
            surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
            hud._paint_upgrade_card(surf, pygame.Rect(0, 0, CARD_W, CARD_H), upg, lvl, False,
                                    icons.get(upg.uid), False)
            if lvl == 0:
                sheet_cards.append(surf)
            name_w = hud.font_md.size(upg.name)[0]
            lvl_txt = f"Ранг {lvl} → {lvl + 1} / {mx}"
            lvl_w = hud.font_xs.size(lvl_txt)[0]
            nxt = rankfx.upgrade_next_rank(upg.uid, lvl)
            nxt_lines = wrap_words(hud.font_xs, nxt, INNER)
            widest = max((hud.font_xs.size(ln)[0] for ln in nxt_lines), default=0)
            name_lines = wrap_words(hud.font_md, upg.name, INNER)[:2]
            name_lh = hud.font_md.get_linesize()
            desc_y = 140 + (len(name_lines) - 1) * name_lh
            desc_end = desc_y + len(wrap_words(hud.font_sm, upg.description, INNER)) * 22
            sep_y = max(206, desc_end + 8)
            next_bottom = sep_y + 6 + len(nxt_lines) * 15
            arrow_broken = any(ln.startswith("→") or ln.endswith("→") for ln in nxt_lines)
            rows.append((upg.uid, lvl, upg.name, name_w, lvl_w, lvl_txt, nxt, nxt_lines, widest,
                         name_lines, next_bottom, arrow_broken))
    # лист: 250×280 карточки, по 6 в ряд
    cols = 6
    grid_rows = (len(sheet_cards) + cols - 1) // cols
    sheet = pygame.Surface((cols * (CARD_W + 10) + 10, grid_rows * (CARD_H + 10) + 10))
    sheet.fill((12, 14, 20))
    for i, c in enumerate(sheet_cards):
        sheet.blit(c, (10 + (i % cols) * (CARD_W + 10), 10 + (i // cols) * (CARD_H + 10)))
    pygame.image.save(sheet, os.path.join(OUT, f"cards_{label}_sheet.png"))

    lines_out = [f"# cards_{label}: внутренняя ширина {INNER} px, карточка {CARD_W}x{CARD_H}"]
    lines_out.append("uid | ранг | название | ширина названия | ширина «Ранг» | ширина строки следующего ранга (max) | строк | переполнение")
    over_name = []
    over_bottom = []
    for uid, lvl, name, nw, lw, lt, nxt, nl, widest, nml, nb, arr in rows:
        flag_name = "ДА" if nw > INNER else "нет"
        flag_next = "ДА" if widest > INNER or len(nl) > 3 else "нет"
        lines_out.append(f"{uid} | {lvl} | {name} | {nw} | {lw} | {widest} | {len(nl)} | "
                         f"имя_строк:{len(nml)} | низ_ранга:{nb} | стрелка_на_краю:{'ДА' if arr else 'нет'} | "
                         f"назв_шире:{flag_name} след_переполн:{flag_next}")
        if any(hud.font_md.size(ln)[0] > INNER for ln in nml):
            over_name.append(name)  # строка имени после переноса шире поля
        if nb > CARD_H - 4:
            over_bottom.append((uid, lvl, nb))
    lines_out.append("")
    lines_out.append("## переносы имени и следующего ранга")
    for uid, lvl, name, nw, lw, lt, nxt, nl, widest, nml, nb, arr in rows:
        if lvl == 0:
            lines_out.append(f"{uid}: имя [{' / '.join(nml)}] | ранг: " + " / ".join(nl))
    lines_out.append(f"# низ блока ранга ниже {CARD_H - 4}: {over_bottom or 'нет'}")
    lines_out.append("")
    one_line = sorted({r[2] for r in rows if r[3] > INNER})
    lines_out.append(f"# имя в одну строку шире {INNER} (дефект до переноса): {one_line or 'нет'}")
    lines_out.append(f"# строки имени после переноса шире {INNER}: {over_name or 'нет'}")
    lines_out.append(f"# имена, переносимые на две строки: {[r[2] for r in rows if r[0] and len(r[9]) > 1 and r[1] == 0] or 'нет'}")
    path = os.path.join(OUT, f"cards_{label}_measure.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines_out) + "\n")
    print("saved", path)
    print("overflow names:", over_name, "bottom:", over_bottom)
    return 0


if __name__ == "__main__":
    sys.exit(main())
