# Чек-скрипт визуала, срез 1 (W1.2)

Порог контраста: ≥ 2.0:1 (WCAG), маска: |Δ| ≥ 12, окно слота: ±64 px.
Телеграф: статически — рисуется внутри Monster.draw только у boss: **да** (у типов среза телеграфа в Monster.draw нет; спрайт их не закрывает).


### before

| уровень | тип | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касается окна |
|---|---|---|---|---|---|---|---|
| L01 | shield | 3116 | 62 | 69 | 1.97 | FAIL | нет |
| L01 | spitter | 1665 | 46 | 47 | 2.72 | PASS | нет |
| L01 | toxic | 1439 | 45 | 45 | 1.94 | FAIL | нет |
| L01 | tank | 3143 | 66 | 60 | 1.25 | FAIL | нет |
| L01 | buffer | 1644 | 45 | 50 | 2.69 | PASS | нет |
| L01 | zombie | 1401 | 50 | 44 | 1.49 | FAIL | нет |
| L02 | shield | 2099 | 53 | 53 | 1.89 | FAIL | нет |
| L02 | spitter | 2176 | 52 | 57 | 2.82 | PASS | нет |
| L02 | toxic | 1439 | 45 | 45 | 1.94 | FAIL | нет |
| L02 | tank | 3143 | 66 | 60 | 1.26 | FAIL | нет |
| L02 | buffer | 1644 | 45 | 50 | 2.7 | PASS | нет |
| L02 | zombie | 1401 | 50 | 44 | 1.49 | FAIL | нет |
| L03 | shield | 2099 | 53 | 53 | 1.43 | FAIL | нет |
| L03 | spitter | 1665 | 46 | 47 | 2.04 | PASS | нет |
| L03 | toxic | 1439 | 45 | 45 | 1.47 | FAIL | нет |
| L03 | tank | 3143 | 66 | 60 | 1.07 | FAIL | нет |
| L03 | buffer | 1644 | 45 | 50 | 2.0 | PASS | нет |
| L03 | zombie | 1401 | 50 | 44 | 1.11 | FAIL | нет |
| L04 | shield | 2099 | 53 | 53 | 1.95 | FAIL | нет |
| L04 | spitter | 1665 | 46 | 47 | 2.8 | PASS | нет |
| L04 | toxic | 2176 | 52 | 57 | 2.42 | PASS | нет |
| L04 | tank | 3143 | 66 | 60 | 1.29 | FAIL | нет |
| L04 | buffer | 1644 | 45 | 50 | 2.78 | PASS | нет |
| L04 | zombie | 1401 | 50 | 44 | 1.53 | FAIL | нет |
| L05 | shield | 2099 | 53 | 53 | 2.07 | PASS | нет |
| L05 | spitter | 2176 | 52 | 57 | 2.71 | PASS | нет |
| L05 | toxic | 1964 | 52 | 57 | 2.82 | PASS | нет |
| L05 | tank | 3846 | 68 | 73 | 1.69 | FAIL | нет |
| L05 | buffer | 1644 | 45 | 50 | 2.97 | PASS | нет |
| L05 | zombie | 2314 | 55 | 59 | 2.16 | PASS | нет |
| L06 | shield | 2099 | 53 | 53 | 1.1 | FAIL | нет |
| L06 | spitter | 1665 | 46 | 47 | 1.56 | FAIL | нет |
| L06 | toxic | 2176 | 52 | 57 | 1.46 | FAIL | нет |
| L06 | tank | 3143 | 66 | 60 | 1.42 | FAIL | нет |
| L06 | buffer | 2176 | 52 | 57 | 1.64 | FAIL | нет |
| L06 | zombie | 1401 | 50 | 44 | 1.16 | FAIL | нет |
| L07 | shield | 2099 | 53 | 53 | 2.08 | PASS | нет |
| L07 | spitter | 1665 | 46 | 47 | 3.0 | PASS | нет |
| L07 | toxic | 1439 | 45 | 45 | 2.13 | PASS | нет |
| L07 | tank | 3143 | 66 | 60 | 1.36 | FAIL | нет |
| L07 | buffer | 2176 | 52 | 57 | 2.81 | PASS | нет |
| L07 | zombie | 1401 | 50 | 44 | 1.64 | FAIL | нет |
| L08 | shield | 2099 | 53 | 53 | 1.39 | FAIL | нет |
| L08 | spitter | 1665 | 46 | 47 | 1.98 | FAIL | нет |
| L08 | toxic | 2037 | 50 | 56 | 1.47 | FAIL | нет |
| L08 | tank | 3143 | 66 | 60 | 1.1 | FAIL | нет |
| L08 | buffer | 1644 | 45 | 50 | 1.96 | FAIL | нет |
| L08 | zombie | 1401 | 50 | 44 | 1.09 | FAIL | нет |
| L09 | shield | 2099 | 53 | 53 | 2.05 | PASS | нет |
| L09 | spitter | 1665 | 46 | 47 | 2.96 | PASS | нет |
| L09 | toxic | 1439 | 45 | 45 | 2.11 | PASS | нет |
| L09 | tank | 3143 | 66 | 60 | 1.37 | FAIL | нет |
| L09 | buffer | 1644 | 45 | 50 | 2.95 | PASS | нет |
| L09 | zombie | 1401 | 50 | 44 | 1.61 | FAIL | нет |
| L10 | shield | 2099 | 53 | 53 | 1.77 | FAIL | нет |
| L10 | spitter | 1665 | 46 | 47 | 2.54 | PASS | нет |
| L10 | toxic | 2176 | 52 | 57 | 2.21 | PASS | нет |
| L10 | tank | 3143 | 66 | 60 | 1.17 | FAIL | нет |
| L10 | buffer | 1644 | 45 | 50 | 2.53 | PASS | нет |
| L10 | zombie | 1401 | 50 | 44 | 1.4 | FAIL | нет |

