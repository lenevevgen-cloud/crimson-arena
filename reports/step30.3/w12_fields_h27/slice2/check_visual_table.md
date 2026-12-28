# Чек-скрипт визуала, slice2 (W1.2)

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
| L01 | burrower | 908 | 45 | 33 | 1.01 | FAIL | нет |
| L01 | collector | 891 | 45 | 33 | 1.04 | FAIL | нет |
| L01 | wasp | 312 | 31 | 29 | 2.07 | PASS | нет |
| L01 | resonator | 1221 | 46 | 45 | 1.13 | FAIL | нет |
| L02 | shield | 1543 | 53 | 51 | 1.13 | FAIL | нет |
| L02 | spitter | 862 | 45 | 34 | 1.01 | FAIL | нет |
| L02 | toxic | 1092 | 45 | 40 | 1.11 | FAIL | нет |
| L02 | tank | 1371 | 60 | 39 | 1.13 | FAIL | нет |
| L02 | buffer | 960 | 45 | 39 | 1.13 | FAIL | нет |
| L02 | zombie | 914 | 45 | 41 | 1.0 | FAIL | нет |
| L02 | burrower | 908 | 45 | 33 | 1.01 | FAIL | нет |
| L02 | collector | 897 | 45 | 34 | 1.07 | FAIL | нет |
| L02 | wasp | 312 | 31 | 29 | 2.07 | PASS | нет |
| L02 | resonator | 1323 | 46 | 49 | 1.15 | FAIL | нет |
| L03 | shield | 1543 | 53 | 51 | 1.48 | FAIL | нет |
| L03 | spitter | 862 | 45 | 34 | 1.27 | FAIL | нет |
| L03 | toxic | 1092 | 45 | 40 | 1.18 | FAIL | нет |
| L03 | tank | 1371 | 60 | 39 | 1.44 | FAIL | нет |
| L03 | buffer | 960 | 45 | 39 | 1.46 | FAIL | нет |
| L03 | zombie | 914 | 45 | 41 | 1.27 | FAIL | нет |
| L03 | burrower | 908 | 45 | 33 | 1.32 | FAIL | нет |
| L03 | collector | 897 | 45 | 34 | 1.37 | FAIL | нет |
| L03 | wasp | 322 | 31 | 30 | 1.51 | FAIL | нет |
| L03 | resonator | 1323 | 46 | 49 | 1.17 | FAIL | нет |
| L04 | shield | 1543 | 53 | 51 | 1.1 | FAIL | нет |
| L04 | spitter | 862 | 45 | 34 | 1.03 | FAIL | нет |
| L04 | toxic | 1092 | 45 | 40 | 1.15 | FAIL | нет |
| L04 | tank | 1370 | 60 | 39 | 1.09 | FAIL | нет |
| L04 | buffer | 960 | 45 | 39 | 1.1 | FAIL | нет |
| L04 | zombie | 914 | 45 | 41 | 1.04 | FAIL | нет |
| L04 | burrower | 926 | 45 | 33 | 1.01 | FAIL | нет |
| L04 | collector | 891 | 45 | 33 | 1.01 | FAIL | нет |
| L04 | wasp | 312 | 31 | 29 | 2.13 | PASS | нет |
| L04 | resonator | 1221 | 46 | 45 | 1.16 | FAIL | нет |
| L05 | shield | 1523 | 53 | 51 | 1.04 | FAIL | нет |
| L05 | spitter | 862 | 45 | 34 | 1.09 | FAIL | нет |
| L05 | toxic | 1092 | 45 | 40 | 1.21 | FAIL | нет |
| L05 | tank | 1364 | 60 | 39 | 1.04 | FAIL | нет |
| L05 | buffer | 960 | 45 | 39 | 1.04 | FAIL | нет |
| L05 | zombie | 910 | 45 | 41 | 1.09 | FAIL | нет |
| L05 | burrower | 908 | 45 | 33 | 1.07 | FAIL | нет |
| L05 | collector | 896 | 45 | 34 | 1.01 | FAIL | нет |
| L05 | wasp | 267 | 38 | 18 | 2.12 | PASS | нет |
| L05 | resonator | 1218 | 46 | 45 | 1.23 | FAIL | нет |
| L06 | shield | 1543 | 53 | 51 | 1.9 | FAIL | нет |
| L06 | spitter | 862 | 45 | 34 | 1.61 | FAIL | нет |
| L06 | toxic | 1092 | 45 | 40 | 1.52 | FAIL | нет |
| L06 | tank | 1371 | 60 | 39 | 1.81 | FAIL | нет |
| L06 | buffer | 960 | 45 | 39 | 1.84 | FAIL | нет |
| L06 | zombie | 914 | 45 | 41 | 1.58 | FAIL | нет |
| L06 | burrower | 908 | 45 | 33 | 1.67 | FAIL | нет |
| L06 | collector | 852 | 45 | 33 | 1.77 | FAIL | нет |
| L06 | wasp | 322 | 31 | 30 | 1.11 | FAIL | нет |
| L06 | resonator | 1221 | 46 | 45 | 1.57 | FAIL | нет |
| L07 | shield | 1528 | 53 | 51 | 1.03 | FAIL | нет |
| L07 | spitter | 861 | 45 | 34 | 1.1 | FAIL | нет |
| L07 | toxic | 1090 | 45 | 40 | 1.22 | FAIL | нет |
| L07 | tank | 1366 | 60 | 39 | 1.04 | FAIL | нет |
| L07 | buffer | 956 | 45 | 39 | 1.04 | FAIL | нет |
| L07 | zombie | 910 | 45 | 41 | 1.09 | FAIL | нет |
| L07 | burrower | 907 | 45 | 33 | 1.08 | FAIL | нет |
| L07 | collector | 896 | 45 | 34 | 1.01 | FAIL | нет |
| L07 | wasp | 272 | 37 | 17 | 2.15 | PASS | нет |
| L07 | resonator | 1219 | 46 | 45 | 1.23 | FAIL | нет |
| L08 | shield | 1543 | 53 | 51 | 1.52 | FAIL | нет |
| L08 | spitter | 862 | 45 | 34 | 1.3 | FAIL | нет |
| L08 | toxic | 1091 | 45 | 40 | 1.21 | FAIL | нет |
| L08 | tank | 1371 | 60 | 39 | 1.47 | FAIL | нет |
| L08 | buffer | 960 | 45 | 39 | 1.48 | FAIL | нет |
| L08 | zombie | 914 | 45 | 41 | 1.29 | FAIL | нет |
| L08 | burrower | 908 | 45 | 33 | 1.34 | FAIL | нет |
| L08 | collector | 852 | 45 | 33 | 1.44 | FAIL | нет |
| L08 | wasp | 312 | 31 | 29 | 1.43 | FAIL | нет |
| L08 | resonator | 1323 | 46 | 49 | 1.19 | FAIL | нет |
| L09 | shield | 1536 | 53 | 51 | 1.05 | FAIL | нет |
| L09 | spitter | 862 | 45 | 34 | 1.08 | FAIL | нет |
| L09 | toxic | 1092 | 45 | 40 | 1.21 | FAIL | нет |
| L09 | tank | 1368 | 60 | 39 | 1.05 | FAIL | нет |
| L09 | buffer | 959 | 45 | 39 | 1.05 | FAIL | нет |
| L09 | zombie | 913 | 45 | 41 | 1.08 | FAIL | нет |
| L09 | burrower | 907 | 45 | 33 | 1.06 | FAIL | нет |
| L09 | collector | 896 | 45 | 34 | 1.01 | FAIL | нет |
| L09 | wasp | 268 | 38 | 18 | 2.09 | PASS | нет |
| L09 | resonator | 1321 | 46 | 49 | 1.25 | FAIL | нет |
| L10 | shield | 1542 | 53 | 51 | 1.21 | FAIL | нет |
| L10 | spitter | 861 | 45 | 34 | 1.05 | FAIL | нет |
| L10 | toxic | 1092 | 45 | 40 | 1.05 | FAIL | нет |
| L10 | tank | 1370 | 60 | 39 | 1.19 | FAIL | нет |
| L10 | buffer | 960 | 45 | 39 | 1.2 | FAIL | нет |
| L10 | zombie | 911 | 45 | 41 | 1.05 | FAIL | нет |
| L10 | burrower | 926 | 45 | 33 | 1.09 | FAIL | нет |
| L10 | collector | 850 | 45 | 33 | 1.1 | FAIL | нет |
| L10 | wasp | 270 | 37 | 17 | 1.79 | FAIL | нет |
| L10 | resonator | 1217 | 46 | 45 | 1.05 | FAIL | нет |

