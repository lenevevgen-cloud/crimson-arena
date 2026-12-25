# Чек-скрипт визуала, slice2 (W1.2)

Порог контраста спрайта: ≥ 2.0:1 (WCAG). Маска: |Δ| ≥ 12; окно слота ±64 px.
Телеграф: контраст ключевого цвета ≥ 2.0:1; видимая доля ≥ 80%; строки с долей ниже порога и перекрытием только от соседей пробной раскладки — «артефакт раскладки, не FAIL».

## Спрайты: before

| уровень | тип | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касание края кадра |
|---|---|---|---|---|---|---|---|
| L01 | shield | 1422 | 43 | 42 | 4.53 | PASS | нет |
| L01 | spitter | 862 | 44 | 41 | 6.02 | PASS | нет |
| L01 | toxic | 1392 | 45 | 45 | 5.36 | PASS | нет |
| L01 | tank | 1047 | 42 | 38 | 5.07 | PASS | нет |
| L01 | buffer | 1169 | 41 | 45 | 5.97 | PASS | нет |
| L01 | zombie | 1401 | 50 | 44 | 1.49 | FAIL | нет |
| L01 | burrower | 916 | 55 | 26 | 2.59 | PASS | нет |
| L01 | collector | 780 | 32 | 32 | 1.56 | FAIL | нет |
| L01 | wasp | 622 | 39 | 26 | 2.73 | PASS | нет |
| L01 | resonator | 804 | 35 | 32 | 1.7 | FAIL | нет |
| L02 | shield | 1422 | 43 | 42 | 4.53 | PASS | нет |
| L02 | spitter | 873 | 44 | 41 | 5.91 | PASS | нет |
| L02 | toxic | 1392 | 45 | 45 | 5.39 | PASS | нет |
| L02 | tank | 1047 | 42 | 38 | 5.06 | PASS | нет |
| L02 | buffer | 1169 | 41 | 45 | 6.01 | PASS | нет |
| L02 | zombie | 1401 | 50 | 44 | 1.49 | FAIL | нет |
| L02 | burrower | 916 | 55 | 26 | 2.58 | PASS | нет |
| L02 | collector | 780 | 32 | 32 | 1.56 | FAIL | нет |
| L02 | wasp | 629 | 39 | 27 | 2.78 | PASS | нет |
| L02 | resonator | 804 | 35 | 32 | 1.68 | FAIL | нет |
| L03 | shield | 1422 | 43 | 42 | 3.25 | PASS | нет |
| L03 | spitter | 902 | 44 | 41 | 4.04 | PASS | нет |
| L03 | toxic | 1392 | 45 | 45 | 3.85 | PASS | нет |
| L03 | tank | 1047 | 42 | 38 | 3.6 | PASS | нет |
| L03 | buffer | 1169 | 41 | 45 | 4.29 | PASS | нет |
| L03 | zombie | 1401 | 50 | 44 | 1.12 | FAIL | нет |
| L03 | burrower | 916 | 55 | 26 | 1.8 | FAIL | нет |
| L03 | collector | 780 | 32 | 32 | 1.11 | FAIL | нет |
| L03 | wasp | 627 | 39 | 26 | 2.03 | PASS | нет |
| L03 | resonator | 804 | 35 | 32 | 1.18 | FAIL | нет |
| L04 | shield | 1422 | 43 | 42 | 4.7 | PASS | нет |
| L04 | spitter | 902 | 44 | 41 | 5.8 | PASS | нет |
| L04 | toxic | 1392 | 45 | 45 | 5.59 | PASS | нет |
| L04 | tank | 1047 | 42 | 38 | 5.26 | PASS | нет |
| L04 | buffer | 1169 | 41 | 45 | 6.18 | PASS | нет |
| L04 | zombie | 1401 | 50 | 44 | 1.54 | FAIL | нет |
| L04 | burrower | 916 | 55 | 26 | 2.68 | PASS | нет |
| L04 | collector | 780 | 32 | 32 | 1.62 | FAIL | нет |
| L04 | wasp | 622 | 39 | 26 | 2.83 | PASS | нет |
| L04 | resonator | 804 | 35 | 32 | 1.75 | FAIL | нет |
| L05 | shield | 1422 | 43 | 42 | 5.05 | PASS | нет |
| L05 | spitter | 901 | 44 | 41 | 6.29 | PASS | нет |
| L05 | toxic | 1392 | 45 | 45 | 6.02 | PASS | нет |
| L05 | tank | 1047 | 42 | 38 | 5.67 | PASS | нет |
| L05 | buffer | 1169 | 41 | 45 | 6.68 | PASS | нет |
| L05 | zombie | 1401 | 50 | 44 | 1.64 | FAIL | нет |
| L05 | burrower | 916 | 55 | 26 | 2.87 | PASS | нет |
| L05 | collector | 780 | 32 | 32 | 1.73 | FAIL | нет |
| L05 | wasp | 623 | 38 | 25 | 3.01 | PASS | нет |
| L05 | resonator | 804 | 35 | 32 | 1.89 | FAIL | нет |
| L06 | shield | 1422 | 43 | 42 | 2.37 | PASS | нет |
| L06 | spitter | 902 | 44 | 41 | 2.96 | PASS | нет |
| L06 | toxic | 1392 | 45 | 45 | 2.8 | PASS | нет |
| L06 | tank | 1047 | 42 | 38 | 2.63 | PASS | нет |
| L06 | buffer | 1169 | 41 | 45 | 3.14 | PASS | нет |
| L06 | zombie | 1401 | 50 | 44 | 1.16 | FAIL | нет |
| L06 | burrower | 916 | 55 | 26 | 1.34 | FAIL | нет |
| L06 | collector | 780 | 32 | 32 | 1.24 | FAIL | нет |
| L06 | wasp | 628 | 39 | 26 | 1.57 | FAIL | нет |
| L06 | resonator | 804 | 35 | 32 | 1.14 | FAIL | нет |
| L07 | shield | 1422 | 43 | 42 | 5.1 | PASS | нет |
| L07 | spitter | 902 | 44 | 41 | 6.33 | PASS | нет |
| L07 | toxic | 1392 | 45 | 45 | 6.02 | PASS | нет |
| L07 | tank | 1047 | 42 | 38 | 5.57 | PASS | нет |
| L07 | buffer | 1169 | 41 | 45 | 6.69 | PASS | нет |
| L07 | zombie | 1401 | 50 | 44 | 1.64 | FAIL | нет |
| L07 | burrower | 916 | 55 | 26 | 2.88 | PASS | нет |
| L07 | collector | 780 | 32 | 32 | 1.73 | FAIL | нет |
| L07 | wasp | 624 | 39 | 26 | 3.02 | PASS | нет |
| L07 | resonator | 804 | 35 | 32 | 1.87 | FAIL | нет |
| L08 | shield | 1422 | 43 | 42 | 3.12 | PASS | нет |
| L08 | spitter | 902 | 44 | 41 | 3.88 | PASS | нет |
| L08 | toxic | 1392 | 45 | 45 | 3.71 | PASS | нет |
| L08 | tank | 1047 | 42 | 38 | 3.49 | PASS | нет |
| L08 | buffer | 1169 | 41 | 45 | 4.15 | PASS | нет |
| L08 | zombie | 1401 | 50 | 44 | 1.09 | FAIL | нет |
| L08 | burrower | 916 | 55 | 26 | 1.77 | FAIL | нет |
| L08 | collector | 780 | 32 | 32 | 1.07 | FAIL | нет |
| L08 | wasp | 628 | 39 | 27 | 2.01 | PASS | нет |
| L08 | resonator | 804 | 35 | 32 | 1.16 | FAIL | нет |
| L09 | shield | 1422 | 43 | 42 | 5.02 | PASS | нет |
| L09 | spitter | 902 | 44 | 41 | 6.21 | PASS | нет |
| L09 | toxic | 1392 | 45 | 45 | 5.99 | PASS | нет |
| L09 | tank | 1047 | 42 | 38 | 5.6 | PASS | нет |
| L09 | buffer | 1169 | 41 | 45 | 6.62 | PASS | нет |
| L09 | zombie | 1401 | 50 | 44 | 1.61 | FAIL | нет |
| L09 | burrower | 916 | 55 | 26 | 2.84 | PASS | нет |
| L09 | collector | 780 | 32 | 32 | 1.72 | FAIL | нет |
| L09 | wasp | 629 | 39 | 26 | 3.02 | PASS | нет |
| L09 | resonator | 804 | 35 | 32 | 1.87 | FAIL | нет |
| L10 | shield | 1422 | 43 | 42 | 4.21 | PASS | нет |
| L10 | spitter | 902 | 44 | 41 | 5.2 | PASS | нет |
| L10 | toxic | 1392 | 45 | 45 | 4.98 | PASS | нет |
| L10 | tank | 1047 | 42 | 38 | 4.67 | PASS | нет |
| L10 | buffer | 1169 | 41 | 45 | 5.54 | PASS | нет |
| L10 | zombie | 1401 | 50 | 44 | 1.39 | FAIL | нет |
| L10 | burrower | 916 | 55 | 26 | 2.38 | PASS | нет |
| L10 | collector | 780 | 32 | 32 | 1.44 | FAIL | нет |
| L10 | wasp | 627 | 38 | 26 | 2.59 | PASS | нет |
| L10 | resonator | 804 | 35 | 32 | 1.57 | FAIL | нет |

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
| L01 | shield | 1422 | 43 | 42 | 4.53 | PASS | нет |
| L01 | spitter | 862 | 44 | 41 | 6.02 | PASS | нет |
| L01 | toxic | 1392 | 45 | 45 | 5.36 | PASS | нет |
| L01 | tank | 1047 | 42 | 38 | 5.07 | PASS | нет |
| L01 | buffer | 1169 | 41 | 45 | 5.97 | PASS | нет |
| L01 | zombie | 964 | 47 | 40 | 4.44 | PASS | нет |
| L01 | burrower | 575 | 36 | 21 | 4.03 | PASS | нет |
| L01 | collector | 1019 | 41 | 39 | 6.0 | PASS | нет |
| L01 | wasp | 1061 | 47 | 43 | 4.05 | PASS | нет |
| L01 | resonator | 902 | 36 | 34 | 6.44 | PASS | нет |
| L02 | shield | 1422 | 43 | 42 | 4.53 | PASS | нет |
| L02 | spitter | 873 | 44 | 41 | 5.91 | PASS | нет |
| L02 | toxic | 1392 | 45 | 45 | 5.39 | PASS | нет |
| L02 | tank | 1047 | 42 | 38 | 5.06 | PASS | нет |
| L02 | buffer | 1169 | 41 | 45 | 6.01 | PASS | нет |
| L02 | zombie | 964 | 47 | 40 | 4.42 | PASS | нет |
| L02 | burrower | 575 | 36 | 21 | 4.03 | PASS | нет |
| L02 | collector | 1037 | 43 | 39 | 5.96 | PASS | нет |
| L02 | wasp | 1061 | 47 | 43 | 4.05 | PASS | нет |
| L02 | resonator | 902 | 36 | 34 | 6.41 | PASS | нет |
| L03 | shield | 1422 | 43 | 42 | 3.25 | PASS | нет |
| L03 | spitter | 902 | 44 | 41 | 4.04 | PASS | нет |
| L03 | toxic | 1392 | 45 | 45 | 3.85 | PASS | нет |
| L03 | tank | 1047 | 42 | 38 | 3.6 | PASS | нет |
| L03 | buffer | 1169 | 41 | 45 | 4.29 | PASS | нет |
| L03 | zombie | 964 | 47 | 40 | 3.12 | PASS | нет |
| L03 | burrower | 575 | 36 | 21 | 2.85 | PASS | нет |
| L03 | collector | 1037 | 43 | 39 | 4.26 | PASS | нет |
| L03 | wasp | 1061 | 47 | 43 | 3.03 | PASS | нет |
| L03 | resonator | 902 | 36 | 34 | 4.51 | PASS | нет |
| L04 | shield | 1422 | 43 | 42 | 4.7 | PASS | нет |
| L04 | spitter | 902 | 44 | 41 | 5.8 | PASS | нет |
| L04 | toxic | 1392 | 45 | 45 | 5.59 | PASS | нет |
| L04 | tank | 1047 | 42 | 38 | 5.26 | PASS | нет |
| L04 | buffer | 1169 | 41 | 45 | 6.18 | PASS | нет |
| L04 | zombie | 964 | 47 | 40 | 4.6 | PASS | нет |
| L04 | burrower | 575 | 36 | 21 | 4.18 | PASS | нет |
| L04 | collector | 955 | 41 | 39 | 6.82 | PASS | нет |
| L04 | wasp | 1061 | 47 | 43 | 4.16 | PASS | нет |
| L04 | resonator | 902 | 36 | 34 | 6.66 | PASS | нет |
| L05 | shield | 1422 | 43 | 42 | 5.05 | PASS | нет |
| L05 | spitter | 901 | 44 | 41 | 6.29 | PASS | нет |
| L05 | toxic | 1392 | 45 | 45 | 6.02 | PASS | нет |
| L05 | tank | 1047 | 42 | 38 | 5.67 | PASS | нет |
| L05 | buffer | 1169 | 41 | 45 | 6.68 | PASS | нет |
| L05 | zombie | 964 | 47 | 40 | 4.95 | PASS | нет |
| L05 | burrower | 575 | 36 | 21 | 4.48 | PASS | нет |
| L05 | collector | 1037 | 43 | 39 | 6.62 | PASS | нет |
| L05 | wasp | 1044 | 47 | 41 | 4.53 | PASS | нет |
| L05 | resonator | 902 | 36 | 34 | 7.17 | PASS | нет |
| L06 | shield | 1422 | 43 | 42 | 2.37 | PASS | нет |
| L06 | spitter | 902 | 44 | 41 | 2.96 | PASS | нет |
| L06 | toxic | 1392 | 45 | 45 | 2.8 | PASS | нет |
| L06 | tank | 1047 | 42 | 38 | 2.63 | PASS | нет |
| L06 | buffer | 1169 | 41 | 45 | 3.14 | PASS | нет |
| L06 | zombie | 964 | 47 | 40 | 2.31 | PASS | нет |
| L06 | burrower | 575 | 36 | 21 | 2.09 | PASS | нет |
| L06 | collector | 1019 | 41 | 39 | 3.08 | PASS | нет |
| L06 | wasp | 1061 | 47 | 43 | 2.36 | PASS | нет |
| L06 | resonator | 902 | 36 | 34 | 3.31 | PASS | нет |
| L07 | shield | 1422 | 43 | 42 | 5.1 | PASS | нет |
| L07 | spitter | 902 | 44 | 41 | 6.33 | PASS | нет |
| L07 | toxic | 1392 | 45 | 45 | 6.02 | PASS | нет |
| L07 | tank | 1047 | 42 | 38 | 5.57 | PASS | нет |
| L07 | buffer | 1169 | 41 | 45 | 6.69 | PASS | нет |
| L07 | zombie | 964 | 47 | 40 | 4.96 | PASS | нет |
| L07 | burrower | 575 | 36 | 21 | 4.5 | PASS | нет |
| L07 | collector | 1037 | 43 | 39 | 6.58 | PASS | нет |
| L07 | wasp | 1089 | 47 | 46 | 4.29 | PASS | нет |
| L07 | resonator | 902 | 36 | 34 | 7.14 | PASS | нет |
| L08 | shield | 1422 | 43 | 42 | 3.12 | PASS | нет |
| L08 | spitter | 902 | 44 | 41 | 3.88 | PASS | нет |
| L08 | toxic | 1392 | 45 | 45 | 3.71 | PASS | нет |
| L08 | tank | 1047 | 42 | 38 | 3.49 | PASS | нет |
| L08 | buffer | 1169 | 41 | 45 | 4.15 | PASS | нет |
| L08 | zombie | 964 | 47 | 40 | 3.05 | PASS | нет |
| L08 | burrower | 575 | 36 | 21 | 2.78 | PASS | нет |
| L08 | collector | 1019 | 41 | 39 | 4.11 | PASS | нет |
| L08 | wasp | 1061 | 47 | 43 | 2.96 | PASS | нет |
| L08 | resonator | 902 | 36 | 34 | 4.41 | PASS | нет |
| L09 | shield | 1422 | 43 | 42 | 5.02 | PASS | нет |
| L09 | spitter | 902 | 44 | 41 | 6.21 | PASS | нет |
| L09 | toxic | 1392 | 45 | 45 | 5.99 | PASS | нет |
| L09 | tank | 1047 | 42 | 38 | 5.6 | PASS | нет |
| L09 | buffer | 1169 | 41 | 45 | 6.62 | PASS | нет |
| L09 | zombie | 964 | 47 | 40 | 4.9 | PASS | нет |
| L09 | burrower | 575 | 36 | 21 | 4.45 | PASS | нет |
| L09 | collector | 1037 | 43 | 39 | 6.6 | PASS | нет |
| L09 | wasp | 1044 | 47 | 41 | 4.49 | PASS | нет |
| L09 | resonator | 902 | 36 | 34 | 7.09 | PASS | нет |
| L10 | shield | 1422 | 43 | 42 | 4.21 | PASS | нет |
| L10 | spitter | 902 | 44 | 41 | 5.2 | PASS | нет |
| L10 | toxic | 1392 | 45 | 45 | 4.98 | PASS | нет |
| L10 | tank | 1047 | 42 | 38 | 4.67 | PASS | нет |
| L10 | buffer | 1169 | 41 | 45 | 5.54 | PASS | нет |
| L10 | zombie | 964 | 47 | 40 | 4.1 | PASS | нет |
| L10 | burrower | 575 | 36 | 21 | 3.72 | PASS | нет |
| L10 | collector | 982 | 40 | 39 | 5.71 | PASS | нет |
| L10 | wasp | 1089 | 47 | 46 | 3.65 | PASS | нет |
| L10 | resonator | 902 | 36 | 34 | 5.94 | PASS | нет |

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
| L01 | burrower | 5.51 | PASS | 1.0 | 40 | PASS |
| L01 | charge | 3.69 | PASS | 0.805 | 120 | PASS |
| L01 | nova | 4.56 | PASS | 1.0 | 30 | PASS |
| L01 | resonator | 8.33 | PASS | 1.0 | 30 | PASS |
| L01 | summon | 4.58 | PASS | 1.0 | 30 | PASS |
| L01 | wasp | 2.64 | PASS | 1.0 | 40 | PASS |
| L02 | burrower | 5.34 | PASS | 1.0 | 40 | PASS |
| L02 | charge | 3.68 | PASS | 0.805 | 120 | PASS |
| L02 | nova | 4.47 | PASS | 1.0 | 30 | PASS |
| L02 | resonator | 8.22 | PASS | 1.0 | 30 | PASS |
| L02 | summon | 4.53 | PASS | 1.0 | 30 | PASS |
| L02 | wasp | 2.69 | PASS | 1.0 | 40 | PASS |
| L03 | burrower | 3.89 | PASS | 1.0 | 40 | PASS |
| L03 | charge | 2.8 | PASS | 0.805 | 120 | PASS |
| L03 | nova | 3.21 | PASS | 1.0 | 30 | PASS |
| L03 | resonator | 5.87 | PASS | 1.0 | 30 | PASS |
| L03 | summon | 3.21 | PASS | 1.0 | 30 | PASS |
| L03 | wasp | 2.17 | PASS | 1.0 | 40 | PASS |
| L04 | burrower | 5.71 | PASS | 1.0 | 40 | PASS |
| L04 | charge | 3.85 | PASS | 0.805 | 120 | PASS |
| L04 | nova | 4.74 | PASS | 1.0 | 30 | PASS |
| L04 | resonator | 8.65 | PASS | 1.0 | 30 | PASS |
| L04 | summon | 4.71 | PASS | 1.0 | 30 | PASS |
| L04 | wasp | 2.74 | PASS | 1.0 | 40 | PASS |
| L05 | burrower | 6.09 | PASS | 1.0 | 40 | PASS |
| L05 | charge | 4.05 | PASS | 0.805 | 120 | PASS |
| L05 | nova | 5.07 | PASS | 1.0 | 30 | PASS |
| L05 | resonator | 9.27 | PASS | 1.0 | 30 | PASS |
| L05 | summon | 5.08 | PASS | 1.0 | 30 | PASS |
| L05 | wasp | 2.83 | PASS | 1.0 | 40 | PASS |
| L06 | burrower | 2.94 | PASS | 1.0 | 40 | PASS |
| L06 | charge | 2.28 | PASS | 0.805 | 120 | PASS |
| L06 | nova | 2.42 | PASS | 1.0 | 30 | PASS |
| L06 | resonator | 4.34 | PASS | 1.0 | 30 | PASS |
| L06 | summon | 2.4 | PASS | 1.0 | 30 | PASS |
| L06 | wasp | 2.21 | PASS | 1.0 | 40 | PASS |
| L07 | burrower | 6.06 | PASS | 1.0 | 40 | PASS |
| L07 | charge | 4.07 | PASS | 0.805 | 120 | PASS |
| L07 | nova | 5.07 | PASS | 1.0 | 30 | PASS |
| L07 | resonator | 9.23 | PASS | 1.0 | 30 | PASS |
| L07 | summon | 5.05 | PASS | 1.0 | 30 | PASS |
| L07 | wasp | 2.9 | PASS | 1.0 | 40 | PASS |
| L08 | burrower | 3.89 | PASS | 1.0 | 40 | PASS |
| L08 | charge | 3.18 | PASS | 0.805 | 120 | PASS |
| L08 | nova | 3.23 | PASS | 1.0 | 30 | PASS |
| L08 | resonator | 5.75 | PASS | 1.0 | 30 | PASS |
| L08 | summon | 3.17 | PASS | 1.0 | 30 | PASS |
| L08 | wasp | 2.97 | PASS | 1.0 | 40 | PASS |
| L09 | burrower | 6.07 | PASS | 1.0 | 40 | PASS |
| L09 | charge | 4.01 | PASS | 0.805 | 120 | PASS |
| L09 | nova | 5.04 | PASS | 1.0 | 30 | PASS |
| L09 | resonator | 9.18 | PASS | 1.0 | 30 | PASS |
| L09 | summon | 5.03 | PASS | 1.0 | 30 | PASS |
| L09 | wasp | 2.8 | PASS | 1.0 | 40 | PASS |
| L10 | burrower | 5.12 | PASS | 1.0 | 40 | PASS |
| L10 | charge | 3.54 | PASS | 0.805 | 120 | PASS |
| L10 | nova | 4.24 | PASS | 1.0 | 30 | PASS |
| L10 | resonator | 7.69 | PASS | 1.0 | 30 | PASS |
| L10 | summon | 4.24 | PASS | 1.0 | 30 | PASS |
| L10 | wasp | 2.6 | PASS | 1.0 | 40 | PASS |

