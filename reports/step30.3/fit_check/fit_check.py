"""Системная проверка вмещения по ui2-экранам: все обрезки с «...» на экранах, которые рисуют харнессы.

Работает в КОПИИ рабочей папки (/tmp/fitcheck), чтобы харнессы не перезаписали закоммиченные кадры.
Результат: reports/step30.3/fit_check/fit_check.txt (таблица) и fit_check.json.

Запуск: cd reports/step30.3/fit_check && PYTHONUTF8=1 /tmp/venv_arena/bin/python fit_check.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
PY = sys.executable
COPY = "/tmp/fitcheck"
OUT_DIR = os.path.join(COPY, "fc_out")

# (имя, скрипт относительно корня, аргументы; {OUT} — папка вывода копии)
JOBS = [
    ("codex (кодекс, вкладки)", "reports/step30.3/w2_2/w22_harness.py", ["after"]),
    ("pause (Esc, пауза)", "reports/step30.3/w2_3/w23_harness.py", ["after"]),
    ("skill tree (дерево умений)", "reports/step30.3/w2_4/w24_harness.py", ["after"]),
    ("camp hero panel (панель героя)", "reports/step30.3/w2_6/w26_harness.py", ["{OUT}/w26"]),
    ("pause menu w2_7", "reports/step30.3/w2_7/w27_harness.py", ["after"]),
    ("win/over screens w2_8", "reports/step30.3/w2_8/w28_harness.py", []),
    ("upgrade cards (N9/N10)", "reports/step30.3/n9_cards/c3_frames.py", ["{COPY}", "{OUT}/n9"]),
    ("upgrade banished (N10)", "reports/step30.3/n10_banished/c3_frames.py", ["{COPY}", "{OUT}/n10"]),
    ("shop", "reports/step30.3/shop_d/shop_frames.py", ["{COPY}", "{OUT}/shop"]),
    ("evolution cards (w2_9)", "reports/step30.3/w2_9/part2/c3_frames.py", ["{COPY}", "{OUT}/w29"]),
    ("test hud_clipping", "tests/test_hud_clipping.py", []),
    ("test game over ui2", "tests/test_game_over_ui2.py", []),
    ("test level select ui2", "tests/test_level_select_ui2.py", []),
    ("test results record", "tests/test_results_record.py", []),
    ("test skill tree ui2", "tests/test_skill_tree_ui2.py", []),
    ("test slot wrap", "tests/test_slot_wrap.py", []),
    ("test upgrade cards wrap", "tests/test_upgrade_cards_wrap.py", []),
]


def _copy_repo() -> None:
    shutil.rmtree(COPY, ignore_errors=True)
    os.makedirs(COPY)
    # рабочая копия без .git и без кеша ассетов (assets/ пересобирается харнессами)
    subprocess.run(
        ["bash", "-c", f"cd '{ROOT}' && tar --exclude=.git --exclude=./assets --exclude=./reports/logs -cf - . | tar -xf - -C '{COPY}'"],
        check=True,
    )


def main() -> int:
    t0 = time.time()
    _copy_repo()
    os.makedirs(OUT_DIR, exist_ok=True)
    events_dir = os.path.join(COPY, "events")
    os.makedirs(events_dir, exist_ok=True)
    status = []
    for i, (name, script, args) in enumerate(JOBS):
        log = os.path.join(events_dir, f"{i:02d}.jsonl")
        open(log, "w").close()
        subst = {"{COPY}": COPY, "{OUT}": OUT_DIR}
        real_args = []
        for a in args:
            for k, v in subst.items():
                a = a.replace(k, v)
            real_args.append(a)
        env = dict(os.environ, FITCHECK_ROOT=COPY, FITCHECK_LOG=log, PYTHONUTF8="1",
                   SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
        cmd = [PY, os.path.join(HERE, "fit_runner.py"), script] + real_args
        try:
            p = subprocess.run(cmd, cwd=COPY, env=env, capture_output=True, text=True, timeout=900)
            rc = p.returncode
            err = (p.stderr.strip().splitlines() or [""])[-1][:160]
        except subprocess.TimeoutExpired:
            rc, err = -1, "timeout 900 s"
        n = sum(1 for _ in open(log, encoding="utf-8"))
        status.append((name, script, rc, n, err))
        print(f"[{i+1:02d}/{len(JOBS)}] {name}: rc={rc}, обрезок={n}", flush=True)

    rows = []
    for i, (name, script, args) in enumerate(JOBS):
        log = os.path.join(events_dir, f"{i:02d}.jsonl")
        for line in open(log, encoding="utf-8"):
            rec = json.loads(line)
            rec["screen"] = name
            rows.append(rec)

    # уникальные обрезки: одна строка на (место, текст, роль)
    uniq = {}
    for r in rows:
        key = (r["caller"], r["text"], r["role"])
        if key not in uniq:
            uniq[key] = dict(r, screens=[r["screen"]])
        elif r["screen"] not in uniq[key]["screens"]:
            uniq[key]["screens"].append(r["screen"])
    items = sorted(uniq.values(), key=lambda r: (r["caller"], r["text"]))

    lines = []
    lines.append("# fit_check — системная проверка вмещения (ui2-экраны)")
    lines.append(f"# копия рабочей папки; прогон {time.strftime('%Y-%m-%d %H:%M:%S')}; время {time.time() - t0:.0f} с")
    lines.append("# обрезка = текст с «...» (hud_text.fit или wrap_lines с max_lines). Вне хука (прямой blit без fit) не видно — см. REPORT_fit.md.")
    lines.append("")
    lines.append("## Прогоны")
    lines.append("| экран / скрипт | rc | обрезок | стд.ошибка (последняя строка) |")
    lines.append("|---|---|---|---|")
    for name, script, rc, n, err in status:
        lines.append(f"| {name} / `{script}` | {rc} | {n} | {err.replace('|', '/')} |")
    lines.append("")
    lines.append(f"## Уникальные обрезки: {len(items)} (всего срабатываний {len(rows)})")
    lines.append("| место (файл:строка, функция) | вид | текст | роль | max_w | измерено | экраны |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in items:
        meas = r.get("measure", f"{r.get('lines_needed')}>{r.get('max_lines')} строк")
        lines.append(f"| {r['caller']} | {r['kind']} | {r['text'].replace('|', '/')} | {r['role']} | {r['max_w']} | {meas} | {', '.join(r['screens'])} |")
    by_caller = Counter(r["caller"] for r in items)
    lines.append("")
    lines.append("## По местам вызова")
    for k, v in by_caller.most_common():
        lines.append(f"- {v}× {k}")
    out_txt = os.path.join(HERE, "fit_check.txt")
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(HERE, "fit_check.json"), "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    print(f"уникальных обрезок: {len(items)}; записано {out_txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
