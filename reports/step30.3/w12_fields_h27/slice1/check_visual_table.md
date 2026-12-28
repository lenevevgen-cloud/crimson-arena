# Чек-скрипт визуала, slice1 (W1.2)

Порог контраста спрайта: ≥ 2.0:1 (WCAG). Маска: |Δ| ≥ 12; окно слота ±64 px.
Телеграф: контраст ключевого цвета ≥ 2.0:1; видимая доля ≥ 80%; строки с долей ниже порога и перекрытием только от соседей пробной раскладки — «артефакт раскладки, не FAIL».

## Спрайты: before

| уровень | тип | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края кадра |
|---|---|---|---|---|---|---|---|
| L01 | shield | 1542 | 53 | 51 | 1.13 | FAIL | нет |
| L01 | spitter | 862 | 45 | 34 | 1.01 | FAIL | нет |
| L01 | toxic | 1092 | 45 | 40 | 1.11 | FAIL | нет |
| L01 | tank | 1371 | 60 | 39 | 1.13 | FAIL | нет |
| L01 | buffer | 960 | 45 | 39 | 1.13 | FAIL | нет |
| L01 | zombie | 914 | 45 | 41 | 1.01 | FAIL | нет |
| L02 | shield | 1543 | 53 | 51 | 1.13 | FAIL | нет |
| L02 | spitter | 862 | 45 | 34 | 1.01 | FAIL | нет |
| L02 | toxic | 1092 | 45 | 40 | 1.11 | FAIL | нет |
| L02 | tank | 1371 | 60 | 39 | 1.13 | FAIL | нет |
| L02 | buffer | 960 | 45 | 39 | 1.13 | FAIL | нет |
| L02 | zombie | 914 | 45 | 41 | 1.0 | FAIL | нет |
| L03 | shield | 1543 | 53 | 51 | 1.48 | FAIL | нет |
| L03 | spitter | 862 | 45 | 34 | 1.27 | FAIL | нет |
| L03 | toxic | 1092 | 45 | 40 | 1.18 | FAIL | нет |
| L03 | tank | 1371 | 60 | 39 | 1.44 | FAIL | нет |
| L03 | buffer | 960 | 45 | 39 | 1.46 | FAIL | нет |
| L03 | zombie | 914 | 45 | 41 | 1.27 | FAIL | нет |
| L04 | shield | 1543 | 53 | 51 | 1.1 | FAIL | нет |
| L04 | spitter | 862 | 45 | 34 | 1.03 | FAIL | нет |
| L04 | toxic | 1092 | 45 | 40 | 1.15 | FAIL | нет |
| L04 | tank | 1370 | 60 | 39 | 1.09 | FAIL | нет |
| L04 | buffer | 960 | 45 | 39 | 1.1 | FAIL | нет |
| L04 | zombie | 914 | 45 | 41 | 1.04 | FAIL | нет |
| L05 | shield | 1523 | 53 | 51 | 1.04 | FAIL | нет |
| L05 | spitter | 862 | 45 | 34 | 1.09 | FAIL | нет |
| L05 | toxic | 1092 | 45 | 40 | 1.21 | FAIL | нет |
| L05 | tank | 1364 | 60 | 39 | 1.04 | FAIL | нет |
| L05 | buffer | 960 | 45 | 39 | 1.04 | FAIL | нет |
| L05 | zombie | 910 | 45 | 41 | 1.09 | FAIL | нет |
| L06 | shield | 1543 | 53 | 51 | 1.9 | FAIL | нет |
| L06 | spitter | 862 | 45 | 34 | 1.61 | FAIL | нет |
| L06 | toxic | 1092 | 45 | 40 | 1.52 | FAIL | нет |
| L06 | tank | 1371 | 60 | 39 | 1.81 | FAIL | нет |
| L06 | buffer | 960 | 45 | 39 | 1.84 | FAIL | нет |
| L06 | zombie | 914 | 45 | 41 | 1.58 | FAIL | нет |
| L07 | shield | 1528 | 53 | 51 | 1.03 | FAIL | нет |
| L07 | spitter | 861 | 45 | 34 | 1.1 | FAIL | нет |
| L07 | toxic | 1090 | 45 | 40 | 1.22 | FAIL | нет |
| L07 | tank | 1366 | 60 | 39 | 1.04 | FAIL | нет |
| L07 | buffer | 956 | 45 | 39 | 1.04 | FAIL | нет |
| L07 | zombie | 910 | 45 | 41 | 1.09 | FAIL | нет |
| L08 | shield | 1543 | 53 | 51 | 1.52 | FAIL | нет |
| L08 | spitter | 862 | 45 | 34 | 1.3 | FAIL | нет |
| L08 | toxic | 1091 | 45 | 40 | 1.21 | FAIL | нет |
| L08 | tank | 1371 | 60 | 39 | 1.47 | FAIL | нет |
| L08 | buffer | 960 | 45 | 39 | 1.48 | FAIL | нет |
| L08 | zombie | 914 | 45 | 41 | 1.29 | FAIL | нет |
| L09 | shield | 1536 | 53 | 51 | 1.05 | FAIL | нет |
| L09 | spitter | 862 | 45 | 34 | 1.08 | FAIL | нет |
| L09 | toxic | 1092 | 45 | 40 | 1.21 | FAIL | нет |
| L09 | tank | 1368 | 60 | 39 | 1.05 | FAIL | нет |
| L09 | buffer | 959 | 45 | 39 | 1.05 | FAIL | нет |
| L09 | zombie | 913 | 45 | 41 | 1.08 | FAIL | нет |
| L10 | shield | 1542 | 53 | 51 | 1.21 | FAIL | нет |
| L10 | spitter | 861 | 45 | 34 | 1.05 | FAIL | нет |
| L10 | toxic | 1092 | 45 | 40 | 1.05 | FAIL | нет |
| L10 | tank | 1370 | 60 | 39 | 1.19 | FAIL | нет |
| L10 | buffer | 960 | 45 | 39 | 1.2 | FAIL | нет |
| L10 | zombie | 911 | 45 | 41 | 1.05 | FAIL | нет |

