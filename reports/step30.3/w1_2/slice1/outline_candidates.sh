#!/bin/bash
# Подбор тона контура (срез 1, вариант A): для каждого кандидата — пересъёмка after, чек-скрипт, итог.
# Запуск из корня репо: bash reports/step30.3/w1_2/slice1/outline_candidates.sh
set -u
cd "$(dirname "$0")"
ROOT=../../../..
for tone in "P05 0x8c 0x96 0xad" "P06 0xdf 0xe7 0xf5" "P07 0xf2 0xf6 0xff"; do
  set -- $tone
  name=$1; r=$2; g=$3; b=$4
  sed -i "s/^OUTLINE = .*/OUTLINE = ($r, $g, $b)  # $name/" $ROOT/ai2_monsters.py
  PYTHONUTF8=1 /tmp/venv_arena/bin/python frames_levels.py $ROOT after >/tmp/fl_$name.log 2>&1
  PYTHONUTF8=1 /tmp/venv_arena/bin/python check_visual.py >/tmp/cv_$name.log 2>&1
  cp check_visual_table.md /tmp/cvt_$name.md
  echo "== $name: $(grep -c FAIL /tmp/cvt_$name.md) строк FAIL в таблице"
  tail -3 /tmp/cv_$name.log
done
