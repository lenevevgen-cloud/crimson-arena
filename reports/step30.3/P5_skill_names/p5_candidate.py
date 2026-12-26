"""п.5, кандидат A (только харнесс, hud.py не меняется): названия узлов ×2 (FONT_TEXT), если самое длинное
слово влезает в поле узла; иначе ×1 (FONT_SMALL). Запуск: python p5_candidate.py <out.png>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p5_frames  # noqa: E402  (ставит sys.path и SDL-переменные)
import pygame  # noqa: E402
import hud  # noqa: E402
import skilltree  # noqa: E402

def _draw_node_candidate(self, surf, save, node, selected):
    rect = self.skill_node_rects[node.uid]
    status = skilltree.node_status(save, node.uid)
    rank = skilltree.rank_of(save, node.uid)
    skin, name_col, rank_col = hud.SKILL_NODE_STYLE[status]
    surf.blit(hud.HT.plate(rect.w, rect.h, skin), rect.topleft)
    if selected:
        pygame.draw.rect(surf, hud._rgb(hud.HT.HEAD), rect.inflate(-2, -2), 2)
    inner = rect.w - 12
    longest = max(hud.FONT_TEXT.size(w)[0] for w in node.name.split())
    face = hud.FONT_TEXT if longest <= inner else hud.FONT_SMALL
    hud._face_wrap(surf, node.name, rect.x + 6, rect.y + 6, inner, name_col, face, gap=3, max_lines=2)
    rank_txt = hud.FONT_TEXT.render(f"{rank}/{node.max_rank}", True, rank_col)
    surf.blit(rank_txt, (rect.right - rank_txt.get_width() - 6, rect.bottom - rank_txt.get_height() - 5))

hud.HUD._draw_skill_node = _draw_node_candidate

if __name__ == "__main__":
    print(p5_frames.render(sys.argv[1]))
