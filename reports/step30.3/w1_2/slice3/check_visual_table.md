# Чек-скрипт боссов, срез 3 (W1.2): 10 уровней × фазы I/II

Спрайт: маска |Δ|≥12, окно ±80 px вокруг (640, 330), порог 2.0:1. Телеграф: контраст ≥ 2.0:1, видимая доля ≥ 80%. Спилл — вне окна, без полосы HUD (y<120).

## Спрайт босса: before

| уровень | фаза | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края окна | спилл вне окна, пикс. |
|---|---|---|---|---|---|---|---|---|
| L01 | 1 | 14461 | 136 | 138 | 1.46 | FAIL | нет | 0 |
| L01 | 2 | 14461 | 136 | 138 | 1.46 | FAIL | нет | 0 |
| L02 | 1 | 15082 | 136 | 138 | 1.8 | FAIL | нет | 0 |
| L02 | 2 | 15082 | 136 | 138 | 1.8 | FAIL | нет | 0 |
| L03 | 1 | 14461 | 136 | 138 | 1.06 | FAIL | нет | 0 |
| L03 | 2 | 14461 | 136 | 138 | 1.06 | FAIL | нет | 0 |
| L04 | 1 | 15082 | 136 | 138 | 1.23 | FAIL | нет | 0 |
| L04 | 2 | 15082 | 136 | 138 | 1.23 | FAIL | нет | 0 |
| L05 | 1 | 14461 | 136 | 138 | 1.24 | FAIL | нет | 0 |
| L05 | 2 | 14461 | 136 | 138 | 1.24 | FAIL | нет | 0 |
| L06 | 1 | 14461 | 136 | 138 | 1.11 | FAIL | нет | 0 |
| L06 | 2 | 14461 | 136 | 138 | 1.11 | FAIL | нет | 0 |
| L07 | 1 | 14448 | 136 | 138 | 1.05 | FAIL | нет | 0 |
| L07 | 2 | 14448 | 136 | 138 | 1.05 | FAIL | нет | 0 |
| L08 | 1 | 14461 | 136 | 138 | 1.07 | FAIL | нет | 0 |
| L08 | 2 | 14461 | 136 | 138 | 1.07 | FAIL | нет | 0 |
| L09 | 1 | 14461 | 136 | 138 | 1.71 | FAIL | нет | 0 |
| L09 | 2 | 14461 | 136 | 138 | 1.71 | FAIL | нет | 0 |
| L10 | 1 | 14276 | 136 | 138 | 1.6 | FAIL | нет | 0 |
| L10 | 2 | 14276 | 136 | 138 | 1.6 | FAIL | нет | 0 |

## Телеграфы босса (пиксельно): before

