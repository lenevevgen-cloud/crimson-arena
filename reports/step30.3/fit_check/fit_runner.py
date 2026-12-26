"""Раннер системной проверки вмещения (зам. 1 / мелкие фиксы): ставит хук на hud_text и запускает скрипт.

Хук пишет в FITCHECK_LOG (JSON lines) каждую обрезку с многоточием:
  kind = "fit"  — hud_text.fit: строка не влезла в max_w и обрезана;
  kind = "wrap" — hud_text.wrap_lines: строк больше max_lines, хвост обрезан.
Вызов: FITCHECK_ROOT=<копия репо> FITCHECK_LOG=<файл> python fit_runner.py <скрипт> [аргументы]
"""
import json
import os
import runpy
import sys
import traceback

ROOT = os.environ["FITCHECK_ROOT"]
LOG = os.environ["FITCHECK_LOG"]
sys.path.insert(0, ROOT)
os.chdir(ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import hud_text as HT  # noqa: E402

_orig_fit = HT.fit
_orig_wrap = HT.wrap_lines


def _caller() -> str:
    for fr in reversed(traceback.extract_stack()[:-2]):
        if "fit_runner" in fr.filename or fr.filename.endswith("hud_text.py"):
            continue
        return f"{os.path.relpath(fr.filename, ROOT)}:{fr.lineno} {fr.name}"
    return "?"


def _write(rec: dict) -> None:
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def fit(text, role, color, max_w, shadow=False):
    t = HT.normalize(text)
    m = HT.measure(t, role)
    if m > max_w:
        _write({"kind": "fit", "caller": _caller(), "text": text, "role": role, "max_w": max_w, "measure": m})
    return _orig_fit(text, role, color, max_w, shadow)


def wrap_lines(text, role, max_w, max_lines=2):
    full = _orig_wrap(text, role, max_w, max_lines=10_000)
    res = _orig_wrap(text, role, max_w, max_lines=max_lines)
    if len(full) > max_lines:
        _write({"kind": "wrap", "caller": _caller(), "text": text, "role": role, "max_w": max_w,
                "max_lines": max_lines, "lines_needed": len(full), "shown": res})
    return res


HT.fit = fit
HT.wrap_lines = wrap_lines

if __name__ == "__main__":
    script = sys.argv[1]
    sys.argv = sys.argv[1:]
    runpy.run_path(os.path.join(ROOT, script) if not os.path.isabs(script) else script, run_name="__main__")
