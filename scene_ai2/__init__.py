"""Сцена главного меню «Пепельная Арена» (AI2): детерминированный индексный рендер 960×640.

Порт reference/scene_ai2 (шаг 30.3, этап 2). Побайтно совпадает с оракулом TS:
FNV-1a эталона 1c690fb4, MD5 сырого RGBA 5b7aca846010f213f17eef922f2c3694.
Модуль не зависит от pygame: render_menu_scene() возвращает bytearray RGBA.
"""
from .scene import render_menu_scene, SCENE_W, SCENE_H  # noqa: F401

__all__ = ["render_menu_scene", "SCENE_W", "SCENE_H"]
