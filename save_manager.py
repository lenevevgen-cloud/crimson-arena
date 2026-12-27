"""
Модуль save_manager.py — сохранение мета-прогресса Crimson Arena в progress.json.

Формат файла:
{
  "unlocked_levels": n,                 # сколько уровней открыто (минимум 1)
  "cleared": {"level_idx": max_diff},   # level_idx — 0-based, max_diff — 1..5
  "skill_points": n,                    # неизрасходованные очки мастерства
  "skill_tree": {"uid": rank},          # ранги узлов постоянного дерева умений
  "best_score": n,                      # лучший счёт за один забег
  "player_name": "имя",                 # последнее введённое имя (до 12 символов), предзаполняет ввод
  "weapons_unlocked": ["laser", ...],   # открытое кампанией оружие (шаг 22); пистолет, автомат, дробовик — всегда
  "last_class": "rifleman",             # последний выбранный класс персонажа (шаг 22 C)
  "last_level": 0,                      # последний выбранный уровень, индекс 0..9 (шаг 29 C)
  "bosses_defeated": [6],               # уровни, где побеждён босс (0-based; шаг 22 D)
  "settings": {"music_volume": x, "sound_volume": y, "all_weapons_open": false, "screen_shake": true}
}

Версия (шаг 23 A): поле "version" — текущая PROGRESS_VERSION. Файл без поля — версия 0
(старый формат): миграция заполняет отсутствующие поля дефолтами, существующие не трогает.
Файл новее текущей версии загружается как есть, с предупреждением в лог.
Сохранение всегда пишет текущую версию.
Поле "app_version" (шаг 26а) — версия игры из version.py (строка). Поля нет — до-версионность:
записывается текущая версия при первом сохранении. Поле "version" выше — версия формата, не игры.

Отсутствующий или битый файл переживается так же, как BEST_FILE в main.py:
молча берутся значения по умолчанию, игра не падает.
Запись атомарная (временный файл + os.replace), чтобы обрыв записи не
портил прогресс.
"""
from __future__ import annotations

import json
import logging
import os
import tempfile
from typing import Dict, Optional, Tuple

from appdir import data_path
from version import VERSION
from display import MODE_FULLSCREEN, valid_mode

PROGRESS_FILE = data_path("progress.json")

TOTAL_LEVELS = 10          # число уровней в LEVELS
MAX_DIFFICULTIES = 5       # верхняя граница расширяемого списка DIFFICULTIES
STARS_SHOWN = 3            # сколько звёзд рисуется на карточке

POINTS_PER_CLEAR = 6       # очки мастерства за прохождение уровня (Рядовой)
POINTS_PER_EXTRA_DIFF = 3  # +3 за каждую сложность выше I
DEFAULT_PLAYER_NAME = "Без имени"  # имя записи, если ввод пропущен (Esc)
MAX_NAME_LEN = 12                   # максимум символов в имени игрока
DEFAULT_MUSIC_VOLUME = 1.0         # громкость музыки по умолчанию (0..1): как до настроек
DEFAULT_SOUND_VOLUME = 1.0         # громкость звуков по умолчанию (0..1)

# Оружие: три открыты всегда, остальные семь — по одному за пройденный уровень кампании
# (wid -> индекс уровня, 0-based: уровень 1..7). Пройден уровень — открыто его оружие.
ALWAYS_OPEN_WEAPONS = ("pistol", "smg", "shotgun")

# Классы (шаг 22 D): рядовой открыт всегда. Остальные — по правилу (вид, индекс уровня 0-based).
# "level" — пройден уровень; "boss" — побеждён босс этого уровня.
CLASS_UNLOCK: Dict[str, Tuple[str, int]] = {
    "saboteur": ("level", 2),   # пройти уровень 3
    "drummer": ("level", 4),    # пройти уровень 5
    "berserker": ("boss", 6),   # победить босса уровня 7
}
WEAPON_CAMPAIGN_UNLOCK: Dict[str, int] = {
    "laser": 0, "grenade": 1, "minigun": 2, "plasma": 3, "missile": 4, "cryo": 5, "acid": 6,
}


