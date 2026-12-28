"""Ход 27, п.2: кадры w1_2 (срезы 1–2) с полями (F.ENABLED=True) или без (before). Тот же frames_levels.py, без правок.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/w12_fields_h27/run_frames_fields.py <slice1|slice2> <before|after>
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SLICE, MODE = sys.argv[1], sys.argv[2]
CODE = "/home/user/crimson-arena"
sys.path.insert(0, CODE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import fields  # noqa: E402

fields.ENABLED = (MODE == "after")
sys.argv = ["frames_levels.py", CODE, MODE]
runpy.run_path(os.path.join(HERE, SLICE, "frames_levels.py"), run_name="__main__")
