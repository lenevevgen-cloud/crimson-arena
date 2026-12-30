# -*- mode: python ; coding: utf-8 -*-

import os

import pygame  # только чтобы найти папку пакета pygame

# Запасной шрифт pygame: SysFont("arial") без Arial берёт pygame/freesansbold.ttf. PyInstaller
# его не собирает сам, без этого файла HUD упадёт на старте сборки.
PYGAME_FONT = os.path.join(os.path.dirname(os.path.abspath(pygame.__file__)), 'freesansbold.ttf')


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    # Иллюстрация фона главного меню (menu_art/): читается из _MEIPASS в сборке (assets._menu_art_path)
    datas=[(PYGAME_FONT, 'pygame'), (os.path.join(SPECPATH, 'menu_art', 'menu_bg_illustration.png'), 'menu_art'),
           # Спрайты ролей ИИ3 (ход 18e): читаются из _MEIPASS (ai3_monsters._supply_dir)
           (os.path.join(SPECPATH, 'ai3_supply'), 'ai3_supply'),
           # Полы тем (шаг 30.3, пакет ИИ1): читаются из _MEIPASS (assets._ai1_tiles_dir)
           (os.path.join(SPECPATH, 'scene_ai1', 'tiles'), os.path.join('scene_ai1', 'tiles')),
           # Лист оружия (ход 31, п.1): кропы для Кодекса и HUD (weapon_sheet.sheet_path)
           (os.path.join(SPECPATH, 'weapon_art', 'weapons_sheet.png'), 'weapon_art'),
           (os.path.join(SPECPATH, 'field_art', 'arena_lab_ai4', 'arena.png'), os.path.join('field_art', 'arena_lab_ai4')),
           (os.path.join(SPECPATH, 'field_art', 'arena_lab_ai4', 'mask.png'), os.path.join('field_art', 'arena_lab_ai4')),
           (os.path.join(SPECPATH, 'field_art', 'arena_lab_ai4', 'placements.json'), os.path.join('field_art', 'arena_lab_ai4')),
           # ход 32: спрайты набора лаборатории (sprites/*.png) — все файлы подпапки
           *[(os.path.join(SPECPATH, 'field_art', 'arena_lab_ai4', 'sprites', n), os.path.join('field_art', 'arena_lab_ai4', 'sprites'))
             for n in sorted(os.listdir(os.path.join(SPECPATH, 'field_art', 'arena_lab_ai4', 'sprites')))]],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='CrimsonArena',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
