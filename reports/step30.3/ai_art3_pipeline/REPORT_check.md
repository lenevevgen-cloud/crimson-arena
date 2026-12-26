# ai_art3 — самопроверка пайплайна на ai_art2

| роль | состояние | кадров | уник. walk | контраст min | тема | поле min | палитра вне ядра | итог |
|---|---|---|---|---|---|---|---|---|
| flyer | idle | 2 |  | 2.35 | lab | 3 | 5 | FAIL |
| flyer | flight | 4 | 4 | 2.32 | lab | 3 | 5 | FAIL |
| flyer | dive | 2 |  | 2.29 | lab | 2 | 5 | FAIL |
| flyer | stunned | 2 |  | 2.32 | lab | 3 | 5 | FAIL |
| flyer | death | 3 |  | 2.31 | lab | 3 | 4 | FAIL |
| burrower | emerge | 3 |  | 2.03 | lab | 3 | 5 | FAIL |
| burrower | attack | 2 |  | 2.28 | lab | 3 | 5 | FAIL |
| burrower | vulnerable | 2 |  | 1.51 | lab | 7 | 4 | FAIL |
| burrower | retreat | 2 |  | 2.0 | lab | 2 | 5 | FAIL |
| burrower | death | 3 |  | 2.02 | lab | 7 | 4 | FAIL |
| shield | idle | 2 |  | 1.96 | lab | 2 | 5 | FAIL |
| shield | walk | 4 | 4 | 1.94 | lab | 2 | 5 | FAIL |
| shield | attack | 2 |  | 2.04 | lab | 2 | 5 | FAIL |
| shield | shield_cracked | 2 |  | 2.01 | lab | 2 | 5 | FAIL |
| shield | death | 3 |  | 1.74 | lab | 2 | 3 | FAIL |
| amplifier | idle | 2 |  | 2.84 | lab | 4 | 5 | FAIL |
| amplifier | charge | 4 | 4 | 2.68 | lab | 4 | 5 | FAIL |
| amplifier | pulse | 2 |  | 2.81 | lab | 4 | 5 | FAIL |
| amplifier | death | 3 |  | 2.52 | lab | 4 | 4 | FAIL |
| collector | idle | 2 |  | 2.49 | lab | 3 | 5 | FAIL |
| collector | run | 4 | 4 | 2.49 | lab | 3 | 5 | FAIL |
| collector | steal | 3 |  | 2.55 | lab | 3 | 5 | FAIL |
| collector | run_full | 4 |  | 2.61 | lab | 3 | 5 | FAIL |
| collector | death | 3 |  | 2.55 | lab | 4 | 4 | FAIL |
| marksman | idle | 2 |  | 2.24 | lab | 3 | 5 | FAIL |
| marksman | walk | 4 | 4 | 2.24 | lab | 3 | 5 | FAIL |
| marksman | aim | 2 |  | 2.3 | lab | 3 | 5 | FAIL |
| marksman | fire | 2 |  | 2.27 | lab | 2 | 5 | FAIL |
| marksman | reload | 2 |  | 2.3 | lab | 3 | 5 | FAIL |
| marksman | death | 3 |  | 1.53 | lab | 4 | 4 | FAIL |
| flyer | fx:shadow | 1 | — | 1.0 | ash_reactor | — | 3 | видимая доля — |
| flyer | fx:dive_telegraph | 2 | — | 3.73 | lab | — | 2 | видимая доля 0.9 |
| burrower | fx:underground | 2 | — | 1.85 | lab | — | 5 | видимая доля — |
| shield | fx:shield_overlay | 3 | — | 1.75 | lab | — | 5 | видимая доля — |
| amplifier | fx:radius_ring | 1 | — | 3.92 | lab | — | 3 | видимая доля — |
| collector | fx:bag_overlay | 2 | — | 3.7 | lab | — | 4 | видимая доля — |
| marksman | fx:aim_telegraph | 2 | — | 4.13 | lab | — | 3 | видимая доля 0.82 |

## Провалы

- flyer: idle: цвета вне арт-палитры: 5
- flyer: flight: цвета вне арт-палитры: 5
- flyer: dive: цвета вне арт-палитры: 5
- flyer: dive: поле 2 px < 3
- flyer: stunned: цвета вне арт-палитры: 5
- flyer: death: цвета вне арт-палитры: 4
- flyer: shadow: цвета вне арт-палитры: 3
- flyer: dive_telegraph: цвета вне арт-палитры: 2
- burrower: emerge: цвета вне арт-палитры: 5
- burrower: attack: цвета вне арт-палитры: 5
- burrower: vulnerable: контраст 1.51 < 2.0 (lab)
- burrower: vulnerable: цвета вне арт-палитры: 4
- burrower: retreat: цвета вне арт-палитры: 5
- burrower: retreat: поле 2 px < 3
- burrower: death: цвета вне арт-палитры: 4
- burrower: underground: цвета вне арт-палитры: 5
- shield: idle: контраст 1.96 < 2.0 (lab)
- shield: idle: цвета вне арт-палитры: 5
- shield: idle: поле 2 px < 3
- shield: walk: контраст 1.94 < 2.0 (lab)
- shield: walk: цвета вне арт-палитры: 5
- shield: walk: поле 2 px < 3
- shield: attack: цвета вне арт-палитры: 5
- shield: attack: поле 2 px < 3
- shield: shield_cracked: цвета вне арт-палитры: 5
- shield: shield_cracked: поле 2 px < 3
- shield: death: контраст 1.74 < 2.0 (lab)
- shield: death: цвета вне арт-палитры: 3
- shield: death: поле 2 px < 3
- shield: shield_overlay: цвета вне арт-палитры: 5
- amplifier: idle: цвета вне арт-палитры: 5
- amplifier: charge: цвета вне арт-палитры: 5
- amplifier: pulse: цвета вне арт-палитры: 5
- amplifier: death: цвета вне арт-палитры: 4
- amplifier: radius_ring: цвета вне арт-палитры: 3
- collector: idle: цвета вне арт-палитры: 5
- collector: run: цвета вне арт-палитры: 5
- collector: steal: цвета вне арт-палитры: 5
- collector: run_full: цвета вне арт-палитры: 5
- collector: death: цвета вне арт-палитры: 4
- collector: bag_overlay: цвета вне арт-палитры: 4
- marksman: idle: цвета вне арт-палитры: 5
- marksman: walk: цвета вне арт-палитры: 5
- marksman: aim: цвета вне арт-палитры: 5
- marksman: fire: цвета вне арт-палитры: 5
- marksman: fire: поле 2 px < 3
- marksman: reload: цвета вне арт-палитры: 5
- marksman: death: контраст 1.53 < 2.0 (lab)
- marksman: death: цвета вне арт-палитры: 4
- marksman: aim_telegraph: цвета вне арт-палитры: 3
- предупреждение — flyer: idle: полупрозрачных пикселей: 783 (проверить по DESIGN)
- предупреждение — flyer: flight: полупрозрачных пикселей: 1597 (проверить по DESIGN)
- предупреждение — flyer: dive: полупрозрачных пикселей: 869 (проверить по DESIGN)
- предупреждение — flyer: stunned: полупрозрачных пикселей: 499 (проверить по DESIGN)
- предупреждение — burrower: retreat: полупрозрачных пикселей: 471 (проверить по DESIGN)
- предупреждение — amplifier: idle: полупрозрачных пикселей: 101 (проверить по DESIGN)
- предупреждение — amplifier: charge: полупрозрачных пикселей: 903 (проверить по DESIGN)
- предупреждение — amplifier: pulse: полупрозрачных пикселей: 679 (проверить по DESIGN)