Тень исключена из маски (отличие L*.png от L*_ns.png), пикс.:

| L01 | L02 | L03 | L04 | L05 | L06 | L07 | L08 | L09 | L10 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Спилл вне окон и перекрытие bbox соседей:

| уровень | спилл, пикс. | перекрытий bbox | итог |
|---|---|---|---|
| L01 | 0 | 0 | PASS |
| L02 | 0 | 0 | PASS |
| L03 | 0 | 0 | PASS |
| L04 | 0 | 0 | PASS |
| L05 | 0 | 0 | PASS |
| L06 | 0 | 0 | PASS |
| L07 | 0 | 0 | PASS |
| L08 | 0 | 0 | PASS |
| L09 | 0 | 0 | PASS |
| L10 | 0 | 0 | PASS |

## Спрайты: after

| уровень | тип | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края кадра |
|---|---|---|---|---|---|---|---|
| L01 | shield | 1510 | 53 | 51 | 1.19 | FAIL | нет |
| L01 | spitter | 860 | 45 | 34 | 1.1 | FAIL | нет |
| L01 | toxic | 1090 | 45 | 40 | 1.03 | FAIL | нет |
| L01 | tank | 1365 | 60 | 39 | 1.2 | FAIL | нет |
| L01 | buffer | 957 | 45 | 39 | 1.12 | FAIL | нет |
| L01 | zombie | 912 | 45 | 41 | 1.21 | FAIL | нет |
| L02 | shield | 1543 | 53 | 51 | 1.11 | FAIL | нет |
| L02 | spitter | 861 | 45 | 34 | 1.33 | FAIL | нет |
| L02 | toxic | 1079 | 45 | 40 | 1.2 | FAIL | нет |
| L02 | tank | 1370 | 60 | 39 | 1.85 | FAIL | нет |
| L02 | buffer | 960 | 45 | 39 | 1.47 | FAIL | нет |
| L02 | zombie | 911 | 45 | 41 | 1.08 | FAIL | нет |
| L03 | shield | 1542 | 53 | 51 | 1.25 | FAIL | нет |
| L03 | spitter | 860 | 45 | 34 | 1.14 | FAIL | нет |
| L03 | toxic | 1087 | 45 | 40 | 1.06 | FAIL | нет |
| L03 | tank | 1367 | 60 | 39 | 1.06 | FAIL | нет |
| L03 | buffer | 954 | 45 | 39 | 1.18 | FAIL | нет |
| L03 | zombie | 911 | 45 | 41 | 1.05 | FAIL | нет |
| L04 | shield | 1535 | 53 | 51 | 1.48 | FAIL | нет |
| L04 | spitter | 827 | 45 | 34 | 1.17 | FAIL | нет |
| L04 | toxic | 1080 | 45 | 40 | 1.09 | FAIL | нет |
| L04 | tank | 1360 | 60 | 39 | 1.42 | FAIL | нет |
| L04 | buffer | 960 | 45 | 39 | 1.04 | FAIL | нет |
| L04 | zombie | 909 | 45 | 41 | 1.05 | FAIL | нет |
| L05 | shield | 1533 | 53 | 51 | 1.42 | FAIL | нет |
| L05 | spitter | 862 | 45 | 34 | 1.08 | FAIL | нет |
| L05 | toxic | 1092 | 45 | 40 | 1.09 | FAIL | нет |
| L05 | tank | 1364 | 60 | 39 | 1.26 | FAIL | нет |
| L05 | buffer | 955 | 45 | 39 | 1.14 | FAIL | нет |
| L05 | zombie | 911 | 45 | 41 | 1.12 | FAIL | нет |
| L06 | shield | 1542 | 53 | 51 | 1.89 | FAIL | нет |
| L06 | spitter | 862 | 45 | 34 | 1.15 | FAIL | нет |
| L06 | toxic | 1089 | 45 | 40 | 1.31 | FAIL | нет |
| L06 | tank | 1368 | 60 | 39 | 1.52 | FAIL | нет |
| L06 | buffer | 957 | 45 | 39 | 1.05 | FAIL | нет |
| L06 | zombie | 903 | 45 | 41 | 1.28 | FAIL | нет |
| L07 | shield | 1543 | 53 | 51 | 1.98 | FAIL | нет |
| L07 | spitter | 861 | 45 | 34 | 1.27 | FAIL | нет |
| L07 | toxic | 1092 | 45 | 40 | 2.04 | PASS | нет |
| L07 | tank | 1368 | 60 | 39 | 1.35 | FAIL | нет |
| L07 | buffer | 959 | 45 | 39 | 2.41 | PASS | нет |
| L07 | zombie | 914 | 45 | 41 | 2.04 | PASS | нет |
| L08 | shield | 1540 | 53 | 51 | 1.8 | FAIL | нет |
| L08 | spitter | 858 | 45 | 34 | 1.62 | FAIL | нет |
| L08 | toxic | 1092 | 45 | 40 | 1.98 | FAIL | нет |
| L08 | tank | 1366 | 60 | 39 | 2.27 | PASS | нет |
| L08 | buffer | 955 | 45 | 39 | 1.07 | FAIL | нет |
| L08 | zombie | 914 | 45 | 41 | 2.97 | PASS | нет |
| L09 | shield | 1541 | 53 | 51 | 1.79 | FAIL | нет |
| L09 | spitter | 859 | 45 | 34 | 1.25 | FAIL | нет |
| L09 | toxic | 1091 | 45 | 40 | 2.23 | PASS | нет |
| L09 | tank | 1368 | 60 | 39 | 1.65 | FAIL | нет |
| L09 | buffer | 960 | 45 | 39 | 2.22 | PASS | нет |
| L09 | zombie | 913 | 45 | 41 | 2.01 | PASS | нет |
| L10 | shield | 1539 | 53 | 51 | 1.95 | FAIL | нет |
| L10 | spitter | 861 | 45 | 34 | 1.8 | FAIL | нет |
| L10 | toxic | 1092 | 45 | 40 | 2.26 | PASS | нет |
| L10 | tank | 1366 | 60 | 39 | 2.29 | PASS | нет |
| L10 | buffer | 954 | 45 | 39 | 1.33 | FAIL | нет |
| L10 | zombie | 914 | 45 | 41 | 2.78 | PASS | нет |