| уровень | фаза | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|---|
| L01 | 1 | charge | 4.49 | PASS | 1.0 | 12 | PASS |
| L01 | 1 | nova | 4.63 | PASS | 1.0 | 3 | PASS |
| L01 | 1 | summon | 4.61 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | charge | 4.49 | PASS | 1.0 | 12 | PASS |
| L01 | 2 | nova | 4.63 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | summon | 4.61 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | charge | 4.26 | PASS | 1.0 | 12 | PASS |
| L02 | 1 | nova | 4.48 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | summon | 4.62 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | charge | 4.26 | PASS | 1.0 | 12 | PASS |
| L02 | 2 | nova | 4.48 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | summon | 4.62 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | charge | 3.19 | PASS | 1.0 | 12 | PASS |
| L03 | 1 | nova | 3.25 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | summon | 3.25 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | charge | 3.19 | PASS | 1.0 | 12 | PASS |
| L03 | 2 | nova | 3.25 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | summon | 3.25 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | charge | 4.75 | PASS | 1.0 | 12 | PASS |
| L04 | 1 | nova | 4.85 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | summon | 4.75 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | charge | 4.75 | PASS | 1.0 | 12 | PASS |
| L04 | 2 | nova | 4.85 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | summon | 4.75 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | charge | 4.91 | PASS | 1.0 | 12 | PASS |
| L05 | 1 | nova | 5.23 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | summon | 5.14 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | charge | 4.91 | PASS | 1.0 | 12 | PASS |
| L05 | 2 | nova | 5.23 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | summon | 5.14 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | charge | 2.35 | PASS | 1.0 | 12 | PASS |
| L06 | 1 | nova | 2.39 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | summon | 2.4 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | charge | 2.35 | PASS | 1.0 | 12 | PASS |
| L06 | 2 | nova | 2.39 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | summon | 2.4 | PASS | 1.0 | 3 | PASS |
| L07 | 1 | charge | 4.9 | PASS | 1.0 | 12 | PASS |
| L07 | 1 | nova | 5.23 | PASS | 1.0 | 3 | PASS |
| L07 | 1 | summon | 5.15 | PASS | 1.0 | 3 | PASS |
| L07 | 2 | charge | 4.9 | PASS | 1.0 | 12 | PASS |
| L07 | 2 | nova | 5.23 | PASS | 1.0 | 3 | PASS |
| L07 | 2 | summon | 5.15 | PASS | 1.0 | 3 | PASS |
| L08 | 1 | charge | 3.18 | PASS | 1.0 | 12 | PASS |
| L08 | 1 | nova | 3.24 | PASS | 1.0 | 3 | PASS |
| L08 | 1 | summon | 3.17 | PASS | 1.0 | 3 | PASS |
| L08 | 2 | charge | 3.18 | PASS | 1.0 | 12 | PASS |
| L08 | 2 | nova | 3.24 | PASS | 1.0 | 3 | PASS |
| L08 | 2 | summon | 3.17 | PASS | 1.0 | 3 | PASS |
| L09 | 1 | charge | 4.89 | PASS | 1.0 | 12 | PASS |
| L09 | 1 | nova | 5.12 | PASS | 1.0 | 3 | PASS |
| L09 | 1 | summon | 5.11 | PASS | 1.0 | 3 | PASS |
| L09 | 2 | charge | 4.89 | PASS | 1.0 | 12 | PASS |
| L09 | 2 | nova | 5.12 | PASS | 1.0 | 3 | PASS |
| L09 | 2 | summon | 5.11 | PASS | 1.0 | 3 | PASS |
| L10 | 1 | charge | 4.25 | PASS | 1.0 | 12 | PASS |
| L10 | 1 | nova | 4.35 | PASS | 1.0 | 3 | PASS |
| L10 | 1 | summon | 4.25 | PASS | 1.0 | 3 | PASS |
| L10 | 2 | charge | 4.25 | PASS | 1.0 | 12 | PASS |
| L10 | 2 | nova | 4.35 | PASS | 1.0 | 3 | PASS |
| L10 | 2 | summon | 4.25 | PASS | 1.0 | 3 | PASS |

## Спрайт босса: after

| уровень | фаза | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края окна | спилл вне окна, пикс. |
|---|---|---|---|---|---|---|---|---|
| L01 | 1 | 7147 | 115 | 114 | 3.52 | PASS | нет | 0 |
| L01 | 2 | 7226 | 115 | 116 | 3.59 | PASS | нет | 0 |
| L02 | 1 | 4481 | 106 | 106 | 4.66 | PASS | нет | 0 |
| L02 | 2 | 5357 | 98 | 107 | 5.34 | PASS | нет | 0 |
| L03 | 1 | 4916 | 115 | 110 | 2.99 | PASS | нет | 0 |
| L03 | 2 | 5038 | 115 | 118 | 3.12 | PASS | нет | 0 |
| L04 | 1 | 7620 | 108 | 112 | 3.19 | PASS | нет | 0 |
| L04 | 2 | 7654 | 108 | 112 | 3.25 | PASS | нет | 0 |
| L05 | 1 | 7123 | 115 | 114 | 3.92 | PASS | нет | 0 |
| L05 | 2 | 7202 | 115 | 116 | 3.99 | PASS | нет | 0 |
| L06 | 1 | 4251 | 106 | 106 | 2.55 | PASS | нет | 0 |
| L06 | 2 | 5056 | 98 | 107 | 2.93 | PASS | нет | 0 |
| L07 | 1 | 6981 | 115 | 114 | 4.04 | PASS | нет | 0 |
| L07 | 2 | 7060 | 115 | 116 | 4.12 | PASS | нет | 0 |
| L08 | 1 | 4916 | 115 | 110 | 2.93 | PASS | нет | 0 |
| L08 | 2 | 5038 | 115 | 118 | 3.06 | PASS | нет | 0 |
| L09 | 1 | 3776 | 106 | 106 | 5.72 | PASS | нет | 0 |
| L09 | 2 | 4640 | 98 | 107 | 6.37 | PASS | нет | 0 |
| L10 | 1 | 6736 | 123 | 114 | 3.24 | PASS | нет | 0 |
| L10 | 2 | 7520 | 123 | 119 | 3.51 | PASS | нет | 0 |

## Телеграфы босса (пиксельно): after

