"""П.9 (W3.5 для 10 видов): кадры боя из реального Game — герой стреляет в неподвижного монстра, огонь зажат.
Запуск: python combat_frames.py <корень_дерева> <папка_вывода>
Кадр снимается в момент вспышки дула (выстрел только что сделан), окно 340×220 вокруг героя ×2; прогрев 240 кадров.
Подмены только для харнесса: мышь (прицел и огонь), HP героя и монстра. Физика и оружие не меняются."""
import os, sys, tempfile
ROOT, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, ROOT); os.chdir(tempfile.mkdtemp()); os.makedirs(OUT, exist_ok=True)
import pygame  # noqa: E402
pygame.init()
import main as M  # noqa: E402
import monsters as MON  # noqa: E402
import display as screen_modes  # noqa: E402  (main.py: screen_modes = display)

WIDS = ["pistol", "laser", "minigun", "acid", "grenade", "cryo", "shotgun", "smg", "plasma", "missile"]
_fire = [False]
pygame.mouse.get_pressed = lambda *a, **k: (_fire[0], False, False)  # огонь зажат (после прогрева)
g = M.Game()
g.start_new_run(level_idx=0, diff_idx=0)
for _ in range(240):          # прогрев: заставка уровня «Готово» не должна попасть в кадр
    g.update(1.0 / 60.0)
_fire[0] = True
g.player.max_hp = 1e9
g.player.hp = 1e9
g.player.invuln_timer = 0.0
g.level_rt.obstacles = []
W, H = 340, 220
saved = []
for wid in WIDS:
    g.monsters = []
    g.player_bullets = []
    p = g.player
    p.x, p.y = max(p.x, 600.0), max(p.y, 400.0)
    p.current_weapon = wid
    if wid not in p.owned_weapons:
        p.owned_weapons.append(wid)
    p.ammo[wid] = 99999
    p.recoil = 0.0; p.muzzle_timer = 0.0; p.dash_timer = 0.0
    m = MON.Monster("zombie", p.x + 150.0, p.y)
    m.hp = 1e9
    m.speed = 0.0
    g.monsters.append(m)
    g._update_camera()
    target = (int(m.x - g.cam_x), int(m.y - g.cam_y))
    screen_modes.mouse_pos = lambda t=target: t          # прицел — на монстра
    got = None
    for i in range(600):
        g.update(1.0 / 60.0)
        if g.player.muzzle_timer > 0.0 and g.player_bullets:
            g.screen.fill((0, 0, 0))
            g.draw()
            sx, sy = int(g.player.x - g.cam_x), int(g.player.y - g.cam_y)
            got = g.screen.subsurface(pygame.Rect(sx - 170, sy - 110, W, H)).copy()
            break
    if got is None:
        raise SystemExit(f"{wid}: выстрел не произошёл")
    big = pygame.transform.scale(got, (W * 2, H * 2))
    pygame.image.save(big, os.path.join(OUT, f"combat_{wid}.png"))
    saved.append(wid)
    print("ok", wid, "bullets", len(g.player_bullets), "weapon", g.player.current_weapon)
print("done", len(saved), os.listdir(OUT))
