"""Ход 25 (решение автора): записи убийств boss:N сбрасываются разово при переходе на версию формата 15."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

import save_manager as SM  # noqa: E402


def test_version_is_15() -> None:
    assert SM.PROGRESS_VERSION == 15


def test_old_file_drops_boss_kills_and_keeps_others() -> None:
    raw = {"version": 14, "codex_monsters": ["zombie", "boss:6", "boss:10", "wasp"]}
    data = SM._migrate(raw)
    assert sorted(data["codex_monsters"]) == ["wasp", "zombie"]


def test_current_file_keeps_boss_kills() -> None:
    raw = {"version": 15, "codex_monsters": ["zombie", "boss:6"]}
    data = SM._migrate(raw)
    assert sorted(data["codex_monsters"]) == ["boss:6", "zombie"]


def main() -> int:
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for t in tests:
        t()
        print("ok ", t.__name__)
    print(f"итого: {len(tests)}/{len(tests)} тестов зелёные")
    return 0


if __name__ == "__main__":
    sys.exit(main())
