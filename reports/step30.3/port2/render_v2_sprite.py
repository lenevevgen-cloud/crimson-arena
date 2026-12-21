"""Рендер v2 sprite64 (база и премиум) на подложке #141018 + проверка двух отклонений (а), (б).
Запуск: python render_v2_sprite.py  -> out/v2_sprite64_base.png, out/v2_sprite64_premium.png, out/v2_sprite_check.txt"""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pygame
import palette as P
import sprite64 as S

pygame.init()
SCALE = 4
FLOOR = P.C["floor"]
CORE_SET = {P.to_u8(v) for k in ("darkest", "steel", "steelLight", "orange", "orangeLight", "cyan", "gold") for v in P.C[k]}

def surf(rgba: bytes, n=64):
    s = pygame.image.frombuffer(rgba, (n, n), "RGBA").copy()
    return s

def on_floor(src):
    out = pygame.Surface((64 * SCALE + 16, 64 * SCALE + 16))
    out.fill(FLOOR)
    out.blit(pygame.transform.scale(src, (64 * SCALE, 64 * SCALE)), (8, 8))
    return out

lines = []
imgs = {}
for skin in ("base", "premium"):
    chars, _ = S.compose(skin)
    rgba = S.to_rgba(chars, skin)
    s = surf(rgba)
    imgs[skin] = s
    pygame.image.save(on_floor(s), os.path.join(HERE, "render", f"v2_sprite64_{skin}.png"))
    # (б): цвета, которых нет среди 6 ядерных (+ золото для премиума)
    used = set()
    for i in range(0, len(rgba), 4):
        if rgba[i + 3]:
            used.add((rgba[i], rgba[i + 1], rgba[i + 2]))
    derived = sorted(c for c in used if c not in {P.hex_to_rgb(v) for v in P.CORE_HEX.values()})
    lines.append(f"[{skin}] цветов в спрайте: {len(used)}; вне ядра (производные): {len(derived)}")
    lines.append("  производные: " + ", ".join(P.rgb_to_hex(c) for c in derived))
    # Чистый #000000 — запрещён
    black = sum(1 for i in range(0, len(rgba), 4) if rgba[i + 3] and rgba[i:i + 3] == bytes(3))
    lines.append(f"  чистый #000000: {black}")

# (а): силуэт базы против премиума (альфа-маска)
def mask(rgba):
    return {i // 4 for i in range(0, len(rgba), 4) if rgba[i + 3]}
mb = mask(S.to_rgba(S.compose("base")[0], "base"))
mp = mask(S.to_rgba(S.compose("premium")[0], "premium"))
lines.append(f"(а) силуэт: база {len(mb)} px, премиум {len(mp)} px; только в премиуме (плащ и пр.) {len(mp - mb)}; только в базе {len(mb - mp)}; совпало {len(mb & mp)}")
lines.append(f"    bbox база {S.bounds(S.to_rgba(S.compose('base')[0],'base'))}, премиум {S.bounds(S.to_rgba(S.compose('premium')[0],'premium'))}")

# общий лист: база | премиум
W = (64 * SCALE + 16) * 2 + 16 + 60
sheet = pygame.Surface((W, 64 * SCALE + 16 + 40))
sheet.fill(FLOOR)
font = pygame.font.Font(None, 22)
sheet.blit(on_floor(imgs["base"]), (0, 40))
sheet.blit(on_floor(imgs["premium"]), (64 * SCALE + 16 + 16, 40))
sheet.blit(font.render("v2 · база 64×64", True, (220, 220, 220)), (8, 14))
sheet.blit(font.render("v2 · премиум 64×64 (+плащ, отклонение а)", True, (220, 220, 220)), (64 * SCALE + 32, 14))
pygame.image.save(sheet, os.path.join(HERE, "render", "v2_sprite64_pair.png"))
with open(os.path.join(HERE, "render", "v2_sprite_check.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("\n".join(lines))
