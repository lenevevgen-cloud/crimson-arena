# Ход 39, фаза 1 — большой мир (L1 и L6 при 2560×1440)

Решения автора: L1 и L6 → 2560×1440 (3× и 1.5× отклонены); L2–L10 не трогать; фон — вариант D (процедурный пол как на L2–L10, `_bake_level_floor`); монстры гонятся всегда, радиус активации не вводится; `arena.png` 1280×720 фоном не используется. Фаза 2 (ИИ-фоны 2560×1440, живописный пол) не начата.

## 1. Что сделано по пунктам задачи

| п. | Пункт | Результат |
|---|---|---|
| 1 | Параметризация `arena_import` по холсту | Холст = размер `mask.png`; допустимы 1280×720 и 2560×1440 (`ALLOWED_CANVASES`); `arena.png` необязателен; `scene_counts(width)`; `walkable_bytes(path, w, h)`. |
| 1а | `MAX_MASK_RECTS` — замер и пересмотр | Замер на 2560×1440: кладбище **5** прямоугольников, лаборатория **4**, сцены лаборатории (60 сидов) — **4** у всех. Старый порог 1500 был в ~300 раз выше максимума и ничего не ловил. Новый порог **64** (запас ×13). Тест `test_fractured_mask_guard`: шахматка 2560×1440 даёт ошибку импорта, готовые маски проходят. |
| 2 | `LevelDef` L1 и L6 → 2560×1440 | `levels.py`. L2–L10 без изменений. |
| 3 | `spawn_box` → окно камеры | Коробка интерьера (L1) ∩ окно камеры ±30 px, как в `_pick_edge_spawn`; пустое пересечение → вся коробка интерьера. Спавн по всему интерьеру убран. |
| 4 | `Ambient` масштабируется по площади | `juice.ambient_count(w, h)` от `AMBIENT_REF_AREA = 1280·720`, фиксированные 24 убраны. |
| 5 | `random_scene` под 2560×1440, `LAB_SCENE_FALLBACK_SEED` | Каталог слотов пересобран под холст (`scene_counts`, отступы от `arena_w`). Сид 35 проверен на 2560×1440: проходит проверку и тест. Пересчёт не понадобился. |
| 6 | Бюджет загрузки L6 ≤ 2.5 с | `test_lab_load_budget` 3/3: 1.79 с и 1.49 с (сид 2 провален первой попыткой, затем откат на сид 35). Лимит 2 попытки + сид 35 не менялся. |
| 7 | Босс и достижимость сканов L1 | `tests/test_grave_scan.py` (новый): L1 без босса; скан 40 стартов: 36293/36293 клеток достижимы из каждого старта; спавн-коробка в компоненте старта. `test_boss_unstick` OK. |
| 8 | Эталон боя и тесты пакета | См. раздел 3. Эталон пересобран отдельным коммитом; тесты пакета переведены на 2560×1440. |
| — | Фон L1 и L6 | Пакет без фона получает процедурный пол (вариант D). Поле `fields.py` накладывается только при полном покрытии арены (`fields.covers_arena`). На L6 поле `lab_02` 2048 px не покрывает 2560, поэтому не накладывается (шов устранён отказом, а не расширением поля). |
| — | Стены | `main.paint_mask_walls`: белое в маске = стена. Тест `tests/test_big_world_walls.py`: упор в каждую из 4 стен L6 и камера L1/L6 через настоящие методы игры. |

## 2. Маска кладбища — черновик

Маска кладбища ×2 nearest от черновой маски ai3__V2 1280×720 (`build_packs.py`). Помечено: маска черновая, автор подтверждает или переделывает. Прежний `arena.png` 1280×720 перенесён в `field_art/arena_grave_ai3/archive/arena_1280.png` и фоном не используется. Лаборатория: `placements.json` ×2 nearest, маска 4 полосы по 144 px.

## 3. Эталон боя (`tests/golden/damage_baseline.json`)

Харнесс больше не закрепляет старую геометрию L1 (убрана подмена `LEVELS[0]`). Пересборка детерминирована: два независимых прогона дали идентичные файлы. Изменились **7 из 54** пунктов; все они зависят от геометрии (бой на L1 и TTK L6 по расписанию сложности). Остальные 47 совпадают байт в байт — побочных эффектов нет.

