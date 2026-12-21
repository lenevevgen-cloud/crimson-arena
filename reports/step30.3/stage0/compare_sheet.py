"""Этап 0 шага 30.3: лист сравнения ai_art (v1) и ai_art2 (v2) рядом, фон #141018, подписи ролей.

Только чтение: генераторы обеих версий вызываются как есть, файлы в ai_art/ и ai_art2/ не меняются.
Запуск из корня репозитория:
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy /tmp/venv_arena/bin/python reports/step30.3/stage0/compare_sheet.py
Выход: reports/step30.3/stage0/compare_ai_art_vs_ai_art2.png и таблица автопроверок в stdout.
"""
import importlib.util
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "compare_ai_art_vs_ai_art2.png")
BG = (20, 16, 24)          # #141018 — плоский фон, без шума и виньетки
INK = (46, 37, 53)
MUTED = (149, 139, 155)
PAPER = (224, 216, 222)
ACCENT = (226, 168, 116)
WARN = (255, 120, 110)

SLOTS = 6                  # кадров (состояний) на блок одной версии
CELL = 136                 # ширина ячейки, одинаковая для обычных и боссов
LABEL_W = 230
GAP_BLOCK = 40
PAD = 24
ORD_SCALE = 2              # обычные 44–56 px -> x2; боссы 128 px — x1 (показаны в натуральном размере)

