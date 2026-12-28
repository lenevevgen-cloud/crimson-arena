@echo off
rem Заливка в git: sync -> add -> commit -> push
rem Использование: push.cmd "текст коммита"

cd /d "%~dp0"

echo === 1/5 Сверка с origin (pull --rebase) ===
git pull --rebase || goto :fail

echo === 2/5 Статус изменений ===
git status --short

echo === 3/5 Добавление всех изменений ===
git add -A

echo === 4/5 Коммит ===
if "%~1"=="" (
    set /p MSG=Введите текст коммита:
) else (
    set "MSG=%~1"
)
git commit -m "%MSG%" || echo Нечего коммитить - пропускаю

echo === 5/5 Пуш ===
git push || goto :fail

echo.
echo ГОТОВО. Текущий HEAD:
git log --oneline -3
exit /b 0

:fail
echo.
echo ОШИБКА - остановлено. Смотри сообщения выше.
echo Если конфликт при rebase - НЕ решай сам, пришли вывод Алисе.
exit /b 1
