# Чек-скрипт боссов, срез 3 (W1.2): 10 уровней × фазы I/II

Спрайт: маска |Δ|≥12, окно ±80 px вокруг (640, 330), порог 2.0:1. Телеграф: контраст ≥ 2.0:1, видимая доля ≥ 80%. Спилл — вне окна, без полосы HUD (y<120).

## Спрайт босса: before

| уровень | фаза | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края окна | спилл вне окна, пикс. |
|---|---|---|---|---|---|---|---|---|
| L01 | 1 | 15139 | 136 | 156 | 1.29 | FAIL | нет | 0 |
| L01 | 2 | 15139 | 136 | 156 | 1.29 | FAIL | нет | 0 |
| L02 | 1 | 5836 | 82 | 111 | 1.04 | FAIL | нет | 0 |
| L02 | 2 | 6053 | 75 | 109 | 1.04 | FAIL | нет | 0 |
| L03 | 1 | 3716 | 77 | 96 | 1.35 | FAIL | нет | 0 |
| L03 | 2 | 3321 | 79 | 94 | 1.22 | FAIL | нет | 0 |
| L04 | 1 | 5836 | 82 | 111 | 1.08 | FAIL | нет | 0 |
| L04 | 2 | 6053 | 75 | 109 | 1.07 | FAIL | нет | 0 |
| L05 | 1 | 3714 | 77 | 96 | 1.03 | FAIL | нет | 0 |
| L05 | 2 | 3321 | 79 | 94 | 1.09 | FAIL | нет | 0 |
| L06 | 1 | 4651 | 82 | 111 | 1.68 | FAIL | нет | 0 |
| L06 | 2 | 4619 | 75 | 109 | 1.71 | FAIL | нет | 0 |
| L07 | 1 | 3707 | 77 | 96 | 1.03 | FAIL | нет | 0 |
| L07 | 2 | 3315 | 79 | 94 | 1.1 | FAIL | нет | 0 |
| L08 | 1 | 4597 | 84 | 112 | 1.35 | FAIL | нет | 0 |
| L08 | 2 | 4979 | 92 | 126 | 1.32 | FAIL | нет | 0 |
| L09 | 1 | 3629 | 69 | 100 | 1.03 | FAIL | нет | 0 |
| L09 | 2 | 3484 | 76 | 92 | 1.03 | FAIL | нет | 0 |
| L10 | 1 | 3333 | 76 | 112 | 1.32 | FAIL | нет | 0 |
| L10 | 2 | 4194 | 77 | 117 | 1.35 | FAIL | нет | 0 |

## Телеграфы босса (пиксельно): before