# (подпись строки, роль v1, [(состояние, индекс кадра, подпись)], роль v2, [(состояние, индекс, подпись)])
# Пары ролей — ПРЕДЛОЖЕНИЕ по смыслу (функция роли), не окончательное соответствие игре.
PAIRS = [
    ("flyer / flyer", "flyer",
     [("idle", 0, "idle"), ("fly", 0, "flight"), ("dive", 0, "dive"), ("stun", 0, "stun"), ("death", 0, "death")],
     "flyer",
     [("idle", 0, "idle"), ("flight", 1, "flight"), ("dive", 0, "dive"), ("stunned", 0, "stunned"), ("death", 0, "death")]),
    ("burrower / burrower", "burrower",
     [("under", 0, "under"), ("emerge", 1, "emerge"), ("attack", 0, "attack"), ("vulnerable", 0, "vulnerable"), ("death", 0, "death")],
     "burrower",
     [("underground", 0, "underground"), ("emerge", 1, "emerge"), ("attack", 0, "attack"), ("vulnerable", 0, "vulnerable"), ("death", 1, "death")]),
    ("shield / shieldbearer", "shielder",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("attack", 0, "attack"), ("shield_cracked", 0, "cracked"), ("shield_levels", 0, "shield lv0"), ("death", 0, "death")],
     "shieldbearer",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("attack", 0, "attack"), ("shield_cracked", 0, "cracked"), ("shield_overlay", 0, "shield intact"), ("death", 0, "death")]),
    ("amplifier / amplifier", "amplifier",
     [("idle", 0, "idle"), ("charge", 1, "charge"), ("pulse", 0, "pulse"), ("death", 0, "death")],
     "amplifier",
     [("idle", 0, "idle"), ("charge", 1, "charge"), ("pulse", 0, "pulse"), ("death", 0, "death"), ("radius_ring", 0, "radius ring")]),
    ("collector / collector", "collector",
     [("idle", 0, "idle"), ("run", 1, "run"), ("steal", 1, "steal"), ("run_full", 1, "run full"), ("death", 0, "death")],
     "collector",
     [("idle", 0, "idle"), ("run", 1, "run"), ("steal", 1, "steal"), ("run_full", 1, "run full"), ("death", 0, "death"), ("bag_overlay", 0, "bag empty")]),
    ("sniper / marksman", "sharpshooter",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("aim", 0, "aim"), ("shoot", 0, "fire"), ("reload", 0, "reload"), ("death", 0, "death")],
     "marksman",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("aim", 0, "aim"), ("fire", 0, "fire"), ("reload", 0, "reload"), ("death", 0, "death")]),
    ("grenadier / lobber", "grenadier",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("windup", 0, "windup"), ("fire", 0, "fire"), ("death", 0, "death")],
     "lobber",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("windup", 0, "windup"), ("fire", 0, "fire"), ("death", 0, "death"), ("landing_ring", 0, "landing ring")]),
    ("fan / fan_shooter", "fanshooter",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("charge", 1, "charge"), ("salvo", 0, "salvo"), ("death", 0, "death")],
     "fan_shooter",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("charge", 1, "charge"), ("volley", 0, "volley"), ("death", 0, "death")]),
    ("ram / rammer", "ram",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("crouch", 0, "crouch"), ("charge", 0, "charge"), ("stunned", 0, "stunned"), ("death", 0, "death")],
     "rammer",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("crouch", 0, "crouch"), ("dash", 0, "dash"), ("stunned", 0, "stunned"), ("death", 0, "death")]),
    ("serpent / serpentine_walker", "serpent",
     [("crawl", 0, "crawl"), ("crawl", 3, "crawl"), ("lunge", 0, "lunge"), ("death", 0, "death")],
     "serpentine_walker",
     [("crawl", 0, "crawl"), ("crawl", 3, "crawl"), ("lunge", 1, "lunge"), ("death", 0, "death")]),
    ("BOSS 1 / slammer / striker", "boss_slammer",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("attack_a", 0, "attack a"), ("attack_b", 0, "attack b"), ("special", 0, "special"), ("rage", 0, "rage")],
     "boss_striker",
     [("idle_right", 0, "idle"), ("walk_right", 1, "walk"), ("attack1_right", 0, "attack 1"), ("attack2_right", 0, "attack 2"), ("special_right", 0, "special"), ("rage_right", 0, "rage")]),
    ("BOSS 2 / swarm", "boss_swarm",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("attack_a", 0, "attack a"), ("attack_b", 0, "attack b"), ("special", 0, "special"), ("rage", 0, "rage")],
     "boss_swarm",
     [("idle_right", 0, "idle"), ("walk_right", 1, "walk"), ("attack1_right", 0, "attack 1"), ("attack2_right", 0, "attack 2"), ("special_right", 0, "special"), ("rage_right", 0, "rage")]),
    ("BOSS 3 / guillotine", "boss_guillotine",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("attack_a", 0, "attack a"), ("attack_b", 0, "attack b"), ("special", 0, "special"), ("rage", 0, "rage")],
     "boss_guillotine",
     [("idle_right", 0, "idle"), ("walk_right", 1, "walk"), ("attack1_right", 0, "attack 1"), ("attack2_right", 0, "attack 2"), ("special_right", 0, "special"), ("rage_right", 0, "rage")]),
    ("BOSS 4 / bastion / bulwark", "boss_bastion",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("attack_a", 0, "attack a"), ("attack_b", 0, "attack b"), ("special", 0, "special"), ("rage", 0, "rage")],
     "boss_bulwark",
     [("idle_right", 0, "idle"), ("walk_right", 1, "walk"), ("attack1_right", 0, "attack 1"), ("attack2_right", 0, "attack 2"), ("special_right", 0, "special"), ("rage_right", 0, "rage")]),
    ("BOSS 5 / final", "boss_final",
     [("idle", 0, "idle"), ("walk", 1, "walk"), ("attack_a", 0, "attack a"), ("attack_b", 0, "attack b"), ("special", 0, "special"), ("rage", 0, "rage")],
     "boss_final",
     [("idle_right", 0, "idle"), ("walk_right", 1, "walk"), ("attack1_right", 0, "attack 1"), ("attack2_right", 0, "attack 2"), ("special_right", 0, "special"), ("rage_right", 0, "rage")]),
]


def load_module(name, folder):
    path = os.path.join(ROOT, folder, "ai_sprites.py")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(ROOT, folder))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(os.path.join(ROOT, folder))
    return mod


def frames_v1(mod, role):
    # v1: один общий seed модуля (S.SEED), как у её собственного make_contact_sheet
    return mod.GENERATORS[role](mod.SEED)


def frames_v2(mod, role, row_index):
    # v2: seed строки 731 + i, как у её собственного make_contact_sheet
    return mod.GENERATORS[role](seed=731 + row_index)


def audit(surf):
    """-> (size, чистый чёрный пиксель, есть ли арт в 2 px от края)."""
    w, h = surf.get_size()
    raw = np.frombuffer(pygame.image.tobytes(surf, "RGBA"), dtype=np.uint8).reshape(h, w, 4)
    a = raw[..., 3]
    black = int(((raw[..., :3].sum(axis=2) == 0) & (a > 0)).sum())
    edge = bool(a[:2].any() or a[-2:].any() or a[:, :2].any() or a[:, -2:].any())
    return (w, h), black, edge