Тень исключена из маски (отличие L*.png от L*_ns.png), пикс.:

| L01 | L02 | L03 | L04 | L05 | L06 | L07 | L08 | L09 | L10 |
|---|---|---|---|---|---|---|---|---|---|
| 300 | 300 | 300 | 300 | 300 | 300 | 300 | 300 | 300 | 300 |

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
| L01 | burrower | 904 | 45 | 33 | 1.01 | FAIL | нет |
| L01 | collector | 884 | 45 | 33 | 1.19 | FAIL | нет |
| L01 | wasp | 305 | 31 | 29 | 1.75 | FAIL | нет |
| L01 | resonator | 1215 | 46 | 45 | 1.03 | FAIL | нет |
| L02 | shield | 1543 | 53 | 51 | 1.11 | FAIL | нет |
| L02 | spitter | 861 | 45 | 34 | 1.33 | FAIL | нет |
| L02 | toxic | 1079 | 45 | 40 | 1.2 | FAIL | нет |
| L02 | tank | 1370 | 60 | 39 | 1.85 | FAIL | нет |
| L02 | buffer | 960 | 45 | 39 | 1.47 | FAIL | нет |
| L02 | zombie | 911 | 45 | 41 | 1.08 | FAIL | нет |
| L02 | burrower | 907 | 45 | 33 | 1.27 | FAIL | нет |
| L02 | collector | 897 | 45 | 34 | 1.27 | FAIL | нет |
| L02 | wasp | 312 | 31 | 29 | 1.12 | FAIL | нет |
| L02 | resonator | 1323 | 46 | 49 | 1.91 | FAIL | нет |
| L03 | shield | 1542 | 53 | 51 | 1.25 | FAIL | нет |
| L03 | spitter | 860 | 45 | 34 | 1.14 | FAIL | нет |
| L03 | toxic | 1087 | 45 | 40 | 1.06 | FAIL | нет |
| L03 | tank | 1367 | 60 | 39 | 1.06 | FAIL | нет |
| L03 | buffer | 954 | 45 | 39 | 1.18 | FAIL | нет |
| L03 | zombie | 911 | 45 | 41 | 1.05 | FAIL | нет |
| L03 | burrower | 900 | 45 | 33 | 1.02 | FAIL | нет |
| L03 | collector | 897 | 45 | 34 | 1.07 | FAIL | нет |
| L03 | wasp | 322 | 31 | 30 | 2.49 | PASS | нет |
| L03 | resonator | 1322 | 46 | 49 | 1.19 | FAIL | нет |
| L04 | shield | 1535 | 53 | 51 | 1.48 | FAIL | нет |
| L04 | spitter | 827 | 45 | 34 | 1.17 | FAIL | нет |
| L04 | toxic | 1080 | 45 | 40 | 1.09 | FAIL | нет |
| L04 | tank | 1360 | 60 | 39 | 1.42 | FAIL | нет |
| L04 | buffer | 960 | 45 | 39 | 1.04 | FAIL | нет |
| L04 | zombie | 909 | 45 | 41 | 1.05 | FAIL | нет |
| L04 | burrower | 925 | 45 | 33 | 1.04 | FAIL | нет |
| L04 | collector | 891 | 45 | 33 | 1.02 | FAIL | нет |
| L04 | wasp | 309 | 31 | 29 | 1.44 | FAIL | нет |
| L04 | resonator | 1220 | 46 | 45 | 1.05 | FAIL | нет |
| L05 | shield | 1533 | 53 | 51 | 1.42 | FAIL | нет |
| L05 | spitter | 862 | 45 | 34 | 1.08 | FAIL | нет |
| L05 | toxic | 1092 | 45 | 40 | 1.09 | FAIL | нет |
| L05 | tank | 1364 | 60 | 39 | 1.26 | FAIL | нет |
| L05 | buffer | 955 | 45 | 39 | 1.14 | FAIL | нет |
| L05 | zombie | 911 | 45 | 41 | 1.12 | FAIL | нет |
| L05 | burrower | 903 | 45 | 33 | 1.1 | FAIL | нет |
| L05 | collector | 897 | 45 | 34 | 1.43 | FAIL | нет |
| L05 | wasp | 268 | 38 | 18 | 1.42 | FAIL | нет |
| L05 | resonator | 1221 | 46 | 45 | 1.05 | FAIL | нет |
| L06 | shield | 1542 | 53 | 51 | 1.89 | FAIL | нет |
| L06 | spitter | 862 | 45 | 34 | 1.15 | FAIL | нет |
| L06 | toxic | 1089 | 45 | 40 | 1.31 | FAIL | нет |
| L06 | tank | 1368 | 60 | 39 | 1.52 | FAIL | нет |
| L06 | buffer | 957 | 45 | 39 | 1.05 | FAIL | нет |
| L06 | zombie | 903 | 45 | 41 | 1.28 | FAIL | нет |
| L06 | burrower | 904 | 45 | 33 | 1.31 | FAIL | нет |
| L06 | collector | 850 | 45 | 33 | 1.32 | FAIL | нет |
| L06 | wasp | 322 | 31 | 30 | 1.08 | FAIL | нет |
| L06 | resonator | 1216 | 46 | 45 | 1.11 | FAIL | нет |
| L07 | shield | 1543 | 53 | 51 | 1.98 | FAIL | нет |
| L07 | spitter | 861 | 45 | 34 | 1.27 | FAIL | нет |
| L07 | toxic | 1092 | 45 | 40 | 2.04 | PASS | нет |
| L07 | tank | 1368 | 60 | 39 | 1.35 | FAIL | нет |
| L07 | buffer | 959 | 45 | 39 | 2.41 | PASS | нет |
| L07 | zombie | 914 | 45 | 41 | 2.04 | PASS | нет |
| L07 | burrower | 908 | 45 | 33 | 1.95 | FAIL | нет |
| L07 | collector | 893 | 45 | 34 | 1.39 | FAIL | нет |
| L07 | wasp | 272 | 37 | 17 | 2.05 | PASS | нет |
| L07 | resonator | 1215 | 46 | 45 | 1.04 | FAIL | нет |
| L08 | shield | 1540 | 53 | 51 | 1.8 | FAIL | нет |
| L08 | spitter | 858 | 45 | 34 | 1.62 | FAIL | нет |
| L08 | toxic | 1092 | 45 | 40 | 1.98 | FAIL | нет |
| L08 | tank | 1366 | 60 | 39 | 2.27 | PASS | нет |
| L08 | buffer | 955 | 45 | 39 | 1.07 | FAIL | нет |
| L08 | zombie | 914 | 45 | 41 | 2.97 | PASS | нет |
| L08 | burrower | 907 | 45 | 33 | 1.72 | FAIL | нет |
| L08 | collector | 851 | 45 | 33 | 2.43 | PASS | нет |
| L08 | wasp | 312 | 31 | 29 | 1.38 | FAIL | нет |
| L08 | resonator | 1323 | 46 | 49 | 2.29 | PASS | нет |
| L09 | shield | 1541 | 53 | 51 | 1.79 | FAIL | нет |
| L09 | spitter | 859 | 45 | 34 | 1.25 | FAIL | нет |
| L09 | toxic | 1091 | 45 | 40 | 2.23 | PASS | нет |
| L09 | tank | 1368 | 60 | 39 | 1.65 | FAIL | нет |
| L09 | buffer | 960 | 45 | 39 | 2.22 | PASS | нет |
| L09 | zombie | 913 | 45 | 41 | 2.01 | PASS | нет |
| L09 | burrower | 908 | 45 | 33 | 2.0 | FAIL | нет |
| L09 | collector | 896 | 45 | 34 | 1.69 | FAIL | нет |
| L09 | wasp | 270 | 38 | 18 | 1.27 | FAIL | нет |
| L09 | resonator | 1319 | 46 | 49 | 1.72 | FAIL | нет |
| L10 | shield | 1539 | 53 | 51 | 1.95 | FAIL | нет |
| L10 | spitter | 861 | 45 | 34 | 1.8 | FAIL | нет |
| L10 | toxic | 1092 | 45 | 40 | 2.26 | PASS | нет |
| L10 | tank | 1366 | 60 | 39 | 2.29 | PASS | нет |
| L10 | buffer | 954 | 45 | 39 | 1.33 | FAIL | нет |
| L10 | zombie | 914 | 45 | 41 | 2.78 | PASS | нет |
| L10 | burrower | 921 | 45 | 33 | 1.66 | FAIL | нет |
| L10 | collector | 851 | 45 | 33 | 2.3 | PASS | нет |
| L10 | wasp | 271 | 37 | 17 | 1.67 | FAIL | нет |
| L10 | resonator | 1221 | 46 | 45 | 2.47 | PASS | нет |

