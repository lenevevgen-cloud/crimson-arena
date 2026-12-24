# Восстановление рабочей копии (RECOVERY)

Песочница может быть пересоздана между ходами. Тогда `/tmp` пуст, а локальный git
стоит на базе `main` (`d0568c9`) с неполной (shallow) историей. Ниже — порядок
действий механикой, без опоры на память.

## 0. Окружение

    bash bootstrap_env.sh

Создаёт `/tmp/venv_arena` (или `$ARENA_VENV`) и ставит `requirements.txt`.
Повторный запуск безопасен.

## 1. Проверка HEAD

    git rev-parse --short HEAD
    git ls-remote origin refs/heads/arena/c1ed9b14-crimson-arena

Если локальный HEAD совпадает с удалённой веткой — дальше не нужно. Если нет — шаг 2.

## 2. Загрузка истории

    git fetch --unshallow origin arena/c1ed9b14-crimson-arena || git fetch origin arena/c1ed9b14-crimson-arena
    git cat-file -t <TARGET>        # должно вывести: commit

`<TARGET>` — удалённый tip ветки (из шага 1). Если нужен конкретный коммит, он тоже задаётся явно.

## 3. Сверка рабочего дерева по blob-id (файлы не меняются)

    git ls-tree -r <TARGET> | while read mode type sha path; do
      if [ -e "$path" ]; then
        h=$(git hash-object -- "$path"); [ "$h" = "$sha" ] || echo "DIFF $path"
      else
        echo "MISSING $path"
      fi
    done

Ожидаемо: `DIFF` только у файлов, которые были изменены в текущем ходе и не закоммичены
(список перечислить в отчёте). Любой `MISSING` или неожиданный `DIFF` — стоп, сообщить.
Неотслеживаемые файлы (`??`) сверке не подлежат; не добавлять в коммит `reports/concept/`,
`reports/step30.3/decor_archive/`, `reports/step30.3/stage0/boss_phase_table.md`.

## 4. Сброс указателя и индекса (файлы не трогаются)

    md5sum <изменённые файлы> > /tmp/wt_before.md5
    git reset --mixed <TARGET>
    md5sum -c /tmp/wt_before.md5

`--mixed` двигает ветку и индекс, но не рабочее дерево. Проверка `md5sum -c` должна
пройти для всех файлов. Затем `git status --short` должен показать только ожидаемые изменения.

## 5. Логи

Логи прогонов пишутся в `reports/logs/` внутри репозитория (не в `/tmp`), например:

    PYTHONUTF8=1 python tests/run_all.py > reports/logs/run_all_<этап>.log 2>&1

## Что не делать

- Не `git reset --hard` и не `git checkout --` на файлах с правками текущего хода.
- Не удалять `.git` и корень репозитория.
- Не переключать ветку: работаем только на `arena/c1ed9b14-crimson-arena`.