Файл эталона зафиксирован отдельным коммитом. `test_damage_regression`: 54 сценария совпадают с новым эталоном.

Полная таблица по каждому пункту эталона:

| пункт эталона | изменён | старое (L1 1280×720) | новое (L1 2560×1440) |
|---|---|---|---|
| `acid_puddle` | **да** | {"trace": [[170.0, 27.0], [170.0, 27.0], [170.0, 27.0], [170.0, 22.0], [170.0, 17.0]]} | {"trace": [[170.0, 27.0], [170.0, 22.0], [170.0, 7.0], [170.0, 0.0], [170.0, 0.0]]} |
| `berserker` | нет | {"kills": 10, "player_hp_trace": [60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0]} | {"kills": 10, "player_hp_trace": [60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0]} |
| `blood_harvest` | нет | {"kills": 10, "player_hp_trace": [68.0, 76.0, 84.0, 92.0, 100.0, 108.0, 116.0, 124.0, 132.0, 140.0]} | {"kills": 10, "player_hp_trace": [68.0, 76.0, 84.0, 92.0, 100.0, 108.0, 116.0, 124.0, 132.0, 140.0]} |
| `bomber_blast` | нет | {"dead": true, "player_hp_lost": 14.0} | {"dead": true, "player_hp_lost": 14.0} |
| `chain_lightning` | нет | {"hp": [24.0, 39.6, 39.6, 48.0]} | {"hp": [24.0, 39.6, 39.6, 48.0]} |
| `contact.bomber` | нет | {"monster_hp": 38.0, "player_hp_lost": 54.0} | {"monster_hp": 38.0, "player_hp_lost": 54.0} |
| `contact.buffer` | нет | {"monster_hp": 34.0, "player_hp_lost": 80.0} | {"monster_hp": 34.0, "player_hp_lost": 80.0} |
| `contact.shield` | нет | {"monster_hp": 90.0, "player_hp_lost": 208.0} | {"monster_hp": 90.0, "player_hp_lost": 208.0} |
| `contact.spitter` | нет | {"monster_hp": 42.0, "player_hp_lost": 120.0} | {"monster_hp": 42.0, "player_hp_lost": 120.0} |
| `contact.sprinter` | нет | {"monster_hp": 26.0, "player_hp_lost": 128.0} | {"monster_hp": 26.0, "player_hp_lost": 128.0} |
| `contact.tank` | нет | {"monster_hp": 185.0, "player_hp_lost": 256.0} | {"monster_hp": 185.0, "player_hp_lost": 256.0} |
| `contact.toxic` | нет | {"monster_hp": 46.0, "player_hp_lost": 112.0} | {"monster_hp": 46.0, "player_hp_lost": 112.0} |
| `contact.zombie` | нет | {"monster_hp": 48.0, "player_hp_lost": 160.0} | {"monster_hp": 48.0, "player_hp_lost": 160.0} |
| `drone` | нет | {"dead": [true, true, true], "hp": [0.0, 0.0, 0.0]} | {"dead": [true, true, true], "hp": [0.0, 0.0, 0.0]} |
| `enemy_bullets.spitter` | нет | {"player_hp_lost": 140.0} | {"player_hp_lost": 140.0} |
| `enemy_bullets.toxic` | **да** | {"player_hp_lost": 156.0} | {"player_hp_lost": 160.0} |
| `explosion` | нет | {"dead": [true, true, true, true], "hp": [0.0, 0.0, 0.0, 0.0]} | {"dead": [true, true, true, true], "hp": [0.0, 0.0, 0.0, 0.0]} |
| `orbital` | нет | {"dead": [true, true, true], "hp": [0.0, 0.0, 0.0]} | {"dead": [true, true, true], "hp": [0.0, 0.0, 0.0]} |
| `ttk.bomber` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 4, "ttk_frames": 23} | {"dead": true, "player_hp_lost": 0.0, "shots": 4, "ttk_frames": 23} |
| `ttk.boss1` | нет | {"dead": true, "player_hp_lost": 488.0, "shots": 71, "ttk_frames": 421} | {"dead": true, "player_hp_lost": 488.0, "shots": 71, "ttk_frames": 421} |
| `ttk.boss10` | нет | {"dead": true, "player_hp_lost": 1164.0, "shots": 113, "ttk_frames": 678} | {"dead": true, "player_hp_lost": 1164.0, "shots": 113, "ttk_frames": 678} |
| `ttk.boss6` | нет | {"dead": true, "player_hp_lost": 552.0, "shots": 71, "ttk_frames": 421} | {"dead": true, "player_hp_lost": 552.0, "shots": 71, "ttk_frames": 421} |
| `ttk.boss7` | нет | {"dead": true, "player_hp_lost": 620.0, "shots": 80, "ttk_frames": 475} | {"dead": true, "player_hp_lost": 620.0, "shots": 80, "ttk_frames": 475} |
| `ttk.boss8` | нет | {"dead": true, "player_hp_lost": 816.0, "shots": 84, "ttk_frames": 499} | {"dead": true, "player_hp_lost": 816.0, "shots": 84, "ttk_frames": 499} |
| `ttk.boss9` | **да** | {"dead": true, "player_hp_lost": 796.0, "shots": 97, "ttk_frames": 577} | {"dead": true, "player_hp_lost": 796.0, "shots": 96, "ttk_frames": 571} |
| `ttk.buffer` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 27} | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 27} |
| `ttk.d0.boss10` | нет | {"dead": true, "max_hp": 6210.0, "player_hp_lost": 9524.64, "shots": 259, "ttk_frames": 1549} | {"dead": true, "max_hp": 6210.0, "player_hp_lost": 9524.64, "shots": 259, "ttk_frames": 1549} |
| `ttk.d0.boss6` | **да** | {"dead": true, "max_hp": 2856.0, "player_hp_lost": 2703.599999, "shots": 128, "ttk_frames": 763} | {"dead": true, "max_hp": 2856.0, "player_hp_lost": 2795.999999, "shots": 119, "ttk_frames": 709} |
| `ttk.d0.boss7` | нет | {"dead": true, "max_hp": 3420.0, "player_hp_lost": 3927.040002, "shots": 143, "ttk_frames": 853} | {"dead": true, "max_hp": 3420.0, "player_hp_lost": 3927.040002, "shots": 143, "ttk_frames": 853} |
| `ttk.d0.boss8` | нет | {"dead": true, "max_hp": 3900.0, "player_hp_lost": 4965.44, "shots": 163, "ttk_frames": 973} | {"dead": true, "max_hp": 3900.0, "player_hp_lost": 4965.44, "shots": 163, "ttk_frames": 973} |
| `ttk.d0.boss9` | нет | {"dead": true, "max_hp": 4830.0, "player_hp_lost": 5775.680003, "shots": 202, "ttk_frames": 1207} | {"dead": true, "max_hp": 4830.0, "player_hp_lost": 5775.680003, "shots": 202, "ttk_frames": 1207} |
| `ttk.d1.boss10` | нет | {"dead": true, "max_hp": 10060.2, "player_hp_lost": 15991.520001, "shots": 420, "ttk_frames": 2519} | {"dead": true, "max_hp": 10060.2, "player_hp_lost": 15991.520001, "shots": 420, "ttk_frames": 2519} |
| `ttk.d1.boss4` | нет | {"dead": true, "max_hp": 3258.9, "player_hp_lost": 2726.479999, "shots": 136, "ttk_frames": 811} | {"dead": true, "max_hp": 3258.9, "player_hp_lost": 2726.479999, "shots": 136, "ttk_frames": 811} |
| `ttk.d1.boss5` | нет | {"dead": true, "max_hp": 3975.75, "player_hp_lost": 3911.840001, "shots": 166, "ttk_frames": 991} | {"dead": true, "max_hp": 3975.75, "player_hp_lost": 3911.840001, "shots": 166, "ttk_frames": 991} |
| `ttk.d1.boss6` | **да** | {"dead": true, "max_hp": 4536.0, "player_hp_lost": 4784.399999, "shots": 197, "ttk_frames": 1177} | {"dead": true, "max_hp": 4536.0, "player_hp_lost": 5037.599999, "shots": 190, "ttk_frames": 1135} |
| `ttk.d1.boss7` | нет | {"dead": true, "max_hp": 5589.0, "player_hp_lost": 6118.720003, "shots": 233, "ttk_frames": 1393} | {"dead": true, "max_hp": 5589.0, "player_hp_lost": 6118.720003, "shots": 233, "ttk_frames": 1393} |
| `ttk.d1.boss8` | нет | {"dead": true, "max_hp": 7107.75, "player_hp_lost": 9651.359999, "shots": 297, "ttk_frames": 1777} | {"dead": true, "max_hp": 7107.75, "player_hp_lost": 9651.359999, "shots": 297, "ttk_frames": 1777} |
| `ttk.d1.boss9` | нет | {"dead": true, "max_hp": 7824.6, "player_hp_lost": 10405.280005, "shots": 327, "ttk_frames": 1957} | {"dead": true, "max_hp": 7824.6, "player_hp_lost": 10405.280005, "shots": 327, "ttk_frames": 1957} |
| `ttk.d2.boss10` | нет | {"dead": true, "max_hp": 14531.4, "player_hp_lost": 23687.600001, "shots": 607, "ttk_frames": 3641} | {"dead": true, "max_hp": 14531.4, "player_hp_lost": 23687.600001, "shots": 607, "ttk_frames": 3641} |
| `ttk.d2.boss2` | нет | {"dead": true, "max_hp": 3427.2, "player_hp_lost": 2171.199998, "shots": 143, "ttk_frames": 853} | {"dead": true, "max_hp": 3427.2, "player_hp_lost": 2171.199998, "shots": 143, "ttk_frames": 853} |
| `ttk.d2.boss3` | нет | {"dead": true, "max_hp": 4275.0, "player_hp_lost": 3318.720001, "shots": 179, "ttk_frames": 1069} | {"dead": true, "max_hp": 4275.0, "player_hp_lost": 3318.720001, "shots": 179, "ttk_frames": 1069} |
| `ttk.d2.boss4` | нет | {"dead": true, "max_hp": 5112.0, "player_hp_lost": 4503.439998, "shots": 214, "ttk_frames": 1281} | {"dead": true, "max_hp": 5112.0, "player_hp_lost": 4503.439998, "shots": 214, "ttk_frames": 1281} |
| `ttk.d2.boss5` | нет | {"dead": true, "max_hp": 6417.0, "player_hp_lost": 5666.440002, "shots": 268, "ttk_frames": 1603} | {"dead": true, "max_hp": 6417.0, "player_hp_lost": 5666.440002, "shots": 268, "ttk_frames": 1603} |
| `ttk.d2.boss6` | **да** | {"dead": true, "max_hp": 8164.8, "player_hp_lost": 8976.399998, "shots": 348, "ttk_frames": 2083} | {"dead": true, "max_hp": 8164.8, "player_hp_lost": 8976.399998, "shots": 341, "ttk_frames": 2041} |
| `ttk.d2.boss7` | нет | {"dead": true, "max_hp": 8002.8, "player_hp_lost": 11048.640005, "shots": 334, "ttk_frames": 1999} | {"dead": true, "max_hp": 8002.8, "player_hp_lost": 11048.640005, "shots": 334, "ttk_frames": 1999} |
| `ttk.d2.boss8` | нет | {"dead": true, "max_hp": 9126.0, "player_hp_lost": 12523.359999, "shots": 381, "ttk_frames": 2281} | {"dead": true, "max_hp": 9126.0, "player_hp_lost": 12523.359999, "shots": 381, "ttk_frames": 2281} |
| `ttk.d2.boss9` | нет | {"dead": true, "max_hp": 11302.2, "player_hp_lost": 15412.320007, "shots": 471, "ttk_frames": 2821} | {"dead": true, "max_hp": 11302.2, "player_hp_lost": 15412.320007, "shots": 471, "ttk_frames": 2821} |
| `ttk.shield` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 15, "ttk_frames": 89} | {"dead": true, "player_hp_lost": 0.0, "shots": 15, "ttk_frames": 89} |
| `ttk.spitter` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 29} | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 29} |
| `ttk.sprinter` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 4, "ttk_frames": 22} | {"dead": true, "player_hp_lost": 0.0, "shots": 4, "ttk_frames": 22} |
| `ttk.tank` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 10, "ttk_frames": 59} | {"dead": true, "player_hp_lost": 0.0, "shots": 10, "ttk_frames": 59} |
| `ttk.toxic` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 27} | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 27} |
| `ttk.zombie` | нет | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 25} | {"dead": true, "player_hp_lost": 0.0, "shots": 5, "ttk_frames": 25} |
| `vampirism` | **да** | {"kills": 25, "player_hp_trace": [62.0, 62.0, 62.0, 62.0, 64.0, 64.0, 64.0, 66.0, 68.0, 70.0, 70.0, 72.0, 74.0, 76.0, 78.0, 78.0, 78.0, 80.0, 80.0,… | {"kills": 25, "player_hp_trace": [60.0, 60.0, 60.0, 62.0, 62.0, 62.0, 62.0, 64.0, 64.0, 64.0, 66.0, 68.0, 68.0, 70.0, 70.0, 70.0, 70.0, 70.0, 70.0,… |

## 4. Тесты

| Набор | Результат |
|---|---|
| `run_all` (114 файлов) | **114/114 зелёные** — `reports/logs/run_all_h39.log` |
| `test_arena_import` (вкл. `test_fractured_mask_guard`) | OK |
| `test_grave_pack` | 5/5; фаззинг 20 000 кадров, выходов за карту 0 |
| `test_grave_scan` (новый) | 3/3; L1 без босса; 40 стартов, 36293/36293 клеток из каждого |
| `test_lab_load_budget` | 3/3; 1.79 с и 1.49 с (лимит 2.5 с) |
| `test_lab_random_scene` | OK; тест пустого кольца переписан на детерминированный случай (сид 22 на 2560×1440 пустого кольца не даёт; ни один сид 0–59 не даёт) |
| `test_big_world_walls` (новый) | 3/3; упор героя в каждую из 4 стен L6; камера L1/L6 через `Game._update_camera` |
| `test_monster_obstacles_h34` | OK; боссы L6–L10 на 2560×1440 доходят до героя ≤ 30 с, 4 раскладки × 5 боссов × 2 спавна |
| `test_death_freeze` | OK; тест ставил камеру на старте, а не от героя. Исправлено вызовом `_update_camera()` (проверка маркера не ослаблена) |
| `test_damage_regression` | 54/54 по новому эталону |
| `test_fields`, `test_juice`, `test_boss_unstick`, `test_clear_release`, `test_evolution_effects`, `test_ai3_wiring` | OK |
| `test_arena_pack_runtime` | OK; `_fuzz_run` берёт размер мира из уровня (на 1280 при маске 2560 давал 6083 ложных выхода) |

## 5. Превью (2560×1440)

Папка `reports/step39/preview/`, рисует `reports/step39/render_big_world_preview.py`. Монстры убраны во всех кадрах.

| Уровень | Общий вид | Кадр A (герой в левом верхнем углу) | Кадр B (правый нижний угол) | Герой в движении |
|---|---|---|---|---|
| L1 кладбище | `L1_grave_overview.png` | `L1_grave_cam_A_top_left.png` | `L1_grave_cam_B_bottom_right.png` | `L1_grave_hero_moving.png` |
| L6 лаборатория | `L6_lab_overview.png` | `L6_lab_cam_A_top_left.png` | `L6_lab_cam_B_bottom_right.png` | `L6_lab_hero_moving.png` |

Общий вид: мир в масштабе ½, стены маски красным, коробка спавна L1 жёлтым, старт зелёным. Кадры: настоящий `Game.draw()`.

## 6. Открыто и что решает автор

- **Пол L6 процедурный (вариант D).** Синий пол лаборатории — тот же процедурный пол, что на L2–L10. Живописный пол и ИИ-фоны 2560×1440 — фаза 2, не в этом ходу.
- **Темп монстров.** Гонятся всегда; радиус активации не вводился. Живой темп в этом ходе не замерялся (только тест боссов ≤ 30 с). Нужна проверка автором на живом прогоне.
- **Спавн L6.** Коробки интерьера у L6 нет (`spawn_inside_mask` включён только на L1, как и в ходе 38). Монстры спавнятся по краю окна камеры вне препятствий и стен, как раньше.
- **Маска кладбища черновая** (×2 nearest от 1280×720). Подтвердить или переделать.
- **Фон L1 и L6 заменён процедурным полом.** Прежний `arena.png` 1280×720 — только в `archive/`.
