# Аномалия коммита df8ccbb — фиксация (без оценки происхождения)

Происхождение файлов решает автор. Здесь только метаданные и состав. Файлы не удалялись и не перезаписывались в исходном коммите; откат — отдельным revert-коммитом (см. «Разрешение»).

## Метаданные коммита

| поле | значение |
|---|---|
| commit | df8ccbb1b40c8dd747cbbb701c3cf5b63f29c882 |
| author | lenevevgen-cloud <lenevevgen@gmail.com> |
| author date | 2026-12-24T13:20:52+03:00 |
| committer | GitHub <noreply@github.com> |
| commit date | 2026-12-24T13:20:52+03:00 |
| сообщение | Add files via upload |
| parent | e5807b3a943bda8651991af74e5c9f61322eee70 |
| ветка | arena/c1ed9b14-crimson-arena (origin); в истории после e5807b3 |
| статистика | 13 файлов, +2971 / −878 |

## Файлы (статус относительно parent)

| файл | статус | blob | размер, B | sha256 (начало) |
|---|---|---|---|---|
| scene_ai1/PixelPlate.tsx | A | b3cb915a892aa60c48e9120aafa53759d9bc7a63 | 4838 | a58f9f33df5f6dad… |
| scene_ai1/Reveal.tsx | A | be02fde8c2fce6d3e97c74fa6b6c6ae134b3e74a | 899 | 0506d169ef502ef2… |
| scene_ai1/ScenePlate.tsx | A | 96cdd69b594c778e09b4aeb623ebbae782ade338 | 5361 | 8c3b854c6bb73a11… |
| scene_ai1/SheetPlate.tsx | A | 22a6de8696ae82486b492cff0c3798398df52498 | 3234 | f8aa543fd9239d1f… |
| scene_ai1/ThemeSection.tsx | A | 59c2d8b0770a7bbdec9ed05351ff5d5b33b1269b | 5577 | cb866a5abd85f3a3… |
| scene_ai1/decor.ts | A | 68d100fb8ba388f0065e3424774d621e88bc0af7 | 36415 | cc84e754cbbb117a… |
| scene_ai1/doc.ts | A | d97d4f5c61673357cee7f5372894af6b3e22e77c | 16068 | 53206a81c5e996b1… |
| scene_ai1/engine.ts | M | d550212bb887f6ede4f9a78925e3d4d52e631cf3 | 8748 | c5ec70858ca3f1d2… |
| scene_ai1/palette.ts | A | e69df7ea188743add1e110a892be4098532f89af | 4491 | 1cd65d5dc8c1f829… |
| scene_ai1/scene.ts | A | b58d3ae519d61051dc73178b0f631ca9e2a62f9b | 4560 | 3fd53eab44bec072… |
| scene_ai1/sheet.ts | A | 5e94bed4bd886daf195dd37352c7a1b81ddf6330 | 2812 | 41e4e623955d85c4… |
| scene_ai1/themes.ts | A | 598d13a93fb00cf8d47873a8c58e73e7b9052620 | 23819 | 0a6e7f826431e79d… |
| scene_ai1/tiles.ts | A | 0e918f5330c2c9f2de38044a34b603da30f1f6bd | 5675 | d83a8efcd3ae244a… |

## Версия engine.ts до df8ccbb

- Версия до коммита: blob e670a2665c3e0ead9cb81416c78ec34630ebf843, 57 113 B, коммит e5807b3.
- Версия из df8ccbb: blob d550212bb887f6ede4f9a78925e3d4d52e631cf3, 8 748 B.
- Порт препятствий (`obstacles_ai1.py`, `reports/step30.3/obstacles/`) сделан с версии до df8ccbb (в истории git).

## Состояние репозитория

- В рабочем дереве и в ветке файлы df8ccbb присутствуют и не изменены этой работой.
- PNG в `scene_ai1/scenes/` и `scene_ai1/tiles/` этим коммитом не менялись.

## Разрешение

- Автор подтвердил: случайная загрузка автора, файлы от ИИ2 не предназначались этому репозиторию.
- Проверено до отката: ни `obstacles_ai1.py`, ни `assets.py`, ни `CrimsonArena.spec`, ни тесты (`tests/test_ai1_obstacles.py`, `tests/test_ai1_floors.py`) не ссылаются на 12 добавленных файлов df8ccbb и не читают их. Упоминания `engine.ts` в `obstacles_ai1.py` — только в комментариях и докстрингах. Тесты читают `scene_ai1/project.ts`, `scene_ai1/tiles/` и PNG, которые df8ccbb не менял.
- Откат: `git revert df8ccbb` → коммит `11891fb3600f95c3188cd937dd0081b0a286f78d` (обычный коммит, без force, поверх истории). Вернул `scene_ai1/engine.ts` к версии до df8ccbb (blob e670a2665c3e0ead9cb81416c78ec34630ebf843) и удалил 12 добавленных файлов.
- Исходное состояние доступно в истории git (sha df8ccbb). Коммиты 8d913c9 и b3705f9 не менялись.
