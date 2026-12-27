# ai_art3 — приёмка ИИ3 (эффекты в теле)

| роль | состояние | кадров | уник. walk | контраст min | тема | поле min | палитра вне ядра | итог |
|---|---|---|---|---|---|---|---|---|
| e3_zombie | idle | 2 |  | 1.53 | lab | 4 | 0 | PASS |
| e3_zombie | walk | 4 | 4 | 1.4 | lab | 3 | 0 | PASS |
| e3_zombie | attack | 3 |  | 1.52 | lab | 3 | 0 | PASS |
| e3_shield | idle | 2 |  | 1.01 | wasteland | 3 | 0 | PASS |
| e3_shield | walk | 4 | 4 | 1.01 | ash_reactor | 3 | 0 | PASS |
| e3_shield | attack | 3 |  | 1.04 | wasteland | 4 | 0 | PASS |
| e3_spitter | idle | 2 |  | 1.06 | lab | 9 | 0 | PASS |
| e3_spitter | walk | 4 | 4 | 1.1 | lab | 6 | 0 | PASS |
| e3_spitter | attack | 3 |  | 1.05 | lab | 3 | 0 | PASS |
| e3_toxic | idle | 2 |  | 1.0 | lab | 5 | 0 | PASS |
| e3_toxic | walk | 4 | 4 | 1.0 | lab | 4 | 0 | PASS |
| e3_toxic | attack | 3 |  | 1.04 | lab | 3 | 0 | PASS |
| e3_tank | idle | 2 |  | 1.05 | wasteland | 6 | 0 | PASS |
| e3_tank | walk | 4 | 4 | 1.02 | wasteland | 7 | 0 | PASS |
| e3_tank | attack | 3 |  | 1.08 | wasteland | 3 | 0 | PASS |
| e3_buffer | idle | 2 |  | 1.1 | lab | 7 | 0 | PASS |
| e3_buffer | walk | 4 | 4 | 1.08 | lab | 4 | 0 | PASS |
| e3_buffer | attack | 3 |  | 1.26 | lab | 3 | 0 | PASS |
| e3_bomber | idle | 2 |  | 1.01 | lab | 3 | 0 | PASS |
| e3_bomber | walk | 4 | 4 | 1.02 | lab | 3 | 0 | PASS |
| e3_bomber | attack | 3 |  | 1.01 | lab | 3 | 0 | PASS |
| e3_sprinter | idle | 2 |  | 1.0 | lab | 6 | 0 | PASS |
| e3_sprinter | walk | 4 | 4 | 1.03 | lab | 3 | 0 | PASS |
| e3_sprinter | attack | 3 |  | 1.03 | lab | 3 | 0 | PASS |
| e3_burrower | emerge | 2 |  | 1.19 | lab | 3 | 0 | PASS |
| e3_burrower | leap | 2 |  | 1.24 | lab | 3 | 0 | PASS |
| e3_burrower | idle | 2 |  | 1.08 | lab | 4 | 0 | PASS |
| e3_burrower | attack | 3 |  | 1.14 | wasteland | 3 | 0 | PASS |
| e3_wasp | idle | 2 |  | 2.12 | lab | 3 | 0 | PASS |
| e3_wasp | walk | 4 | 4 | 2.07 | lab | 3 | 0 | PASS |
| e3_wasp | attack | 3 |  | 1.93 | lab | 4 | 0 | PASS |
| e3_resonator | idle | 2 |  | 1.0 | lab | 3 | 0 | PASS |
| e3_resonator | walk | 4 | 4 | 1.05 | lab | 4 | 0 | PASS |
| e3_resonator | attack | 3 |  | 1.01 | lab | 3 | 0 | PASS |
| e3_serpentine | walk | 4 | 4 | 1.49 | lab | 3 | 0 | PASS |
| e3_serpentine | idle | 2 |  | 1.34 | lab | 5 | 0 | PASS |
| e3_serpentine | attack | 3 |  | 1.49 | lab | 3 | 0 | PASS |
| e3_broodmother | idle | 2 |  | 1.1 | wasteland | 16 | 0 | FAIL |
| e3_broodmother | telegraph | 2 |  | 1.07 | lab | 18 | 0 | FAIL |
| e3_broodmother | attackA | 2 |  | 1.02 | lab | 3 | 0 | FAIL |
| e3_broodmother | attackB | 2 |  | 1.01 | lab | 3 | 0 | FAIL |

## Провалы

- e3_collector: файл не передан
- e3_bonebreaker: файл не передан
- e3_broodmother: telegraph: видимая доля телеграфа (в области телеграфа +2 px) 0.19 < 0.8
- e3_demolisher: файл не передан
- e3_colossus: файл не передан
- e3_reaper: файл не передан
