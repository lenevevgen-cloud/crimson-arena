@echo off
rem Забрать из git: fetch + rebase, показ изменений

cd /d "%~dp0"

echo === 1/3 Забираю с origin ===
git pull --rebase || goto :fail

echo === 2/3 Что изменилось локально ===
git status --short

echo === 3/3 Последние коммиты ===
git log --oneline -5
exit /b 0

:fail
echo.
echo ОШИБКА - остановлено. Если конфликт при rebase - НЕ решай сам,
echo пришли вывод Алисе (git rebase --abort откатит всё обратно).
exit /b 1
