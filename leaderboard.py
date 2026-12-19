"""
Модуль leaderboard.py — локальная таблица лидеров.
Хранится в leaderboard.txt рядом с игрой, формат — JSON-список записей
(топ-10 по счёту). Записи добавляются при смерти игрока и при победе.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import List

from appdir import data_path
from save_manager import DEFAULT_PLAYER_NAME, sanitize_name

LEADERBOARD_FILE = data_path("leaderboard.txt")
MAX_ENTRIES = 10


@dataclass(frozen=True)
class LeaderboardEntry:
    """Одна запись забега в таблице лидеров."""

    score: int
    kills: int
    hero_level: int
    reached_level: int
    date: str  # ISO-формат
    name: str = DEFAULT_PLAYER_NAME  # имя игрока, старые записи — «Без имени»


def load_entries() -> List[LeaderboardEntry]:
    """Читает таблицу из файла. Любая ошибка = пустая таблица."""
    try:
        with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, list):
            return []
        entries: List[LeaderboardEntry] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            try:
                entries.append(
                    LeaderboardEntry(
                        score=int(item.get("score", 0)),
                        kills=int(item.get("kills", 0)),
                        hero_level=int(item.get("hero_level", 1)),
                        reached_level=int(item.get("reached_level", 1)),
                        date=str(item.get("date", "")),
                        name=sanitize_name(str(item.get("name", DEFAULT_PLAYER_NAME))),
                    )
                )
            except (TypeError, ValueError):
                continue
        entries.sort(key=lambda e: (-e.score, -e.kills, -e.hero_level))
        return entries[:MAX_ENTRIES]
    except (OSError, ValueError):
        return []


def qualifies(score: int, kills: int, hero_level: int) -> bool:
    """True, если результат попадёт в топ-10: таблица не полна или результат строго лучше последнего места."""
    entries = load_entries()
    if len(entries) < MAX_ENTRIES:
        return True
    worst = entries[-1]
    return (-int(score), -int(kills), -int(hero_level)) < (-worst.score, -worst.kills, -worst.hero_level)


def add_entry(
    score: int, kills: int, hero_level: int, reached_level: int, name: str = DEFAULT_PLAYER_NAME,
) -> List[LeaderboardEntry]:
    """Добавляет результат забега и возвращает обновлённый топ-10."""
    entries = load_entries()
    entries.append(
        LeaderboardEntry(
            score=max(0, int(score)),
            kills=max(0, int(kills)),
            hero_level=max(1, int(hero_level)),
            reached_level=max(1, int(reached_level)),
            date=datetime.now().isoformat(timespec="seconds"),
            name=sanitize_name(name),
        )
    )
    entries.sort(key=lambda e: (-e.score, -e.kills, -e.hero_level))
    entries = entries[:MAX_ENTRIES]
    try:
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
            json.dump([asdict(e) for e in entries], f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    return entries