Тень исключена из маски (отличие L*.png от L*_ns.png), пикс.:

| L01 | L02 | L03 | L04 | L05 | L06 | L07 | L08 | L09 | L10 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Спилл вне окон и перекрытие bbox соседей:

| уровень | спилл, пикс. | перекрытий bbox | итог |
|---|---|---|---|
| L01 | 0 | 0 | PASS |
| L02 | 0 | 0 | PASS |
| L03 | 0 | 0 | PASS |
| L04 | 0 | 0 | PASS |
| L05 | 0 | 0 | PASS |
| L06 | 0 | 0 | PASS |
| L07 | 0 | 0 | PASS |
| L08 | 0 | 0 | PASS |
| L09 | 0 | 0 | PASS |
| L10 | 0 | 0 | PASS |

## Телеграфы (пиксельно): before

| уровень | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|
| L01 | burrower | 5.28 | PASS | 1.0 | 24 | PASS |
| L01 | charge | 3.83 | PASS | 0.835 | 72 | PASS |
| L01 | nova | 4.5 | PASS | 1.0 | 18 | PASS |
| L01 | resonator | 8.29 | PASS | 1.0 | 18 | PASS |
| L01 | summon | 4.5 | PASS | 1.0 | 18 | PASS |
| L01 | wasp | 3.37 | PASS | 1.0 | 24 | PASS |
| L02 | burrower | 5.28 | PASS | 1.0 | 24 | PASS |
| L02 | charge | 3.79 | PASS | 0.834 | 72 | PASS |
| L02 | nova | 4.36 | PASS | 1.0 | 18 | PASS |
| L02 | resonator | 8.16 | PASS | 1.0 | 18 | PASS |
| L02 | summon | 4.51 | PASS | 1.0 | 18 | PASS |
| L02 | wasp | 3.42 | PASS | 1.0 | 24 | PASS |
| L03 | burrower | 3.88 | PASS | 1.0 | 24 | PASS |
| L03 | charge | 2.98 | PASS | 0.834 | 72 | PASS |
| L03 | nova | 3.15 | PASS | 1.0 | 18 | PASS |
| L03 | resonator | 5.87 | PASS | 1.0 | 18 | PASS |
| L03 | summon | 3.22 | PASS | 1.0 | 18 | PASS |
| L03 | wasp | 2.69 | PASS | 1.0 | 24 | PASS |
| L04 | burrower | 5.46 | PASS | 1.0 | 24 | PASS |
| L04 | charge | 3.9 | PASS | 0.834 | 72 | PASS |
| L04 | nova | 4.65 | PASS | 1.0 | 18 | PASS |
| L04 | resonator | 8.59 | PASS | 1.0 | 18 | PASS |
| L04 | summon | 4.67 | PASS | 1.0 | 18 | PASS |
| L04 | wasp | 3.43 | PASS | 1.0 | 24 | PASS |
| L05 | burrower | 5.84 | PASS | 1.0 | 24 | PASS |
| L05 | charge | 4.12 | PASS | 0.837 | 72 | PASS |
| L05 | nova | 5.0 | PASS | 1.0 | 18 | PASS |
| L05 | resonator | 9.21 | PASS | 1.0 | 18 | PASS |
| L05 | summon | 5.0 | PASS | 1.0 | 18 | PASS |
| L05 | wasp | 3.55 | PASS | 1.0 | 24 | PASS |
| L06 | burrower | 2.94 | PASS | 1.0 | 24 | PASS |
| L06 | charge | 2.27 | PASS | 0.834 | 72 | PASS |
| L06 | nova | 2.43 | PASS | 1.0 | 18 | PASS |
| L06 | resonator | 4.34 | PASS | 1.0 | 18 | PASS |
| L06 | summon | 2.4 | PASS | 1.0 | 18 | PASS |
| L06 | wasp | 2.21 | PASS | 1.0 | 24 | PASS |
| L07 | burrower | 5.76 | PASS | 1.0 | 24 | PASS |
| L07 | charge | 4.1 | PASS | 0.837 | 72 | PASS |
| L07 | nova | 5.0 | PASS | 1.0 | 18 | PASS |
| L07 | resonator | 9.21 | PASS | 1.0 | 18 | PASS |
| L07 | summon | 5.01 | PASS | 1.0 | 18 | PASS |
| L07 | wasp | 3.6 | PASS | 1.0 | 24 | PASS |
| L08 | burrower | 3.91 | PASS | 1.0 | 24 | PASS |
| L08 | charge | 3.18 | PASS | 0.834 | 72 | PASS |
| L08 | nova | 3.23 | PASS | 1.0 | 18 | PASS |
| L08 | resonator | 5.78 | PASS | 1.0 | 18 | PASS |
| L08 | summon | 3.17 | PASS | 1.0 | 18 | PASS |
| L08 | wasp | 2.97 | PASS | 1.0 | 24 | PASS |
| L09 | burrower | 5.79 | PASS | 1.0 | 24 | PASS |
| L09 | charge | 4.09 | PASS | 0.836 | 72 | PASS |
| L09 | nova | 4.96 | PASS | 1.0 | 18 | PASS |
| L09 | resonator | 9.13 | PASS | 1.0 | 18 | PASS |
| L09 | summon | 4.96 | PASS | 1.0 | 18 | PASS |
| L09 | wasp | 3.53 | PASS | 1.0 | 24 | PASS |
| L10 | burrower | 4.93 | PASS | 1.0 | 24 | PASS |
| L10 | charge | 3.61 | PASS | 0.835 | 72 | PASS |
| L10 | nova | 4.16 | PASS | 1.0 | 18 | PASS |
| L10 | resonator | 7.68 | PASS | 1.0 | 18 | PASS |
| L10 | summon | 4.18 | PASS | 1.0 | 18 | PASS |
| L10 | wasp | 3.28 | PASS | 1.0 | 24 | PASS |

