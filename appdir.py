"""
Папка данных игры: сохранения (progress.json, best_score.txt, leaderboard.txt) и кеш ассетов.

В сборке PyInstaller (sys.frozen) данные пишутся рядом с exe. Папка распаковки (sys._MEIPASS /
_internal) временная и для записи не предназначена, а текущая папка при запуске ярлыком
может быть любой. Из исходников данные остаются в текущей папке, как описано в README.
"""

import os
import sys


def _resolve_data_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return ""  # пустая строка: относительные пути, то есть текущая папка


DATA_DIR = _resolve_data_dir()


def data_path(name: str) -> str:
    """Путь к файлу данных игры. Из исходников совпадает с прежним относительным именем."""
    return os.path.join(DATA_DIR, name) if DATA_DIR else name
