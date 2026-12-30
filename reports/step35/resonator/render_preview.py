"""Ход 35, п.2: превью резонатора до/после — рядом с героем 68 px и зомби ×2; полоса 9 кадров цикла (×2 для просмотра).
ДО = процедурный корпус (спрайтов резонатора нет, радиус 16); ПОСЛЕ = цикл sheet-06 (масштаб в файлах, радиус 28).
Запуск: SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python reports/step35/resonator/render_preview.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets as A  # noqa: E402
import monsters as MO  # noqa: E402
import monsters_new as MN  # noqa: E402

PW, PH = 360, 300
OUT = os.path.join(HERE, "previews")
font = pygame.font.Font(os.path.join(ROOT, "tests", "fixtures", "fonts", "Arimo-Bold.ttf"), 16)


def panel(sprites, hero, zombie, res_radius_label, anim_frame_t):
    img = pygame.image.load(os.path.join(ROOT, "field_art", "arena_lab_ai4", "arena.png")).convert()
    surf = img.subsurface(pygame.Rect(560, 260, PW, PH)).copy()
    surf.blit(hero, (110 - hero.get_width() // 2, 200 - hero.get_height() // 2))
    surf.blit(zombie, (200 - zombie.get_width() // 2, 150 - zombie.get_height() // 2))
    m = MO.Monster("resonator", 270, 200, elite=False)
    m.anim_timer = anim_frame_t
    m.nstate.phase = "idle"  # фиксируем фазу: без заряда и вспышки (состояние при создании случайно)
    m.nstate.flash = 0.0
    m.player_dir = (-1.0, 0.0)
    m.draw(surf, 0, 0, sprites)
    surf.blit(font.render(res_radius_label, True, (235, 235, 235)), (6, 6))
    return surf


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    d = A.generate_all_assets()
    sprites_after = d["monsters"]
    sprites_before = {k: v for k, v in sprites_after.items() if not k.startswith("resonator_")}
    hero = d["player_classes"]["rifleman"]["down"][8]
    zombie = sprites_after["zombie"]["down"][0] if isinstance(sprites_after["zombie"], dict) else sprites_after["zombie"][0]
    before = panel(sprites_before, hero, zombie, "ДО: процедурный, радиус 16", 0.0)
    after = panel(sprites_after, hero, zombie, "ПОСЛЕ: цикл sheet-06, радиус 28", 0.0)
    W = PW * 2 + 20
    out = pygame.Surface((W, PH + 10))
    out.fill((12, 12, 16))
    out.blit(before, (0, 5))
    out.blit(after, (PW + 20, 5))
    pygame.image.save(pygame.transform.scale(out, (out.get_width() * 2, out.get_height() * 2)),
                      os.path.join(OUT, "resonator_before_after_x2.png"))
    # полоса 9 кадров цикла в игровом масштабе (×2 для просмотра)
    frames = sprites_after["resonator_idle"]
    strip = pygame.Surface((sum(f.get_width() + 8 for f in frames) + 8, 90))
    strip.fill((30, 34, 44))
    x = 8
    for i, f in enumerate(frames):
        strip.blit(f, (x, 10))
        strip.blit(font.render(str(i), True, (220, 220, 220)), (x, 74))
        x += f.get_width() + 8
    pygame.image.save(pygame.transform.scale(strip, (strip.get_width() * 2, strip.get_height() * 2)),
                      os.path.join(OUT, "resonator_cycle_strip_x2.png"))
    print("saved previews:", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