Тень исключена из маски (отличие L*.png от L*_ns.png), пикс.:

| L01 | L02 | L03 | L04 | L05 | L06 | L07 | L08 | L09 | L10 |
|---|---|---|---|---|---|---|---|---|---|
| 300 | 300 | 300 | 300 | 300 | 300 | 300 | 300 | 300 | 300 |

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
| L01 | burrower | 5.28 | PASS | 1.0 | 40 | PASS |
| L01 | charge | 3.83 | PASS | 0.835 | 120 | PASS |
| L01 | nova | 4.5 | PASS | 1.0 | 30 | PASS |
| L01 | resonator | 8.29 | PASS | 1.0 | 30 | PASS |
| L01 | summon | 4.5 | PASS | 1.0 | 30 | PASS |
| L01 | wasp | 3.37 | PASS | 1.0 | 40 | PASS |
| L02 | burrower | 5.28 | PASS | 1.0 | 40 | PASS |
| L02 | charge | 3.79 | PASS | 0.834 | 120 | PASS |
| L02 | nova | 4.36 | PASS | 1.0 | 30 | PASS |
| L02 | resonator | 8.16 | PASS | 1.0 | 30 | PASS |
| L02 | summon | 4.51 | PASS | 1.0 | 30 | PASS |
| L02 | wasp | 3.42 | PASS | 1.0 | 40 | PASS |
| L03 | burrower | 3.88 | PASS | 1.0 | 40 | PASS |
| L03 | charge | 2.98 | PASS | 0.834 | 120 | PASS |
| L03 | nova | 3.15 | PASS | 1.0 | 30 | PASS |
| L03 | resonator | 5.87 | PASS | 1.0 | 30 | PASS |
| L03 | summon | 3.22 | PASS | 1.0 | 30 | PASS |
| L03 | wasp | 2.69 | PASS | 1.0 | 40 | PASS |
| L04 | burrower | 5.46 | PASS | 1.0 | 40 | PASS |
| L04 | charge | 3.9 | PASS | 0.834 | 120 | PASS |
| L04 | nova | 4.65 | PASS | 1.0 | 30 | PASS |
| L04 | resonator | 8.59 | PASS | 1.0 | 30 | PASS |
| L04 | summon | 4.67 | PASS | 1.0 | 30 | PASS |
| L04 | wasp | 3.43 | PASS | 1.0 | 40 | PASS |
| L05 | burrower | 5.84 | PASS | 1.0 | 40 | PASS |
| L05 | charge | 4.12 | PASS | 0.837 | 120 | PASS |
| L05 | nova | 5.0 | PASS | 1.0 | 30 | PASS |
| L05 | resonator | 9.21 | PASS | 1.0 | 30 | PASS |
| L05 | summon | 5.0 | PASS | 1.0 | 30 | PASS |
| L05 | wasp | 3.55 | PASS | 1.0 | 40 | PASS |
| L06 | burrower | 2.94 | PASS | 1.0 | 40 | PASS |
| L06 | charge | 2.27 | PASS | 0.834 | 120 | PASS |
| L06 | nova | 2.42 | PASS | 1.0 | 30 | PASS |
| L06 | resonator | 4.34 | PASS | 1.0 | 30 | PASS |
| L06 | summon | 2.4 | PASS | 1.0 | 30 | PASS |
| L06 | wasp | 2.21 | PASS | 1.0 | 40 | PASS |
| L07 | burrower | 5.76 | PASS | 1.0 | 40 | PASS |
| L07 | charge | 4.1 | PASS | 0.837 | 120 | PASS |
| L07 | nova | 5.0 | PASS | 1.0 | 30 | PASS |
| L07 | resonator | 9.21 | PASS | 1.0 | 30 | PASS |
| L07 | summon | 5.01 | PASS | 1.0 | 30 | PASS |
| L07 | wasp | 3.6 | PASS | 1.0 | 40 | PASS |
| L08 | burrower | 3.89 | PASS | 1.0 | 40 | PASS |
| L08 | charge | 3.18 | PASS | 0.834 | 120 | PASS |
| L08 | nova | 3.23 | PASS | 1.0 | 30 | PASS |
| L08 | resonator | 5.75 | PASS | 1.0 | 30 | PASS |
| L08 | summon | 3.17 | PASS | 1.0 | 30 | PASS |
| L08 | wasp | 2.97 | PASS | 1.0 | 40 | PASS |
| L09 | burrower | 5.79 | PASS | 1.0 | 40 | PASS |
| L09 | charge | 4.09 | PASS | 0.836 | 120 | PASS |
| L09 | nova | 4.96 | PASS | 1.0 | 30 | PASS |
| L09 | resonator | 9.13 | PASS | 1.0 | 30 | PASS |
| L09 | summon | 4.96 | PASS | 1.0 | 30 | PASS |
| L09 | wasp | 3.53 | PASS | 1.0 | 40 | PASS |
| L10 | burrower | 4.93 | PASS | 1.0 | 40 | PASS |
| L10 | charge | 3.61 | PASS | 0.835 | 120 | PASS |
| L10 | nova | 4.16 | PASS | 1.0 | 30 | PASS |
| L10 | resonator | 7.68 | PASS | 1.0 | 30 | PASS |
| L10 | summon | 4.18 | PASS | 1.0 | 30 | PASS |
| L10 | wasp | 3.28 | PASS | 1.0 | 40 | PASS |