| уровень | фаза | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|---|
| L01 | 1 | charge | 4.59 | PASS | 1.0 | 12 | PASS |
| L01 | 1 | nova | 4.7 | PASS | 1.0 | 3 | PASS |
| L01 | 1 | summon | 4.62 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | charge | 4.59 | PASS | 1.0 | 12 | PASS |
| L01 | 2 | nova | 4.7 | PASS | 1.0 | 3 | PASS |
| L01 | 2 | summon | 4.62 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | charge | 4.38 | PASS | 1.0 | 12 | PASS |
| L02 | 1 | nova | 4.7 | PASS | 1.0 | 3 | PASS |
| L02 | 1 | summon | 4.62 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | charge | 4.38 | PASS | 1.0 | 12 | PASS |
| L02 | 2 | nova | 4.71 | PASS | 1.0 | 3 | PASS |
| L02 | 2 | summon | 4.62 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | charge | 3.23 | PASS | 1.0 | 12 | PASS |
| L03 | 1 | nova | 3.32 | PASS | 1.0 | 3 | PASS |
| L03 | 1 | summon | 3.26 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | charge | 3.23 | PASS | 1.0 | 12 | PASS |
| L03 | 2 | nova | 3.32 | PASS | 1.0 | 3 | PASS |
| L03 | 2 | summon | 3.26 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | charge | 4.77 | PASS | 1.0 | 12 | PASS |
| L04 | 1 | nova | 4.86 | PASS | 1.0 | 3 | PASS |
| L04 | 1 | summon | 4.76 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | charge | 4.77 | PASS | 1.0 | 12 | PASS |
| L04 | 2 | nova | 4.86 | PASS | 1.0 | 3 | PASS |
| L04 | 2 | summon | 4.76 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | charge | 5.09 | PASS | 1.0 | 12 | PASS |
| L05 | 1 | nova | 5.23 | PASS | 1.0 | 3 | PASS |
| L05 | 1 | summon | 5.15 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | charge | 5.09 | PASS | 1.0 | 12 | PASS |
| L05 | 2 | nova | 5.23 | PASS | 1.0 | 3 | PASS |
| L05 | 2 | summon | 5.15 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | charge | 2.38 | PASS | 1.0 | 12 | PASS |
| L06 | 1 | nova | 2.44 | PASS | 1.0 | 3 | PASS |
| L06 | 1 | summon | 2.4 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | charge | 2.38 | PASS | 1.0 | 12 | PASS |
| L06 | 2 | nova | 2.44 | PASS | 1.0 | 3 | PASS |
| L06 | 2 | summon | 2.4 | PASS | 1.0 | 3 | PASS |
| L07 | 1 | charge | 5.1 | PASS | 1.0 | 12 | PASS |
| L07 | 1 | nova | 5.24 | PASS | 1.0 | 3 | PASS |
| L07 | 1 | summon | 5.16 | PASS | 1.0 | 3 | PASS |
| L07 | 2 | charge | 5.1 | PASS | 1.0 | 12 | PASS |
| L07 | 2 | nova | 5.24 | PASS | 1.0 | 3 | PASS |
| L07 | 2 | summon | 5.16 | PASS | 1.0 | 3 | PASS |
| L08 | 1 | charge | 3.18 | PASS | 1.0 | 12 | PASS |
| L08 | 1 | nova | 3.24 | PASS | 1.0 | 3 | PASS |
| L08 | 1 | summon | 3.17 | PASS | 1.0 | 3 | PASS |
| L08 | 2 | charge | 3.18 | PASS | 1.0 | 12 | PASS |
| L08 | 2 | nova | 3.23 | PASS | 1.0 | 3 | PASS |
| L08 | 2 | summon | 3.17 | PASS | 1.0 | 3 | PASS |
| L09 | 1 | charge | 5.05 | PASS | 1.0 | 12 | PASS |
| L09 | 1 | nova | 5.17 | PASS | 1.0 | 3 | PASS |
| L09 | 1 | summon | 5.11 | PASS | 1.0 | 3 | PASS |
| L09 | 2 | charge | 5.05 | PASS | 1.0 | 12 | PASS |
| L09 | 2 | nova | 5.17 | PASS | 1.0 | 3 | PASS |
| L09 | 2 | summon | 5.11 | PASS | 1.0 | 3 | PASS |
| L10 | 1 | charge | 4.25 | PASS | 1.0 | 12 | PASS |
| L10 | 1 | nova | 4.35 | PASS | 1.0 | 3 | PASS |
| L10 | 1 | summon | 4.26 | PASS | 1.0 | 3 | PASS |
| L10 | 2 | charge | 4.25 | PASS | 1.0 | 12 | PASS |
| L10 | 2 | nova | 4.35 | PASS | 1.0 | 3 | PASS |
| L10 | 2 | summon | 4.26 | PASS | 1.0 | 3 | PASS |

## Итог

- before: спрайты строк 20, FAIL 20, спилл вне окна >0 в 0 строках; телеграфы строк 60, FAIL 0.
- after: спрайты строк 20, FAIL 0, спилл вне окна >0 в 0 строках; телеграфы строк 60, FAIL 0.