По уровню: спилл вне окон и перекрытие bbox соседей:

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

### after

| уровень | тип | пикс. спрайта | ширина | высота | контраст к полу | порог 2:1 | касается окна |
|---|---|---|---|---|---|---|---|
| L01 | shield | 1422 | 43 | 42 | 4.53 | PASS | нет |
| L01 | spitter | 862 | 44 | 41 | 6.02 | PASS | нет |
| L01 | toxic | 1392 | 45 | 45 | 5.36 | PASS | нет |
| L01 | tank | 1047 | 42 | 38 | 5.07 | PASS | нет |
| L01 | buffer | 1169 | 41 | 45 | 5.97 | PASS | нет |
| L01 | zombie | 1401 | 50 | 44 | 1.49 | FAIL | нет |
| L02 | shield | 1422 | 43 | 42 | 4.53 | PASS | нет |
| L02 | spitter | 873 | 44 | 41 | 5.91 | PASS | нет |
| L02 | toxic | 1392 | 45 | 45 | 5.39 | PASS | нет |
| L02 | tank | 1047 | 42 | 38 | 5.06 | PASS | нет |
| L02 | buffer | 1169 | 41 | 45 | 6.01 | PASS | нет |
| L02 | zombie | 1401 | 50 | 44 | 1.49 | FAIL | нет |
| L03 | shield | 1422 | 43 | 42 | 3.25 | PASS | нет |
| L03 | spitter | 902 | 44 | 41 | 4.04 | PASS | нет |
| L03 | toxic | 1392 | 45 | 45 | 3.84 | PASS | нет |
| L03 | tank | 1047 | 42 | 38 | 3.59 | PASS | нет |
| L03 | buffer | 1169 | 41 | 45 | 4.27 | PASS | нет |
| L03 | zombie | 1401 | 50 | 44 | 1.13 | FAIL | нет |
| L04 | shield | 1422 | 43 | 42 | 4.7 | PASS | нет |
| L04 | spitter | 902 | 44 | 41 | 5.8 | PASS | нет |
| L04 | toxic | 1392 | 45 | 45 | 5.59 | PASS | нет |
| L04 | tank | 1047 | 42 | 38 | 5.26 | PASS | нет |
| L04 | buffer | 1169 | 41 | 45 | 6.18 | PASS | нет |
| L04 | zombie | 1401 | 50 | 44 | 1.54 | FAIL | нет |
| L05 | shield | 1422 | 43 | 42 | 5.05 | PASS | нет |
| L05 | spitter | 901 | 44 | 41 | 6.29 | PASS | нет |
| L05 | toxic | 1392 | 45 | 45 | 6.02 | PASS | нет |
| L05 | tank | 1047 | 42 | 38 | 5.67 | PASS | нет |
| L05 | buffer | 1169 | 41 | 45 | 6.68 | PASS | нет |
| L05 | zombie | 1401 | 50 | 44 | 1.64 | FAIL | нет |
| L06 | shield | 1422 | 43 | 42 | 2.37 | PASS | нет |
| L06 | spitter | 902 | 44 | 41 | 2.96 | PASS | нет |
| L06 | toxic | 1392 | 45 | 45 | 2.8 | PASS | нет |
| L06 | tank | 1047 | 42 | 38 | 2.64 | PASS | нет |
| L06 | buffer | 2141 | 52 | 57 | 2.16 | PASS | нет |
| L06 | zombie | 1401 | 50 | 44 | 1.16 | FAIL | нет |
| L07 | shield | 1422 | 43 | 42 | 5.1 | PASS | нет |
| L07 | spitter | 902 | 44 | 41 | 6.33 | PASS | нет |
| L07 | toxic | 1392 | 45 | 45 | 6.02 | PASS | нет |
| L07 | tank | 1047 | 42 | 38 | 5.57 | PASS | нет |
| L07 | buffer | 1169 | 41 | 45 | 6.69 | PASS | нет |
| L07 | zombie | 2075 | 54 | 58 | 2.22 | PASS | нет |
| L08 | shield | 1422 | 43 | 42 | 3.12 | PASS | нет |
| L08 | spitter | 902 | 44 | 41 | 3.88 | PASS | нет |
| L08 | toxic | 1392 | 45 | 45 | 3.71 | PASS | нет |
| L08 | tank | 1047 | 42 | 38 | 3.49 | PASS | нет |
| L08 | buffer | 1169 | 41 | 45 | 4.15 | PASS | нет |
| L08 | zombie | 1401 | 50 | 44 | 1.09 | FAIL | нет |
| L09 | shield | 1422 | 43 | 42 | 5.02 | PASS | нет |
| L09 | spitter | 1835 | 48 | 55 | 4.02 | PASS | нет |
| L09 | toxic | 1392 | 45 | 45 | 5.99 | PASS | нет |
| L09 | tank | 1047 | 42 | 38 | 5.6 | PASS | нет |
| L09 | buffer | 1169 | 41 | 45 | 6.62 | PASS | нет |
| L09 | zombie | 1401 | 50 | 44 | 1.61 | FAIL | нет |
| L10 | shield | 1422 | 43 | 42 | 4.19 | PASS | нет |
| L10 | spitter | 902 | 44 | 41 | 5.22 | PASS | нет |
| L10 | toxic | 2152 | 52 | 57 | 3.51 | PASS | нет |
| L10 | tank | 3609 | 68 | 73 | 2.8 | PASS | нет |
| L10 | buffer | 1169 | 41 | 45 | 5.55 | PASS | нет |
| L10 | zombie | 2314 | 55 | 59 | 1.63 | FAIL | нет |

