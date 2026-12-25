# Чистка рабочего дерева (подготовка большой волны)

## 1. leaderboard.txt — решение автора: НЕ отслеживать
- Файл данных времени выполнения, пишется `leaderboard.py` (`LEADERBOARD_FILE = data_path("leaderboard.txt")`).
- Уже в `.gitignore` (строка 11). В индекс не добавлен.
- Восстановлен на диске из `d0568c9:leaderboard.txt` (blob `61439655…`, байт в байт). Оставлен на диске.

## 2. Untracked-остатки — сверка с 803dce5
- `RECOVERY.md`, `ai_art2/`, `ui2/` отслеживаются в HEAD (наши коммиты `3817593`, `b13439b`), не untracked.
- Семь файлов untracked: ни один не есть в `803dce5`; из списка отката df8ccbb ничего не осталось.
  Решение автора: это материалы проекта — коммитятся отдельным коммитом (см. реестр, пункт «Чистка»):
  - reports/concept/ashen_arena/CONCEPT.md
  - reports/step30.3/decor_archive/README.md, decor.py, decorated_menu_compare.png, decorated_menu_compare.py, decorated_menu_stats.txt
  - reports/step30.3/stage0/boss_phase_table.md (пригодится в W4.3)

## 3. Аномалия истории — принятое объяснение (от автора)
- `d0568c9` — боковая тупиковая ветвь, ответвлённая от нашей истории после `069751f`
  (на ней были df8ccbb и откат). НЕ база рабочей ветки.
- Рабочая ветка: `origin/arena/c1ed9b14-crimson-arena`. История не переписывается.
- Причина, по которой `git log -- leaderboard.txt` и цепочка first-parent показывали разное: см. этот же раздел.

## 4. Окружение и контрольный прогон
- `bash bootstrap_env.sh` → `VENV_OK /tmp/venv_arena` (pygame-ce 2.5.8, numpy 2.4.6).
- `run_all` после пересоздания: 88/88, `RUN_ALL_EXIT=0` → `reports/logs/run_all_venv_rebuild.log`.