def _as_int(value: object, default: int = 0, lo: int = 0, hi: int | None = None) -> int:
    """Безопасно приводит значение из JSON к int в диапазоне [lo, hi]."""
    if isinstance(value, bool):
        return default
    try:
        result = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return default
    result = max(lo, result)
    if hi is not None:
        result = min(hi, result)
    return result


def _as_unit(value: object, default: float) -> float:
    """Безопасно приводит значение из JSON к float в диапазоне [0.0, 1.0]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    if value != value:  # NaN
        return default
    return max(0.0, min(1.0, float(value)))


def is_name_char(ch: str) -> bool:
    """Допустимые символы имени: русские и латинские буквы, цифры, пробел."""
    if len(ch) != 1:
        return False
    o = ord(ch)
    return (
        ch == " " or 48 <= o <= 57 or 65 <= o <= 90 or 97 <= o <= 122
        or 0x410 <= o <= 0x44F or o in (0x401, 0x451)
    )


def clean_name(raw: str) -> str:
    """Оставляет допустимые символы, обрезает до MAX_NAME_LEN, убирает крайние пробелы. Может вернуть ''."""
    filtered = "".join(ch for ch in raw if is_name_char(ch))
    return filtered.strip()[:MAX_NAME_LEN].strip()


def sanitize_name(raw: str) -> str:
    """Имя для записи в таблице лидеров: очищенное имя или DEFAULT_PLAYER_NAME."""
    return clean_name(raw) or DEFAULT_PLAYER_NAME


DEATH_MARKS_MAX = 30       # контуры смертей прошлых забегов (шаг 29 F): хранится не больше стольких, старые уходят первыми
PROGRESS_VERSION = 15         # текущая версия формата progress.json (15 — сброс убийств боссов boss:N при смене раскладки боссов, ход 25; 14 — полный экран по умолчанию, W1.1; 13 — режим экрана, шаг 29б; ниже — см. историю) (шаг 23 A; 2 — накопители Кодекса, C; 3 — бестиарий, D; 4 — эволюции, шаг 26 D; 5 — телеметрия последнего забега, шаг 27 A; 6 — счётчики подсказок, шаг 27 E; 7 — флаг альтернативной темы, шаг 27 F; 8 — последний выбранный уровень, шаг 29 C; 9 — тряска экрана, шаг 29 A; 10 — контуры смертей прошлых забегов, шаг 29 F; 11 — презентации новых видов, шаг 30 V; 12 — встречи, счётчики убийств и смертей от видов, шаг 30 K)
_log = logging.getLogger("crimson_arena.save")


def _default_data() -> Dict[str, object]:
    return {
        "unlocked_levels": 1,
        "cleared": {},
        "skill_points": 0,
        "skill_tree": {},
        "best_score": 0,
        "player_name": "",
        "weapons_unlocked": [],
        "last_class": "rifleman",
        "last_level": 0,
        "bosses_defeated": [],
        # Накопители Кодекса (шаг 23 C): что получали/покупали хоть раз за историю
        "codex_upgrades": [],
        "codex_shop": [],
        "codex_skills": [],
        "codex_monsters": [],   # бестиарий (D): типы монстров и боссы (boss:N), убитые хоть раз
        "codex_evolutions": [], # эволюции (шаг 26 D): uid рецептов, активированных хоть раз; миграция v3 -> v4 — пусто
        # Телеметрия последнего забега (шаг 27 A/B): словарь telemetry.RunTelemetry.to_dict(); миграция v4 -> v5 — пусто
        "last_run": {},
        # Контуры смертей прошлых забегов (шаг 29 F): {level, x, y} из last_run; миграция v9 -> v10 — пусто
        "death_marks": [],
        # Презентации новых видов (шаг 30 V): виды, чей баннер уже показан (один раз за прогресс); миграция v10 -> v11 — пусто
        "presented": [],
        # Бестиарий, шаг 30 K: встреченные новые виды; число убийств по ключу; смерти от вида (накопители)
        "codex_seen": [],
        "kill_counts": {},
        "death_by": {},
        # Счётчики показанных подсказок (шаг 27 E): «зажми [F] + 1-4» — первые несколько раз; миграция v5 -> v6 — пусто
        "hint_counts": {},
        # Альтернативная цветовая тема (шаг 27 F, косметика): включается кодом в главном меню; миграция v6 -> v7 — False.
        # Не путать с app_version (версия игры) и version (версия формата).
        "alt_theme": False,
        "settings": {
            "music_volume": DEFAULT_MUSIC_VOLUME,
            "sound_volume": DEFAULT_SOUND_VOLUME,
            "all_weapons_open": False,
            "screen_shake": True,
            "display_mode": 2,  # режим экрана: 0 окно, 1 без рамки, 2 полный экран (шаг 29б; по умолчанию — полный экран, W1.1)
        },
    }


def _file_version(raw: Dict[str, object]) -> int:
    """Версия из файла; поля нет или она не число — 0 (старый формат)."""
    v = raw.get("version")
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0


def _migrate(raw: Dict[str, object]) -> Dict[str, object]:
    """Приводит словарь файла к текущей версии. Существующие значения не меняются:
    миграция только добавляет отсутствующие поля дефолтами."""
    version = _file_version(raw)
    data = dict(raw)
    if not isinstance(raw.get("app_version"), str):
        # до-версионность (шаг 26а): поля app_version нет — запишется текущая версия при первом сохранении
        _log.info("progress.json без app_version (до-версионность); будет записано %s", VERSION)
    if version > PROGRESS_VERSION:
        _log.warning(
            "progress.json: версия %s новее поддерживаемой (%s); загружено как есть",
            version, PROGRESS_VERSION,
        )
    if version < PROGRESS_VERSION:
        # старый формат (без version или версия ниже текущей): новые поля — дефолтами,
        # существующие значения не трогаем
        for key, default in _default_data().items():
            data.setdefault(key, default)
    if version < 15:
        # ход 25 (решение автора): записи убийств боссов boss:N сбрасываются — раскладка боссов по уровням изменилась,
        # старые записи относились к другим боссам. Разово, только при переходе на версию 15.
        codex = data.get("codex_monsters")
        if isinstance(codex, list):
            data["codex_monsters"] = [k for k in codex if not (isinstance(k, str) and k.startswith("boss:"))]
    if version < 14:
        # W1.1: полный экран по умолчанию. Файлы до версии 14 переводятся однократно (до этого по умолчанию было окно)
        settings = dict(data["settings"]) if isinstance(data.get("settings"), dict) else {}
        settings["display_mode"] = 2  # MODE_FULLSCREEN
        data["settings"] = settings
    data["version"] = version
    return data


def _count_map(raw: object) -> Dict[str, int]:
    """Словарь «ключ → целое ≥ 0» из файла; мусор отбрасывается (шаг 30 K)."""
    out: Dict[str, int] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                out[k] = v
    return out


def _str_set(raw: object) -> set:
    """Список строк из файла (накопители Кодекса); мусор отбрасывается."""
    if not isinstance(raw, list):
        return set()
    return {s for s in raw if isinstance(s, str) and 0 < len(s) <= 40}


class SaveManager:
    """Хранит и сохраняет мета-прогресс. Один экземпляр на игру."""

    def __init__(self, path: str = PROGRESS_FILE, total_levels: int = TOTAL_LEVELS) -> None:
        self.path = path
        self.total_levels = max(1, total_levels)
        self.unlocked_levels = 1
        self.cleared: Dict[int, int] = {}      # level_idx -> максимальная пройденная сложность (1..5)
        self.skill_points = 0
        self.skill_tree: Dict[str, int] = {}   # uid -> ранг
        self.best_score = 0
        self.player_name = ""                 # последнее введённое имя
        self.weapons_unlocked: set = set()    # открытое кампанией оружие (пистолет/автомат/дробовик — всегда)
        self.all_weapons_open = False         # переключатель «Всё оружие открыто» (settings)
        self.last_class = "rifleman"          # последний выбранный класс (валидирует main.py)
        self.last_level = 0                   # последний выбранный уровень, индекс 0-based (шаг 29 C)
        self.bosses_defeated: set = set()     # уровни (0-based), где побеждён босс (шаг 22 D)
        self.codex_upgrades: set = set()      # uid улучшений из пула, полученных хоть раз (Кодекс, C)
        self.codex_shop: set = set()          # uid товаров магазина, купленных хоть раз (Кодекс, C)
        self.codex_skills: set = set()        # uid узлов дерева, купленных хоть раз (Кодекс, C)
        self.codex_monsters: set = set()      # ключи бестиария, убитые хоть раз: "zombie", "boss:6" (D)
        self.codex_evolutions: set = set()    # uid эволюций, активированных хоть раз (шаг 26 D)
        self.presented: set = set()           # виды с показанной презентационной волной (шаг 30 V)
        self.codex_seen: set = set()          # новые виды, встреченные в бою (шаг 30 K: «встречен» до первого убийства)
        self.kill_counts: Dict[str, int] = {}  # убийства по ключу бестиария (шаг 30 K); пишутся при save()
        self.death_by: Dict[str, int] = {}     # смерти игрока от вида (шаг 30 K); пишутся при save()
        self.music_volume = DEFAULT_MUSIC_VOLUME  # громкость музыки (0..1), блок settings
        self.sound_volume = DEFAULT_SOUND_VOLUME  # громкость звуков (0..1), блок settings
        self.display_mode = MODE_FULLSCREEN   # режим экрана: окно / без рамки / полный экран (шаг 29б; по умолчанию — полный, W1.1)
        self._last_payload: Optional[str] = None  # последний записанный (или загруженный) JSON, шаг 30 часть 3
        self.load()  # _last_payload = None: при выходе первый раз пишем файл (в т. ч. миграция старого формата)

    # ------------------------------------------------------------------
    # Чтение / запись
    # ------------------------------------------------------------------
    def load(self) -> None:
        """Читает progress.json. Любая ошибка -> значения по умолчанию."""
        raw: object = None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except (OSError, ValueError):
            raw = None
        if not isinstance(raw, dict):
            raw = {}
        self._apply(_migrate(raw))

    def _apply(self, data: Dict[str, object]) -> None:
        """Валидирует и применяет словарь (защита от ручной правки файла)."""
        self.unlocked_levels = _as_int(data.get("unlocked_levels"), 1, 1, self.total_levels)
        self.cleared = {}
        cleared_raw = data.get("cleared")
        if isinstance(cleared_raw, dict):
            for key, val in cleared_raw.items():
                idx = _as_int(key, -1, -1)
                diff = _as_int(val, 0, 0, MAX_DIFFICULTIES)
                if 0 <= idx < self.total_levels and diff > 0:
                    self.cleared[idx] = diff
        self.skill_points = _as_int(data.get("skill_points"), 0, 0)
        self.skill_tree = {}
        tree_raw = data.get("skill_tree")
        if isinstance(tree_raw, dict):
            for uid, rank in tree_raw.items():
                r = _as_int(rank, 0, 0, 9)
                if isinstance(uid, str) and r > 0:
                    self.skill_tree[uid] = r
        self.best_score = _as_int(data.get("best_score"), 0, 0)
        raw_name = data.get("player_name")
        self.player_name = clean_name(raw_name) if isinstance(raw_name, str) else ""
        # Оружие: сохранённый список + выведенное из пройденных уровней (старый файл без списка — совместим)
        self.weapons_unlocked = set()
        weapons_raw = data.get("weapons_unlocked")
        if isinstance(weapons_raw, list):
            for wid in weapons_raw:
                if isinstance(wid, str) and wid in WEAPON_CAMPAIGN_UNLOCK:
                    self.weapons_unlocked.add(wid)
        for wid, idx in WEAPON_CAMPAIGN_UNLOCK.items():
            if idx in self.cleared:
                self.weapons_unlocked.add(wid)
        # Настройки: нет блока или битые поля — дефолты (старый progress.json совместим)
        settings_raw = data.get("settings")
        if not isinstance(settings_raw, dict):
            settings_raw = {}
        self.music_volume = _as_unit(settings_raw.get("music_volume"), DEFAULT_MUSIC_VOLUME)
        self.sound_volume = _as_unit(settings_raw.get("sound_volume"), DEFAULT_SOUND_VOLUME)
        self.all_weapons_open = settings_raw.get("all_weapons_open") is True
        # тряска экрана (шаг 29 A); поля нет в старых файлах — включена (миграция v8→v9)
        self.screen_shake = settings_raw.get("screen_shake") is not False
        # режим экрана (шаг 29б); мусор и поле из старых файлов — окно (миграция v12→v13)
        mode_raw = settings_raw.get("display_mode")
        self.display_mode = mode_raw if valid_mode(mode_raw) else MODE_FULLSCREEN
        last_run_raw = data.get("last_run")
        self.last_run = dict(last_run_raw) if isinstance(last_run_raw, dict) else {}
        marks_raw = data.get("death_marks")  # шаг 29 F; в старых файлах поля нет — пусто (миграция v9→v10)
        self.death_marks = []
        if isinstance(marks_raw, list):
            for mk in marks_raw[-DEATH_MARKS_MAX:]:
                if isinstance(mk, dict) and isinstance(mk.get("level"), int) and isinstance(mk.get("x"), (int, float)) \
                        and isinstance(mk.get("y"), (int, float)):
                    self.death_marks.append({"level": int(mk["level"]), "x": float(mk["x"]), "y": float(mk["y"])})
        hints_raw = data.get("hint_counts")
        self.hint_counts = {}
        if isinstance(hints_raw, dict):
            for key, val in hints_raw.items():
                n = _as_int(val, 0, 0)
                if isinstance(key, str) and n > 0:
                    self.hint_counts[key] = n
        self.alt_theme = data.get("alt_theme") is True  # шаг 27 F: косметика, мусор в файле → выключено
        self.bosses_defeated = set()
        bosses_raw = data.get("bosses_defeated")
        if isinstance(bosses_raw, list):
            for idx in bosses_raw:
                if isinstance(idx, int) and 0 <= idx < self.total_levels:
                    self.bosses_defeated.add(idx)
        self.codex_upgrades = _str_set(data.get("codex_upgrades"))
        self.codex_shop = _str_set(data.get("codex_shop"))
        self.codex_skills = _str_set(data.get("codex_skills"))
        self.codex_monsters = _str_set(data.get("codex_monsters"))
        self.codex_evolutions = _str_set(data.get("codex_evolutions"))
        self.presented = _str_set(data.get("presented"))  # шаг 30 V; в старых файлах поля нет — пусто
        self.codex_seen = _str_set(data.get("codex_seen"))  # шаг 30 K; миграция v11→v12 — пусто
        self.kill_counts = _count_map(data.get("kill_counts"))
        self.death_by = _count_map(data.get("death_by"))
        lc = data.get("last_class")
        self.last_class = lc if isinstance(lc, str) and 0 < len(lc) <= 20 else "rifleman"
        ll = data.get("last_level")
        self.last_level = ll if isinstance(ll, int) and not isinstance(ll, bool) and 0 <= ll < self.total_levels else 0
        # Согласованность: пройденный уровень открывает следующий
        for idx in self.cleared:
            self.unlocked_levels = max(self.unlocked_levels, min(self.total_levels, idx + 2))

    def to_dict(self) -> Dict[str, object]:
        return {
            "unlocked_levels": self.unlocked_levels,
            "cleared": {str(k): v for k, v in sorted(self.cleared.items())},
            "skill_points": self.skill_points,
            "skill_tree": dict(sorted(self.skill_tree.items())),
            "best_score": self.best_score,
            "player_name": self.player_name,
            "weapons_unlocked": sorted(self.weapons_unlocked),
            "version": PROGRESS_VERSION,
            "app_version": VERSION,   # версия игры, пишется при каждом сохранении (шаг 26а)
            "last_class": self.last_class,
            "last_level": self.last_level,
            "bosses_defeated": sorted(self.bosses_defeated),
            "codex_upgrades": sorted(self.codex_upgrades),
            "codex_shop": sorted(self.codex_shop),
            "codex_skills": sorted(self.codex_skills),
            "codex_monsters": sorted(self.codex_monsters),
            "codex_evolutions": sorted(self.codex_evolutions),
            "presented": sorted(self.presented),
            "codex_seen": sorted(self.codex_seen),
            "kill_counts": dict(sorted(self.kill_counts.items())),
            "death_by": dict(sorted(self.death_by.items())),
            "last_run": self.last_run,
            "death_marks": self.death_marks,
            "hint_counts": dict(sorted(self.hint_counts.items())),
            "alt_theme": self.alt_theme,
            "settings": {
                "music_volume": self.music_volume,
                "sound_volume": self.sound_volume,
                "all_weapons_open": self.all_weapons_open,
                "screen_shake": self.screen_shake,
                "display_mode": self.display_mode,
            },
        }

    def _dump(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def save(self) -> bool:
        """Атомарно пишет progress.json. Возвращает False при ошибке записи."""
        payload = self._dump()
        ok = self._write(payload)
        if ok:
            self._last_payload = payload
        return ok

    def save_if_changed(self) -> bool:
        """Пишет, только если прогресс изменился с последней записи (шаг 30, часть 3, п.3).

        Нужно при выходе из игры: после _finish_run или выхода в меню прогресс уже записан, и второй записи
        не нужно. Несохранённые изменения (например, счётчики бестиария в бою) записываются."""
        if self._dump() == self._last_payload:
            return True
        return self.save()

    def _write(self, payload: str) -> bool:
        directory = os.path.dirname(os.path.abspath(self.path)) or "."
        tmp_path = ""
        try:
            fd, tmp_path = tempfile.mkstemp(prefix="progress_", suffix=".tmp", dir=directory)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(payload)
            os.replace(tmp_path, self.path)
            return True
        except OSError:
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            return False

    # ------------------------------------------------------------------
    # Уровни и сложности
    # ------------------------------------------------------------------
    def is_level_unlocked(self, level_idx: int) -> bool:
        """Уровень открыт, если он первый или пройден предыдущий (на любой сложности)."""
        if level_idx < 0 or level_idx >= self.total_levels:
            return False
        return level_idx == 0 or level_idx < self.unlocked_levels

    def max_cleared_difficulty(self, level_idx: int) -> int:
        """Максимальная пройденная сложность на уровне (0 — не пройден, 1 — I, ...)."""
        return self.cleared.get(level_idx, 0)

    def is_cleared(self, level_idx: int) -> bool:
        return self.max_cleared_difficulty(level_idx) > 0

    def is_difficulty_unlocked(self, level_idx: int, diff_idx: int, diff_count: int = MAX_DIFFICULTIES) -> bool:
        """
        diff_idx — 0-based. Сложность N+1 доступна, только если N пройдена
        на ЭТОМ уровне; сложность I доступна всегда (если открыт сам уровень).
        """
        if not self.is_level_unlocked(level_idx):
            return False
        if diff_idx < 0 or diff_idx >= diff_count:
            return False
        return diff_idx <= self.max_cleared_difficulty(level_idx)

    def highest_available_difficulty(self, level_idx: int, diff_count: int = MAX_DIFFICULTIES) -> int:
        """Индекс (0-based) максимальной доступной сложности — выбирается по умолчанию."""
        best = min(self.max_cleared_difficulty(level_idx), diff_count - 1)
        return max(0, best)

    def stars(self, level_idx: int) -> int:
        """Число звёзд на карточке: по одной за каждую пройденную сложность (до 3)."""
        return min(STARS_SHOWN, self.max_cleared_difficulty(level_idx))

    def points_for_clear(self, diff_idx: int) -> int:
        """6 очков за уровень + 3 за каждую сложность выше I (Рядовой: 60 за кампанию)."""
        return POINTS_PER_CLEAR + POINTS_PER_EXTRA_DIFF * max(0, diff_idx)

    def register_clear(self, level_idx: int, diff_idx: int, score: int = 0) -> Tuple[int, bool, bool]:
        """
        Фиксирует прохождение уровня и сразу пишет файл.
        Возвращает (начислено_очков, открыт_новый_уровень, новая_звезда).
        """
        if level_idx < 0 or level_idx >= self.total_levels:
            return 0, False, False
        diff_num = max(1, min(MAX_DIFFICULTIES, diff_idx + 1))
        new_star = diff_num > self.cleared.get(level_idx, 0)
        if new_star:
            self.cleared[level_idx] = diff_num
        for wid, idx in WEAPON_CAMPAIGN_UNLOCK.items():
            if idx == level_idx:
                self.weapons_unlocked.add(wid)  # пройден уровень — открыто его оружие
        gained = self.points_for_clear(diff_idx)
        self.skill_points += gained
        new_unlock = False
        target = min(self.total_levels, level_idx + 2)
        if target > self.unlocked_levels:
            self.unlocked_levels = target
            new_unlock = True
        if score > self.best_score:
            self.best_score = score
        self.save()
        return gained, new_unlock, new_star

    def unlock_all_levels(self) -> bool:
        """Чит Alt+1: открывает все уровни и пишет progress.json через save(). False — ошибка записи."""
        self.unlocked_levels = self.total_levels
        return self.save()

    def set_volumes(self, music: float, sound: float) -> bool:
        """Запоминает громкости (0..1) и пишет progress.json. False — ошибка записи."""
        self.music_volume = _as_unit(music, DEFAULT_MUSIC_VOLUME)
        self.sound_volume = _as_unit(sound, DEFAULT_SOUND_VOLUME)
        return self.save()

    def class_unlocked(self, cid: str) -> bool:
        """Класс открыт: рядовой всегда; остальные — по CLASS_UNLOCK."""
        if cid == "rifleman":
            return True
        rule = CLASS_UNLOCK.get(cid)
        if rule is None:
            return False
        kind, idx = rule
        return self.is_cleared(idx) if kind == "level" else idx in self.bosses_defeated

    def class_unlock_hint(self, cid: str) -> str:
        """Подпись закрытого класса: «Открывается: уровень N» или «Босс уровня N»; у открытого — пусто."""
        rule = CLASS_UNLOCK.get(cid)
        if rule is None or self.class_unlocked(cid):
            return ""
        kind, idx = rule
        return f"Открывается: уровень {idx + 1}" if kind == "level" else f"Босс уровня {idx + 1}"

    def register_boss_kill(self, level_idx: int) -> bool:
        """Побеждён босс уровня (0-based). Пишет файл. False — ошибка записи."""
        self.bosses_defeated.add(level_idx)
        return self.save()

    def set_last_level(self, level_idx: int) -> bool:
        """Запоминает выбранный уровень (0-based) и пишет файл (шаг 29 C). False — ошибка записи."""
        if not (0 <= level_idx < self.total_levels):
            return False
        self.last_level = level_idx
        return self.save()

    def set_last_class(self, cid: str) -> bool:
        """Запоминает выбранный класс и пишет файл. False — ошибка записи."""
        self.last_class = cid
        return self.save()

    def add_death_mark(self, level: int, x: float, y: float) -> bool:
        """Контур смерти (шаг 29 F): место смерти на уровне level; хранится до DEATH_MARKS_MAX. False — ошибка записи."""
        self.death_marks.append({"level": int(level), "x": round(float(x), 1), "y": round(float(y), 1)})
        del self.death_marks[:-DEATH_MARKS_MAX]
        return self.save()

    def set_screen_shake(self, flag: bool) -> bool:
        """Настройка «Тряска экрана» (шаг 29 A): действует сразу, пишется в progress.json. False — ошибка записи."""
        self.screen_shake = bool(flag)
        return self.save()

    def set_display_mode(self, mode: int) -> bool:
        """Режим экрана (шаг 29б): запоминается в progress.json и применяется при старте. Мусор — окно."""
        self.display_mode = mode if valid_mode(mode) else MODE_FULLSCREEN
        return self.save()

    def set_all_weapons_open(self, flag: bool) -> bool:
        """Переключатель «Всё оружие открыто»: действует сразу и всегда. False — ошибка записи."""
        self.all_weapons_open = bool(flag)
        return self.save()

    def weapon_open(self, wid: str) -> bool:
        """Оружие открыто: всегда открытые, открытые кампанией или весь арсенал переключателем."""
        return self.all_weapons_open or wid in ALWAYS_OPEN_WEAPONS or wid in self.weapons_unlocked

    def set_player_name(self, name: str) -> bool:
        """Запоминает последнее имя игрока и пишет progress.json. False — ошибка записи."""
        self.player_name = clean_name(name)
        return self.save()

    def update_best_score(self, score: int) -> bool:
        """Обновляет рекорд (например, при смерти). Пишет файл только при улучшении."""
        if score > self.best_score:
            self.best_score = score
            self.save()
            return True
        return False

    # ------------------------------------------------------------------
    # Дерево умений
    # ------------------------------------------------------------------
    def skill_rank(self, uid: str) -> int:
        return self.skill_tree.get(uid, 0)

    def spend_skill_points(self, cost: int) -> bool:
        """Списывает очки, если хватает. Файл не пишет — это делает purchase_skill."""
        if cost < 0 or self.skill_points < cost:
            return False
        self.skill_points -= cost
        return True

    def purchase_skill(self, uid: str, cost: int, max_rank: int) -> bool:
        """
        Покупка ранга узла: проверяет лимит ранга и баланс, списывает очки и
        сразу сохраняет. Проверку родителя делает skilltree.py (он знает граф).
        """
        rank = self.skill_rank(uid)
        if rank >= max_rank or cost < 0 or self.skill_points < cost:
            return False
        self.skill_points -= cost
        self.skill_tree[uid] = rank + 1
        self.codex_skills.add(uid)  # накопитель Кодекса: пишется при первой покупке (C)
        self.save()
        return True

    # ------------------------------------------------------------------
    # Накопители Кодекса (шаг 23 C): «открыто» = получено/куплено хоть раз
    # ------------------------------------------------------------------
    def _record_codex(self, group: set, uid: str) -> bool:
        """Добавляет uid в накопитель и пишет файл только при первом получении. True — новая запись."""
        if uid in group:
            return False
        group.add(uid)
        self.save()
        return True

    def record_upgrade_taken(self, uid: str) -> bool:
        return self._record_codex(self.codex_upgrades, uid)

    def record_shop_bought(self, uid: str) -> bool:
        return self._record_codex(self.codex_shop, uid)

    def hint_count(self, key: str) -> int:
        """Сколько раз показана подсказка key (шаг 27 E)."""
        return self.hint_counts.get(key, 0)

    def bump_hint(self, key: str) -> None:
        """Отмечает показ подсказки и сразу сохраняет файл (показов мало — запись дешёвая)."""
        self.hint_counts[key] = self.hint_count(key) + 1
        self.save()

    def set_last_run(self, data: Dict[str, object]) -> None:
        """Телеметрия конца забега (шаг 27 A): попадает в файл при ближайшем save()."""
        self.last_run = dict(data)

    def record_evolution_taken(self, uid: str) -> bool:
        """Эволюции (шаг 26 D): факт первой активации рецепта; пишется один раз, раскрывает запись в Кодексе навсегда."""
        return self._record_codex(self.codex_evolutions, uid)

    def is_seen(self, mtype: str) -> bool:
        """Новый вид встречен в бою (шаг 30 K)."""
        return mtype in self.codex_seen

    def mark_seen(self, mtype: str) -> bool:
        """Отмечает встречу вида и сразу пишет файл (один раз). True — отметка новая."""
        return self._record_codex(self.codex_seen, mtype)

    def kill_count(self, key: str) -> int:
        return self.kill_counts.get(key, 0)

    def count_kill(self, key: str) -> None:
        """Счётчик убийств (шаг 30 K): в памяти; файл пишется при ближайшем save() (конец забега)."""
        self.kill_counts[key] = self.kill_counts.get(key, 0) + 1

    def death_count(self, key: str) -> int:
        return self.death_by.get(key, 0)

    def add_death_by(self, key: str) -> None:
        """Смерть игрока от вида (шаг 30 K); файл пишется при ближайшем save() (конец забега)."""
        if key:
            self.death_by[key] = self.death_by.get(key, 0) + 1

    def is_presented(self, mtype: str) -> bool:
        """Презентация нового вида уже показана в этом прогрессе (шаг 30 V)."""
        return mtype in self.presented

    def mark_presented(self, mtype: str) -> bool:
        """Отмечает презентацию вида и сразу пишет файл. True — отметка новая."""
        return self._record_codex(self.presented, mtype)

    def record_monster_killed(self, key: str) -> bool:
        """Бестиарий (D): ключ типа («zombie») или босса («boss:6»); пишется при первом убийстве."""
        return self._record_codex(self.codex_monsters, key)

    def reset_skills_refund(self, costs_spent: int) -> None:
        """Служебный сброс дерева с возвратом очков (в игре не используется, нужен для отладки)."""
        self.skill_points += max(0, costs_spent)
        self.skill_tree.clear()
        self.save()
