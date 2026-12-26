"""N1 (зам. 13): цикл ходьбы тела ИИ3 в бою — хэши и листы «до/после».
До = функция из HEAD 5afd032 (копия: [canvas] * 8). После = assets._ai3_body_frames (рабочая копия).
Запуск: PYTHONUTF8=1 SDL_VIDEODRIVER=dummy python reports/step30.3/n1_hero_walk/render_n1.py"""
import os, sys, hashlib
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, REPO)
import pygame
pygame.init(); pygame.display.set_mode((10, 10))
import assets as A

def before(cid):  # HEAD 5afd032, assets._ai3_body_frames
    src = pygame.image.load(os.path.join(A.AI3_BODY_DIR, A.AI3_CLASS_FILE[cid] + ".png")).convert_alpha()
    canvas = pygame.Surface((A.AI3_CAMP_CANVAS, A.AI3_CAMP_CANVAS), pygame.SRCALPHA)
    canvas.blit(src, A.AI3_CAMP_OFFSET)
    return [canvas] * 8

def h(s): return hashlib.md5(pygame.image.tobytes(s, "RGBA")).hexdigest()[:10]
lines = []
for cid in A.AI3_CLASS_FILE:
    for name, frames in (("before", before(cid)), ("after", A._ai3_body_frames(cid)["right"])):
        hs = [h(f) for f in frames[:4]]
        lines.append(f"{cid:10s} {name:6s} walk0..3={hs} уникальных_ходьба={len(set(hs))} все8={len({h(f) for f in frames})}")
    sheet = pygame.Surface((8 * 140 + 10, 2 * 140 + 15)); sheet.fill((40, 44, 58))
    for row, frames in enumerate((before(cid), A._ai3_body_frames(cid)["right"])):
        for i, f in enumerate(frames):
            sheet.blit(pygame.transform.scale(f, (136, 136)), (i * 140 + 2, 5 + row * 140))
    pygame.image.save(sheet, os.path.join(HERE, f"walk_{cid}.png"))
open(os.path.join(HERE, "hashes.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
