"""Сохранение при штатном выходе (шаг 30, часть 3, п.3).

- штатный pygame.QUIT (закрыть окно) вызывает сохранение прогресса до выхода;
- несохранённые счётчики бестиария (накопители) попадают в progress.json;
- после _finish_run прогресс уже записан: при выходе второй записи нет (защита от двойного сохранения).

Запуск: python tests/test_quit_save.py
"""
import json
import os
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
WORK = tempfile.mkdtemp()
os.chdir(WORK)

import pygame  # noqa: E402

import main as M  # noqa: E402
from save_manager import SaveManager  # noqa: E402


def _game() -> M.Game:
    g = M.Game()
    g.save.path = os.path.join(WORK, "progress.json")  # изолированный файл на тест
    return g


def _count_writes(g: M.Game) -> list:
    """Подменяет запись файла на счётчик (поведение записи не меняется: возвращаем реальный _write)."""
    writes = []
    real = g.save._write

    def counting(payload: str) -> bool:
        writes.append(len(payload))
        return real(payload)

    g.save._write = counting
    return writes


def test_quit_event_routes_to_save_before_exit() -> None:
    """Событие pygame.QUIT из очереди доходит до обработчика выхода, который сохраняет прогресс."""
    g = _game()
    calls = []
    g._on_quit = lambda: calls.append("quit")  # симуляция: выход не выполняем
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    g.handle_events()
    assert calls == ["quit"], "QUIT из очереди вызывает обработчик выхода"


def test_quit_saves_unsaved_bestiary_counters() -> None:
    """Выход с несохранёнными счётчиками бестиария: после выхода они в progress.json."""
    g = _game()
    g.save.count_kill("zombie")
    g.save.count_kill("zombie")
    g._save_on_quit()
    data = json.load(open(g.save.path, encoding="utf-8"))
    reloaded = SaveManager(path=g.save.path)
    assert reloaded.kill_count("zombie") == 2, f"счётчики сохранены при выходе: {data.get('kill_counts')}"


def test_quit_after_finish_run_does_not_write_twice() -> None:
    """После _finish_run прогресс уже записан; QUIT без изменений не делает второй записи."""
    g = _game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g._finish_run(victory=False, reached_level=1)
    writes = _count_writes(g)
    g._save_on_quit()
    assert writes == [], f"при выходе без изменений запись не нужна: записей {len(writes)}"


def test_quit_after_new_change_writes_once() -> None:
    """Изменение после _finish_run (счётчик) — при выходе записывается ровно один раз."""
    g = _game()
    g.start_new_run(level_idx=0, diff_idx=0)
    g._finish_run(victory=False, reached_level=1)
    g.save.count_kill("tank")
    writes = _count_writes(g)
    g._save_on_quit()
    g._save_on_quit()  # повтор без изменений — без записи
    assert len(writes) == 1, f"записей: {len(writes)}"


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
