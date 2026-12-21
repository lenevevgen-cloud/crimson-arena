# Оракулы (TS → эталонный вывод) для порта v1 и v2

Оракул — исходный TypeScript из `reference/` (v1) и `reference2/` (v2), выполняемый в Node через `tsx`.
Его вывод (RGBA, сетки, силуэты) — эталон, с которым побайтно сверяется Python-порт.
Выходные JSON НЕ коммитятся (большие; `/tmp` не источник правды — пересоздаются этими командами).

## Установка (один раз)
```
mkdir -p /tmp/tsx_oracle && cd /tmp/tsx_oracle && npm init -y && npm install tsx@4
```
Node 22+ уже есть в окружении. Путь `/tmp/tsx_oracle/node_modules/.bin/tsx` используется ниже.

## Команды (из корня репозитория)
| Скрипт | Что выгружает | Команда |
|---|---|---|
| `v2/dump_v2_sprite.ts` | PARTS без плаща, сетки, RGBA база/премиум, силуэт | `/tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/oracle/v2/dump_v2_sprite.ts > /tmp/oracle_v2_sprite.json` |
| `v2/verify_v2_sprite.py` | сверка порта `port2/sprite64.py` с выводом выше | `python reports/step30.3/oracle/v2/verify_v2_sprite.py /tmp/oracle_v2_sprite.json` |
| `v1/dump_v1_battle.ts` | RGBA и силуэт 4 классов v1, база и премиум, 64 px | `/tmp/tsx_oracle/node_modules/.bin/tsx reports/step30.3/oracle/v1/dump_v1_battle.ts > /tmp/oracle_v1_battle.json` |

## Правила
- Плащ v2 исключён через `EXCLUDED = {'cape'}` в `dump_v2_sprite.ts` (решение автора). Исходный `reference2/sprite64.ts` не меняется.
- Оракул не меняет исходники: только читает `reference/` и `reference2/`.
- Для каждого примитива движка v1 будет отдельный тест-оракул (контрольные наборы точек) — см. `v1/` по мере порта.