def main():
    pygame.font.init()
    f_title = pygame.font.Font(None, 30)
    f_head = pygame.font.Font(None, 22)
    f_row = pygame.font.Font(None, 20)
    f_cap = pygame.font.Font(None, 15)

    v1 = load_module("ai_v1", "ai_art")
    v2 = load_module("ai_v2", "ai_art2")

    block_w = SLOTS * CELL
    width = PAD + LABEL_W + block_w + GAP_BLOCK + block_w + PAD
    row_h = {}
    rows = []
    for i, (title, r1, s1, r2, s2) in enumerate(PAIRS):
        boss = r1.startswith("boss_")
        fr1 = frames_v1(v1, r1)
        fr2 = frames_v2(v2, r2, i)
        rows.append((i, title, boss, r1, s1, fr1, r2, s2, fr2))
        row_h[i] = (128 if boss else 104) + 42

    height = PAD + 70 + sum(row_h.values()) + PAD
    sheet = pygame.Surface((width, height))
    sheet.fill(BG)

    sheet.blit(f_title.render("ai_art (v1)  vs  ai_art2 (v2)  —  один лист, фон #141018", False, PAPER), (PAD, PAD))
    sheet.blit(f_cap.render("обычные враги x2, боссы x1; слева v1 (seed 1337), справа v2 (seed 731+i); подписи — состояния",
                            False, MUTED), (PAD, PAD + 30))
    x1 = PAD + LABEL_W
    x2 = x1 + block_w + GAP_BLOCK
    sheet.blit(f_head.render("ai_art  (v1)", False, ACCENT), (x1, PAD + 50))
    sheet.blit(f_head.render("ai_art2  (v2)", False, ACCENT), (x2, PAD + 50))

    y = PAD + 70
    audit_rows = []
    for i, title, boss, r1, s1, fr1, r2, s2, fr2 in rows:
        top = y
        pygame.draw.line(sheet, INK, (PAD, top - 4), (width - PAD, top - 4), 1)
        sheet.blit(f_row.render(title, False, PAPER), (PAD, top + 2))
        sheet.blit(f_cap.render(f"v1 {r1}", False, MUTED), (PAD, top + 20))
        sheet.blit(f_cap.render(f"v2 {r2}", False, MUTED), (PAD, top + 33))
        for side, (base_x, states, frames, role) in enumerate(((x1, s1, fr1, r1), (x2, s2, fr2, r2))):
            ver = "v1" if side == 0 else "v2"
            for slot, (state, idx, cap) in enumerate(states[:SLOTS]):
                if state not in frames:
                    cap_img = f_cap.render(f"нет: {state}", False, WARN)
                    sheet.blit(cap_img, (base_x + slot * CELL + 4, top + 40))
                    continue
                seq = frames[state]
                surf = seq[idx % len(seq)]
                size, black, edge = audit(surf)
                audit_rows.append((i, title, ver, role, state, size, black, edge, len(seq)))
                scale = 1 if boss else ORD_SCALE
                if scale != 1:
                    surf = pygame.transform.scale(surf, (surf.get_width() * scale, surf.get_height() * scale))
                cx = base_x + slot * CELL + (CELL - surf.get_width()) // 2
                sheet.blit(surf, (cx, top + 8))
                cap_img = f_cap.render(f"{cap} [{len(seq)}]", False, MUTED)
                sheet.blit(cap_img, (base_x + slot * CELL + (CELL - cap_img.get_width()) // 2, top + row_h[i] - 22))
        y += row_h[i]

    pygame.image.save(sheet, OUT)
    print("saved", os.path.relpath(OUT, ROOT), sheet.get_size())

    # автопроверки (только отчёт, не блокирует лист)
    print("\n=== автопроверки (кадр, на листе показан первый указанный индекс)")
    print("role        version  state            size      black  edge2px  frames")
    for i, title, ver, role, state, size, black, edge, n in audit_rows:
        flag = ""
        if black:
            flag += " BLACK"
        if edge:
            flag += " EDGE"
        print(f"{role:<22} {ver:<4} {state:<16} {size[0]}x{size[1]:<6} {black:>5}  {str(edge):<7} {n}{flag}")


if __name__ == "__main__":
    main()
