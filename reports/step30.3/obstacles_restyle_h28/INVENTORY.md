# Ход 28, задача 3 — инвентаризация процедурных препятствий (до кода)

**Остатки прошлых ходов (не в git):** `reports/logs/run_all_h27_lock_x12.log`, `reports/logs/run_all_h27_menu_v3_final.log`, `reports/logs/run_all_h27_menu_v3_rebuilt.log`, `reports/logs/run_all_h28_obstacles_hook.log`, `reports/logs/run_all_h28_telegraphs_mirror.log`, `reports/logs/run_all_h28_telegraphs_final.log`, `reports/step30.3/fields_h27/patches/`.

## 1. Что живо в игре

Тема уровня → `assets.LEVEL_THEMES` (L1–5 `ash_*`, L6 `lab`, L7 `dock`, L8 `wasteland`, L9 `crypt`, L10 `throne`). Спрайты препятствий собирает `assets._ai1_theme_set` → `obstacles_ai1.crate_surface / pillar_surface`. Рисуются в `main.py` (≈3152): `screen.blit(tiles[kind], rect − cam)` — простой blit, теней-движка для препятствий нет.

| объект | файл, функция | размер | цвета (источник) | особенности по теме |
|---|---|---|---|---|
| ящик | `obstacles_ai1._draw_crate` | 48×48 | `obstacle`, `obstacleLight` (#6b7fb0, фикс.), `obstacleShadow`, `obstacleDetail`, `INK` #1c1f2e | полосы: ash_depot, dock, wasteland; крест: остальные; throne — верхняя/левая кромка |
| колонна | `obstacles_ai1._draw_column` | 64×64 | то же + полигон-восьмиугольник | dock — вертикальные рёбра; crypt/ash_yard/ash_lair — крест; throne — двойная рамка; ash_reactor/lab — угловые точки |
| палитра | `obstacles_ai1.obstacle_palette(theme)` | — | смесь тонов ядра ИИ2 (`CORE`: darkest, steel, steelLight, orange, cyan, gold) по `THEME_FLOOR_MIX`; тон `obstacle` подбирается по `nearest_neutral_tone` | 10 тем |
| тень | запечена в спрайт | — | ящик: полоса 3 px INK снизу + `obstacleShadow`; колонна: нижняя линия INK 4 px + `obstacleShadow` | движковой тени у препятствий нет (`juice.shadow_sprite` и `assets._draw_shadow` — только для существ) |

Тест: `tests/test_ai1_obstacles.py` — размеры, аудит цветов (только ядро ИИ2 и смеси), соответствие таблице `THEME_FLOOR_MIX` из `scene_ai1/project.ts`.

## 2. Мёртвый код (не вызывается в игре; не трогаем без решения)

- `assets._obstacle_lab_crate/pillar`, `_obstacle_dock_*`, `_obstacle_wasteland_*`, `_obstacle_crypt_*`, `_obstacle_throne_*` — 0 вызовов (перекрыты `_ai1_theme_set`).
- `assets._obstacle_default_crate/pillar` — 1 вызов, только в `_generate_tiles_and_obstacles` для `DEFAULT_THEME` (фолбэк для неизвестного номера уровня; уровни 1–10 — не фолбэк).

## 3. Поле под препятствиями (контекст палитры)

С `fields.ENABLED = True` фон арены — авторское поле биома (`fields.LEVEL_FIELD`): grave (L1–2), swamp (L3–4), lab (L5–6), hogg (L7–10). Пол темы (ai1) под полем не виден. То есть препятствия стоят на поле биома, а их палитра взята из темы ai1, которая с полем не совпадает. Это главный вопрос задачи (см. §5).

## 4. Что уже известно из метрик

- Препятствия не выпадают из поля по геометрии (размеры и коллизии не меняются).
- Читаемость на светлых/тёмных полях не измерялась. Инструмент: `reports/step30.3/w12_fields_h27/check_visual.py` (контраст силуэта к полу, порог 2:1) — для спрайтов монстров; для препятствий будет отдельный замер.

## 5. Вопросы, без ответов которых код не пишется

1. **Палитра биома.** В `ui2/data/palette.json` нет палитр биомов: там UI-тона P00–P11 и смеси M01–M14 (зелёных нет). Варианты: (а) тонировка ящика/колонны по средней окраске поля своего биома, собранная только из тонов ui2; (б) оставить палитру тем ai1, но выбрать тему по полю биома; (в) автор задаёт палитру биомов таблицей.
2. **Тень.** Системы освещения для препятствий нет, тень запечена в спрайт. Варианты: (а) тонировать запечённую тень под биом; (б) добавить движковую тень, как у существ (новая механика, нужна ОК).
3. **Тест аудита цветов** (`test_ai1_obstacles`) опирается на ядро ИИ2. Смена палитры изменит тест — подтвердить, что это решение автора, а не регресс пакета ИИ1 (вариант B принят ранее).