| уровень | фаза | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|---|
| L01 | 1 | charge | 3.93 | PASS | 1.0 | 12 | PASS |
| L01 | 1 | nova | 3.57 | PASS | 1.0 | 3 | PASS |
| L01 | 1 | summon | 4.61 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | charge | 3.93 | PASS | 1.0 | 12 | PASS |
| L01 | 2 | nova | 3.57 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | summon | 4.61 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | charge | 4.35 | PASS | 1.0 | 12 | PASS |
| L02 | 1 | nova | 4.69 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | summon | 4.61 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | charge | 4.35 | PASS | 1.0 | 12 | PASS |
| L02 | 2 | nova | 4.69 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | summon | 4.61 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | charge | 3.23 | PASS | 1.0 | 12 | PASS |
| L03 | 1 | nova | 3.33 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | summon | 3.25 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | charge | 3.23 | PASS | 1.0 | 12 | PASS |
| L03 | 2 | nova | 3.32 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | summon | 3.25 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | charge | 4.77 | PASS | 1.0 | 12 | PASS |
| L04 | 1 | nova | 4.86 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | summon | 4.76 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | charge | 4.78 | PASS | 1.0 | 12 | PASS |
| L04 | 2 | nova | 4.87 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | summon | 4.76 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | charge | 4.94 | PASS | 1.0 | 12 | PASS |
| L05 | 1 | nova | 5.12 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | summon | 5.15 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | charge | 4.93 | PASS | 1.0 | 12 | PASS |
| L05 | 2 | nova | 5.12 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | summon | 5.15 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | charge | 2.38 | PASS | 1.0 | 12 | PASS |
| L06 | 1 | nova | 2.44 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | summon | 2.4 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | charge | 2.38 | PASS | 1.0 | 12 | PASS |
| L06 | 2 | nova | 2.44 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | summon | 2.4 | PASS | 1.0 | 3 | PASS |
| L07 | 1 | charge | 4.97 | PASS | 1.0 | 12 | PASS |
| L07 | 1 | nova | 5.13 | PASS | 1.0 | 3 | PASS |
| L07 | 1 | summon | 5.16 | PASS | 1.0 | 3 | PASS |
| L07 | 2 | charge | 4.97 | PASS | 1.0 | 12 | PASS |
| L07 | 2 | nova | 5.14 | PASS | 1.0 | 3 | PASS |
| L07 | 2 | summon | 5.16 | PASS | 1.0 | 3 | PASS |
| L08 | 1 | charge | 3.18 | PASS | 1.0 | 12 | PASS |
| L08 | 1 | nova | 3.23 | PASS | 1.0 | 3 | PASS |
| L08 | 1 | summon | 3.17 | PASS | 1.0 | 3 | PASS |
| L08 | 2 | charge | 3.18 | PASS | 1.0 | 12 | PASS |
| L08 | 2 | nova | 3.23 | PASS | 1.0 | 3 | PASS |
| L08 | 2 | summon | 3.17 | PASS | 1.0 | 3 | PASS |
| L09 | 1 | charge | 4.87 | PASS | 1.0 | 12 | PASS |
| L09 | 1 | nova | 5.07 | PASS | 1.0 | 3 | PASS |
| L09 | 1 | summon | 5.11 | PASS | 1.0 | 3 | PASS |
| L09 | 2 | charge | 4.84 | PASS | 1.0 | 12 | PASS |
| L09 | 2 | nova | 5.07 | PASS | 1.0 | 3 | PASS |
| L09 | 2 | summon | 5.11 | PASS | 1.0 | 3 | PASS |
| L10 | 1 | charge | 4.23 | PASS | 1.0 | 12 | PASS |
| L10 | 1 | nova | 4.29 | PASS | 1.0 | 3 | PASS |
| L10 | 1 | summon | 4.26 | PASS | 1.0 | 3 | PASS |
| L10 | 2 | charge | 4.23 | PASS | 1.0 | 12 | PASS |
| L10 | 2 | nova | 4.3 | PASS | 1.0 | 3 | PASS |
| L10 | 2 | summon | 4.26 | PASS | 1.0 | 3 | PASS |

## Спрайт босса: after

| уровень | фаза | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края окна | спилл вне окна, пикс. |
|---|---|---|---|---|---|---|---|---|
| L01 | 1 | 15139 | 136 | 156 | 1.16 | FAIL | нет | 0 |
| L01 | 2 | 15139 | 136 | 156 | 1.16 | FAIL | нет | 0 |
| L02 | 1 | 5810 | 82 | 111 | 1.44 | FAIL | нет | 0 |
| L02 | 2 | 6016 | 75 | 109 | 1.37 | FAIL | нет | 0 |
| L03 | 1 | 3714 | 77 | 96 | 1.52 | FAIL | нет | 0 |
| L03 | 2 | 3315 | 79 | 94 | 1.37 | FAIL | нет | 0 |
| L04 | 1 | 5826 | 82 | 111 | 1.13 | FAIL | нет | 0 |
| L04 | 2 | 6039 | 75 | 109 | 1.11 | FAIL | нет | 0 |
| L05 | 1 | 3716 | 77 | 96 | 1.35 | FAIL | нет | 0 |
| L05 | 2 | 3318 | 79 | 94 | 1.23 | FAIL | нет | 0 |
| L06 | 1 | 4622 | 82 | 111 | 1.47 | FAIL | нет | 0 |
| L06 | 2 | 4583 | 75 | 109 | 1.5 | FAIL | нет | 0 |
| L07 | 1 | 3705 | 77 | 96 | 1.93 | FAIL | нет | 0 |
| L07 | 2 | 3315 | 79 | 94 | 1.76 | FAIL | нет | 0 |
| L08 | 1 | 4596 | 84 | 112 | 2.64 | PASS | нет | 0 |
| L08 | 2 | 4975 | 92 | 126 | 2.67 | PASS | нет | 0 |
| L09 | 1 | 3633 | 69 | 100 | 1.84 | FAIL | нет | 0 |
| L09 | 2 | 3487 | 76 | 92 | 1.74 | FAIL | нет | 0 |
| L10 | 1 | 3372 | 76 | 112 | 3.19 | PASS | нет | 0 |
| L10 | 2 | 4240 | 77 | 117 | 3.3 | PASS | нет | 0 |

## Телеграфы босса (пиксельно): after