## Телеграфы (пиксельно): after

| уровень | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|
| L01 | burrower | 3.88 | PASS | 1.0 | 40 | PASS |
| L01 | charge | 3.08 | PASS | 0.84 | 120 | PASS |
| L01 | nova | 3.51 | PASS | 1.0 | 30 | PASS |
| L01 | resonator | 7.0 | PASS | 1.0 | 30 | PASS |
| L01 | summon | 3.6 | PASS | 1.0 | 30 | PASS |
| L01 | wasp | 2.94 | PASS | 1.0 | 40 | PASS |
| L02 | burrower | 2.34 | PASS | 1.0 | 40 | PASS |
| L02 | charge | 1.68 | FAIL | 0.834 | 120 | FAIL |
| L02 | nova | 1.96 | FAIL | 1.0 | 30 | FAIL |
| L02 | resonator | 4.08 | PASS | 1.0 | 30 | PASS |
| L02 | summon | 2.23 | PASS | 1.0 | 30 | PASS |
| L02 | wasp | 1.61 | FAIL | 1.0 | 40 | FAIL |
| L03 | burrower | 3.65 | PASS | 1.0 | 40 | PASS |
| L03 | charge | 2.54 | PASS | 0.834 | 120 | PASS |
| L03 | nova | 3.46 | PASS | 1.0 | 30 | PASS |
| L03 | resonator | 6.79 | PASS | 1.0 | 30 | PASS |
| L03 | summon | 3.45 | PASS | 1.0 | 30 | PASS |
| L03 | wasp | 2.49 | PASS | 1.0 | 40 | PASS |
| L04 | burrower | 3.79 | PASS | 1.0 | 40 | PASS |
| L04 | charge | 2.45 | PASS | 0.837 | 120 | PASS |
| L04 | nova | 3.35 | PASS | 1.0 | 30 | PASS |
| L04 | resonator | 6.64 | PASS | 1.0 | 30 | PASS |
| L04 | summon | 3.51 | PASS | 1.0 | 30 | PASS |
| L04 | wasp | 2.8 | PASS | 1.0 | 40 | PASS |
| L05 | burrower | 3.89 | PASS | 1.0 | 40 | PASS |
| L05 | charge | 2.52 | PASS | 0.835 | 120 | PASS |
| L05 | nova | 3.14 | PASS | 1.0 | 30 | PASS |
| L05 | resonator | 6.43 | PASS | 1.0 | 30 | PASS |
| L05 | summon | 3.41 | PASS | 1.0 | 30 | PASS |
| L05 | wasp | 2.79 | PASS | 1.0 | 40 | PASS |
| L06 | burrower | 2.93 | PASS | 1.0 | 40 | PASS |
| L06 | charge | 1.85 | FAIL | 0.834 | 120 | FAIL |
| L06 | nova | 2.42 | PASS | 1.0 | 30 | PASS |
| L06 | resonator | 5.31 | PASS | 1.0 | 30 | PASS |
| L06 | summon | 2.84 | PASS | 1.0 | 30 | PASS |
| L06 | wasp | 2.02 | PASS | 1.0 | 40 | PASS |
| L07 | burrower | 1.72 | FAIL | 1.0 | 40 | FAIL |
| L07 | charge | 1.23 | FAIL | 0.834 | 120 | FAIL |
| L07 | nova | 1.52 | FAIL | 1.0 | 30 | FAIL |
| L07 | resonator | 3.16 | PASS | 1.0 | 30 | PASS |
| L07 | summon | 1.5 | FAIL | 1.0 | 30 | FAIL |
| L07 | wasp | 1.28 | FAIL | 1.0 | 40 | FAIL |
| L08 | burrower | 1.23 | FAIL | 1.0 | 40 | FAIL |
| L08 | charge | 1.0 | FAIL | 0.834 | 120 | FAIL |
| L08 | nova | 1.01 | FAIL | 1.0 | 30 | FAIL |
| L08 | resonator | 2.26 | PASS | 1.0 | 30 | PASS |
| L08 | summon | 1.18 | FAIL | 1.0 | 30 | FAIL |
| L08 | wasp | 1.0 | FAIL | 1.0 | 40 | FAIL |
| L09 | burrower | 1.92 | FAIL | 1.0 | 40 | FAIL |
| L09 | charge | 1.49 | FAIL | 0.834 | 120 | FAIL |
| L09 | nova | 1.67 | FAIL | 1.0 | 30 | FAIL |
| L09 | resonator | 2.99 | PASS | 1.0 | 30 | PASS |
| L09 | summon | 1.63 | FAIL | 1.0 | 30 | FAIL |
| L09 | wasp | 1.45 | FAIL | 1.0 | 40 | FAIL |
| L10 | burrower | 1.28 | FAIL | 1.0 | 40 | FAIL |
| L10 | charge | 1.05 | FAIL | 0.834 | 120 | FAIL |
| L10 | nova | 1.29 | FAIL | 1.0 | 30 | FAIL |
| L10 | resonator | 2.46 | PASS | 1.0 | 30 | PASS |
| L10 | summon | 1.33 | FAIL | 1.0 | 30 | FAIL |
| L10 | wasp | 1.05 | FAIL | 1.0 | 40 | FAIL |

## Итог

- спрайты before: строк 100, FAIL 94; спилл/перекрытие FAIL 0.
- спрайты after: строк 100, FAIL 83; спилл/перекрытие FAIL 0.
- телеграфы before: строк 60, FAIL 0, артефакт раскладки 0.
- телеграфы after: строк 60, FAIL 24, артефакт раскладки 0.