По уровню: спилл вне окон и перекрытие bbox соседей:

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

## Телеграфы: пиксельная проверка (решение автора 3)


### before

| уровень | слот | контраст телеграфа к полу (min по видам/фазам/направлениям) | порог 2:1 | видимая доля (min) | порог 80% | перекрыто чужими спрайтами, пикс. (min–max) |
|---|---|---|---|---|---|---|
| L01 | shield | 4.58 | PASS | 0.828 | PASS | 0–194 |
| L01 | spitter | 4.6 | PASS | 0.792 | FAIL | 0–235 |
| L01 | toxic | 3.7 | PASS | 0.854 | PASS | 0–165 |
| L01 | tank | 4.6 | PASS | 0.842 | PASS | 0–178 |
| L01 | buffer | 4.09 | PASS | 0.81 | PASS | 0–215 |
| L01 | zombie | 3.69 | PASS | 1.0 | PASS | 0–0 |
| L02 | shield | 4.53 | PASS | 0.814 | PASS | 0–210 |
| L02 | spitter | 4.6 | PASS | 0.814 | PASS | 0–210 |
| L02 | toxic | 3.69 | PASS | 0.854 | PASS | 0–165 |
| L02 | tank | 4.59 | PASS | 0.842 | PASS | 0–178 |
| L02 | buffer | 4.14 | PASS | 0.81 | PASS | 0–215 |
| L02 | zombie | 3.68 | PASS | 1.0 | PASS | 0–0 |
| L03 | shield | 3.22 | PASS | 0.828 | PASS | 0–194 |
| L03 | spitter | 3.24 | PASS | 0.814 | PASS | 0–210 |
| L03 | toxic | 2.81 | PASS | 0.854 | PASS | 0–165 |
| L03 | tank | 3.27 | PASS | 0.842 | PASS | 0–178 |
| L03 | buffer | 3.2 | PASS | 0.81 | PASS | 0–215 |
| L03 | zombie | 2.81 | PASS | 1.0 | PASS | 0–0 |
| L04 | shield | 4.72 | PASS | 0.828 | PASS | 0–194 |
| L04 | spitter | 4.74 | PASS | 0.814 | PASS | 0–210 |
| L04 | toxic | 3.87 | PASS | 0.854 | PASS | 0–165 |
| L04 | tank | 4.73 | PASS | 0.842 | PASS | 0–178 |
| L04 | buffer | 4.07 | PASS | 0.81 | PASS | 0–215 |
| L04 | zombie | 3.85 | PASS | 1.0 | PASS | 0–0 |
| L05 | shield | 4.69 | PASS | 0.814 | PASS | 0–210 |
| L05 | spitter | 5.15 | PASS | 0.814 | PASS | 0–210 |
| L05 | toxic | 4.05 | PASS | 0.823 | PASS | 0–200 |
| L05 | tank | 5.15 | PASS | 0.842 | PASS | 0–178 |
| L05 | buffer | 4.38 | PASS | 0.779 | FAIL | 0–250 |
| L05 | zombie | 4.05 | PASS | 1.0 | PASS | 0–0 |
| L06 | shield | 2.39 | PASS | 0.828 | PASS | 0–194 |
| L06 | spitter | 2.37 | PASS | 0.814 | PASS | 0–210 |
| L06 | toxic | 2.25 | PASS | 0.854 | PASS | 0–165 |
| L06 | tank | 2.39 | PASS | 0.814 | PASS | 0–210 |
| L06 | buffer | 2.41 | PASS | 0.81 | PASS | 0–215 |
| L06 | zombie | 2.23 | PASS | 1.0 | PASS | 0–0 |
| L07 | shield | 4.88 | PASS | 0.828 | PASS | 0–194 |
| L07 | spitter | 5.15 | PASS | 0.814 | PASS | 0–210 |
| L07 | toxic | 4.07 | PASS | 0.854 | PASS | 0–165 |
| L07 | tank | 5.14 | PASS | 0.814 | PASS | 0–210 |
| L07 | buffer | 4.44 | PASS | 0.81 | PASS | 0–215 |
| L07 | zombie | 4.08 | PASS | 1.0 | PASS | 0–0 |
| L08 | shield | 3.18 | PASS | 0.828 | PASS | 0–194 |
| L08 | spitter | 3.18 | PASS | 0.814 | PASS | 0–210 |
| L08 | toxic | 2.84 | PASS | 0.854 | PASS | 0–165 |
| L08 | tank | 3.18 | PASS | 0.842 | PASS | 0–178 |
| L08 | buffer | 3.18 | PASS | 0.81 | PASS | 0–215 |
| L08 | zombie | 2.82 | PASS | 1.0 | PASS | 0–0 |
| L09 | shield | 4.95 | PASS | 0.828 | PASS | 0–194 |
| L09 | spitter | 5.08 | PASS | 0.814 | PASS | 0–210 |
| L09 | toxic | 4.02 | PASS | 0.854 | PASS | 0–165 |
| L09 | tank | 5.08 | PASS | 0.842 | PASS | 0–178 |
| L09 | buffer | 4.18 | PASS | 0.81 | PASS | 0–215 |
| L09 | zombie | 4.01 | PASS | 1.0 | PASS | 0–0 |
| L10 | shield | 4.25 | PASS | 0.828 | PASS | 0–194 |
| L10 | spitter | 4.25 | PASS | 0.814 | PASS | 0–210 |
| L10 | toxic | 4.25 | PASS | 0.854 | PASS | 0–165 |
| L10 | tank | 4.24 | PASS | 0.842 | PASS | 0–178 |
| L10 | buffer | 3.84 | PASS | 0.81 | PASS | 0–215 |
| L10 | zombie | 4.24 | PASS | 1.0 | PASS | 0–0 |

