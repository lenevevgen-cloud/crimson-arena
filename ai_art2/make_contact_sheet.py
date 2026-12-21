"""Render a deterministic overview of every sprite role to contact_sheet.png."""

from __future__ import annotations

import random
from pathlib import Path

import pygame

from ai_sprites import GENERATORS

BACKGROUND = (20, 16, 24)  # #141018
INK = (46, 37, 53)
MUTED = (149, 139, 155)
PAPER = (224, 216, 222)
ACCENT = (226, 168, 116)

ROWS: list[tuple[str, str, list[tuple[str, int, str]]]] = [
    ("flyer", "A / FLYER", [("flight", i, "FLIGHT") for i in range(4)] + [("dive", 0, "DIVE"), ("stunned", 0, "STUN")]),
    ("burrower", "B / BURROWER", [("underground", 0, "MARKER"), ("emerge", 1, "EMERGE"), ("attack", 0, "ATTACK"), ("vulnerable", 0, "OPEN"), ("retreat", 0, "RETREAT"), ("death", 1, "DEATH")]),
    ("shieldbearer", "C / SHIELDBEARER", [("idle", 0, "IDLE"), ("walk", 1, "WALK"), ("attack", 0, "STRIKE"), ("shield_cracked", 0, "CRACKED"), ("death", 1, "DEATH")]),
    ("amplifier", "D / AMPLIFIER", [("idle", 0, "IDLE"), ("charge", 1, "CHARGE"), ("charge", 3, "READY"), ("pulse", 1, "PULSE"), ("death", 1, "DEATH")]),
    ("collector", "E / COLLECTOR", [("idle", 0, "IDLE"), ("run", 1, "RUN"), ("steal", 1, "STEAL"), ("run_full", 2, "FULL BAG"), ("death", 1, "DEATH")]),
    ("marksman", "F / MARKSMAN", [("idle", 0, "IDLE"), ("walk", 1, "WALK"), ("aim", 1, "AIM"), ("fire", 0, "FIRE"), ("reload", 1, "RELOAD"), ("death", 1, "DEATH")]),
    ("lobber", "G / LOBBER", [("idle", 0, "IDLE"), ("walk", 1, "WALK"), ("windup", 1, "WINDUP"), ("fire", 0, "FIRE"), ("death", 1, "DEATH")]),
    ("fan_shooter", "H / FAN SHOOTER", [("idle", 0, "IDLE"), ("walk", 1, "WALK"), ("charge", 1, "CHARGE"), ("charge", 2, "READY"), ("volley", 1, "VOLLEY"), ("death", 1, "DEATH")]),
    ("rammer", "I / RAMMER", [("idle", 0, "IDLE"), ("walk", 1, "WALK"), ("crouch", 1, "TELL"), ("dash", 1, "DASH"), ("stunned", 0, "STUN"), ("death", 1, "DEATH")]),
    ("serpentine_walker", "J / SERPENTINE WALKER", [("crawl", i, "CRAWL") for i in (0, 1, 3, 5)] + [("lunge", 1, "LUNGE"), ("death", 1, "DEATH")]),
    ("boss_striker", "BOSS 1 / STRIKER", [("idle_right", 0, "IDLE"), ("walk_right", 1, "WALK"), ("attack1_right", 1, "CLEAVE"), ("attack2_right", 1, "POUND"), ("rage_right", 0, "RAGE"), ("death_right", 1, "DEATH")]),
    ("boss_swarm", "BOSS 2 / SWARM", [("idle_right", 0, "IDLE"), ("walk_right", 1, "DRIFT"), ("attack1_right", 1, "DARTS"), ("attack2_right", 1, "VOLLEY"), ("rage_right", 0, "RAGE"), ("death_right", 1, "DEATH")]),
    ("boss_guillotine", "BOSS 3 / GUILLOTINE", [("idle_right", 0, "IDLE"), ("walk_right", 1, "WALK"), ("attack1_right", 1, "CUT"), ("attack2_right", 1, "SWEEP"), ("rage_right", 0, "RAGE"), ("death_right", 1, "DEATH")]),
    ("boss_bulwark", "BOSS 4 / BULWARK", [("idle_right", 0, "IDLE"), ("walk_right", 1, "WALK"), ("attack1_right", 1, "RAM"), ("attack2_right", 1, "SHARDS"), ("rage_right", 0, "RAGE"), ("death_right", 1, "DEATH")]),
    ("boss_final", "BOSS 5 / FINAL", [("idle_right", 0, "IDLE"), ("walk_right", 1, "WALK"), ("attack1_right", 1, "SWEEP"), ("attack2_right", 1, "LANCE"), ("special_right", 1, "PHASE"), ("rage_right", 0, "RAGE")]),
]

