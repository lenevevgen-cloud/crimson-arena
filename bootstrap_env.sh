#!/usr/bin/env bash
# Создаёт виртуальное окружение для тестов и игры и ставит зависимости из requirements.txt одной командой.
# Идемпотентно: повторный запуск только доустанавливает пакеты. Путь к окружению — ARENA_VENV (по умолчанию /tmp/venv_arena).
# Запуск из корня репозитория:  bash bootstrap_env.sh
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="${ARENA_VENV:-/tmp/venv_arena}"
PY="${PYTHON:-/usr/bin/python3}"
if [ ! -x "$VENV/bin/python" ]; then
  "$PY" -m venv "$VENV"
fi
"$VENV/bin/pip" install -q -r "$REPO/requirements.txt"
"$VENV/bin/python" -c "import pygame, numpy; print('pygame', pygame.version.ver, 'numpy', numpy.__version__)"
echo "VENV_OK $VENV"
