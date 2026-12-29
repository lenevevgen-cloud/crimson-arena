"""Ход 30, задача 4: анимация ходьбы героя в бою подключена (N1, зам. 13).

Проверяем сам генератор игры (assets._generate_player_class_sprites), а не файлы листов:
- у каждого класса ИИ3 в бою 4 различных кадра ходьбы (направление вправо);
- влево — зеркало вправо; вверх и вниз — боковой кадр;
- покой и выстрел (кадры 4..7) — исходное тело, без поломки слотов pick_frame;
- при ходьбе Player.current_frame выбирает кадры по фазе (anim % 4), а не один и тот же.
Запуск: python tests/test_hero_walk.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.chdir(tempfile.mkdtemp(prefix="hero_walk_"))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((1280, 720))
import assets  # noqa: E402
import player as P  # noqa: E402

CLASSES = ["rifleman", "saboteur", "drummer", "berserker"]


def _key(surf: pygame.Surface) -> bytes:
    return pygame.image.tobytes(surf, "RGBA")


def check_walk_frames_unique() -> None:
    res = assets._generate_player_class_sprites({})
    for cid in CLASSES:
        right = res[cid]["right"]
        assert len(right) == 8, (cid, len(right))
        walk = [_key(f) for f in right[:4]]
        assert len(set(walk)) == 4, f"{cid}: кадров ходьбы {len(set(walk))} из 4 — анимация не подключена"
        rest = [_key(f) for f in right[4:]]
        assert rest[0] == rest[1] == rest[2] == rest[3], f"{cid}: кадры покоя/выстрела сменили исходное тело"
        print(f"  {cid}: 4 уникальных кадра ходьбы")


def check_direction_mirrors() -> None:
    res = assets._generate_player_class_sprites({})
    for cid in CLASSES:
        right, left = res[cid]["right"], res[cid]["left"]
        for i in range(4):
            mirrored = pygame.transform.flip(right[i], True, False)
            assert _key(left[i]) == _key(mirrored), f"{cid}: влево — не зеркало вправо, кадр {i}"
        assert _key(res[cid]["up"][0]) == _key(right[0]), f"{cid}: вверх — не боковой кадр"
        assert _key(res[cid]["down"][0]) == _key(right[0]), f"{cid}: вниз — не боковой кадр"
    print("  направления: влево — зеркало, вверх/вниз — боковой кадр")


def check_player_picks_walk_phase() -> None:
    """Игрок в движении: Player.current_frame меняет кадр по фазе anim_timer (не один кадр на все позиции)."""
    res = assets._generate_player_class_sprites({})
    p = P.Player(0.0, 0.0) if hasattr(P, "Player") else None
    if p is None:
        raise RuntimeError("класс Player не найден в player.py")
    p.char_class = "rifleman"
    p.facing = "right"
    p.moving = True
    p.muzzle_timer = 0.0
    p.recoil = 0.0
    frames = res["rifleman"]
    seen = set()
    for step in range(4):
        p.anim_timer = float(step)
        seen.add(_key(p.current_frame(frames)))
    assert len(seen) == 4, f"при ходьбе выбрано кадров: {len(seen)} из 4"
    print("  Player.current_frame при ходьбе: 4 разных кадра по фазе")


def main() -> int:
    check_walk_frames_unique()
    check_direction_mirrors()
    check_player_picks_walk_phase()
    print("OK: test_hero_walk")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