WIDTH = 1450
HEADER_HEIGHT = 82
ROW_HEIGHT = 166
LEFT_GUTTER = 258
CELL_WIDTH = 190

EXPECTED_COUNTS: dict[str, dict[str, int]] = {
    "flyer": {"idle": 2, "flight": 4, "dive": 2, "stunned": 2, "death": 3},
    "burrower": {"underground": 2, "emerge": 3, "attack": 2, "vulnerable": 2, "retreat": 2, "death": 3},
    "shieldbearer": {"idle": 2, "walk": 4, "attack": 2, "shield_cracked": 2, "death": 3, "shield_overlay": 3},
    "amplifier": {"idle": 2, "charge": 4, "pulse": 2, "death": 3},
    "collector": {"idle": 2, "run": 4, "steal": 3, "run_full": 4, "death": 3, "bag_overlay": 2},
    "marksman": {"idle": 2, "walk": 4, "aim": 2, "fire": 2, "reload": 2, "death": 3},
    "lobber": {"idle": 2, "walk": 4, "windup": 2, "fire": 2, "death": 3},
    "fan_shooter": {"idle": 2, "walk": 4, "charge": 3, "volley": 2, "death": 3},
    "rammer": {"idle": 2, "walk": 4, "crouch": 2, "dash": 2, "stunned": 2, "death": 3},
    "serpentine_walker": {"crawl": 6, "lunge": 3, "death": 3},
    "boss_striker": {"idle_right": 2, "walk_right": 4, "attack1_right": 3, "attack2_right": 3, "special_right": 3, "rage_right": 2, "death_right": 4},
    "boss_swarm": {"idle_right": 2, "walk_right": 4, "attack1_right": 3, "attack2_right": 3, "special_right": 3, "rage_right": 2, "death_right": 4},
    "boss_guillotine": {"idle_right": 2, "walk_right": 4, "attack1_right": 3, "attack2_right": 3, "special_right": 3, "rage_right": 2, "death_right": 4},
    "boss_bulwark": {"idle_right": 2, "walk_right": 4, "attack1_right": 3, "attack2_right": 3, "special_right": 3, "rage_right": 2, "death_right": 4},
    "boss_final": {"idle_right": 2, "walk_right": 4, "attack1_right": 3, "attack2_right": 3, "special_right": 3, "rage_right": 2, "death_right": 4},
}


def _background(image: pygame.Surface) -> None:
    image.fill(BACKGROUND)
    for x in range(0, WIDTH, 48):
        pygame.draw.line(image, (30, 24, 34), (x, 0), (x, image.get_height()), 1)
    for y in range(HEADER_HEIGHT, image.get_height(), 48):
        pygame.draw.line(image, (28, 23, 33), (0, y), (WIDTH, y), 1)
    rng = random.Random(90417)
    for _ in range(950):
        x = rng.randrange(WIDTH)
        y = rng.randrange(image.get_height())
        image.set_at((x, y), (28, 23, 33))


def _label(font: pygame.font.Font, text: str, color: tuple[int, int, int]) -> pygame.Surface:
    return font.render(text, False, color)