### after

| уровень | слот | контраст телеграфа к полу (min по видам/фазам/направлениям) | порог 2:1 | видимая доля (min) | порог 80% | перекрыто чужими спрайтами, пикс. (min–max) |
|---|---|---|---|---|---|---|
| L01 | shield | 4.58 | PASS | 0.875 | PASS | 0–141 |
| L01 | spitter | 4.6 | PASS | 0.823 | PASS | 0–200 |
| L01 | toxic | 3.7 | PASS | 0.923 | PASS | 0–87 |
| L01 | tank | 4.6 | PASS | 0.852 | PASS | 0–167 |
| L01 | buffer | 4.09 | PASS | 0.835 | PASS | 0–187 |
| L01 | zombie | 3.69 | PASS | 1.0 | PASS | 0–0 |
| L02 | shield | 4.53 | PASS | 0.875 | PASS | 0–141 |
| L02 | spitter | 4.6 | PASS | 0.823 | PASS | 0–200 |
| L02 | toxic | 3.69 | PASS | 0.923 | PASS | 0–87 |
| L02 | tank | 4.59 | PASS | 0.852 | PASS | 0–167 |
| L02 | buffer | 4.14 | PASS | 0.835 | PASS | 0–187 |
| L02 | zombie | 3.68 | PASS | 1.0 | PASS | 0–0 |
| L03 | shield | 3.22 | PASS | 0.875 | PASS | 0–141 |
| L03 | spitter | 3.27 | PASS | 0.823 | PASS | 0–200 |
| L03 | toxic | 3.12 | PASS | 0.924 | PASS | 0–86 |
| L03 | tank | 3.26 | PASS | 0.855 | PASS | 0–163 |
| L03 | buffer | 3.21 | PASS | 0.845 | PASS | 0–176 |
| L03 | zombie | 3.17 | PASS | 1.0 | PASS | 0–0 |
| L04 | shield | 4.67 | PASS | 0.873 | PASS | 0–143 |
| L04 | spitter | 4.76 | PASS | 0.823 | PASS | 0–200 |
| L04 | toxic | 3.87 | PASS | 0.923 | PASS | 0–87 |
| L04 | tank | 4.74 | PASS | 0.852 | PASS | 0–167 |
| L04 | buffer | 4.06 | PASS | 0.835 | PASS | 0–187 |
| L04 | zombie | 3.85 | PASS | 1.0 | PASS | 0–0 |
| L05 | shield | 4.69 | PASS | 0.873 | PASS | 0–143 |
| L05 | spitter | 5.14 | PASS | 0.823 | PASS | 0–200 |
| L05 | toxic | 4.05 | PASS | 0.923 | PASS | 0–87 |
| L05 | tank | 5.15 | PASS | 0.852 | PASS | 0–167 |
| L05 | buffer | 4.38 | PASS | 0.835 | PASS | 0–187 |
| L05 | zombie | 4.05 | PASS | 1.0 | PASS | 0–0 |
| L06 | shield | 2.39 | PASS | 0.873 | PASS | 0–143 |
| L06 | spitter | 2.37 | PASS | 0.823 | PASS | 0–200 |
| L06 | toxic | 2.25 | PASS | 0.923 | PASS | 0–87 |
| L06 | tank | 2.39 | PASS | 0.814 | PASS | 0–210 |
| L06 | buffer | 2.41 | PASS | 0.835 | PASS | 0–187 |
| L06 | zombie | 2.23 | PASS | 1.0 | PASS | 0–0 |
| L07 | shield | 4.88 | PASS | 0.873 | PASS | 0–143 |
| L07 | spitter | 5.15 | PASS | 0.823 | PASS | 0–200 |
| L07 | toxic | 4.07 | PASS | 0.923 | PASS | 0–87 |
| L07 | tank | 5.14 | PASS | 0.852 | PASS | 0–167 |
| L07 | buffer | 4.44 | PASS | 0.835 | PASS | 0–187 |
| L07 | zombie | 4.08 | PASS | 1.0 | PASS | 0–0 |
| L08 | shield | 3.18 | PASS | 0.873 | PASS | 0–143 |
| L08 | spitter | 3.18 | PASS | 0.823 | PASS | 0–200 |
| L08 | toxic | 2.84 | PASS | 0.923 | PASS | 0–87 |
| L08 | tank | 3.18 | PASS | 0.852 | PASS | 0–167 |
| L08 | buffer | 3.18 | PASS | 0.835 | PASS | 0–187 |
| L08 | zombie | 2.82 | PASS | 1.0 | PASS | 0–0 |
| L09 | shield | 4.95 | PASS | 0.823 | PASS | 0–200 |
| L09 | spitter | 5.08 | PASS | 0.823 | PASS | 0–200 |
| L09 | toxic | 4.02 | PASS | 0.867 | PASS | 0–150 |
| L09 | tank | 5.09 | PASS | 0.852 | PASS | 0–167 |
| L09 | buffer | 4.18 | PASS | 0.835 | PASS | 0–187 |
| L09 | zombie | 4.01 | PASS | 1.0 | PASS | 0–0 |
| L10 | shield | 4.16 | PASS | 0.875 | PASS | 0–141 |
| L10 | spitter | 4.18 | PASS | 0.823 | PASS | 0–200 |
| L10 | toxic | 3.7 | PASS | 0.823 | PASS | 0–200 |
| L10 | tank | 4.17 | PASS | 0.855 | PASS | 0–163 |
| L10 | buffer | 3.83 | PASS | 0.779 | FAIL | 0–250 |
| L10 | zombie | 3.74 | PASS | 1.0 | PASS | 0–0 |

## Итог

- before: слотов проверено 60, FAIL 35.
- after: слотов проверено 60, FAIL 9.
- телеграф before: проверено 60 слотов×уровней, FAIL 2.
- телеграф after: проверено 60 слотов×уровней, FAIL 1.
