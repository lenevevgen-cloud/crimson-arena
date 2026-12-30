@echo off
rem Заливка в git: add -> commit -> pull --rebase -> push
rem Использование: push.cmd "текст коммита"

cd /d "%~dp0"
chcp 65001 > nul

echo === 1/5 Статус изменений ===
git status --short

echo === 2/5 Добавление всех изменений ===
git add -A

echo === 3/5 Коммит ===
if "%~1"=="" (
    set /p MSG=Введите текст коммита:
) else (
    set "MSG=%~1"
)
git commit -m "%MSG%" || echo Нечего коммитить - продолжаю без коммита

echo === 4/5 Забираю с origin (pull --rebase) ===
git pull --rebase || goto :fail

echo === 5/5 Пуш ===
git push || goto :fail

echo.
echo ГОТОВО. Текущий HEAD:
git log --oneline -3
exit /b 0

:fail
echo.
echo ОШИБКА - остановлено. Если конфликт при rebase - НЕ решай сам,
echo пришли вывод Алисе (git rebase --abort откатит всё обратно).
exit /b 1