def _validate_frames(role: str, frames: dict[str, list[pygame.Surface]]) -> None:
    for state, expected_count in EXPECTED_COUNTS[role].items():
        actual = frames.get(state)
        if actual is None or len(actual) != expected_count:
            raise ValueError(f"{role}.{state}: expected {expected_count} frames")
    for state, state_frames in frames.items():
        sizes = {frame.get_size() for frame in state_frames}
        if len(sizes) > 1:
            raise ValueError(f"{role}.{state}: frame sizes differ: {sorted(sizes)}")
    if role.startswith("boss_"):
        for state, expected_count in EXPECTED_COUNTS[role].items():
            mirror = state.removesuffix("_right") + "_left"
            if mirror not in frames or len(frames[mirror]) != expected_count:
                raise ValueError(f"{role}.{mirror}: mirrored frame count mismatch")


def build_contact_sheet() -> pygame.Surface:
    height = HEADER_HEIGHT + ROW_HEIGHT * len(ROWS) + 26
    sheet = pygame.Surface((WIDTH, height), pygame.SRCALPHA, 32)
    _background(sheet)
    title_font = pygame.font.Font(None, 30)
    role_font = pygame.font.Font(None, 21)
    state_font = pygame.font.Font(None, 15)
    meta_font = pygame.font.Font(None, 16)

    sheet.blit(_label(title_font, "PROCEDURAL FIELD ATLAS", PAPER), (28, 18))
    sheet.blit(_label(meta_font, "15 ROLES / SEEDED PRIMITIVE SPRITES / 52 PX + 128 PX", MUTED), (30, 50))
    sheet.blit(_label(meta_font, "FLOOR  #141018", ACCENT), (WIDTH - 180, 23))
    pygame.draw.line(sheet, (88, 70, 93), (24, HEADER_HEIGHT - 2), (WIDTH - 24, HEADER_HEIGHT - 2), 1)

    for row_index, (role, title, samples) in enumerate(ROWS):
        top = HEADER_HEIGHT + row_index * ROW_HEIGHT
        band = (25, 20, 30) if row_index % 2 == 0 else (23, 19, 28)
        pygame.draw.rect(sheet, band, (16, top + 2, WIDTH - 32, ROW_HEIGHT - 3))
        pygame.draw.line(sheet, (49, 40, 55), (24, top + ROW_HEIGHT - 1), (WIDTH - 24, top + ROW_HEIGHT - 1), 1)
        sheet.blit(_label(role_font, title, PAPER), (30, top + 23))
        size_note = "128 x 128" if role.startswith("boss_") else "52 x 52"
        sheet.blit(_label(meta_font, size_note, MUTED), (31, top + 49))

        frames = GENERATORS[role](seed=731 + row_index)
        _validate_frames(role, frames)
        for column, (state, frame_index, caption) in enumerate(samples):
            frame = frames[state][frame_index % len(frames[state])]
            thumb_size = 128 if role.startswith("boss_") else 104
            # pygame.transform.scale is nearest-neighbor; sprite pixels stay crisp.
            thumb = pygame.transform.scale(frame, (thumb_size, thumb_size))
            cell_x = LEFT_GUTTER + column * CELL_WIDTH
            cell_y = top + (11 if thumb_size == 128 else 22)
            x = cell_x + (CELL_WIDTH - thumb_size) // 2
            sheet.blit(thumb, (x, cell_y))
            caption_img = _label(state_font, caption, MUTED)
            caption_x = cell_x + (CELL_WIDTH - caption_img.get_width()) // 2
            sheet.blit(caption_img, (caption_x, top + ROW_HEIGHT - 20))

    return sheet


def main() -> None:
    pygame.font.init()
    sheet = build_contact_sheet()
    output = Path(__file__).with_name("contact_sheet.png")
    pygame.image.save(sheet, str(output))
    print(f"Saved {output}")
    pygame.quit()


if __name__ == "__main__":
    main()