| уровень | фаза | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|---|
| L01 | 1 | charge | 2.87 | PASS | 1.0 | 12 | PASS |
| L01 | 1 | nova | 3.59 | PASS | 1.0 | 3 | PASS |
| L01 | 1 | summon | 3.53 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | charge | 2.87 | PASS | 1.0 | 12 | PASS |
| L01 | 2 | nova | 3.59 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | summon | 3.53 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | charge | 2.39 | PASS | 1.0 | 12 | PASS |
| L02 | 1 | nova | 3.15 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | summon | 3.08 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | charge | 2.26 | PASS | 1.0 | 12 | PASS |
| L02 | 2 | nova | 3.17 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | summon | 3.08 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | charge | 2.19 | PASS | 1.0 | 12 | PASS |
| L03 | 1 | nova | 2.73 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | summon | 3.28 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | charge | 2.19 | PASS | 1.0 | 12 | PASS |
| L03 | 2 | nova | 2.76 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | summon | 3.28 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | charge | 4.13 | PASS | 1.0 | 12 | PASS |
| L04 | 1 | nova | 4.43 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | summon | 4.49 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | charge | 4.13 | PASS | 1.0 | 12 | PASS |
| L04 | 2 | nova | 4.43 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | summon | 4.49 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | charge | 3.47 | PASS | 1.0 | 12 | PASS |
| L05 | 1 | nova | 3.69 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | summon | 3.79 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | charge | 3.48 | PASS | 1.0 | 12 | PASS |
| L05 | 2 | nova | 3.69 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | summon | 3.79 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | charge | 2.59 | PASS | 1.0 | 12 | PASS |
| L06 | 1 | nova | 2.84 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | summon | 2.8 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | charge | 2.59 | PASS | 1.0 | 12 | PASS |
| L06 | 2 | nova | 2.84 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | summon | 2.8 | PASS | 1.0 | 3 | PASS |
| L07 | 1 | charge | 1.27 | FAIL | 1.0 | 12 | FAIL |
| L07 | 1 | nova | 1.58 | FAIL | 1.0 | 3 | FAIL |
| L07 | 1 | summon | 1.52 | FAIL | 1.0 | 3 | FAIL |
| L07 | 2 | charge | 1.27 | FAIL | 1.0 | 12 | FAIL |
| L07 | 2 | nova | 1.58 | FAIL | 1.0 | 3 | FAIL |
| L07 | 2 | summon | 1.52 | FAIL | 1.0 | 3 | FAIL |
| L08 | 1 | charge | 1.12 | FAIL | 1.0 | 12 | FAIL |
| L08 | 1 | nova | 1.23 | FAIL | 1.0 | 3 | FAIL |
| L08 | 1 | summon | 1.21 | FAIL | 1.0 | 3 | FAIL |
| L08 | 2 | charge | 1.12 | FAIL | 1.0 | 12 | FAIL |
| L08 | 2 | nova | 1.23 | FAIL | 1.0 | 3 | FAIL |
| L08 | 2 | summon | 1.21 | FAIL | 1.0 | 3 | FAIL |
| L09 | 1 | charge | 1.38 | FAIL | 1.0 | 12 | FAIL |
| L09 | 1 | nova | 1.55 | FAIL | 1.0 | 3 | FAIL |
| L09 | 1 | summon | 1.53 | FAIL | 1.0 | 3 | FAIL |
| L09 | 2 | charge | 1.38 | FAIL | 1.0 | 12 | FAIL |
| L09 | 2 | nova | 1.55 | FAIL | 1.0 | 3 | FAIL |
| L09 | 2 | summon | 1.53 | FAIL | 1.0 | 3 | FAIL |
| L10 | 1 | charge | 1.14 | FAIL | 1.0 | 12 | FAIL |
| L10 | 1 | nova | 1.18 | FAIL | 1.0 | 3 | FAIL |
| L10 | 1 | summon | 1.18 | FAIL | 1.0 | 3 | FAIL |
| L10 | 2 | charge | 1.14 | FAIL | 1.0 | 12 | FAIL |
| L10 | 2 | nova | 1.18 | FAIL | 1.0 | 3 | FAIL |
| L10 | 2 | summon | 1.18 | FAIL | 1.0 | 3 | FAIL |

## Итог

- before: спрайты строк 20, FAIL 20, спилл вне окна >0 в 0 строках; телеграфы строк 60, FAIL 0.
- after: спрайты строк 20, FAIL 16, спилл вне окна >0 в 0 строках; телеграфы строк 60, FAIL 24.