## Телеграфы (пиксельно): after

| уровень | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|
| L01 | burrower | 3.88 | PASS | 1.0 | 24 | PASS |
| L01 | charge | 3.08 | PASS | 0.84 | 72 | PASS |
| L01 | nova | 3.51 | PASS | 1.0 | 18 | PASS |
| L01 | resonator | 7.02 | PASS | 1.0 | 18 | PASS |
| L01 | summon | 3.6 | PASS | 1.0 | 18 | PASS |
| L01 | wasp | 2.94 | PASS | 1.0 | 24 | PASS |
| L02 | burrower | 2.84 | PASS | 1.0 | 24 | PASS |
| L02 | charge | 2.16 | PASS | 0.834 | 72 | PASS |
| L02 | nova | 2.55 | PASS | 1.0 | 18 | PASS |
| L02 | resonator | 4.83 | PASS | 1.0 | 18 | PASS |
| L02 | summon | 2.55 | PASS | 1.0 | 18 | PASS |
| L02 | wasp | 1.99 | FAIL | 1.0 | 24 | FAIL |
| L03 | burrower | 3.65 | PASS | 1.0 | 24 | PASS |
| L03 | charge | 2.54 | PASS | 0.834 | 72 | PASS |
| L03 | nova | 3.46 | PASS | 1.0 | 18 | PASS |
| L03 | resonator | 6.79 | PASS | 1.0 | 18 | PASS |
| L03 | summon | 3.45 | PASS | 1.0 | 18 | PASS |
| L03 | wasp | 2.49 | PASS | 1.0 | 24 | PASS |
| L04 | burrower | 3.79 | PASS | 1.0 | 24 | PASS |
| L04 | charge | 2.45 | PASS | 0.837 | 72 | PASS |
| L04 | nova | 3.46 | PASS | 1.0 | 18 | PASS |
| L04 | resonator | 6.64 | PASS | 1.0 | 18 | PASS |
| L04 | summon | 3.51 | PASS | 1.0 | 18 | PASS |
| L04 | wasp | 2.94 | PASS | 1.0 | 24 | PASS |
| L05 | burrower | 4.04 | PASS | 1.0 | 24 | PASS |
| L05 | charge | 3.19 | PASS | 0.835 | 72 | PASS |
| L05 | nova | 3.47 | PASS | 1.0 | 18 | PASS |
| L05 | resonator | 6.43 | PASS | 1.0 | 18 | PASS |
| L05 | summon | 3.41 | PASS | 1.0 | 18 | PASS |
| L05 | wasp | 2.95 | PASS | 1.0 | 24 | PASS |
| L06 | burrower | 2.93 | PASS | 1.0 | 24 | PASS |
| L06 | charge | 1.85 | FAIL | 0.834 | 72 | FAIL |
| L06 | nova | 2.42 | PASS | 1.0 | 18 | PASS |
| L06 | resonator | 5.31 | PASS | 1.0 | 18 | PASS |
| L06 | summon | 2.84 | PASS | 1.0 | 18 | PASS |
| L06 | wasp | 2.02 | PASS | 1.0 | 24 | PASS |
| L07 | burrower | 1.93 | FAIL | 1.0 | 24 | FAIL |
| L07 | charge | 1.62 | FAIL | 0.834 | 72 | FAIL |
| L07 | nova | 1.83 | FAIL | 1.0 | 18 | FAIL |
| L07 | resonator | 3.23 | PASS | 1.0 | 18 | PASS |
| L07 | summon | 1.84 | FAIL | 1.0 | 18 | FAIL |
| L07 | wasp | 1.4 | FAIL | 1.0 | 24 | FAIL |
| L08 | burrower | 1.23 | FAIL | 1.0 | 24 | FAIL |
| L08 | charge | 1.0 | FAIL | 0.834 | 72 | FAIL |
| L08 | nova | 1.01 | FAIL | 1.0 | 18 | FAIL |
| L08 | resonator | 2.26 | PASS | 1.0 | 18 | PASS |
| L08 | summon | 1.18 | FAIL | 1.0 | 18 | FAIL |
| L08 | wasp | 1.05 | FAIL | 1.0 | 24 | FAIL |
| L09 | burrower | 1.96 | FAIL | 1.0 | 24 | FAIL |
| L09 | charge | 1.49 | FAIL | 0.834 | 72 | FAIL |
| L09 | nova | 1.67 | FAIL | 1.0 | 18 | FAIL |
| L09 | resonator | 2.99 | PASS | 1.0 | 18 | PASS |
| L09 | summon | 1.63 | FAIL | 1.0 | 18 | FAIL |
| L09 | wasp | 1.55 | FAIL | 1.0 | 24 | FAIL |
| L10 | burrower | 1.28 | FAIL | 1.0 | 24 | FAIL |
| L10 | charge | 1.05 | FAIL | 0.834 | 72 | FAIL |
| L10 | nova | 1.29 | FAIL | 1.0 | 18 | FAIL |
| L10 | resonator | 2.46 | PASS | 1.0 | 18 | PASS |
| L10 | summon | 1.33 | FAIL | 1.0 | 18 | FAIL |
| L10 | wasp | 1.05 | FAIL | 1.0 | 24 | FAIL |

## Итог

- спрайты before: строк 60, FAIL 60; спилл/перекрытие FAIL 0.
- спрайты after: строк 60, FAIL 49; спилл/перекрытие FAIL 0.
- телеграфы before: строк 60, FAIL 0, артефакт раскладки 0.
- телеграфы after: строк 60, FAIL 22, артефакт раскладки 0.

