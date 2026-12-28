"""Ход 27, п.2: кадры w1_2 с включёнными полями (F.ENABLED = True) — тот же frames_levels.py, без правок.
Запуск: /tmp/venv_arena/bin/python reports/step30.3/fields_h27/w12/run_frames_fields.py <корень_кода> after
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.abspath(sys.argv[1])
sys.path.insert(0, CODE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import fields  # noqa: E402

fields.ENABLED = (sys.argv[2] == "after")  # before — процедурный пол, after — поля (ход 27)
sys.argv = ["frames_levels.py", CODE, sys.argv[2]]
runpy.run_path(os.path.join(HERE, "frames_levels.py"), run_name="__main__")