## Телеграфы (пиксельно): after

| уровень | вид | контраст ключевого цвета (min) | порог 2:1 | видимая доля (min) | кейсов | статус |
|---|---|---|---|---|---|---|
| L01 | burrower | 5.51 | PASS | 1.0 | 40 | PASS |
| L01 | charge | 3.69 | PASS | 0.823 | 120 | PASS |
| L01 | nova | 4.56 | PASS | 1.0 | 30 | PASS |
| L01 | resonator | 8.33 | PASS | 1.0 | 30 | PASS |
| L01 | summon | 4.58 | PASS | 1.0 | 30 | PASS |
| L01 | wasp | 2.64 | PASS | 1.0 | 40 | PASS |
| L02 | burrower | 5.34 | PASS | 1.0 | 40 | PASS |
| L02 | charge | 3.68 | PASS | 0.823 | 120 | PASS |
| L02 | nova | 4.47 | PASS | 1.0 | 30 | PASS |
| L02 | resonator | 8.22 | PASS | 1.0 | 30 | PASS |
| L02 | summon | 4.53 | PASS | 1.0 | 30 | PASS |
| L02 | wasp | 2.69 | PASS | 1.0 | 40 | PASS |
| L03 | burrower | 3.89 | PASS | 1.0 | 40 | PASS |
| L03 | charge | 2.8 | PASS | 0.823 | 120 | PASS |
| L03 | nova | 3.21 | PASS | 1.0 | 30 | PASS |
| L03 | resonator | 5.87 | PASS | 1.0 | 30 | PASS |
| L03 | summon | 3.21 | PASS | 1.0 | 30 | PASS |
| L03 | wasp | 2.17 | PASS | 1.0 | 40 | PASS |
| L04 | burrower | 5.71 | PASS | 1.0 | 40 | PASS |
| L04 | charge | 3.85 | PASS | 0.823 | 120 | PASS |
| L04 | nova | 4.74 | PASS | 1.0 | 30 | PASS |
| L04 | resonator | 8.65 | PASS | 1.0 | 30 | PASS |
| L04 | summon | 4.71 | PASS | 1.0 | 30 | PASS |
| L04 | wasp | 2.74 | PASS | 1.0 | 40 | PASS |
| L05 | burrower | 6.09 | PASS | 1.0 | 40 | PASS |
| L05 | charge | 4.05 | PASS | 0.823 | 120 | PASS |
| L05 | nova | 5.07 | PASS | 1.0 | 30 | PASS |
| L05 | resonator | 9.27 | PASS | 1.0 | 30 | PASS |
| L05 | summon | 5.08 | PASS | 1.0 | 30 | PASS |
| L05 | wasp | 2.83 | PASS | 1.0 | 40 | PASS |
| L06 | burrower | 2.94 | PASS | 1.0 | 40 | PASS |
| L06 | charge | 2.28 | PASS | 0.823 | 120 | PASS |
| L06 | nova | 2.42 | PASS | 1.0 | 30 | PASS |
| L06 | resonator | 4.34 | PASS | 1.0 | 30 | PASS |
| L06 | summon | 2.4 | PASS | 1.0 | 30 | PASS |
| L06 | wasp | 2.21 | PASS | 1.0 | 40 | PASS |
| L07 | burrower | 6.06 | PASS | 1.0 | 40 | PASS |
| L07 | charge | 4.07 | PASS | 0.823 | 120 | PASS |
| L07 | nova | 5.07 | PASS | 1.0 | 30 | PASS |
| L07 | resonator | 9.23 | PASS | 1.0 | 30 | PASS |
| L07 | summon | 5.05 | PASS | 1.0 | 30 | PASS |
| L07 | wasp | 2.9 | PASS | 1.0 | 40 | PASS |
| L08 | burrower | 3.89 | PASS | 1.0 | 40 | PASS |
| L08 | charge | 3.18 | PASS | 0.823 | 120 | PASS |
| L08 | nova | 3.23 | PASS | 1.0 | 30 | PASS |
| L08 | resonator | 5.75 | PASS | 1.0 | 30 | PASS |
| L08 | summon | 3.17 | PASS | 1.0 | 30 | PASS |
| L08 | wasp | 2.97 | PASS | 1.0 | 40 | PASS |
| L09 | burrower | 6.07 | PASS | 1.0 | 40 | PASS |
| L09 | charge | 4.01 | PASS | 0.823 | 120 | PASS |
| L09 | nova | 5.04 | PASS | 1.0 | 30 | PASS |
| L09 | resonator | 9.18 | PASS | 1.0 | 30 | PASS |
| L09 | summon | 5.03 | PASS | 1.0 | 30 | PASS |
| L09 | wasp | 2.8 | PASS | 1.0 | 40 | PASS |
| L10 | burrower | 5.12 | PASS | 1.0 | 40 | PASS |
| L10 | charge | 3.54 | PASS | 0.823 | 120 | PASS |
| L10 | nova | 4.24 | PASS | 1.0 | 30 | PASS |
| L10 | resonator | 7.69 | PASS | 1.0 | 30 | PASS |
| L10 | summon | 4.24 | PASS | 1.0 | 30 | PASS |
| L10 | wasp | 2.6 | PASS | 1.0 | 40 | PASS |

## Итог

- спрайты before: строк 100, FAIL 34; спилл/перекрытие FAIL 0.
- спрайты after: строк 100, FAIL 0; спилл/перекрытие FAIL 0.
- телеграфы before: строк 60, FAIL 0, артефакт раскладки 0.
- телеграфы after: строк 60, FAIL 0, артефакт раскладки 0.

